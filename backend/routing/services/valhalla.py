from django.conf import settings

from routing.exceptions import NoRouteError
from routing.geo import decode_polyline

from .http import request_json
from .truck_path import TruckPathBuilder

PROFILE = "truck"

# The public server rejects requests above 1,500 km (930 mi) of straight-line distance,
# and detours through a hub need some of that.
MAX_TRIP_MILES = 750

EMPTY_TRUCK_LB = 35_000
LB_PER_METRIC_TON = 2204.62
VIA_SEARCH_RADIUS_METERS = 200


def fetch_paths(stops, load_lb, alternates=0):
    """Truck routes through the stops, fastest first."""
    status_code, data = request_json(
        "routing",
        "POST",
        f"{settings.VALHALLA_URL}/route",
        allowed_statuses=(400,),
        json={
            "locations": [
                _location(stop, is_via=0 < index < len(stops) - 1)
                for index, stop in enumerate(stops)
            ],
            "costing": "truck",
            "costing_options": {
                "truck": {"weight": round((EMPTY_TRUCK_LB + load_lb) / LB_PER_METRIC_TON, 1)}
            },
            "alternates": alternates,
            "units": "miles",
        },
    )
    if status_code == 400:
        raise NoRouteError()
    trips = [data["trip"]] + [option["trip"] for option in data.get("alternates", [])]
    return [_build_path(trip) for trip in trips]


def _location(stop, *, is_via):
    location = {"lat": stop[0], "lon": stop[1]}
    if is_via:
        location["type"] = "through"
        location["radius"] = VIA_SEARCH_RADIUS_METERS
        location["search_filter"] = {"min_road_class": "primary"}
    return location


def _build_path(trip):
    builder = TruckPathBuilder()
    for leg in trip["legs"]:
        points = decode_polyline(leg["shape"])
        for maneuver in leg["maneuvers"]:
            begin, end = maneuver["begin_shape_index"], maneuver["end_shape_index"]
            builder.add_step(
                points[begin : end + 1],
                miles=maneuver["length"],
                seconds=maneuver["time"],
                road_names=maneuver.get("street_names", []),
            )
    return builder.build()
