"""Google Gemini Vision API - clothing classification."""
import io
import json
import re
from pathlib import Path

import google.generativeai as genai

from config import GEMINI_API_KEY

# Smaller images = faster. Max dimension and JPEG quality for any image sent to Gemini.
_GEMINI_MAX_PX = 400
_GEMINI_JPEG_QUALITY = 78

# Valid values for robust parsing and fallbacks
VALID_TYPES = {"shirt", "pants", "dress", "shoes", "jacket", "skirt", "sweater", "accessory", "blouse", "shorts", "coat", "hat", "scarf", "bag", "other"}
VALID_STYLES = {"casual", "classy", "streetwear", "sporty", "professional", "bohemian", "minimalist"}
VALID_SEASONS = {"summer", "winter", "spring", "fall", "all-season"}
VALID_FORMALITY = {"formal", "semi-formal", "casual", "partywear"}


def _parse_safe(text: str) -> dict:
    """Extract JSON from Gemini response, handling markdown and extra text."""
    if not text or not isinstance(text, str):
        raise ValueError("Gemini response could not be parsed as JSON")
    text = text.strip()
    # Remove markdown code blocks (try first block only)
    if "```" in text:
        match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
        if match:
            text = match.group(1).strip()
    # Find JSON object boundaries - take from first { to last }
    start = text.find("{")
    end = text.rfind("}") + 1
    if start >= 0 and end > start:
        text = text[start:end]
    # Fix common issues: trailing comma before } or ]
    text = re.sub(r",\s*}", "}", text)
    text = re.sub(r",\s*]", "]", text)
    # Try parsing
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # Try with single quotes replaced (invalid JSON but some models do it)
    try:
        single = text.replace("'", '"')
        return json.loads(single)
    except json.JSONDecodeError:
        pass
    # Last resort: try to extract key:"value" pairs
    out = {}
    for key in ("type", "color", "style", "season", "formality"):
        m = re.search(rf'"{key}"\s*:\s*"([^"]*)"', text, re.IGNORECASE)
        if m:
            out[key] = m.group(1).strip()
        else:
            m = re.search(rf'"{key}"\s*:\s*\'([^\']*)\'', text, re.IGNORECASE)
            if m:
                out[key] = m.group(1).strip()
    if out:
        return out
    raise ValueError("Gemini response could not be parsed as JSON")


def _resize_image_bytes(data: bytes, mime_type: str) -> tuple[bytes, str]:
    """Resize image to max _GEMINI_MAX_PX so Gemini is fast. Returns (jpeg_bytes, 'image/jpeg')."""
    try:
        from PIL import Image
    except ImportError:
        return data, mime_type
    try:
        img = Image.open(io.BytesIO(data))
        img = img.convert("RGB")
        w, h = img.size
        if w <= _GEMINI_MAX_PX and h <= _GEMINI_MAX_PX and len(data) < 80_000:
            img.close()
            return data, mime_type
        if w >= h:
            new_w = _GEMINI_MAX_PX
            new_h = max(1, int(h * (new_w / w)))
        else:
            new_h = _GEMINI_MAX_PX
            new_w = max(1, int(w * (new_h / h)))
        img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
        out = io.BytesIO()
        img.save(out, "JPEG", quality=_GEMINI_JPEG_QUALITY, optimize=True)
        img.close()
        return out.getvalue(), "image/jpeg"
    except Exception:
        return data, mime_type


def _coerce_value(key: str, val: str | None, valid_set: set[str], default: str) -> str:
    """Coerce value to valid set; return default if invalid."""
    if not val or not isinstance(val, str):
        return default
    v = val.lower().strip()
    if v in valid_set:
        return v
    # Fuzzy match: check if any valid option is contained
    for opt in valid_set:
        if opt in v or v in opt:
            return opt
    return default


