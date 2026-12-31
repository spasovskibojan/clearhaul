from django.conf import settings
from django.core.cache import cache

from .http import request_json
from .trip_planner import timezone_at

NORTH_AMERICA_BBOX = "-168,24,-52,72"
MAX_RESULTS = 6
CACHE_SECONDS = 60 * 60 * 24


def search_places(query):
    """Cities first, because freight lanes are named by city. Digits mean an address or ZIP."""
    cache_key = f"geocode:{query.lower().encode().hex()}"
    places = cache.get(cache_key)
    if places is None:
        has_digits = any(character.isdigit() for character in query)
        features = [] if has_digits else _request_features(query, layer="city")
        places = _unique_places(features or _request_features(query))
        cache.set(cache_key, places, CACHE_SECONDS)
    return places


def _request_features(query, layer=None):
    params = {"q": query, "limit": MAX_RESULTS, "lang": "en", "bbox": NORTH_AMERICA_BBOX}
    if layer:
        params["layer"] = layer
    _, data = request_json("address search", "GET", f"{settings.PHOTON_URL}/api/", params=params)
    return data["features"]


def _unique_places(features):
    place_by_label = {}
    for feature in features:
        place = _to_place(feature)
        place_by_label.setdefault(place["label"], place)
    return list(place_by_label.values())


def _to_place(feature):
    properties = feature["properties"]
    lng, lat = feature["geometry"]["coordinates"]
    street = " ".join(properties[key] for key in ("housenumber", "street") if key in properties)
    parts = [
        properties.get("name"),
        street,
        properties.get("city"),
        properties.get("state") or properties.get("country"),
    ]
    return {
        "label": ", ".join(dict.fromkeys(part for part in parts if part)),
        "lat": round(lat, 5),
        "lng": round(lng, 5),
        "timezone": timezone_at((lat, lng)),
    }
