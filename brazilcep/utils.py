import asyncio
import json
import re
from collections.abc import Mapping
from typing import cast

import aiohttp
import requests

from . import exceptions
from .types import Address

NUMBERS = re.compile(r"[^0-9]")


def _validate_address(address: dict[str, object], requested_cep: str) -> Address:
    """Validate a newly mapped address and normalize null optional fields in place.

    Args:
        address: The six address fields mapped by the provider.
        requested_cep: Postal code used for the lookup.

    Returns:
        The validated address containing only strings.

    Raises:
        exceptions.InvalidResponse: If a field is invalid or the CEP differs.
    """
    for field in ("cep", "city", "uf"):
        value = address[field]
        if not isinstance(value, str) or not value.strip():
            raise exceptions.InvalidResponse(f"Expected a nonblank string for {field}.")

    for field in ("street", "district", "complement"):
        value = address[field]
        if value is None:
            address[field] = ""
        elif not isinstance(value, str):
            raise exceptions.InvalidResponse(f"Expected a string or null for {field}.")

    # All six keys now contain strings. The loops cannot narrow a dict to a TypedDict.
    validated = cast(Address, address)
    digits = NUMBERS.sub("", validated["cep"])
    if len(digits) != 8 or digits != NUMBERS.sub("", requested_cep):
        raise exceptions.InvalidResponse("Returned cep must match the eight requested digits.")

    return validated


def _decode_json_object(text: str) -> dict[str, object]:
    """Decode a provider response without validating address fields.

    Args:
        text: Response body to decode.

    Returns:
        The decoded JSON object, which may be empty.

    Raises:
        exceptions.JSONLoadError: If the body is not valid JSON.
        exceptions.InvalidResponse: If the top-level value is not an object.
    """
    try:
        payload: object = json.loads(text)
    except json.JSONDecodeError as exc:
        raise exceptions.JSONLoadError("Provider returned invalid JSON.") from exc

    if not isinstance(payload, dict):
        raise exceptions.InvalidResponse("Expected a JSON object from the provider.")

    return payload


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
