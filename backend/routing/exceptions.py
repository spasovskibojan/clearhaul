import math

from rest_framework import status
from rest_framework.exceptions import APIException, Throttled, ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler


class ExternalServiceError(APIException):
    status_code = status.HTTP_502_BAD_GATEWAY
    default_detail = "An external service is not responding. Try again in a moment."


class ServiceBusyError(ExternalServiceError):
    """The service asked us to slow down. `retry_after` is in seconds."""

    status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    def __init__(self, service, retry_after):
        minutes = math.ceil(retry_after / 60)
        wait = "a minute" if minutes <= 1 else f"{minutes} minutes"
        super().__init__(f"The free {service} service is at its limit. Try again in {wait}.")
        self.retry_after = retry_after


class WeatherBusyError(ServiceBusyError):
    """Carries the refused requests, so the browser can send them from its own IP address."""

    def __init__(self, retry_after, weather_requests):
        super().__init__("weather", retry_after)
        self.weather_requests = weather_requests


class NoRouteError(APIException):
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    default_detail = "No truck route found between these locations."


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None
    if isinstance(exc, ValidationError):
        return Response(
            {"error": "Check the highlighted fields.", "fields": exc.detail},
            status=response.status_code,
        )
    if isinstance(exc, Throttled):
        return Response(
            {"error": "Too many requests. Wait a minute and try again."},
            status=response.status_code,
            headers=dict(response.items()),
        )

    data = {"error": str(exc.detail)}
    if isinstance(exc, ServiceBusyError):
        data["retry_after"] = exc.retry_after
    if isinstance(exc, WeatherBusyError):
        data["weather_requests"] = exc.weather_requests
    return Response(data, status=response.status_code)
