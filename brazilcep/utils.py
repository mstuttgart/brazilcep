import asyncio
import json

import aiohttp
import requests

from . import exceptions


def _decode_json_object(text: str) -> dict:
    """Decode a provider response without validating address fields.

    Args:
        text: Response body to decode.

    Returns:
        The decoded JSON object, which may be empty.

    Raises:
        exceptions.JSONLoadError: If the body is not valid JSON.
        exceptions.BrazilCEPException: If the top-level value is not an object.
    """
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise exceptions.JSONLoadError("Provider returned invalid JSON.") from exc

    if not isinstance(payload, dict):
        raise exceptions.BrazilCEPException("Expected a JSON object from the provider.")

    return payload


async def aiohttp_get(
    url: str,
    timeout: int | float | None = None,
    raise_for_status: bool = False,
    proxies: dict | None = None,
) -> tuple[int, str]:
    """
    Perform an asynchronous GET request using aiohttp.

    Args:
        url (str): The URL to request.
        timeout (int | float | None): Total seconds for the request, or None for no limit.
        raise_for_status (bool): Whether to raise an exception for HTTP errors. Defaults to False.
        proxies (dict | None): Only the ``https`` proxy is used.

    Returns:
        tuple[int, str]: The HTTP status code and response text.

    Raises:
        exceptions.Timeout: Raised when the request times out.
        exceptions.ConnectionError: Raised for connection-related errors.
        exceptions.BrazilCEPException: Raised for any general exception during the request.
    """
    try:
        async with aiohttp.ClientSession() as session:
            client_timeout = aiohttp.ClientTimeout(total=timeout)
            proxy = proxies.get("https") if proxies is not None else None

            async with session.get(url, timeout=client_timeout, proxy=proxy) as response:
                if raise_for_status:
                    response.raise_for_status()

                response_text = await response.text()
                return response.status, response_text

    except asyncio.TimeoutError as exc:
        raise exceptions.Timeout(exc) from exc

    except aiohttp.ClientConnectionError as exc:
        raise exceptions.ConnectionError(exc) from exc

    except (aiohttp.ClientError, Exception) as exc:
        raise exceptions.BrazilCEPException(exc) from exc


def requests_get(
    url: str, timeout: int | float | None = None, proxies: dict | None = None
) -> tuple[int, str]:
    """
    Perform a synchronous GET request using requests.

    Args:
        url (str): The URL to request.
        timeout (int | float | None): Connect and read inactivity limits in seconds, or None.
        proxies (Optional[dict]): Proxy configuration for the request. Defaults to None.

    Returns:
        tuple[int, str]: The HTTP status code and response text.

    Raises:
        exceptions.ConnectionError: Raised for connection errors.
        exceptions.HTTPError: Raised for HTTP errors.
        exceptions.URLRequired: Raised for invalid URLs.
        exceptions.TooManyRedirects: Raised for too many redirects.
        exceptions.Timeout: Raised for request timeouts.
        exceptions.BrazilCEPException: Raised for any general exception during the request.
    """
    try:
        # Requests may merge environment proxies into the supplied mapping.
        response = requests.get(
            url, timeout=timeout, proxies=None if proxies is None else proxies.copy()
        )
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

    except Exception as exc:
        raise exceptions.BrazilCEPException(exc) from exc
