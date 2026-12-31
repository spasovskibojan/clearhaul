from datetime import timedelta
from zoneinfo import ZoneInfo

import pytest
from django.core.cache import cache
from django.utils import timezone

from routing.risk import WIND
from routing.services import heatmap, trip_planner
from routing.services.truck_path import TruckPathBuilder
from routing.services.weather import HOURLY_FIELDS, Forecast

CHICAGO = {"lat": 41.8781, "lng": -87.6298}
DENVER = {"lat": 39.7392, "lng": -104.9903}
TRIP_MILES = 900
STORM_WEST_OF_LNG = -100


@pytest.fixture(autouse=True)
def clear_throttle_history():
    cache.clear()


def fake_routes(origin, destination, load_lb):
    builder = TruckPathBuilder()
    middle = ((origin[0] + destination[0]) / 2, (origin[1] + destination[1]) / 2)
    builder.add_step(
        [origin, middle, destination],
        miles=TRIP_MILES,
        seconds=TRIP_MILES / 60 * 3600,
        road_names=["I 80"],
    )
    return [builder.build()], "truck"


def fake_forecasts(points, start, end, browser_forecasts=None):
    hours = int((end - start) / timedelta(hours=1)) + 3
    first_hour = start.replace(minute=0, second=0, microsecond=0)
    return [
        Forecast(
            first_hour,
            {name: [0] * hours for name in HOURLY_FIELDS}
            | {"wind_speed_10m": [42 if lng < STORM_WEST_OF_LNG else 10] * hours},
        )
        for _, lng in points
    ]


@pytest.fixture(autouse=True)
def fake_services(monkeypatch):
    monkeypatch.setattr(trip_planner, "generate_route_options", fake_routes)
    monkeypatch.setattr(trip_planner, "fetch_forecasts", fake_forecasts)
    monkeypatch.setattr(heatmap, "fetch_forecasts", fake_forecasts)


def trip(**changes):
    tomorrow = timezone.now().astimezone(ZoneInfo("America/Chicago")) + timedelta(days=1)
    return {
        "origin": CHICAGO,
        "destination": DENVER,
        "departure": f"{tomorrow:%Y-%m-%dT08:00}",
        "load_weight": 38_000,
        "interval": 50,
    } | changes


def plan(client, **changes):
    return client.post("/api/trips/plan/", trip(**changes), content_type="application/json")


@pytest.mark.parametrize("interval", [10, 25, 50])
def test_checkpoints_follow_the_interval_and_end_at_the_destination(client, interval):
    route = plan(client, interval=interval).json()["routes"][0]
    miles = [checkpoint["mile"] for checkpoint in route["checkpoints"]]
    assert miles == list(range(0, TRIP_MILES + 1, interval))


def test_eta_includes_driving_time_and_rests(client):
    data = plan(client).json()
    departure = timezone.datetime.fromisoformat(data["departure"])
    etas = {
        checkpoint["mile"]: timezone.datetime.fromisoformat(checkpoint["eta"])
        for checkpoint in data["routes"][0]["checkpoints"]
    }
    assert etas[300] - departure == timedelta(hours=5)
    assert etas[700] - departure == timedelta(hours=11 + 40 / 60 + 10.5)


def test_departure_is_local_time_at_the_origin(client):
    data = plan(client).json()
    departure = timezone.datetime.fromisoformat(data["departure"])
    assert data["timezone"] == "America/Chicago"
    assert departure.astimezone(ZoneInfo("America/Chicago")).hour == 8


def test_miles_by_level_add_up_and_match_the_drawn_segments(client):
    route = plan(client).json()["routes"][0]
    assert sum(route["miles_by_level"].values()) == pytest.approx(TRIP_MILES, abs=1)
    assert [segment["risk_level"] for segment in route["segments"]] == ["low", "high"]
    assert route["segments"][0]["end"] == route["segments"][1]["start"]
    assert route["segments"][-1]["end"] == len(route["line"]) - 1


def test_heavier_load_changes_the_same_weather_to_severe(client):
    route = plan(client, load_weight=44_000).json()["routes"][0]
    assert route["risk_level"] == "severe"
    assert route["miles_by_level"]["high"] == 0


@pytest.mark.parametrize(
    ("changes", "field"),
    [
        ({"departure": "2020-01-01T08:00"}, "departure"),
        ({"departure": "2099-01-01T08:00"}, "departure"),
        ({"load_weight": 90_000}, "load_weight"),
        ({"interval": 30}, "interval"),
        ({"destination": CHICAGO}, "destination"),
    ],
)
def test_invalid_input_names_the_field(client, changes, field):
    response = plan(client, **changes)
    assert response.status_code == 400
    assert field in response.json()["fields"]


def test_heatmap_covers_48_hours_and_applies_the_load(client):
    response = client.post(
        "/api/heatmap/",
        {
            "points": [CHICAGO, DENVER],
            "departure": timezone.now().isoformat(),
            "load_weight": 44_000,
        },
        content_type="application/json",
    )
    data = response.json()
    assert {len(hours) for hours in data["layers"]["risk"]} == {49}
    assert len(data["layers"]["wind"]) == len(data["cells"])
    assert data["conditions"]["wind"]["limits"] == list(WIND.limits)
    assert 3 <= max(max(hours) for hours in data["layers"]["risk"]) < 4