def classify_clothing(image_path: str | Path) -> dict:
    """
    Use Gemini Vision to classify a clothing item.
    Returns JSON with: type, color, style, season, formality.
    """
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY environment variable is not set")

    genai.configure(api_key=GEMINI_API_KEY)
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {path}")

    image_bytes = path.read_bytes()
    ext = path.suffix.lower()
    mime_map = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".gif": "image/gif"}
    mime_type = mime_map.get(ext, "image/jpeg")
    image_bytes, mime_type = _resize_image_bytes(image_bytes, mime_type)

    prompt = """Analyze this clothing item image and return a single JSON object with exactly these keys.
Use only these allowed values where specified:

- "type": one of shirt, pants, dress, shoes, jacket, skirt, sweater, blouse, shorts, coat, hat, scarf, bag, accessory, other
- "color": the primary color as a simple word (e.g. blue, black, white, red, navy)
- "style": one of casual, classy, streetwear, sporty, professional, bohemian, minimalist
- "season": one of summer, winter, spring, fall, all-season
- "formality": one of formal, semi-formal, casual, partywear

Return ONLY valid JSON. No markdown, no explanation, no extra text."""

    model = genai.GenerativeModel("gemini-2.5-flash")
    response = model.generate_content(
        [
        {"inline_data": {"mime_type": mime_type, "data": image_bytes}},
        prompt,
        ],
        generation_config={"max_output_tokens": 256},
    )

    if not response.candidates or not response.candidates[0].content.parts:
        raise ValueError("Gemini returned no text (possibly blocked or empty)")
    text = (response.text or "").strip()
    if not text:
        raise ValueError("Gemini returned empty text")

    try:
        raw = _parse_safe(text)
    except ValueError:
        # Parsing failed - return a safe default so upload still succeeds
        raw = {}

    return {
        "type": _coerce_value("type", raw.get("type"), VALID_TYPES, "other"),
        "color": (raw.get("color") or "unknown").strip()[:50] if isinstance(raw.get("color"), str) else "unknown",
        "style": _coerce_value("style", raw.get("style"), VALID_STYLES, "casual"),
        "season": _coerce_value("season", raw.get("season"), VALID_SEASONS, "all-season"),
        "formality": _coerce_value("formality", raw.get("formality"), VALID_FORMALITY, "casual"),
    }


def find_similar_in_wardrobe(
    query_image_path: str | Path,
    wardrobe_items: list[dict],
    uploads_dir: Path,
    max_wardrobe_images: int = 6,
) -> list[int]:
    """
    Compare a query clothing image to wardrobe item images using Gemini Vision.
    Returns list of wardrobe item ids that look similar (same type, similar color/style).
    Only considers items whose image_path exists under uploads_dir.
    """
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY environment variable is not set")

    genai.configure(api_key=GEMINI_API_KEY)
    query_path = Path(query_image_path)
    if not query_path.exists():
        raise FileNotFoundError(f"Query image not found: {query_path}")

    uploads_dir = Path(uploads_dir)
    # Build list of (wardrobe_item, path) for items that have a real image file
    valid: list[tuple[dict, Path]] = []
    for w in wardrobe_items:
        img_path = w.get("image_path")
        if not img_path or not isinstance(img_path, str):
            continue
        if img_path.startswith("demo/"):
            continue
        # Resolve path: DB stores "uploads/filename.jpg"; file is at uploads_dir/filename
        name = Path(img_path).name
        full = uploads_dir / name
        if not full.exists() and img_path.startswith("uploads/"):
            full = uploads_dir.parent / img_path
        if not full.exists():
            continue
        valid.append((w, full))

    if not valid:
        return []

    # Limit number of images sent to Gemini (query + up to max_wardrobe_images)
    valid = valid[:max_wardrobe_images]
    parts = []

    mime_map = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".gif": "image/gif"}

    query_bytes = query_path.read_bytes()
    q_ext = query_path.suffix.lower()
    q_mime = mime_map.get(q_ext, "image/jpeg")
    query_bytes, q_mime = _resize_image_bytes(query_bytes, q_mime)
    parts.append({"inline_data": {"mime_type": q_mime, "data": query_bytes}})

    for _w, w_path in valid:
        w_bytes = w_path.read_bytes()
        w_ext = w_path.suffix.lower()
        w_mime = mime_map.get(w_ext, "image/jpeg")
        w_bytes, w_mime = _resize_image_bytes(w_bytes, w_mime)
        parts.append({"inline_data": {"mime_type": w_mime, "data": w_bytes}})

    prompt = """You are comparing clothing items. Image 1 is a clothing item the user is considering buying or adding.
Images 2 through """ + str(len(valid) + 1) + """ are items already in their wardrobe.
Return a JSON object with a single key "similar_indices": a list of 1-based indices (2 to """ + str(len(valid) + 1) + """) of wardrobe images that look SIMILAR to image 1.
Consider: same type of garment (e.g. both shirts), similar color, similar style. Only include clear matches.
If none are similar, return {"similar_indices": []}.
Return ONLY valid JSON, no markdown, no explanation."""

    model = genai.GenerativeModel("gemini-2.5-flash")
    response = model.generate_content(
        parts + [prompt],
        generation_config={"max_output_tokens": 128},
    )
    if not response.candidates or not response.candidates[0].content.parts:
        return []
    text = (response.text or "").strip()
    if not text:
        return []
    raw = _parse_safe(text)
    indices_1based = raw.get("similar_indices")
    if not isinstance(indices_1based, list):
        return []

    # Map 1-based indices (2 = first wardrobe image) to wardrobe item ids
    result_ids = []
    for idx in indices_1based:
        if not isinstance(idx, int) or idx < 2 or idx > len(valid) + 1:
            continue
        w_item = valid[idx - 2][0]
        result_ids.append(w_item["id"])
    return result_ids
