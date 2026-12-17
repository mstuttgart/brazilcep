from unittest.mock import AsyncMock, Mock

import pytest

from brazilcep import (
    WebService,
    async_get_address_from_cep,
    client,
    exceptions,
    get_address_from_cep,
)
from brazilcep.client import _format_cep


@pytest.fixture
def providers(monkeypatch: pytest.MonkeyPatch) -> tuple[Mock, AsyncMock]:
    sync_provider, async_provider = Mock(), AsyncMock()
    monkeypatch.setattr(client, "services", dict.fromkeys(WebService, sync_provider))
    monkeypatch.setattr(client, "async_services", dict.fromkeys(WebService, async_provider))
    return sync_provider, async_provider


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "cep",
    [
        "01001000",
        "01.001-000",
        " 01 001-000;",
        "A01.001-000!",
        "01001-000",
        " 01001-000 ",
        "CEP: 01001-000",
        "abc01001000xyz",
        "１01001000٢",
    ],
)
async def test_normalization_and_defaults(cep: str, providers: tuple[Mock, AsyncMock]) -> None:
    sync_provider, async_provider = providers
    get_address_from_cep(cep)
    await async_get_address_from_cep(cep)
    sync_provider.assert_called_once_with("01001000", timeout=5, proxies=None)
    async_provider.assert_awaited_once_with("01001000", timeout=5, proxies=None)


@pytest.mark.asyncio
@pytest.mark.parametrize("cep", [37503003, "", "  \t", None, False, True])
async def test_invalid_cep(cep: object, providers: tuple[Mock, AsyncMock]) -> None:
    with pytest.raises(ValueError):
        get_address_from_cep(cep)
    with pytest.raises(ValueError):
        await async_get_address_from_cep(cep)
    for provider in providers:
        provider.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("service", list(WebService))
@pytest.mark.parametrize(
    "cep", ["abcdef", "---", "1234567", "123456789", "１２３４５６７８", "1234567٨"]
)
@pytest.mark.parametrize("asynchronous", [False, True])
async def test_invalid_normalized_length(
    cep: str, service: WebService, asynchronous: bool, providers: tuple[Mock, AsyncMock]
) -> None:
    with pytest.raises(exceptions.InvalidCEP) as caught:
        if asynchronous:
            await async_get_address_from_cep(cep, service)
        else:
            get_address_from_cep(cep, service)
    assert caught.type is exceptions.InvalidCEP
    for provider in providers:
        provider.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("service", [5, "VIACEP"])
async def test_unsupported_service(service: object, transports: tuple[Mock, AsyncMock]) -> None:
    with pytest.raises(KeyError):
        get_address_from_cep("37.503-130", webservice=service)
    with pytest.raises(KeyError):
        await async_get_address_from_cep("37.503-130", webservice=service)
    for transport in transports:
        transport.assert_not_called()


def test_format_cep_success():
    """
    Test that _format_cep correctly formats valid CEP inputs.
    """
    test_cases = [
        ("00000000", "00000000"),
        ("37.503-003", "37503003"),
        ("   37.503-003", "37503003"),
        ("37 503-003", "37503003"),
        ("37.503&003saasd", "37503003"),
        ("\n \r 37.503-003", "37503003"),
        ("37.503-003;", "37503003"),  # Semicolon
        ("37.503-003;", "37503003"),  # Unicode Greek Question Mark
    ]

    for input_cep, expected_output in test_cases:
        assert _format_cep(input_cep) == expected_output
