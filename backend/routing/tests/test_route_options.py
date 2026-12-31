import math
from collections import Counter
from types import SimpleNamespace

import pytest
from django.core.cache import caches

from routing.exceptions import ExternalServiceError
from routing.services import route_options
from routing.services.route_options import generate_route_options
from routing.services.truck_path import TruckPathBuilder, name_paths

CHICAGO = (41.8781, -87.6298)
DENVER = (39.7392, -104.9903)


@pytest.fixture(autouse=True)
def clear_cache():
    caches["routes"].clear()


def straight_path(stops, road="I 80"):
    builder = TruckPathBuilder()
    builder.add_step(stops, miles=1000, seconds=60_000, road_names=[road])
    return builder.build()


def router(profile, fetch_paths, max_trip_miles=math.inf):
    return SimpleNamespace(PROFILE=profile, MAX_TRIP_MILES=max_trip_miles, fetch_paths=fetch_paths)


def fetch_single_path(stops, load_lb, alternates=0):
    return [straight_path(stops)]


def fail(*args, **kwargs):
    raise ExternalServiceError()


def test_missing_alternatives_are_built_through_hubs(monkeypatch):
    monkeypatch.setattr(route_options, "ROUTERS", (router("truck", fetch_single_path),))
    options, profile = generate_route_options(CHICAGO, DENVER, 40_000)
    assert profile == "truck"
    assert len({tuple(option.points) for option in options}) == 3


def test_routes_that_double_back_are_rejected(monkeypatch):
    def fetch_spur_through_hub(stops, load_lb, alternates=0):
        if len(stops) == 2:
            return [straight_path(stops)]
        origin, hub, destination = stops
        middle = ((origin[0] + destination[0]) / 2, (origin[1] + destination[1]) / 2)
        return [straight_path([origin, middle, hub, middle, destination])]

    monkeypatch.setattr(route_options, "ROUTERS", (router("truck", fetch_spur_through_hub),))
    options, _ = generate_route_options(CHICAGO, DENVER, 40_000)
    assert len(options) == 1


def test_backup_router_takes_over_when_the_first_is_down(monkeypatch):
    routers = (router("truck", fail), router("car", fetch_single_path))
    monkeypatch.setattr(route_options, "ROUTERS", routers)
    assert generate_route_options(CHICAGO, DENVER, 40_000)[1] == "car"


def test_router_is_skipped_beyond_its_distance_limit(monkeypatch):
    routers = (router("truck", fail, max_trip_miles=750), router("car", fetch_single_path))
    monkeypatch.setattr(route_options, "ROUTERS", routers)
    assert generate_route_options(CHICAGO, DENVER, 40_000)[1] == "car"
    assert caches["routes"].get("paused:truck") is None


def test_error_when_every_router_is_down(monkeypatch):
    monkeypatch.setattr(route_options, "ROUTERS", (router("truck", fail), router("car", fail)))
    with pytest.raises(ExternalServiceError):
        generate_route_options(CHICAGO, DENVER, 40_000)


def test_speed_is_capped_at_the_truck_governor():
    builder = TruckPathBuilder()
    builder.add_step([CHICAGO, DENVER], miles=65, seconds=60, road_names=[])
    assert builder.build().driving_seconds == 3600


def test_route_names_use_the_road_that_sets_them_apart():
    paths = [
        SimpleNamespace(road_miles=Counter({"I-80": 660, "I-76": 180, "I-88": 140})),
        SimpleNamespace(road_miles=Counter({"I-80": 577, "I-76": 180, "I-74": 170})),
    ]
    assert name_paths(paths) == ["I-80 / I-88", "I-80 / I-74"]
