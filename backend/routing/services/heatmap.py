import math
from datetime import timedelta

from routing.geo import MILES_PER_DEGREE, haversine_miles
from routing.risk import CONDITIONS, severity

from .weather import fetch_forecasts

FORECAST_HOURS = 48
FULL_VISIBILITY_MILES = 25
CORRIDOR_RADIUS_MILES = 70
MAX_CELLS = 120
GRID_STEPS_DEGREES = (0.125, 0.2, 0.25, 0.4, 0.5, 0.75, 1.0, 1.5, 2.0)


def build_heatmap(points, departure, load_lb, browser_forecasts=None):
    """Weather on a grid around the routes for every hour from 0 to 48 after departure."""
    step, cells, visibility = _corridor_grid(points)
    moments = [departure + timedelta(hours=hour) for hour in range(FORECAST_HOURS + 1)]
    forecasts = fetch_forecasts(
        [(row * step, col * step) for row, col in cells],
        moments[0],
        moments[-1],
        browser_forecasts=browser_forecasts,
    )
    weather_by_cell = [[forecast.at(moment) for moment in moments] for forecast in forecasts]
    layers = {
        condition.name: [
            [weather.value(condition) for weather in hours] for hours in weather_by_cell
        ]
        for condition in CONDITIONS
    }
    layers["risk"] = [
        [round(severity(weather, load_lb), 2) for weather in hours] for hours in weather_by_cell
    ]
    return {
        "departure": departure,
        "hours": FORECAST_HOURS,
        "step": step,
        "cells": cells,
        "visibility": visibility,
        "layers": layers,
        "conditions": {
            condition.name: {
                "unit": condition.unit,
                "limits": condition.limits,
                "no_travel_at_limit": condition.no_travel_at_limit,
            }
            for condition in CONDITIONS
        },
    }


def _corridor_grid(points):
    """The finest grid that covers the corridor within the weather API budget."""
    for step in GRID_STEPS_DEGREES:
        distance_by_cell = _corridor_cells(points, step)
        if len(distance_by_cell) <= MAX_CELLS:
            break
    cells = sorted(distance_by_cell)
    return step, cells, [_visibility(distance_by_cell[cell]) for cell in cells]


def _corridor_cells(points, step):
    """Grid cells near the routes, with the distance from each to the closest route point."""
    distance_by_cell = {}
    for lat, lng in points:
        lng_miles = MILES_PER_DEGREE * math.cos(math.radians(lat))
        row_reach = CORRIDOR_RADIUS_MILES / MILES_PER_DEGREE / step
        col_reach = CORRIDOR_RADIUS_MILES / lng_miles / step
        row, col = lat / step, lng / step

        for r in range(math.ceil(row - row_reach), math.floor(row + row_reach) + 1):
            for c in range(math.ceil(col - col_reach), math.floor(col + col_reach) + 1):
                distance = haversine_miles((lat, lng), (r * step, c * step))
                if distance <= distance_by_cell.get((r, c), CORRIDOR_RADIUS_MILES):
                    distance_by_cell[(r, c)] = distance
    return distance_by_cell


def _visibility(distance_miles):
    """1 near the route, fading to 0 at the edge of the corridor."""
    fade_miles = CORRIDOR_RADIUS_MILES - FULL_VISIBILITY_MILES
    return round(min((CORRIDOR_RADIUS_MILES - distance_miles) / fade_miles, 1), 2)
