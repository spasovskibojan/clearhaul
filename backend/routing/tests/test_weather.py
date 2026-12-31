from datetime import UTC, datetime, timedelta

import pytest
from django.core.cache import cache

from routing.exceptions import ExternalServiceError, ServiceBusyError, WeatherBusyError
from routing.services import weather
from routing.services.weather import HOURLY_FIELDS, Forecast, fetch_forecasts

START = datetime(2026, 1, 5, 14, tzinfo=UTC)
HOURS_IN_WINDOW = 97


@pytest.fixture(autouse=True)
def clear_cache():
    cache.clear()


def hourly(**values):
    return {name: [0] * HOURS_IN_WINDOW for name in HOURLY_FIELDS} | values


def test_wind_is_interpolated_to_the_minute():
    forecast = Forecast(START, hourly(wind_speed_10m=[20, 40, 0]))
    assert forecast.at(START + timedelta(minutes=15)).wind == 25


def test_precipitation_comes_from_the_hour_that_contains_the_eta():
    forecast = Forecast(START, hourly(rain=[0.9, 0.1, 0.5], showers=[0, 0.05, 0]))
    assert forecast.at(START + timedelta(minutes=20)).rain == 0.15
    assert forecast.at(START + timedelta(minutes=80)).rain == 0.5


def test_forecasts_keep_point_order_and_are_cached(monkeypatch):
    requested = []

    def fake_request(service, method, url, data):
        latitudes = data["latitude"].split(",")
        requested.extend(latitudes)
        results = [{"hourly": hourly(rain=[float(lat)] * HOURS_IN_WINDOW)} for lat in latitudes]
        return 200, results if len(results) > 1 else results[0]

    monkeypatch.setattr(weather, "request_json", fake_request)
    points = [(41, -87), (39, -104), (41, -87)]
    forecasts = fetch_forecasts(points, START, START)
    later_that_day = START + timedelta(hours=5)
    fetch_forecasts([(39, -104), (30, -90)], later_that_day, later_that_day)

    assert [forecast.at(START).rain for forecast in forecasts] == [41, 39, 41]
    assert requested == ["41", "39", "30"]


def test_missing_forecast_hours_are_an_error_not_low_risk(monkeypatch):
    result = {"hourly": hourly(rain=[0, None, 0])}
    monkeypatch.setattr(weather, "request_json", lambda *args, **kwargs: (200, result))
    with pytest.raises(ExternalServiceError):
        fetch_forecasts([(41, -87)], START, START)


@pytest.fixture
def busy_weather_service(monkeypatch):
    def refuse(*args, **kwargs):
        raise ServiceBusyError("weather", 40_000)

    monkeypatch.setattr(weather, "request_json", refuse)


def test_refused_requests_are_handed_to_the_browser(busy_weather_service):
    with pytest.raises(WeatherBusyError) as error:
        fetch_forecasts([(41, -87), (39, -104)], START, START)
    [request] = error.value.weather_requests
    assert request["data"]["latitude"] == "41,39"
    assert request["data"]["longitude"] == "-87,-104"


def test_browser_forecasts_are_used_but_not_shared(busy_weather_service):
    browser_forecasts = {"41,-87": hourly(rain=[0.3] * HOURS_IN_WINDOW)}
    [forecast] = fetch_forecasts([(41, -87)], START, START, browser_forecasts)
    assert forecast.at(START).rain == 0.3
    with pytest.raises(WeatherBusyError):
        fetch_forecasts([(41, -87)], START, START)


@pytest.mark.parametrize(
    "rain", [[0.3], [None] * HOURS_IN_WINDOW, ["0.3"] * HOURS_IN_WINDOW, "0.3"]
)
def test_incomplete_browser_forecasts_are_ignored(busy_weather_service, rain):
    with pytest.raises(WeatherBusyError):
        fetch_forecasts([(41, -87)], START, START, {"41,-87": hourly(rain=rain)})
