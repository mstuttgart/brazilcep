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

import logging
from collections.abc import Iterator, Mapping
from contextlib import contextmanager

from . import apicep as apicep
from . import exceptions as exceptions
from . import opencep as opencep
from . import viacep as viacep
from .providers.registry import WebService as WebService
from .providers.registry import _Provider as _Provider
from .providers.registry import _Result as _Result
from .providers.registry import async_services as async_services
from .providers.registry import services as services
from .types import Address
from .validation import NUMBERS as NUMBERS
from .validation import _format_cep as _format_cep
from .validation import _validate_timeout as _validate_timeout

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT: int = 5  # in seconds


@contextmanager
def _log_lookup(service: WebService) -> Iterator[None]:
    """Report lookup outcomes without request data or exception details."""
    logger.debug("Selected provider %s", service.name)
    try:
        yield
    except exceptions.Timeout:
        logger.debug("HTTP timeout for %s", service.name)
        raise
    except exceptions.TransportError:
        logger.debug("HTTP transport failure for %s", service.name)
        raise
    except exceptions.InvalidResponse:
        logger.debug("Invalid provider response from %s", service.name)
        raise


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

            from brazilcep import WebService, get_address_from_cep

            address = get_address_from_cep(
                "01001000", webservice=WebService.VIACEP
            )
            print(address)
    """
    _validate_timeout(timeout)
    provider = services[webservice]
    normalized = _format_cep(cep)
    with _log_lookup(webservice):
        return provider(normalized, timeout=timeout, proxies=proxies)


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

            import asyncio

            from brazilcep import WebService, async_get_address_from_cep

            async def main() -> None:
                address = await async_get_address_from_cep(
                    "01001000", webservice=WebService.VIACEP
                )
                print(address)

            asyncio.run(main())
    """
    _validate_timeout(timeout)
    provider = async_services[webservice]
    normalized = _format_cep(cep)
    with _log_lookup(webservice):
        return await provider(normalized, timeout=timeout, proxies=proxies)
