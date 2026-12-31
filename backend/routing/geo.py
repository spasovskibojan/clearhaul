import math

EARTH_RADIUS_MILES = 3958.8
MILES_PER_DEGREE = 69.0


def haversine_miles(a, b):
    lat1, lng1, lat2, lng2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lng2 - lng1) / 2) ** 2
    )
    return 2 * EARTH_RADIUS_MILES * math.asin(math.sqrt(h))


def interpolate(start, end, fraction):
    return start + (end - start) * fraction


def side_point(origin, destination, offset):
    """Midpoint of a trip, pushed sideways by `offset` times the trip length."""
    lng_scale = math.cos(math.radians((origin[0] + destination[0]) / 2))
    d_lat = destination[0] - origin[0]
    d_lng = (destination[1] - origin[1]) * lng_scale
    return (
        origin[0] + d_lat / 2 + d_lng * offset,
        origin[1] + (d_lng / 2 - d_lat * offset) / lng_scale,
    )


def decode_polyline(encoded, precision=6):
    points = []
    index = lat = lng = 0
    factor = 10**precision
    while index < len(encoded):
        deltas = []
        for _ in range(2):
            shift = result = 0
            while True:
                byte = ord(encoded[index]) - 63
                index += 1
                result |= (byte & 0x1F) << shift
                shift += 5
                if byte < 0x20:
                    break
            deltas.append(~(result >> 1) if result & 1 else result >> 1)
        lat += deltas[0]
        lng += deltas[1]
        points.append((lat / factor, lng / factor))
    return points


def simplified_indexes(points, tolerance_degrees):
    """Douglas-Peucker. Returns the indexes to keep, so parallel lists stay aligned."""
    if len(points) < 3:
        return list(range(len(points)))

    keep = {0, len(points) - 1}
    stack = [(0, len(points) - 1)]
    limit = tolerance_degrees**2
    while stack:
        start, end = stack.pop()
        ax, ay = points[start]
        dx, dy = points[end][0] - ax, points[end][1] - ay
        length = dx * dx + dy * dy
        farthest, farthest_distance = None, limit
        for i in range(start + 1, end):
            px, py = points[i][0] - ax, points[i][1] - ay
            t = max(0.0, min(1.0, (px * dx + py * dy) / length)) if length else 0.0
            distance = (px - t * dx) ** 2 + (py - t * dy) ** 2
            if distance > farthest_distance:
                farthest, farthest_distance = i, distance
        if farthest is not None:
            keep.add(farthest)
            stack += [(start, farthest), (farthest, end)]
    return sorted(keep)
