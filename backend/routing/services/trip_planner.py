from dataclasses import dataclass
from datetime import datetime, timedelta
from itertools import groupby, pairwise

from tzfpy import get_tz

from routing.risk import RiskAssessment, RiskLevel, Weather, assess

from .recommendation import explain, rank_routes
from .route_options import generate_route_options
from .schedule import DrivingSchedule
from .truck_path import TruckPath, name_paths
from .weather import fetch_forecasts


@dataclass
class Checkpoint:
    mile: float
    point: tuple
    eta: datetime
    weather: Weather = None
    risk: RiskAssessment = None


@dataclass
class RoutePlan:
    name: str
    path: TruckPath
    schedule: DrivingSchedule
    checkpoints: list
    longest_option_miles: float

    @property
    def segment_limits(self):
        """Miles where the road passes from one checkpoint's area to the next."""
        miles = [checkpoint.mile for checkpoint in self.checkpoints]
        middles = [(start + end) / 2 for start, end in pairwise(miles)]
        return [0, *middles, self.path.distance_miles]

    @property
    def segments(self):
        """(risk level, start mile, end mile): each mile takes its nearest checkpoint's risk."""
        pieces = zip(self.checkpoints, pairwise(self.segment_limits))
        merged = []
        for level, group in groupby(pieces, key=lambda piece: piece[0].risk.level):
            limits = [limit for _, limit in group]
            merged.append((level, limits[0][0], limits[-1][1]))
        return merged

    def miles_at(self, level):
        return round(sum(end - start for lvl, start, end in self.segments if lvl == level))

    @property
    def average_risk(self):
        """Risk per mile (0 to 4), averaged over the same distance for every option.

        With its own distance, a detour would lower its score just by adding calm miles.
        """
        weighted = sum(level * (end - start) for level, start, end in self.segments)
        return round(weighted / self.longest_option_miles, 2)

    @property
    def worst_level(self):
        return max(checkpoint.risk.level for checkpoint in self.checkpoints)

    @property
    def is_blocked(self):
        return self.worst_level == RiskLevel.NO_TRAVEL

    @property
    def duration_minutes(self):
        return round(self.schedule.elapsed_seconds(self.path.driving_seconds) / 60)


def plan_trip(
    origin,
    destination,
    departure,
    load_lb,
    interval_miles,
    include_rests,
    browser_forecasts=None,
):
    paths, routing_profile = generate_route_options(origin, destination, load_lb)
    longest_option_miles = max(path.distance_miles for path in paths)
    routes = []
    for name, path in zip(name_paths(paths), paths):
        schedule = DrivingSchedule(path.driving_seconds, include_rests)
        checkpoints = _place_checkpoints(path, schedule, departure, interval_miles)
        routes.append(RoutePlan(name, path, schedule, checkpoints, longest_option_miles))
    _add_weather(routes, departure, load_lb, browser_forecasts)
    ranked = rank_routes(routes)
    return {
        "departure": departure,
        "timezone": timezone_at(origin),
        "routing_profile": routing_profile,
        "recommendation": {
            "route_id": None if ranked[0].is_blocked else _route_id(0),
            "reason": explain(ranked),
        },
        "routes": [
            _serialize_route(route, _route_id(rank), departure) for rank, route in enumerate(ranked)
        ],
    }


def timezone_at(point):
    return get_tz(point[1], point[0]) or "UTC"


def _place_checkpoints(path, schedule, departure, interval_miles):
    miles = [*range(0, int(path.distance_miles) + 1, interval_miles)]
    if path.distance_miles - miles[-1] >= 1:
        miles.append(path.distance_miles)

    checkpoints = []
    for mile in miles:
        point, _, driving_seconds = path.at_mile(mile)
        elapsed = schedule.elapsed_seconds(driving_seconds)
        checkpoints.append(Checkpoint(mile, point, eta=departure + timedelta(seconds=elapsed)))
    return checkpoints


