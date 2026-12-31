import json
from concurrent.futures import ThreadPoolExecutor
from itertools import islice
from pathlib import Path

from django.core.cache import caches

from routing.exceptions import ExternalServiceError, NoRouteError
from routing.geo import MILES_PER_DEGREE, haversine_miles, side_point

from . import osrm, valhalla

# In order of preference. The last one has no distance limit and is never paused.
ROUTERS = (valhalla, osrm)
ROUTER_PAUSE_SECONDS = 600

ROUTE_COUNT = 3
PARALLEL_REQUESTS = 2
CANDIDATES_PER_ROUND = 2
MAX_ROUNDS = 4

MAX_DETOUR_RATIO = 1.5
MAX_DURATION_RATIO = 1.5
MAX_SHARED_FRACTION = 0.8
MAX_SHARED_FRACTION_FALLBACK = 0.95
MAX_REPEATED_FRACTION = 0.02
MIN_GAP_FRACTION = 0.07
CORRIDOR_WIDTH_FRACTION = 0.005
MIN_CORRIDOR_MILES = 0.5
MAX_CORRIDOR_MILES = 5
NEIGHBOR_STEPS = 3
SIDE_POINT_OFFSETS = (0.15, -0.15, 0.25, -0.25, 0.4, -0.4)

HUBS = [
    (hub["lat"], hub["lng"])
    for hub in json.loads(
        (Path(__file__).resolve().parent.parent / "data" / "hubs.json").read_text()
    )
]


def generate_route_options(origin, destination, load_lb):
    """Returns (paths, routing profile) from the first routing API that can serve the trip."""
    cache = caches["routes"]
    routers = [
        router
        for router in ROUTERS
        if haversine_miles(origin, destination) <= router.MAX_TRIP_MILES
        and not cache.get(f"paused:{router.PROFILE}")
    ]
    for router in routers:
        cache_key = f"{router.PROFILE}:{origin}:{destination}:{load_lb}".replace(" ", "")
        options = cache.get(cache_key)
        if options:
            return options, router.PROFILE
        try:
            options = _distinct_paths(router, origin, destination, load_lb)
        except ExternalServiceError:
            if router is routers[-1]:
                raise
            cache.set(f"paused:{router.PROFILE}", True, ROUTER_PAUSE_SECONDS)
        else:
            cache.set(cache_key, options)
            return options, router.PROFILE


def _distinct_paths(router, origin, destination, load_lb):
    """Up to three clearly different routes, fastest first.

    The routing API returns too few alternatives on many lanes, so the missing
    options are built by sending the truck through interstate hubs off the main route.
    """

    def fetch_via(via):
        try:
            return router.fetch_paths([origin, via, destination], load_lb)
        except NoRouteError:
            return []

    paths = router.fetch_paths([origin, destination], load_lb, alternates=ROUTE_COUNT - 1)
    candidates = _via_candidates(origin, destination, paths[0])

    options = _pick_distinct(paths, MAX_SHARED_FRACTION)
    for _ in range(MAX_ROUNDS):
        via_points = list(islice(candidates, CANDIDATES_PER_ROUND))
        if len(options) == ROUTE_COUNT or not via_points:
            break
        with ThreadPoolExecutor(PARALLEL_REQUESTS) as executor:
            for via_paths in executor.map(fetch_via, via_points):
                paths += [path for path in via_paths if not _doubles_back(path)]
        options = _pick_distinct(paths, MAX_SHARED_FRACTION)

    if len(options) < ROUTE_COUNT:
        options = _pick_distinct(paths, MAX_SHARED_FRACTION_FALLBACK)
    return options


def _via_candidates(origin, destination, main_path):
    """Hubs well away from the main route and each other, then plain side points."""
    min_gap = haversine_miles(origin, destination) * MIN_GAP_FRACTION
    avoided = [origin, destination, *_evenly_spaced(main_path, min_gap / 2)]

    for hub in sorted(HUBS, key=lambda hub: _detour_ratio(origin, hub, destination)):
        if _detour_ratio(origin, hub, destination) > MAX_DETOUR_RATIO:
            break
        if all(haversine_miles(hub, point) >= min_gap for point in avoided):
            avoided.append(hub)
            yield hub
    for offset in SIDE_POINT_OFFSETS:
        yield side_point(origin, destination, offset)


def _detour_ratio(start, via, end):
    via_miles = haversine_miles(start, via) + haversine_miles(via, end)
    return via_miles / max(haversine_miles(start, end), 1)


def _pick_distinct(paths, max_shared_fraction):
    options = []
    for path in sorted(paths, key=lambda path: path.driving_seconds):
        too_slow = options and (
            path.driving_seconds > options[0].driving_seconds * MAX_DURATION_RATIO
        )
        if too_slow or len(options) == ROUTE_COUNT:
            break
        if all(_shared_fraction(path, option) <= max_shared_fraction for option in options):
            options.append(path)
    return options


def _doubles_back(path):
    """True when a hub is a dead end, so the truck drives in and out on the same road."""
    corridor_miles = _corridor_miles(path)
    first_visit = {}
    repeated = 0
    points = _evenly_spaced(path, corridor_miles)
    for index, point in enumerate(points):
        first_index = first_visit.setdefault(_cell(point, corridor_miles), index)
        repeated += index - first_index > NEIGHBOR_STEPS
    return repeated / len(points) > MAX_REPEATED_FRACTION


def _corridor_miles(path):
    """How far apart two roads can be and still count as the same corridor."""
    width = path.distance_miles * CORRIDOR_WIDTH_FRACTION
    return min(max(width, MIN_CORRIDOR_MILES), MAX_CORRIDOR_MILES)


def _shared_fraction(path, other):
    """Share of `path` that runs in the same corridor as `other`."""
    corridor_miles = _corridor_miles(other)
    covered = {
        (row + d_row, col + d_col)
        for row, col in (_cell(p, corridor_miles) for p in _evenly_spaced(other, corridor_miles))
        for d_row in (-1, 0, 1)
        for d_col in (-1, 0, 1)
    }
    points = _evenly_spaced(path, corridor_miles)
    return sum(_cell(point, corridor_miles) in covered for point in points) / len(points)


def _cell(point, miles):
    size = miles / MILES_PER_DEGREE
    return round(point[0] / size), round(point[1] / size)


def _evenly_spaced(path, spacing_miles):
    count = max(int(path.distance_miles / spacing_miles), 1)
    return [path.at_mile(path.distance_miles * i / count)[0] for i in range(count + 1)]
