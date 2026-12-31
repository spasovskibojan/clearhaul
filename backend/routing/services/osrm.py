import math

from django.conf import settings

from routing.exceptions import NoRouteError
from routing.geo import decode_polyline

from .http import request_json
from .truck_path import TruckPathBuilder

PROFILE = "car"
MAX_TRIP_MILES = math.inf
METERS_PER_MILE = 1609.344


def fetch_paths(stops, load_lb, alternates=0):
    """Car routes through the stops, fastest first. OSRM ignores the truck and its load."""
    coordinates = ";".join(f"{lng},{lat}" for lat, lng in stops)
    status_code, data = request_json(
        "routing",
        "GET",
        f"{settings.OSRM_URL}/route/v1/driving/{coordinates}",
        allowed_statuses=(400,),
        params={
            "alternatives": alternates or "false",
            "steps": "true",
            "overview": "false",
            "geometries": "polyline6",
            "continue_straight": "true",
        },
    )
    if status_code == 400:
        raise NoRouteError()
    return [_build_path(route) for route in data["routes"]]


def _build_path(route):
    builder = TruckPathBuilder()
    for step in (step for leg in route["legs"] for step in leg["steps"]):
        builder.add_step(
            decode_polyline(step["geometry"]),
            miles=step["distance"] / METERS_PER_MILE,
            seconds=step["duration"],
            road_names=[step.get("ref", ""), step["name"]],
        )
    return builder.build()
