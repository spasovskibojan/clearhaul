import logging

import requests
from django.conf import settings
from requests.adapters import HTTPAdapter
from urllib3.util import Retry

from routing.exceptions import ExternalServiceError, ServiceBusyError

logger = logging.getLogger(__name__)

CONNECT_TIMEOUT_SECONDS = 3
READ_TIMEOUT_SECONDS = 10
DEFAULT_RETRY_AFTER_SECONDS = 60
POOL_SIZE = 10


def _build_session():
    retry = Retry(
        total=1,
        connect=0,
        read=1,
        backoff_factor=0.5,
        status_forcelist=[502, 503, 504],
        allowed_methods=["GET", "POST"],
        raise_on_status=False,
        respect_retry_after_header=False,
    )
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry, pool_maxsize=POOL_SIZE))
    session.headers["User-Agent"] = settings.HTTP_USER_AGENT
    return session


session = _build_session()


def request_json(service, method, url, *, allowed_statuses=(), **kwargs):
    """Returns (status_code, json). Any other failure becomes an ExternalServiceError."""
    try:
        response = session.request(
            method, url, timeout=(CONNECT_TIMEOUT_SECONDS, READ_TIMEOUT_SECONDS), **kwargs
        )
        if response.status_code == requests.codes.too_many_requests:
            raise ServiceBusyError(service, _retry_after(response))
        if response.status_code not in allowed_statuses:
            response.raise_for_status()
        return response.status_code, response.json()
    except requests.RequestException as error:
        logger.warning("%s request failed: %s", service, error)
        raise ExternalServiceError(
            f"The {service} service is not responding. Try again in a moment."
        ) from error


def _retry_after(response):
    value = response.headers.get("Retry-After", "")
    return int(value) if value.isdigit() else DEFAULT_RETRY_AFTER_SECONDS