def _add_weather(routes, departure, load_lb, browser_forecasts):
    checkpoints = [checkpoint for route in routes for checkpoint in route.checkpoints]
    forecasts = fetch_forecasts(
        [checkpoint.point for checkpoint in checkpoints],
        start=departure,
        end=max(checkpoint.eta for checkpoint in checkpoints),
        browser_forecasts=browser_forecasts,
    )
    for checkpoint, forecast in zip(checkpoints, forecasts):
        checkpoint.weather = forecast.at(checkpoint.eta)
        checkpoint.risk = assess(checkpoint.weather, load_lb)


def _route_id(rank):
    return "ABC"[rank]


def _serialize_route(route, route_id, departure):
    line, segments = _build_line(route)
    return {
        "id": route_id,
        "name": route.name,
        "distance_miles": round(route.path.distance_miles),
        "driving_minutes": round(route.path.driving_seconds / 60),
        "duration_minutes": route.duration_minutes,
        "arrival": departure + timedelta(minutes=route.duration_minutes),
        "arrival_timezone": timezone_at(route.path.points[-1]),
        "risk_level": route.worst_level.key,
        "average_risk": route.average_risk,
        "miles_by_level": {level.key: route.miles_at(level) for level in RiskLevel},
        "line": line,
        "segments": segments,
        "rests": [_serialize_rest(route, rest, departure) for rest in route.schedule.rests],
        "checkpoints": [_serialize_checkpoint(c) for c in route.checkpoints],
    }


def _serialize_checkpoint(checkpoint):
    return {
        "mile": round(checkpoint.mile),
        "lat": round(checkpoint.point[0], 5),
        "lng": round(checkpoint.point[1], 5),
        "eta": checkpoint.eta,
        "timezone": timezone_at(checkpoint.point),
        "risk_level": checkpoint.risk.level.key,
        "reasons": checkpoint.risk.reasons,
        "weather": vars(checkpoint.weather),
    }


def _serialize_rest(route, rest, departure):
    point, mile, _ = route.path.at_driving_seconds(rest.after_driving_seconds)
    start = route.schedule.elapsed_seconds(rest.after_driving_seconds)
    return {
        "mile": round(mile),
        "lat": round(point[0], 5),
        "lng": round(point[1], 5),
        "start": departure + timedelta(seconds=start),
        "timezone": timezone_at(point),
        "minutes": rest.duration_seconds // 60,
    }


def _build_line(route):
    """The route as [lat, lng, elapsed minutes] vertices, and its segments as index ranges.

    A rest appears as two vertices at one place, so the truck stands still between them.
    """
    path, schedule = route.path, route.schedule
    segments = route.segments
    rest_by_seconds = {rest.after_driving_seconds: rest for rest in schedule.rests}

    vertices = list(zip(path.seconds, path.miles, path.points))
    for _, start_mile, _ in segments[1:]:
        point, mile, seconds = path.at_mile(start_mile)
        vertices.append((seconds, mile, point))
    for rest_seconds in rest_by_seconds:
        point, mile, _ = path.at_driving_seconds(rest_seconds)
        vertices.append((rest_seconds, mile, point))
    vertices.sort(key=lambda vertex: vertex[:2])

    line = []
    starts = []
    for seconds, mile, (lat, lng) in vertices:
        if len(starts) < len(segments) and mile >= segments[len(starts)][1]:
            starts.append(len(line))
        elapsed = schedule.elapsed_seconds(seconds)
        line.append([round(lat, 5), round(lng, 5), round(elapsed / 60, 1)])
        rest = rest_by_seconds.get(seconds)
        if rest:
            departed = elapsed + rest.duration_seconds
            line.append([round(lat, 5), round(lng, 5), round(departed / 60, 1)])

    ends = [*starts[1:], len(line) - 1]
    return line, [
        {"risk_level": level.key, "start": start, "end": end}
        for (level, _, _), start, end in zip(segments, starts, ends)
    ]
