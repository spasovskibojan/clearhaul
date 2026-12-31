import pytest
from django.core.cache import cache

from routing.services import geocoding


def city(name, region, population, country="US", feature="PPL"):
    return {
        "name": name,
        "admin1": region,
        "country_code": country,
        "feature_code": feature,
        "population": population,
        "latitude": 40.0,
        "longitude": -100.0,
        "timezone": "America/Chicago",
    }


@pytest.fixture(autouse=True)
def empty_cache():
    cache.clear()


def search(monkeypatch, query, data):
    monkeypatch.setattr(geocoding, "request_json", lambda *args, **kwargs: (200, data))
    return [place["label"] for place in geocoding.search_places(query)]


def test_matching_names_come_first_then_larger_cities(monkeypatch):
    results = [
        city("Salt Lake", "Hawaii", 38_833),
        city("Albuquerque", "New Mexico", 564_559),
        city("Salt Lake City", "Utah", 215_548),
    ]
    assert search(monkeypatch, "salt lake, us", {"results": results}) == [
        "Salt Lake City, Utah",
        "Salt Lake, Hawaii",
        "Albuquerque, New Mexico",
    ]


def test_only_north_american_cities_are_returned_once(monkeypatch):
    results = [
        city("Salt Lake", "South Australia", None, country="AU"),
        city("Salt Lake Dam", "South Dakota", None, feature="DAM"),
        city("Omaha", "Texas", None),
        city("Omaha", "Texas", 993),
    ]
    assert search(monkeypatch, "omaha", {"results": results}) == ["Omaha, Texas"]


def test_no_match_is_an_empty_list(monkeypatch):
    assert search(monkeypatch, "zzzz", {}) == []
