import json
from unittest.mock import AsyncMock, Mock

import pytest

from brazilcep import (
    WebService,
    async_get_address_from_cep,
    exceptions,
    get_address_from_cep,
    viacep,
)

BASE_URL = "https://viacep.com.br/ws"

RESPONSE_MOCK_TEXT_SUCCESS = """{
    "cep": "37503-130",
    "logradouro": "Rua Geraldino Campista",
    "complemento": "até 214/215",
    "bairro": "Santo Antônio",
    "localidade": "Itajubá",
    "uf": "MG",
    "ibge": "3132404",
    "gia": "",
    "ddd": "35",
    "siafi": "4647"
}"""


@pytest.mark.integration
def test_get_address_from_cep_success_real():
    """
    Test successful address retrieval from real API.
    """
    address = get_address_from_cep("37.503-130", webservice=WebService.VIACEP)

    assert address["district"] == "Santo Antônio"
    assert address["cep"] == "37503-130"
    assert address["city"] == "Itajubá"
    assert address["complement"] == "até 214/215"
    assert address["street"] == "Rua Geraldino Campista"
    assert address["uf"] == "MG"


@pytest.mark.integration
def test_get_address_from_cep_not_found_real():
    """
    Test address not found scenario with real API.
    """
    with pytest.raises(exceptions.CEPNotFound):
        get_address_from_cep("00000-000", webservice=WebService.VIACEP)


def test_get_address_from_cep_success(requests_mock):
    """
    Test successful address retrieval with mocked API.
    """
    requests_mock.get(f"{BASE_URL}/37503130/json", text=RESPONSE_MOCK_TEXT_SUCCESS)

    proxies = {"https": "00.00.000.000", "http": "00.00.000.000"}

    address = get_address_from_cep(
        "37.503-130", webservice=WebService.VIACEP, timeout=10, proxies=proxies
    )

    assert address["district"] == "Santo Antônio"
    assert address["cep"] == "37503-130"
    assert address["city"] == "Itajubá"
    assert address["complement"] == "até 214/215"
    assert address["street"] == "Rua Geraldino Campista"
    assert address["uf"] == "MG"


@pytest.mark.asyncio
@pytest.mark.parametrize("flag", [True, "true"])
@pytest.mark.parametrize("cep", ["00000-000", "99999-999"])
async def test_get_address_from_cep_not_found(
    cep: str, flag: bool | str, transports: tuple[Mock, AsyncMock]
) -> None:
    sync_get, async_get = transports
    sync_get.return_value = async_get.return_value = (200, json.dumps({"erro": flag}))
    with pytest.raises(exceptions.CEPNotFound) as sync_error:
        get_address_from_cep(cep, WebService.VIACEP)
    with pytest.raises(exceptions.CEPNotFound) as async_error:
        await async_get_address_from_cep(cep, WebService.VIACEP)
    assert sync_error.type is async_error.type is exceptions.CEPNotFound
    url = f"{BASE_URL}/{cep.replace('-', '')}/json"
    assert sync_get.call_args.kwargs["url"] == async_get.await_args.kwargs["url"] == url


def test_get_address_invalid_cep(requests_mock):
    """
    Check ViaCEP’s HTTP 400 handling independently of client validation.
    """
    requests_mock.get(f"{BASE_URL}/3750313/json", status_code=400)

    with pytest.raises(exceptions.InvalidCEP):
        viacep.fetch_address("3750313")
    assert requests_mock.call_count == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "status, error",
    [
        (400, exceptions.InvalidCEP),
        (404, exceptions.ProviderError),
        (429, exceptions.BlockedByFlood),
        (503, exceptions.ProviderError),
    ],
)
@pytest.mark.parametrize("body", ["", "{", "private error details"])
async def test_http_status(
    status: int, error: type[Exception], body: str, transports: tuple[Mock, AsyncMock]
) -> None:
    sync_get, async_get = transports
    sync_get.return_value = async_get.return_value = (status, body)
    cep = "37503130"
    with pytest.raises(error) as sync_error:
        get_address_from_cep(cep, WebService.VIACEP)
    with pytest.raises(error) as async_error:
        await async_get_address_from_cep(cep, WebService.VIACEP)
    assert sync_error.type is async_error.type is error
    for exc in (sync_error.value, async_error.value):
        assert "private error details" not in str(exc)
        if error is exceptions.ProviderError:
            assert exc.args == (f"Unexpected error. Status code: {status}",)
            assert exc.__cause__ is None
    assert not async_get.await_args.kwargs.get("raise_for_status", False)
    assert (
        sync_get.call_args.kwargs["url"]
        == async_get.await_args.kwargs["url"]
        == f"{BASE_URL}/37503130/json"
    )


@pytest.mark.integration
@pytest.mark.asyncio
async def test_async_fetch_address_success_real():
    """
    Test fetching an address asynchronously using real API.
    """
    address = await async_get_address_from_cep("37503-130", webservice=WebService.VIACEP)

    assert address["district"] == "Santo Antônio"
    assert address["cep"] == "37503-130"
    assert address["city"] == "Itajubá"
    assert address["complement"] == "até 214/215"
    assert address["street"] == "Rua Geraldino Campista"
    assert address["uf"] == "MG"


@pytest.mark.asyncio
async def test_lookup_parity(transports: tuple[Mock, AsyncMock]) -> None:
    payload = json.loads(RESPONSE_MOCK_TEXT_SUCCESS)
    payload["erro"] = False
    sync_get, async_get = transports
    sync_get.return_value = async_get.return_value = (200, json.dumps(payload))
    expected = {
        "cep": "37503-130",
        "city": "Itajubá",
        "district": "Santo Antônio",
        "uf": "MG",
        "street": "Rua Geraldino Campista",
        "complement": "até 214/215",
    }
    assert get_address_from_cep("37503130", WebService.VIACEP) == expected
    assert await async_get_address_from_cep("37503130", WebService.VIACEP) == expected
