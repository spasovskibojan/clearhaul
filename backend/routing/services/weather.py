from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from django.conf import settings
from django.core.cache import cache

from routing.exceptions import ExternalServiceError, ServiceBusyError, WeatherBusyError
from routing.geo import interpolate
from routing.risk import Weather

from .http import request_json

HOURLY_FIELDS = (
    "wind_speed_10m",
    "wind_gusts_10m",
    "temperature_2m",
    "rain",
    "showers",
    "snowfall",
)
BATCH_SIZE = 150
PARALLEL_REQUESTS = 3
MIN_WINDOW = timedelta(days=4)
SECONDS_PER_HOUR = 3600


@dataclass(frozen=True)
class Forecast:
    first_hour: datetime
    hourly: dict

    def at(self, moment):
        """Weather at any minute, rounded to the precision shown to the driver.

        Wind and temperature are instant values, so they are interpolated. Rain and
        snow are totals of the hour that ends at each timestamp, so 14:20 uses 15:00.
        """
        hours = (moment - self.first_hour).total_seconds() / SECONDS_PER_HOUR
        index = int(hours)
        fraction = hours - index

        def instant(name):
            values = self.hourly[name]
            return round(interpolate(values[index], values[index + 1], fraction), 1)

        def hour_total(name):
            return self.hourly[name][index + 1]

        return Weather(
            wind=instant("wind_speed_10m"),
            gust=instant("wind_gusts_10m"),
            temperature=instant("temperature_2m"),
            rain=round(hour_total("rain") + hour_total("showers"), 2),
            snow=round(hour_total("snowfall"), 2),
        )


def fetch_forecasts(points, start, end, browser_forecasts=None):
    """One hourly forecast per point, in the same order, covering start to end.

    The free API counts locations, not hours. Whole days are fetched, so a new departure
    hour, load or checkpoint interval on the same lane is mostly served from the cache.

    `browser_forecasts` holds what the browser fetched after a WeatherBusyError. It is used
    for this request only, because cached values are shared with other users.
    """
    first_hour = start.astimezone(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    last_hour = max(first_hour + MIN_WINDOW, end + timedelta(hours=2))
    last_hour = last_hour.replace(minute=0, second=0, microsecond=0)

    locations = [(round(lat, 2), round(lng, 2)) for lat, lng in points]
    key_by_location = {
        location: f"weather:{location[0]}:{location[1]}:{first_hour:%Y%m%d%H}:{last_hour:%Y%m%d%H}"
        for location in locations
    }
    hourly_by_key = cache.get_many(key_by_location.values())
    if browser_forecasts:
        hours = int((last_hour - first_hour) / timedelta(hours=1)) + 1
        for location, key in key_by_location.items():
            hourly = browser_forecasts.get(f"{location[0]},{location[1]}")
            if key not in hourly_by_key and _is_complete(hourly, hours):
                hourly_by_key[key] = hourly
    missing = [location for location, key in key_by_location.items() if key not in hourly_by_key]
    batches = [missing[i : i + BATCH_SIZE] for i in range(0, len(missing), BATCH_SIZE)]
    requests = [_build_request(batch, first_hour, last_hour) for batch in batches]

    try:
        with ThreadPoolExecutor(PARALLEL_REQUESTS) as executor:
            results = list(executor.map(_request_hourly, requests))
    except ServiceBusyError as error:
        raise WeatherBusyError(error.retry_after, requests) from error
    fetched = {
        key_by_location[location]: hourly
        for batch, result in zip(batches, results)
        for location, hourly in zip(batch, result)
    }
    cache.set_many(fetched)
    hourly_by_key.update(fetched)

    return [
        Forecast(first_hour, hourly_by_key[key_by_location[location]]) for location in locations
    ]


def _is_complete(hourly, hours):
    return isinstance(hourly, dict) and all(
        isinstance(hourly.get(name), list)
        and len(hourly[name]) == hours
        and all(isinstance(value, int | float) for value in hourly[name])
        for name in HOURLY_FIELDS
    )


def _build_request(locations, first_hour, last_hour):
    return {
        "url": f"{settings.OPEN_METEO_URL}/v1/forecast",
        "data": {
            "latitude": ",".join(str(lat) for lat, _ in locations),
            "longitude": ",".join(str(lng) for _, lng in locations),
            "hourly": ",".join(HOURLY_FIELDS),
            "wind_speed_unit": "mph",
            "temperature_unit": "fahrenheit",
            "precipitation_unit": "inch",
            "timezone": "GMT",
            "start_hour": f"{first_hour:%Y-%m-%dT%H:%M}",
            "end_hour": f"{last_hour:%Y-%m-%dT%H:%M}",
        },
    }


def _request_hourly(request):
    _, data = request_json("weather", "POST", request["url"], data=request["data"])
    results = data if isinstance(data, list) else [data]
    hourly = [{name: result["hourly"][name] for name in HOURLY_FIELDS} for result in results]
    if any(None in values for point in hourly for values in point.values()):
        raise ExternalServiceError("The forecast does not cover the whole trip yet.")
    return hourly
