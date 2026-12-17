import inspect
from collections.abc import Callable
from typing import get_type_hints, is_typeddict
from unittest.mock import AsyncMock, Mock

import pytest

import brazilcep
from brazilcep import Address, WebService, async_get_address_from_cep, client, get_address_from_cep
from brazilcep.exceptions import (
    BlockedByFlood,
    BrazilCEPException,
    CEPNotFound,
    ConnectionError,
    HTTPError,
    InvalidCEP,
    InvalidResponse,
    JSONLoadError,
    ProviderError,
    Timeout,
    TooManyRedirects,
    TransportError,
    URLRequired,
)


@pytest.mark.parametrize(
    "lookup, is_async", [(get_address_from_cep, False), (async_get_address_from_cep, True)]
)
def test_lookup_signature(lookup: Callable, is_async: bool) -> None:
    assert inspect.iscoroutinefunction(lookup) is is_async
    assert get_type_hints(lookup)["return"] is Address
    parameters = inspect.signature(lookup).parameters
    assert list(parameters) == ["cep", "webservice", "timeout", "proxies"]
    assert all(p.kind is inspect.Parameter.POSITIONAL_OR_KEYWORD for p in parameters.values())
    assert parameters["cep"].default is inspect.Parameter.empty
    assert parameters["webservice"].default is WebService.OPENCEP
    assert parameters["timeout"].default == 5
    assert parameters["proxies"].default is None


@pytest.mark.parametrize(
    "error, parent",
    [
        (BrazilCEPException, Exception),
        (InvalidCEP, BrazilCEPException),
        (CEPNotFound, BrazilCEPException),
        (TransportError, BrazilCEPException),
        (ConnectionError, TransportError),
        (Timeout, TransportError),
        (HTTPError, TransportError),
        (URLRequired, TransportError),
        (TooManyRedirects, TransportError),
        (ProviderError, BrazilCEPException),
        (BlockedByFlood, ProviderError),
        (InvalidResponse, ProviderError),
        (JSONLoadError, InvalidResponse),
    ],
)
def test_exception_hierarchy(error: type[Exception], parent: type[Exception]) -> None:
    assert error.__bases__ == (parent,)
    assert issubclass(error, BrazilCEPException)
    assert error.__init__ is Exception.__init__
    assert error().args == ()
    assert error("message", 42).args == ("message", 42)
    instance = error("message")
    assert str(instance) == "message"
    for category in (parent, BrazilCEPException):
        with pytest.raises(category) as caught:
            raise instance
        assert caught.value is instance


def test_web_services() -> None:
    assert WebService.VIACEP.value == 1
    assert WebService.APICEP.value == 2
    assert WebService.OPENCEP.value == 3


@pytest.mark.asyncio
async def test_positional_arguments(monkeypatch: pytest.MonkeyPatch) -> None:
    sync_provider, async_provider = Mock(), AsyncMock()
    monkeypatch.setitem(client.services, WebService.VIACEP, sync_provider)
    monkeypatch.setitem(client.async_services, WebService.VIACEP, async_provider)
    proxies = {"https": "http://proxy.invalid"}
    get_address_from_cep("01001000", WebService.VIACEP, 8, proxies)
    await async_get_address_from_cep("01001000", WebService.VIACEP, 8, proxies)
    sync_provider.assert_called_once_with("01001000", timeout=8, proxies=proxies)
    async_provider.assert_awaited_once_with("01001000", timeout=8, proxies=proxies)


def test_address_contract() -> None:
    assert {
        "Address",
        "WebService",
        "get_address_from_cep",
        "async_get_address_from_cep",
        "__version__",
    } <= set(brazilcep.__all__)
    assert is_typeddict(Address)
    fields = {"cep", "city", "uf", "street", "district", "complement"}
    assert Address.__required_keys__ == fields
    assert get_type_hints(Address) == dict.fromkeys(fields, str)


@pytest.mark.asyncio
async def test_address_runtime_type(transports: tuple[Mock, AsyncMock]) -> None:
    sync_get, async_get = transports
    sync_get.return_value = async_get.return_value = (
        200,
        '{"cep":"01001-000","localidade":"São Paulo","uf":"SP"}',
    )
    assert type(get_address_from_cep("01001000")) is dict
    assert type(await async_get_address_from_cep("01001000")) is dict
