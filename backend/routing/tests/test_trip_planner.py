from datetime import UTC, datetime

from routing.risk import Weather, assess
from routing.services.recommendation import rank_routes
from routing.services.schedule import DrivingSchedule
from routing.services.trip_planner import Checkpoint, RoutePlan
from routing.services.truck_path import TruckPath

LONGEST_MILES = 400


def route(name, wind_by_checkpoint):
    """A route with one checkpoint every 100 miles and the given wind at each of them."""
    miles = [100 * index for index in range(len(wind_by_checkpoint))]
    checkpoints = [
        Checkpoint(
            mile,
            (40, -90),
            datetime(2026, 1, 5, tzinfo=UTC),
            risk=assess(Weather(wind, wind, rain=0, snow=0, temperature=50), load_lb=0),
        )
        for mile, wind in zip(miles, wind_by_checkpoint)
    ]
    path = TruckPath([(40, -90)] * len(miles), miles, [mile * 60 for mile in miles])
    schedule = DrivingSchedule(path.driving_seconds, include_rests=False)
    return RoutePlan(name, path, schedule, checkpoints, LONGEST_MILES)


def test_each_mile_takes_the_risk_of_its_nearest_checkpoint():
    segments = route("A", [0, 30, 40, 0]).segments
    assert [(level.key, start, end) for level, start, end in segments] == [
        ("low", 0, 50),
        ("moderate", 50, 150),
        ("high", 150, 250),
        ("low", 250, 300),
    ]


def test_extra_calm_miles_do_not_make_a_detour_look_safer():
    direct = route("direct", [0, 30, 0, 0])
    detour = route("detour", [0, 30, 0, 0, 0])
    assert direct.average_risk == detour.average_risk == 0.25
    assert rank_routes([detour, direct])[0].name == "direct"
