"""Lightweight weather API - Open-Meteo (no API key required)."""
import httpx


def get_current_season(lat: float = 40.7128, lon: float = -74.0060) -> str:
    """
    Fetch current temperature and return season: summer, winter, spring, fall.
    Simple logic: temp < 5°C → winter, < 15°C → fall, < 25°C → spring, else summer.
    """
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m",
        "timezone": "auto",
    }
    with httpx.Client() as client:
        r = client.get(url, params=params)
        r.raise_for_status()
        data = r.json()
    temp = data.get("current", {}).get("temperature_2m", 20)
    if temp < 5:
        return "winter"
    if temp < 15:
        return "fall"  # or spring - use fall for simplicity
    if temp < 25:
        return "spring"
    return "summer"
