import pytest
import requests

from routing.exceptions import ExternalServiceError, ServiceBusyError
from routing.services import http
from routing.services.http import request_json


def respond_with(monkeypatch, status_code, headers=None):
    response = requests.Response()
    response.status_code = status_code
    response.headers.update(headers or {})
    response._content = b"{}"
    monkeypatch.setattr(http.session, "request", lambda *args, **kwargs: response)


def test_rate_limit_reports_how_long_to_wait(monkeypatch):
    respond_with(monkeypatch, 429, {"Retry-After": "1400"})
    with pytest.raises(ServiceBusyError, match="24 minutes") as error:
        request_json("weather", "GET", "https://example.com")
    assert error.value.retry_after == 1400


def test_server_error_becomes_a_readable_message(monkeypatch):
    respond_with(monkeypatch, 500)
    with pytest.raises(ExternalServiceError, match="weather service is not responding"):
        request_json("weather", "GET", "https://example.com")


def test_allowed_status_is_returned_to_the_caller(monkeypatch):
    respond_with(monkeypatch, 400)
    assert request_json("routing", "GET", "https://example.com", allowed_statuses=(400,)) == (
        400,
        {},
    )
