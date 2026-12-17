import json
from unittest.mock import AsyncMock, Mock

import pytest

from brazilcep import (
    WebService,
    apicep,
    async_get_address_from_cep,
    exceptions,
    get_address_from_cep,
)

# Constants for mock responses
RESPONSE_MOCK_TEXT_SUCCESS = """{
    "status":200,
    "ok":true,
    "code":"37503-130",
    "state":"MG",
    "city":"Itajubá",
    "district":"Santo Antônio",
    "address":"Rua Geraldino Campista - até 214/215",
    "statusText":"ok"
}"""

API_URL = "https://cdn.apicep.com/file/apicep"


@pytest.mark.integration
def test_fetch_address_success_real():
    """
    Test successful address fetch with real API.
    """
    try:
        address = get_address_from_cep("37.503-130", webservice=WebService.APICEP)

        assert address["district"] == "Santo Antônio"
        assert address["cep"] == "37503-130"
        assert address["city"] == "Itajubá"
        assert address["complement"] == ""
        assert address["street"] == "Rua Geraldino Campista"
        assert address["uf"] == "MG"

    except exceptions.BlockedByFlood:
        pytest.skip(
            "Test skipped due to API rate limiting (HTTP 429). Please run this test separately when limits are reset."
        )


@pytest.mark.integration
def test_fetch_address_cep_not_found_real():
    """
    Check ApiCEP’s response to a short CEP directly, bypassing client validation.
    """
    with pytest.raises(exceptions.CEPNotFound):
        try:
            apicep.fetch_address("3750313")

        except exceptions.BlockedByFlood:
            pytest.skip(
                "Test skipped due to API rate limiting (HTTP 429). Please run this test separately when limits are reset."
            )


def test_fetch_address_success(requests_mock):
    """
    Test successful address fetch with mocked API.
    """

    requests_mock.get(f"{API_URL}/37503-130.json", text=RESPONSE_MOCK_TEXT_SUCCESS)

    address = get_address_from_cep("37.503-130", webservice=WebService.APICEP, timeout=5)

    assert address["district"] == "Santo Antônio"
    assert address["cep"] == "37503-130"
    assert address["city"] == "Itajubá"
    assert address["complement"] == ""
    assert address["street"] == "Rua Geraldino Campista"
    assert address["uf"] == "MG"

    # Test another mocked response
    req_mock_text = """{
        "status":200,
        "ok":true,
        "code":"99999-999",
        "state":"PR",
        "city":"Sarandi",
        "district":null,
        "address":null,
        "statusText":"ok"
    }"""

    requests_mock.get(f"{API_URL}/99999-999.json", text=req_mock_text)

    proxies = {"https": "00.00.000.000", "http": "00.00.000.000"}

    address = get_address_from_cep(
        "99999-999", webservice=WebService.APICEP, timeout=5, proxies=proxies
    )

    assert address["district"] == ""
    assert address["cep"] == "99999-999"
    assert address["city"] == "Sarandi"
    assert address["complement"] == ""
    assert address["street"] == ""
    assert address["uf"] == "PR"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "status, error",
    [
        (400, exceptions.ProviderError),
        (404, exceptions.CEPNotFound),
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
        get_address_from_cep(cep, WebService.APICEP)
    with pytest.raises(error) as async_error:
        await async_get_address_from_cep(cep, WebService.APICEP)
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
        == f"{API_URL}/37503-130.json"
    )


@pytest.mark.integration
@pytest.mark.asyncio
async def test_async_fetch_address_success_real():
    """
    Test fetching an address asynchronously using real API.
    """
    try:
        address = await async_get_address_from_cep("37503-130", webservice=WebService.APICEP)

        assert address["district"] == "Santo Antônio"
        assert address["cep"] == "37503-130"
        assert address["city"] == "Itajubá"
        assert address["complement"] == ""
        assert address["street"] == "Rua Geraldino Campista"
        assert address["uf"] == "MG"

    except exceptions.BlockedByFlood:
        pytest.skip(
            "Test skipped due to API rate limiting (HTTP 429). Please run this test separately when limits are reset."
        )


@pytest.mark.parametrize(
    "address, street",
    [
        ("Rua Geraldino Campista - até 214/215", "Rua Geraldino Campista"),
        ("Rua Geraldino Campista", "Rua Geraldino Campista"),
        ("Rua Beija-Flor", "Rua Beija-Flor"),
    ],
)
@pytest.mark.asyncio
async def test_lookup_parity(address: str, street: str, transports: tuple[Mock, AsyncMock]) -> None:
    payload = json.loads(RESPONSE_MOCK_TEXT_SUCCESS)
    payload["address"] = address
    sync_get, async_get = transports
    sync_get.return_value = async_get.return_value = (200, json.dumps(payload))
    expected = {
        "cep": "37503-130",
        "city": "Itajubá",
        "district": "Santo Antônio",
        "uf": "MG",
        "street": street,
        "complement": "",
    }
    assert get_address_from_cep("37503130", WebService.APICEP) == expected
    assert await async_get_address_from_cep("37503130", WebService.APICEP) == expected
