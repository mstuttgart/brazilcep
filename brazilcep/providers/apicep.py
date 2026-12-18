"""
brazilcep.providers.apicep
~~~~~~~~~~~~~~~~~~~~~~~~~~

This module provides an adapter for the BrazilCEP library to interact with the ApiCEP API.

The ApiCEP API is a RESTful web service that allows querying Brazilian postal codes (CEPs)
to retrieve address information. This module includes both synchronous and asynchronous
functions for fetching address data, handling API responses, and formatting the results.

Features:
- Fetch address data using a CEP (postal code).
- Handle API responses and errors gracefully.
- Support for both synchronous and asynchronous operations.

:copyright: (c) 2023 by Michell Stuttgart.
:license: MIT, see LICENSE for more details.
"""

from collections.abc import Mapping

from .. import exceptions, transport, validation
from ..types import Address

URL = "https://cdn.apicep.com/file/apicep/{}.json"


def __format_response(response: dict[str, object], requested_cep: str) -> Address:
    """Map and validate the six address fields.

    The street is split at the first " - até" after validation.

    Args:
        response: The decoded provider object.
        requested_cep: Postal code used for the lookup.

    Returns:
        Six strings with empty strings for missing or null optional fields.

    Raises:
        exceptions.InvalidResponse: If a field is invalid or the CEP differs.
    """
    fields = {
        "district": response.get("district"),
        "cep": response.get("code"),
        "city": response.get("city"),
        "street": response.get("address"),
        "uf": response.get("state"),
        "complement": "",
    }
    address = validation._validate_address(fields, requested_cep)
    address["street"] = address["street"].split(" - até")[0]
    return address


def __handle_response(status_code: int, text: str, requested_cep: str) -> Address:
    """
    Handles the API response based on the HTTP status code and response content.

    Args:
        status_code (int): The HTTP status code returned by the API.
        text (str): The raw response content as a string.
        requested_cep (str): Postal code used for the lookup.

    Raises:
        exceptions.JSONLoadError: If an HTTP 200 response contains invalid JSON.
        exceptions.InvalidResponse: If the JSON root or address is invalid.
        exceptions.ProviderError: If the provider returns an unexpected HTTP status.
        exceptions.InvalidCEP: If the API indicates the provided CEP (postal code) is invalid.
        exceptions.BlockedByFlood: If the API blocks the request due to excessive usage (rate limiting).
        exceptions.CEPNotFound: If the API indicates the requested CEP (postal code) was not found.

    Returns:
        Address: A formatted dictionary containing the parsed and processed response data if the request is successful.
    """

    if status_code == 200:
        return __format_response(validation._decode_json_object(text), requested_cep)

    elif status_code == 404:
        raise exceptions.CEPNotFound()

    elif status_code == 429:
        raise exceptions.BlockedByFlood()

    else:
        raise exceptions.ProviderError(f"Unexpected error. Status code: {status_code}")


def fetch_address(
    cep: str, timeout: int | float | None = None, proxies: Mapping[str, str | None] | None = None
) -> Address:
    """
    Fetch address data from the ApiCEP web service using a given CEP.

    This function sends a synchronous HTTP request to the ApiCEP API to retrieve
    address information for the provided CEP (Brazilian postal code).

    Args:
        cep (str): The CEP to be searched.
        timeout (int | float | None, optional): Requests connection and read inactivity limits
            in seconds. None disables the timeout.
        proxies (Mapping[str, str | None] | None, optional): Full proxy mapping for Requests.

    Raises:
        exceptions.TransportError: If the HTTP client reports a request failure.
        exceptions.ConnectionError: Raised when a connection error occurs.
        exceptions.HTTPError: Raised for HTTP errors.
        exceptions.URLRequired: Raised when an invalid URL is used for the request.
        exceptions.TooManyRedirects: Raised when too many redirects occur.
        exceptions.Timeout: Raised when the request times out.
        exceptions.InvalidCEP: Raised for invalid CEP requests.
        exceptions.BlockedByFlood: Raised when the API blocks the request due to excessive usage.
        exceptions.CEPNotFound: Raised when the requested CEP is not found.
        exceptions.JSONLoadError: If an HTTP 200 response contains invalid JSON.
        exceptions.InvalidResponse: If the JSON root or address is invalid.
        exceptions.ProviderError: If the provider returns an unexpected HTTP status.

    Returns:
        Address: A dictionary containing the formatted address data.
    """
    # apicep exige que o CEP esteja no formato XXXXX-XXX
    cep = f"{cep[:5]}-{cep[5:]}"
    status_code, text = transport.requests_get(
        url=URL.format(cep), timeout=timeout, proxies=proxies
    )
    return __handle_response(status_code=status_code, text=text, requested_cep=cep)


async def async_fetch_address(
    cep: str, timeout: int | float | None = None, proxies: Mapping[str, str | None] | None = None
) -> Address:
    """
    Fetch address data asynchronously from the ApiCEP web service using a given CEP.

    This function sends an asynchronous HTTP request to the ApiCEP API to retrieve
    address information for the provided CEP (Brazilian postal code).

    Args:
        cep (str): The CEP to be searched.
        timeout (int | float | None, optional): aiohttp total request limit
            in seconds. None disables the timeout.
        proxies (Mapping[str, str | None] | None, optional): Only the ``https`` proxy is used.

    Raises:
        exceptions.TransportError: If the HTTP client reports a request failure.
        exceptions.ConnectionError: Raised when a connection error occurs.
        exceptions.HTTPError: Raised for HTTP errors.
        exceptions.URLRequired: Raised when an invalid URL is used for the request.
        exceptions.TooManyRedirects: Raised when too many redirects occur.
        exceptions.Timeout: Raised when the request times out.
        exceptions.InvalidCEP: Raised for invalid CEP requests.
        exceptions.BlockedByFlood: Raised when the API blocks the request due to excessive usage.
        exceptions.CEPNotFound: Raised when the requested CEP is not found.
        exceptions.JSONLoadError: If an HTTP 200 response contains invalid JSON.
        exceptions.InvalidResponse: If the JSON root or address is invalid.
        exceptions.ProviderError: If the provider returns an unexpected HTTP status.

    Returns:
        Address: A dictionary containing the formatted address data.
    """
    # apicep exige que o CEP esteja no formato XXXXX-XXX
    cep = f"{cep[:5]}-{cep[5:]}"

    status_code, text = await transport.aiohttp_get(
        url=URL.format(cep), timeout=timeout, proxies=proxies
    )
    return __handle_response(status_code=status_code, text=text, requested_cep=cep)
