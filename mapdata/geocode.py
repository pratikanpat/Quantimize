# mapdata/geocode.py
import os
import json
import time
from typing import Tuple, Optional

from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter

CACHE_PATH = "mapdata/geocode_cache.json"


def _load_cache() -> dict:
    if not os.path.exists(CACHE_PATH):
        return {}
    try:
        with open(CACHE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _save_cache(cache: dict) -> None:
    try:
        os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)
        with open(CACHE_PATH, "w", encoding="utf-8") as f:
            json.dump(cache, f, indent=2, ensure_ascii=False)
    except Exception:
        pass


# single geolocator instance
_geolocator: Optional[Nominatim] = None
_geocode_rate_limited = None


def _get_geolocator():
    global _geolocator, _geocode_rate_limited
    if _geolocator is None:
        # user_agent must be set (identify your app)
        _geolocator = Nominatim(user_agent="quantimize_geocoder_v1")
        # RateLimiter: ensures at least 1 second between requests (respect Nominatim policy)
        _geocode_rate_limited = RateLimiter(_geolocator.geocode, min_delay_seconds=1)
    return _geocode_rate_limited


def geocode_place(place_name: str, force_refresh: bool = False) -> Tuple[float, float]:
    """
    Geocode a place name to (latitude, longitude).
    Uses a small JSON cache at mapdata/geocode_cache.json to avoid repeated requests.
    Raises ValueError if the place cannot be resolved.
    """
    place_name = place_name.strip()
    cache = _load_cache()

    if not force_refresh and place_name in cache:
        entry = cache[place_name]
        return entry["lat"], entry["lon"]

    geocode_fn = _get_geolocator()
    # attempt geocoding (retry a few times if transient failure)
    last_exc = None
    for attempt in range(3):
        try:
            location = geocode_fn(place_name)
            if location is None:
                # no result
                break
            lat = float(location.latitude)
            lon = float(location.longitude)
            cache[place_name] = {"lat": lat, "lon": lon, "timestamp": int(time.time())}
            _save_cache(cache)
            return lat, lon
        except Exception as e:
            last_exc = e
            time.sleep(1 + attempt)  # backoff
            continue

    # if we get here, geocoding failed
    msg = f"Failed to geocode '{place_name}'."
    if last_exc:
        msg += f" Last error: {last_exc}"
    raise ValueError(msg)
