"""
brazilcep.providers.opencep
~~~~~~~~~~~~~~~~~~~~~~~~~~~

This module provides an adapter for the BrazilCEP library to interact with the OpenCEP API.

The OpenCEP API is a RESTful web service that allows querying Brazilian postal codes (CEPs)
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

URL = "https://opencep.com/v1/{}"


def __format_response(response: dict[str, object], requested_cep: str) -> Address:
    """Map and validate the six address fields.

    OpenCEP’s complemento field supplies the optional complement.

    Args:
        response: The decoded provider object.
        requested_cep: Postal code used for the lookup.

    Returns:
        Six strings with empty strings for missing or null optional fields.

    Raises:
        exceptions.InvalidResponse: If a field is invalid or the CEP differs.
    """
    fields = {
        "district": response.get("bairro"),
        "cep": response.get("cep"),
        "city": response.get("localidade"),
        "street": response.get("logradouro"),
        "uf": response.get("uf"),
        "complement": response.get("complemento"),
    }
    return validation._validate_address(fields, requested_cep)


def __handle_response(status_code: int, text: str, requested_cep: str) -> Address:
    """
    Handles the API response based on the status code and response content.

    Args:
        status_code (int): The HTTP status code returned by the API.
        text (str): The raw response content from the API.
        requested_cep (str): Postal code used for the lookup.

    Raises:
        exceptions.CEPNotFound: If the CEP is not found (404 status code).
        exceptions.BlockedByFlood: If the provider returns HTTP 429 (Too Many Requests).
        exceptions.JSONLoadError: If an HTTP 200 response contains invalid JSON.
        exceptions.InvalidResponse: If the JSON root or address is invalid.
        exceptions.ProviderError: If the provider returns an unexpected HTTP status.

    Returns:
        Address: A formatted dictionary containing address information if the request is successful.
    """
    if status_code == 200:
        response_json = validation._decode_json_object(text)
        return __format_response(response_json, requested_cep)

    if status_code == 404:
        raise exceptions.CEPNotFound()

    if status_code == 429:
        raise exceptions.BlockedByFlood()

    raise exceptions.ProviderError(f"Unexpected error. Status code: {status_code}")


def fetch_address(
    cep: str, timeout: int | float | None = None, proxies: Mapping[str, str | None] | None = None
) -> Address:
    """
    Fetch address data from the OpenCEP API using a given CEP.

    This function queries the OpenCEP REST API to retrieve address information
    for a given Brazilian postal code (CEP). It handles various exceptions and
    returns a standardized address dictionary.

    Args:
        cep (str): The CEP to be searched.
        timeout (int | float | None, optional): Requests connection and read inactivity limits
            in seconds. None disables the timeout.
        proxies (Mapping[str, str | None] | None, optional): Full proxy mapping for Requests.

    Raises:
        exceptions.TransportError: If the HTTP client reports a request failure.
        exceptions.ConnectionError: Raised for connection errors.
        exceptions.HTTPError: Raised for HTTP errors.
        exceptions.URLRequired: Raised for invalid URLs.
        exceptions.TooManyRedirects: Raised for too many redirects.
        exceptions.Timeout: Raised when the request times out.
        exceptions.InvalidCEP: Raised for invalid CEP requests.
        exceptions.CEPNotFound: Raised when the CEP is not found.
        exceptions.BlockedByFlood: If the provider returns HTTP 429 (Too Many Requests).
        exceptions.JSONLoadError: If an HTTP 200 response contains invalid JSON.
        exceptions.InvalidResponse: If the JSON root or address is invalid.
        exceptions.ProviderError: If the provider returns an unexpected HTTP status.

    Returns:
        Address: A dictionary containing standardized address data.
    """
    status_code, text = transport.requests_get(
        url=URL.format(cep), timeout=timeout, proxies=proxies
    )
    return __handle_response(status_code=status_code, text=text, requested_cep=cep)


async def async_fetch_address(
    cep: str, timeout: int | float | None = None, proxies: Mapping[str, str | None] | None = None
) -> Address:
    """
    Fetch address data asynchronously from the OpenCEP API using a given CEP.

    This function queries the OpenCEP REST API asynchronously to retrieve address information
    for a given Brazilian postal code (CEP). It handles various exceptions and
    returns a standardized address dictionary.

    Args:
        cep (str): The CEP to be searched.
        timeout (int | float | None, optional): aiohttp total request limit
            in seconds. None disables the timeout.
        proxies (Mapping[str, str | None] | None, optional): Only the ``https`` proxy is used.

    Raises:
        exceptions.TransportError: If the HTTP client reports a request failure.
        exceptions.ConnectionError: Raised for connection errors.
        exceptions.HTTPError: Raised for HTTP errors.
        exceptions.URLRequired: Raised for invalid URLs.
        exceptions.TooManyRedirects: Raised for too many redirects.
        exceptions.Timeout: Raised when the request times out.
        exceptions.InvalidCEP: Raised for invalid CEP requests.
        exceptions.CEPNotFound: Raised when the CEP is not found.
        exceptions.BlockedByFlood: If the provider returns HTTP 429 (Too Many Requests).
        exceptions.JSONLoadError: If an HTTP 200 response contains invalid JSON.
        exceptions.InvalidResponse: If the JSON root or address is invalid.
        exceptions.ProviderError: If the provider returns an unexpected HTTP status.

    Returns:
        Address: A dictionary containing standardized address data.
    """
    status_code, text = await transport.aiohttp_get(
        url=URL.format(cep), timeout=timeout, proxies=proxies
    )
    return __handle_response(status_code=status_code, text=text, requested_cep=cep)
