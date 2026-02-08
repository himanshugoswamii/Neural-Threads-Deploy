"""DeclutterAgent - suggests donation for in-season items not worn within the time threshold."""
from datetime import datetime, timedelta, timezone

import google.generativeai as genai

from config import GEMINI_API_KEY
from weather_service import get_current_season

# Demo: 5 minutes from last outfit suggestion (use days for production)
MINUTES_THRESHOLD = 5


def _item_season_matches(item_season: str, current_season: str) -> bool:
    """True if item is suitable for current season (in-season)."""
    if not item_season:
        return False
    s = item_season.lower().strip()
    if s == "all-season":
        return True
    c = current_season.lower().strip()
    return s == c


def _parse_datetime(val) -> datetime | None:
    """Parse last_worn from string or datetime."""
    if val is None:
        return None
    if isinstance(val, datetime):
        return val
    if isinstance(val, str):
        try:
            return datetime.fromisoformat(val.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


class DeclutterAgent:
    """Suggests in-season items to donate: match current season but not worn in MINUTES_THRESHOLD."""

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or GEMINI_API_KEY
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY required for DeclutterAgent")

    def suggest(
        self,
        wardrobe_items: list[dict],
        current_season: str | None = None,
        lat: float = 40.7128,
        lon: float = -74.0060,
    ) -> list[dict]:
        """
        Returns list of { item, explanation } for items to donate.
        Rule: item matches current season AND not worn within MINUTES_THRESHOLD (or never worn).
        """
        season = current_season or get_current_season(lat, lon)
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=MINUTES_THRESHOLD)

        to_donate = []
        for it in wardrobe_items:
            last_worn = _parse_datetime(it.get("last_worn"))
            item_season = it.get("season", "")
            # Only in-season items
            if not _item_season_matches(item_season, season):
                continue
            # Include if never worn (demo) or not worn within threshold
            if last_worn is not None and last_worn > cutoff:
                continue

            desc = f"{it.get('color', '')} {it.get('type', 'item')}".strip() or str(it)
            to_donate.append({**it, "_desc": desc})

        if not to_donate:
            return []

        genai.configure(api_key=self.api_key)
        model = genai.GenerativeModel("gemini-2.5-flash")

        result = []
        for it in to_donate:
            desc = it.get("_desc", str(it))
            prompt = f"""You are a friendly declutter assistant. This item matches the current season but the user hasn't worn it in 5 minutes from their last outfit suggestion (or never). They're considering donating it:
- {desc}
- Season: {it.get('season', 'unknown')}
- Style: {it.get('style', 'unknown')}
- Last worn: 5+ minutes from last outfit suggestion (or never)
- Current season: {season}

Write one brief, warm sentence (15-25 words) explaining why donating this in-season item makes sense since they're not wearing it. Be encouraging, not judgmental. No quotes or markdown. Just the sentence."""

            try:
                resp = model.generate_content(prompt)
                if resp.candidates and resp.candidates[0].content.parts:
                    explanation = (resp.text or "").strip()
                    if explanation and explanation.startswith('"'):
                        explanation = explanation.strip('"')
                else:
                    explanation = ""
            except Exception:
                explanation = ""
            if not explanation:
                explanation = "You haven't worn this in-season piece in a while—someone else could get good use out of it."
            item_out = {k: v for k, v in it.items() if not k.startswith("_")}
            for k, v in item_out.items():
                if hasattr(v, "isoformat"):
                    item_out[k] = v.isoformat()
            result.append({
                "item": item_out,
                "explanation": explanation or "Consider donating—hasn't been worn in 5 minutes from last outfit suggestion.",
            })

        return result
