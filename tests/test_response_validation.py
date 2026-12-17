import json
from unittest.mock import AsyncMock, Mock

import pytest

from brazilcep import (
    WebService,
    async_get_address_from_cep,
    exceptions,
    get_address_from_cep,
    utils,
)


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
        assert error.args == ("Provider returned invalid JSON.",)
        assert isinstance(error, exceptions.ProviderError)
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
    with pytest.raises(exceptions.InvalidResponse) as sync_error:
        get_address_from_cep("01001000", service)
    with pytest.raises(exceptions.InvalidResponse) as async_error:
        await async_get_address_from_cep("01001000", service)
    assert sync_error.type is async_error.type is exceptions.InvalidResponse
    for error in (sync_error.value, async_error.value):
        assert "private" not in str(error)
        assert error.args == ("Expected a JSON object from the provider.",)
        assert error.__cause__ is None


def test_decoder_accepts_empty_object() -> None:
    assert utils._decode_json_object("{}") == {}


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


SOURCES = {
    WebService.OPENCEP: {
        "cep": "cep",
        "city": "localidade",
        "uf": "uf",
        "street": "logradouro",
        "district": "bairro",
        "complement": "complemento",
    },
    WebService.VIACEP: {
        "cep": "cep",
        "city": "localidade",
        "uf": "uf",
        "street": "logradouro",
        "district": "bairro",
        "complement": "complemento",
    },
    WebService.APICEP: {
        "cep": "code",
        "city": "city",
        "uf": "state",
        "street": "address",
        "district": "district",
    },
}


def address_payload(service: WebService) -> dict:
    values = {
        "cep": "01001-000",
        "city": "São Paulo",
        "uf": "SP",
        "street": "Praça da Sé",
        "district": "Sé",
        "complement": "lado ímpar",
    }
    return {key: values[field] for field, key in SOURCES[service].items()}


async def assert_invalid_address(
    service: WebService,
    payload: dict,
    field: str,
    transports: tuple[Mock, AsyncMock],
    *,
    message: str | None = None,
) -> None:
    sync_get, async_get = transports
    sync_get.return_value = async_get.return_value = (200, json.dumps(payload))
    with pytest.raises(exceptions.InvalidResponse) as sync_error:
        get_address_from_cep("01001000", service)
    with pytest.raises(exceptions.InvalidResponse) as async_error:
        await async_get_address_from_cep("01001000", service)
    assert sync_error.type is async_error.type is exceptions.InvalidResponse
    if message is None:
        message = (
            f"Expected a nonblank string for {field}."
            if field in ("cep", "city", "uf")
            else f"Expected a string or null for {field}."
        )
    for error in (sync_error.value, async_error.value):
        assert error.args == (message,)
        assert error.__cause__ is None
        assert field in str(error)
        assert json.dumps(payload) not in str(error)


@pytest.mark.asyncio
@pytest.mark.parametrize("service", list(WebService))
async def test_empty_object(service: WebService, transports: tuple[Mock, AsyncMock]) -> None:
    await assert_invalid_address(service, {}, "cep", transports)


@pytest.mark.asyncio
@pytest.mark.parametrize("service", list(WebService))
@pytest.mark.parametrize("field", ["cep", "city", "uf"])
@pytest.mark.parametrize("value", ["missing", None, "", "  \t"])
async def test_required_fields(
    service: WebService, field: str, value: str | None, transports: tuple[Mock, AsyncMock]
) -> None:
    payload = address_payload(service)
    key = SOURCES[service][field]
    if value == "missing":
        del payload[key]
    else:
        payload[key] = value
    await assert_invalid_address(service, payload, field, transports)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "service,field", [(service, field) for service, keys in SOURCES.items() for field in keys]
)
@pytest.mark.parametrize("value", [1, 0, True, False, [], {}, [1], {"private": 1}])
async def test_non_string_field(
    service: WebService, field: str, value: object, transports: tuple[Mock, AsyncMock]
) -> None:
    payload = address_payload(service)
    payload[SOURCES[service][field]] = value
    await assert_invalid_address(service, payload, field, transports)


@pytest.mark.asyncio
@pytest.mark.parametrize("service", list(WebService))
@pytest.mark.parametrize("returned", ["0100100", "010010000", "0100100０", "01001-001"])
async def test_invalid_returned_cep(
    service: WebService, returned: str, transports: tuple[Mock, AsyncMock]
) -> None:
    payload = address_payload(service)
    payload[SOURCES[service]["cep"]] = returned
    await assert_invalid_address(
        service,
        payload,
        "cep",
        transports,
        message="Returned cep must match the eight requested digits.",
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("service", list(WebService))
@pytest.mark.parametrize("returned,optional", [("01001000", ""), (" 01001-000 ", " \t")])
async def test_string_preservation(
    service: WebService, returned: str, optional: str, transports: tuple[Mock, AsyncMock]
) -> None:
    expected = {
        "cep": returned,
        "city": " São Paulo ",
        "uf": " SP ",
        "street": optional,
        "district": optional,
        "complement": "" if service is WebService.APICEP else optional,
    }
    payload = {key: expected[field] for field, key in SOURCES[service].items()}
    payload["extra"] = {"ignored": True}
    sync_get, async_get = transports
    sync_get.return_value = async_get.return_value = (200, json.dumps(payload))
    assert get_address_from_cep("01001-000", service) == expected
    assert await async_get_address_from_cep("01001-000", service) == expected
