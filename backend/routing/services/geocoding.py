from django.conf import settings
from django.core.cache import cache

from .http import request_json

COUNTRY_CODES = ("US", "CA", "MX")
POPULATED_PLACE = "PPL"
CANDIDATES = 50
MAX_RESULTS = 6
CACHE_SECONDS = 60 * 60 * 24


def search_places(query):
    """Cities in North America by name or ZIP code, names that start with the query first."""
    cache_key = f"geocode:{query.lower().encode().hex()}"
    places = cache.get(cache_key)
    if places is None:
        city_name = query.split(",")[0].lower()
        cities = [result for result in _request_results(query) if _is_city(result)]
        cities.sort(
            key=lambda city: (
                not city["name"].lower().startswith(city_name),
                -(city.get("population") or 0),
            )
        )
        places = _unique_places(cities)[:MAX_RESULTS]
        cache.set(cache_key, places, CACHE_SECONDS)
    return places


def _request_results(query):
    params = {"name": query, "count": CANDIDATES, "language": "en"}
    _, data = request_json(
        "place search", "GET", f"{settings.GEOCODING_URL}/v1/search", params=params
    )
    return data.get("results", [])


def _is_city(result):
    is_populated = result.get("feature_code", "").startswith(POPULATED_PLACE)
    return is_populated and result.get("country_code") in COUNTRY_CODES


def _unique_places(cities):
    place_by_label = {}
    for city in cities:
        place = _to_place(city)
        place_by_label.setdefault(place["label"], place)
    return list(place_by_label.values())


def _to_place(city):
    region = city.get("admin1") or city["country_code"]
    return {
        "label": f"{city['name']}, {region}",
        "lat": round(city["latitude"], 5),
        "lng": round(city["longitude"], 5),
        "timezone": city["timezone"],
    }
