import re
from bisect import bisect_left
from collections import Counter
from dataclasses import dataclass, field

from routing.geo import haversine_miles, interpolate, simplified_indexes

GOVERNED_SPEED_MPH = 65
SIMPLIFY_TOLERANCE_DEGREES = 0.0003
MIN_NAMED_SHARE = 0.02
HIGHWAY_PATTERN = re.compile(r"\b(I|US) (\d+)")


@dataclass
class TruckPath:
    """A drivable line. `miles` and `seconds` are cumulative and match `points` by index."""

    points: list
    miles: list
    seconds: list
    road_miles: Counter = field(default_factory=Counter)

    @property
    def distance_miles(self):
        return self.miles[-1]

    @property
    def driving_seconds(self):
        return self.seconds[-1]

    def at_mile(self, mile):
        return self._interpolate(self.miles, mile)

    def at_driving_seconds(self, seconds):
        return self._interpolate(self.seconds, seconds)

    def _interpolate(self, axis, value):
        """Returns (point, mile, seconds) at a position on one of the cumulative axes."""
        end = min(max(bisect_left(axis, value), 1), len(axis) - 1)
        start = end - 1
        span = axis[end] - axis[start]
        fraction = min(max((value - axis[start]) / span, 0), 1) if span else 0
        a, b = self.points[start], self.points[end]
        return (
            (interpolate(a[0], b[0], fraction), interpolate(a[1], b[1], fraction)),
            interpolate(self.miles[start], self.miles[end], fraction),
            interpolate(self.seconds[start], self.seconds[end], fraction),
        )


def name_paths(paths):
    """Main highway plus the one that sets the route apart, like "I-80 / I-74"."""
    return [
        _path_name(path.road_miles, [other.road_miles for other in paths if other is not path])
        for path in paths
    ]


def _path_name(road_miles, other_road_miles):
    def unshared_miles(road):
        return road_miles[road] - max((miles[road] for miles in other_road_miles), default=0)

    main_roads = [
        road
        for road, miles in road_miles.most_common()
        if miles >= road_miles.total() * MIN_NAMED_SHARE
    ]
    distinctive = sorted(main_roads[1:], key=unshared_miles, reverse=True)
    return " / ".join(main_roads[:1] + distinctive[:1]) or "Local roads"


class TruckPathBuilder:
    """Collects the steps of a routing response, whichever API it came from."""

    def __init__(self):
        self.points = []
        self.miles = []
        self.seconds = []
        self.road_miles = Counter()

    def add_step(self, points, miles, seconds, road_names):
        """Spreads the step over its points, so ETAs follow the speed of each road."""
        if not self.points:
            self._append(points[0], 0, 0)
        seconds = max(seconds, miles / GOVERNED_SPEED_MPH * 3600)
        lengths = [haversine_miles(a, b) for a, b in zip(points, points[1:])]
        total = sum(lengths)
        if not total:
            return
        for point, length in zip(points[1:], lengths):
            share = length / total
            self._append(point, self.miles[-1] + miles * share, self.seconds[-1] + seconds * share)
        highway = _highway_name(road_names)
        if highway:
            self.road_miles[highway] += miles

    def _append(self, point, mile, second):
        self.points.append(point)
        self.miles.append(mile)
        self.seconds.append(second)

    def build(self):
        kept = simplified_indexes(self.points, SIMPLIFY_TOLERANCE_DEGREES)
        return TruckPath(
            points=[self.points[i] for i in kept],
            miles=[self.miles[i] for i in kept],
            seconds=[self.seconds[i] for i in kept],
            road_miles=self.road_miles,
        )


def _highway_name(road_names):
    for road_name in road_names:
        match = HIGHWAY_PATTERN.search(road_name)
        if match:
            return f"{match[1]}-{match[2]}"
    return None
