import inspect
from collections.abc import Callable
from unittest.mock import AsyncMock, Mock

import pytest

from brazilcep import WebService, async_get_address_from_cep, client, get_address_from_cep
from brazilcep.exceptions import (
    BlockedByFlood,
    BrazilCEPException,
    CEPNotFound,
    ConnectionError,
    HTTPError,
    InvalidCEP,
    JSONLoadError,
    Timeout,
    TooManyRedirects,
    URLRequired,
)


@pytest.mark.parametrize(
    "lookup, is_async", [(get_address_from_cep, False), (async_get_address_from_cep, True)]
)
def test_lookup_signature(lookup: Callable, is_async: bool) -> None:
    assert inspect.iscoroutinefunction(lookup) is is_async
    parameters = inspect.signature(lookup).parameters
    assert list(parameters) == ["cep", "webservice", "timeout", "proxies"]
    assert all(p.kind is inspect.Parameter.POSITIONAL_OR_KEYWORD for p in parameters.values())
    assert parameters["cep"].default is inspect.Parameter.empty
    assert parameters["webservice"].default is WebService.OPENCEP
    assert parameters["timeout"].default == 5
    assert parameters["proxies"].default is None


def test_exception_hierarchy() -> None:
    assert issubclass(BrazilCEPException, Exception)
    for error in (
        BlockedByFlood,
        CEPNotFound,
        ConnectionError,
        HTTPError,
        InvalidCEP,
        JSONLoadError,
        Timeout,
        TooManyRedirects,
        URLRequired,
    ):
        assert issubclass(error, BrazilCEPException)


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
