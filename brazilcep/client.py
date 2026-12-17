"""
brazilcep.client
~~~~~~~~~~~~~~~~~

This module implements the BrazilCEP client, which provides functionality
to query address information based on Brazilian postal codes (CEP) using
various web services.

Main Features:
- Synchronous and asynchronous methods to fetch address data.
- Support for multiple web services: ViaCEP, ApiCEP, and OpenCEP.
- Automatic formatting of CEP input to ensure valid queries.
- Customizable timeout and proxy support for HTTP requests.

:copyright: (c) 2023 by Michell Stuttgart.
:license: MIT, see LICENSE for more details.
"""

import enum
import math
from collections.abc import Awaitable, Mapping
from typing import Protocol, TypeVar

from . import apicep, exceptions, opencep, viacep
from .types import Address
from .utils import NUMBERS

DEFAULT_TIMEOUT: int = 5  # in seconds


class WebService(enum.Enum):
    """Enum representing the available web services for CEP queries.

    Attributes:
        VIACEP: ViaCEP web service.
        APICEP: ApiCEP web service.
        OPENCEP: OpenCEP web service.
    """

    VIACEP = 1
    APICEP = 2
    OPENCEP = 3


_Result = TypeVar("_Result", covariant=True)


class _Provider(Protocol[_Result]):
    """Provider lookup accepting the client's named request options."""

    def __call__(
        self,
        cep: str,
        timeout: int | float | None = None,
        proxies: Mapping[str, str | None] | None = None,
    ) -> _Result: ...


services: dict[WebService, _Provider[Address]] = {
    WebService.VIACEP: viacep.fetch_address,
    WebService.APICEP: apicep.fetch_address,
    WebService.OPENCEP: opencep.fetch_address,
}

async_services: dict[WebService, _Provider[Awaitable[Address]]] = {
    WebService.VIACEP: viacep.async_fetch_address,
    WebService.APICEP: apicep.async_fetch_address,
    WebService.OPENCEP: opencep.async_fetch_address,
}


def _validate_timeout(timeout: int | float | None) -> None:
    """Validate the timeout before dispatching a lookup."""
    if timeout is None:
        return
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
        raise TypeError("Timeout must be an integer, a float or None.")
    if timeout <= 0 or (isinstance(timeout, float) and not math.isfinite(timeout)):
        raise ValueError("Timeout must be positive and finite.")


def get_address_from_cep(
    cep: str,
    webservice: WebService = WebService.OPENCEP,
    timeout: int | float | None = DEFAULT_TIMEOUT,
    proxies: Mapping[str, str | None] | None = None,
) -> Address:
    """
    This function queries a specified web service to retrieve address information
    based on the provided CEP. It supports multiple web services and allows customization
    of request parameters such as timeout and proxy settings.

    Args:
        cep (str): A postal code containing exactly eight ASCII digits.
            Other characters are ignored and leading zeros are preserved.
            BrazilCEP checks the structure before network access. The provider
            determines whether the CEP exists.
        webservice (WebService, optional): The web service to use.
            Defaults to WebService.OPENCEP.
        timeout (int | float | None, optional): Positive finite seconds, default 5.
            None disables the timeout. Requests applies the limit separately to connection establishment and
            inactivity between reads.
        proxies (Mapping[str, str | None] | None, optional): Mapping of protocols to proxy URLs.
            Requests merges a copy, preserving None to remove matching proxy entries.

    Raises:
        TypeError: If timeout is a boolean or an unsupported type.
        ValueError: If the CEP is a non-string, empty or whitespace-only,
            or a numeric timeout is nonpositive or nonfinite.
        brazilcep.exceptions.InvalidCEP: If normalization leaves fewer or more
            than eight ASCII digits.
        KeyError: If the specified web service is not supported.
        brazilcep.exceptions.JSONLoadError: If an HTTP 200 response contains invalid JSON.
        brazilcep.exceptions.InvalidResponse: If the JSON root or address is invalid,
            including a returned CEP that differs from the request.
        brazilcep.exceptions.CEPNotFound: If the provider cannot find the CEP.
        brazilcep.exceptions.ProviderError: If the provider returns an unexpected status.
        brazilcep.exceptions.TransportError: If the HTTP client reports a request failure.
        brazilcep.exceptions.BrazilCEPException: For other errors wrapped by the transport.
        brazilcep.exceptions.BlockedByFlood: If any provider returns HTTP 429
            (Too Many Requests).

    Returns:
        Address: Six strings. The provider's cep must match the requested digits.
            The cep, city and uf must be nonblank. Missing or null street,
            district and complement values become empty strings.

    Examples:
        .. code-block:: python

            address = get_address_from_cep(
                "01001000", webservice=WebService.VIACEP
            )
            print(address)
    """
    _validate_timeout(timeout)
    return services[webservice](_format_cep(cep), timeout=timeout, proxies=proxies)


