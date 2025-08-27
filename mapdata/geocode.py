# mapdata/geocode.py
from geopy.geocoders import Nominatim
import time

_geocoder = Nominatim(user_agent="quantimize_app")

def geocode_place(place_name: str):
    # simple caching could be added
    location = _geocoder.geocode(place_name, timeout=10)
    if not location:
        raise RuntimeError(f"Geocoding failed for: {place_name}")
    # sleep a tiny bit to be polite to Nominatim
    time.sleep(1)
    return (location.latitude, location.longitude)
