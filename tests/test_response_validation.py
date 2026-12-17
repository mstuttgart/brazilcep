import json
from unittest.mock import AsyncMock, Mock

import pytest

from brazilcep import WebService, async_get_address_from_cep, exceptions, get_address_from_cep


@pytest.mark.asyncio
@pytest.mark.parametrize("service", list(WebService))
@pytest.mark.parametrize("body", ["{", "", " \n\t", '{"private":'])
async def test_invalid_json(
    service: WebService, body: str, transports: tuple[Mock, AsyncMock]
) -> None:
    sync_get, async_get = transports
    sync_get.return_value = async_get.return_value = (200, body)
    with pytest.raises(exceptions.JSONLoadError) as sync_error:
        get_address_from_cep("01001000", service)
    with pytest.raises(exceptions.JSONLoadError) as async_error:
        await async_get_address_from_cep("01001000", service)
    assert sync_error.type is async_error.type is exceptions.JSONLoadError
    for error in (sync_error.value, async_error.value):
        assert isinstance(error.__cause__, json.JSONDecodeError)
        assert error.__cause__.doc == body
        assert "private" not in str(error)


@pytest.mark.asyncio
@pytest.mark.parametrize("service", list(WebService))
@pytest.mark.parametrize("body", ["null", "[]", "[1]", '"private"', "42", "true", "false"])
async def test_non_object_json(
    service: WebService, body: str, transports: tuple[Mock, AsyncMock]
) -> None:
    sync_get, async_get = transports
    sync_get.return_value = async_get.return_value = (200, body)
    with pytest.raises(exceptions.BrazilCEPException) as sync_error:
        get_address_from_cep("01001000", service)
    with pytest.raises(exceptions.BrazilCEPException) as async_error:
        await async_get_address_from_cep("01001000", service)
    assert sync_error.type is async_error.type is exceptions.BrazilCEPException
    for error in (sync_error.value, async_error.value):
        assert "private" not in str(error)


@pytest.mark.asyncio
@pytest.mark.parametrize("service", list(WebService))
async def test_empty_object(service: WebService, transports: tuple[Mock, AsyncMock]) -> None:
    sync_get, async_get = transports
    sync_get.return_value = async_get.return_value = (200, "{}")
    expected = dict.fromkeys(("cep", "city", "uf", "district", "street", "complement"), "")
    assert get_address_from_cep("01001000", service) == expected
    assert await async_get_address_from_cep("01001000", service) == expected


@pytest.mark.asyncio
@pytest.mark.parametrize("service", list(WebService))
@pytest.mark.parametrize("optional", ["absent", "null"])
async def test_optional_fields(
    service: WebService, optional: str, transports: tuple[Mock, AsyncMock]
) -> None:
    if service is WebService.APICEP:
        payload = {"code": "01001-000", "city": "São Paulo", "state": "SP"}
        if optional == "null":
            payload.update(address=None, district=None)
    else:
        payload = {"cep": "01001-000", "localidade": "São Paulo", "uf": "SP"}
        if optional == "null":
            payload.update(logradouro=None, bairro=None, complemento=None)

    sync_get, async_get = transports
    sync_get.return_value = async_get.return_value = (200, json.dumps(payload))
    expected = {
        "cep": "01001-000",
        "city": "São Paulo",
        "uf": "SP",
        "street": "",
        "district": "",
        "complement": "",
    }
    assert get_address_from_cep("01001000", service) == expected
    assert await async_get_address_from_cep("01001000", service) == expected
