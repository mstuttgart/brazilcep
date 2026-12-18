"""Service identifiers and synchronous and asynchronous provider mappings."""

import enum
from collections.abc import Awaitable, Mapping
from typing import Protocol, TypeVar

from ..types import Address
from . import apicep, opencep, viacep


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


# Keep pickles readable by releases predating the providers package.
WebService.__module__ = "brazilcep.client"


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