async def async_get_address_from_cep(
    cep: str,
    webservice: WebService = WebService.OPENCEP,
    timeout: int | float | None = DEFAULT_TIMEOUT,
    proxies: Mapping[str, str | None] | None = None,
) -> Address:
    """
    Asynchronously fetch the address associated with a given CEP (Brazilian postal code).

    This function queries a specified web service to retrieve address information
    based on the provided CEP. It supports multiple web services and allows customization
    of request parameters such as timeout and proxy settings.

    Args:
        cep (str): A postal code containing exactly eight ASCII digits.
            Other characters are ignored and leading zeros are preserved.
            BrazilCEP checks the structure before network access. The provider
            determines whether the CEP exists.
        webservice (WebService, optional): The web service to use.
            Defaults to WebService.OPENCEP.
        timeout (int | float | None, optional): Positive finite seconds, default 5.
            None disables the timeout. aiohttp applies a total limit to the entire request.
        proxies (Mapping[str, str | None] | None, optional): Mapping of protocols to proxy URLs.
            All providers use HTTPS, so only the ``https`` entry is used.
            If it is missing or None, no explicit proxy is set.

    Raises:
        TypeError: If timeout is a boolean or an unsupported type.
        ValueError: If the CEP is a non-string, empty or whitespace-only,
            or a numeric timeout is nonpositive or nonfinite.
        brazilcep.exceptions.InvalidCEP: If normalization leaves fewer or more
            than eight ASCII digits.
        KeyError: If the specified web service is not supported.
        brazilcep.exceptions.JSONLoadError: If an HTTP 200 response contains invalid JSON.
        brazilcep.exceptions.InvalidResponse: If the JSON root or address is invalid,
            including a returned CEP that differs from the request.
        brazilcep.exceptions.CEPNotFound: If the provider cannot find the CEP.
        brazilcep.exceptions.ProviderError: If the provider returns an unexpected status.
        brazilcep.exceptions.TransportError: If the HTTP client reports a request failure.
        brazilcep.exceptions.BrazilCEPException: For other errors wrapped by the transport.
        brazilcep.exceptions.BlockedByFlood: If any provider returns HTTP 429
            (Too Many Requests).

    Returns:
        Address: Six strings. The provider's cep must match the requested digits.
            The cep, city and uf must be nonblank. Missing or null street,
            district and complement values become empty strings.

    Examples:
        .. code-block:: python

            address = await async_get_address_from_cep(
                "01001000", webservice=WebService.VIACEP
            )
            print(address)
    """
    _validate_timeout(timeout)
    return await async_services[webservice](_format_cep(cep), timeout=timeout, proxies=proxies)


def _format_cep(cep: str) -> str:
    """
    Keep only ASCII digits and validate the CEP length.

    Args:
        cep (str): CEP to normalize.

    Raises:
        ValueError: If the input is a non-string, empty or whitespace-only.
        exceptions.InvalidCEP: If the normalized CEP does not have eight digits.

    Returns:
        str: The eight digits, including any leading zeros.
    """
    if not isinstance(cep, str) or not cep.strip():
        raise ValueError("CEP must be a non-empty string.")

    normalized = NUMBERS.sub("", cep)
    if len(normalized) != 8:
        raise exceptions.InvalidCEP("The provided CEP is invalid.")

    return normalized
