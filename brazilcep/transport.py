"""Per-request HTTP helpers and transport exception translation."""

import asyncio
import logging
from collections.abc import Mapping
from typing import cast

import aiohttp
import requests

from . import exceptions

logger = logging.getLogger(__name__)


def _log_status(status: int) -> None:
    """Emit one diagnostic per HTTP response."""
    if status == 429:
        logger.debug("HTTP status %d (rate limited)", status)
    else:
        logger.debug("HTTP status %d", status)


async def aiohttp_get(
    url: str,
    timeout: int | float | None = None,
    raise_for_status: bool = False,
    proxies: Mapping[str, str | None] | None = None,
) -> tuple[int, str]:
    """
    Perform an asynchronous GET request using aiohttp.

    Args:
        url (str): The URL to request.
        timeout (int | float | None): Total seconds for the request, or None for no limit.
        raise_for_status (bool): Whether to raise an exception for HTTP errors. Defaults to False.
        proxies (Mapping[str, str | None] | None): Only the ``https`` proxy is used.

    Returns:
        tuple[int, str]: The HTTP status code and response text.

    Raises:
        exceptions.Timeout: Raised when the request times out.
        exceptions.ConnectionError: Raised for connection-related errors.
        exceptions.TooManyRedirects: Raised when the redirect limit is reached.
        exceptions.HTTPError: Raised for HTTP response errors from aiohttp.
        exceptions.TransportError: Raised for other HTTP client failures.
        exceptions.BrazilCEPException: Raised for other exceptions during the request.
    """
    try:
        async with aiohttp.ClientSession() as session:
            client_timeout = aiohttp.ClientTimeout(total=timeout)
            proxy = proxies.get("https") if proxies is not None else None

            async with session.get(url, timeout=client_timeout, proxy=proxy) as response:
                _log_status(response.status)
                if raise_for_status:
                    response.raise_for_status()

                response_text = await response.text()
                return response.status, response_text

    except asyncio.TimeoutError as exc:
        raise exceptions.Timeout(exc) from exc

    except aiohttp.ClientConnectionError as exc:
        raise exceptions.ConnectionError(exc) from exc

    except aiohttp.TooManyRedirects as exc:
        raise exceptions.TooManyRedirects(exc) from exc

    except aiohttp.ClientResponseError as exc:
        raise exceptions.HTTPError(exc) from exc

    except aiohttp.ClientError as exc:
        raise exceptions.TransportError(exc) from exc

    except Exception as exc:
        raise exceptions.BrazilCEPException(exc) from exc


def requests_get(
    url: str, timeout: int | float | None = None, proxies: Mapping[str, str | None] | None = None
) -> tuple[int, str]:
    """
    Perform a synchronous GET request using requests.

    Args:
        url (str): The URL to request.
        timeout (int | float | None): Connect and read inactivity limits in seconds, or None.
        proxies (Mapping[str, str | None] | None): Proxy configuration for the request. Defaults to None.

    Returns:
        tuple[int, str]: The HTTP status code and response text.

    Raises:
        exceptions.ConnectionError: Raised for connection errors.
        exceptions.HTTPError: Raised for HTTP errors.
        exceptions.URLRequired: Raised for invalid URLs.
        exceptions.TooManyRedirects: Raised for too many redirects.
        exceptions.Timeout: Raised for request timeouts.
        exceptions.TransportError: Raised for other HTTP client failures.
        exceptions.BrazilCEPException: Raised for other exceptions during the request.
    """
    try:
        # Requests mutates the copy during merging and uses None to remove proxy
        # entries, although types-requests only accepts string values.
        request_proxies = None if proxies is None else cast(dict[str, str], dict(proxies))
        response = requests.get(url, timeout=timeout, proxies=request_proxies)
        _log_status(response.status_code)
        return response.status_code, response.text

    except requests.exceptions.Timeout as exc:
        raise exceptions.Timeout(exc) from exc

    except requests.exceptions.ConnectionError as exc:
        raise exceptions.ConnectionError(exc) from exc

    except requests.exceptions.HTTPError as exc:
        raise exceptions.HTTPError(exc) from exc

    except requests.exceptions.URLRequired as exc:
        raise exceptions.URLRequired(exc) from exc

    except requests.exceptions.TooManyRedirects as exc:
        raise exceptions.TooManyRedirects(exc) from exc

    except requests.exceptions.RequestException as exc:
        raise exceptions.TransportError(exc) from exc

    except Exception as exc:
        raise exceptions.BrazilCEPException(exc) from exc
