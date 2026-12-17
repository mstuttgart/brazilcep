from unittest.mock import AsyncMock, Mock

import pytest
from requests_mock import Mocker

from brazilcep import (
    WebService,
    async_get_address_from_cep,
    exceptions,
    get_address_from_cep,
)

# Constants
BASE_URL = "https://opencep.com/v1/"

RESPONSE_MOCK_TEXT_SUCCESS = """{
    "cep": "37503-130",
    "logradouro": "Rua Geraldino Campista",
    "complemento": "até 214/215",
    "bairro": "Santo Antônio",
    "localidade": "Itajubá",
    "uf": "MG",
    "ibge": "3132404"
}"""


@pytest.mark.integration
def test_fetch_address_success_real():
    """
    Test fetching a valid address from the real API.
    """
    address = get_address_from_cep("37.503-130", webservice=WebService.OPENCEP)

    assert address["district"] == "Santo Antônio"
    assert address["cep"] == "37503-130"
    assert address["city"] == "Itajubá"
    assert address["complement"] == ""
    assert address["street"] == "Rua Geraldino Campista"
    assert address["uf"] == "MG"


@pytest.mark.integration
def test_fetch_address_cep_not_found_real():
    """
    Test fetching an invalid CEP from the real API.
    """
    with pytest.raises(exceptions.CEPNotFound):
        get_address_from_cep("00000-000", webservice=WebService.OPENCEP)


def test_fetch_address_success(requests_mock: Mocker) -> None:
    """
    Test fetching a valid address using mocked requests.
    """
    requests_mock.get(f"{BASE_URL}37503130", text=RESPONSE_MOCK_TEXT_SUCCESS, status_code=200)

    address = get_address_from_cep("37.503-130", webservice=WebService.OPENCEP, timeout=5)

    assert address["district"] == "Santo Antônio"
    assert address["cep"] == "37503-130"
    assert address["street"] == "Rua Geraldino Campista"
    assert address["uf"] == "MG"

    assert address["city"] == "Itajubá"
    assert address["complement"] == "até 214/215"

    req_mock_text = """{
        "cep": "99999-999",
        "logradouro": "Avenida das Torres",
        "complemento": null,
        "unidade": "",
        "bairro": "Jardim Centro Cívico",
        "localidade": "Sarandi",
        "uf": "PR",
        "ibge": "4126256"
    }"""

    requests_mock.get(f"{BASE_URL}99999999", text=req_mock_text, status_code=200)

    proxies = {"https": "00.00.000.000", "http": "00.00.000.000"}

    address = get_address_from_cep(
        "99999-999", webservice=WebService.OPENCEP, timeout=6, proxies=proxies
    )

    assert address["district"] == "Jardim Centro Cívico"
    assert address["cep"] == "99999-999"
    assert address["city"] == "Sarandi"
    assert address["complement"] == ""
    assert address["street"] == "Avenida das Torres"
    assert address["uf"] == "PR"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "status, error",
    [
        (400, exceptions.ProviderError),
        (404, exceptions.CEPNotFound),
        (429, exceptions.BlockedByFlood),
        (500, exceptions.ProviderError),
        (503, exceptions.ProviderError),
    ],
)
@pytest.mark.parametrize("body", ["", "{", "private error details"])
async def test_http_status(
    status: int, error: type[Exception], body: str, transports: tuple[Mock, AsyncMock]
) -> None:
    sync_get, async_get = transports
    sync_get.return_value = async_get.return_value = (status, body)
    cep = "00000000" if status == 404 else "37503130"
    with pytest.raises(error) as sync_error:
        get_address_from_cep(cep, WebService.OPENCEP)
    with pytest.raises(error) as async_error:
        await async_get_address_from_cep(cep, WebService.OPENCEP)
    assert sync_error.type is async_error.type is error
    for exc in (sync_error.value, async_error.value):
        assert "private error details" not in str(exc)
        if error is exceptions.ProviderError:
            assert exc.args == (f"Unexpected error. Status code: {status}",)
            assert exc.__cause__ is None
    assert not async_get.await_args.kwargs.get("raise_for_status", False)
    assert (
        sync_get.call_args.kwargs["url"] == async_get.await_args.kwargs["url"] == f"{BASE_URL}{cep}"
    )


@pytest.mark.integration
@pytest.mark.asyncio
async def test_async_fetch_address_success_real():
    """
    Test fetching an address asynchronously using real API.
    """
    address = await async_get_address_from_cep("37503-130", webservice=WebService.OPENCEP)

    assert address["district"] == "Santo Antônio"
    assert address["cep"] == "37503-130"
    assert address["city"] == "Itajubá"
    assert address["complement"] == ""
    assert address["street"] == "Rua Geraldino Campista"
    assert address["uf"] == "MG"


@pytest.mark.asyncio
async def test_lookup_parity(transports: tuple[Mock, AsyncMock]) -> None:
    sync_get, async_get = transports
    sync_get.return_value = async_get.return_value = (200, RESPONSE_MOCK_TEXT_SUCCESS)
    expected = {
        "cep": "37503-130",
        "city": "Itajubá",
        "district": "Santo Antônio",
        "uf": "MG",
        "street": "Rua Geraldino Campista",
        "complement": "até 214/215",
    }
    assert get_address_from_cep("37503130", WebService.OPENCEP) == expected
    assert await async_get_address_from_cep("37503130", WebService.OPENCEP) == expected
