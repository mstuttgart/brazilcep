from brazilcep import client, transport, utils, validation


def test_legacy_transport_imports() -> None:
    assert utils.requests_get is transport.requests_get
    assert utils.aiohttp_get is transport.aiohttp_get


def test_legacy_validation_imports() -> None:
    assert client._format_cep is validation._format_cep
    assert client._validate_timeout is validation._validate_timeout
    assert client.NUMBERS is utils.NUMBERS is validation.NUMBERS
    assert utils._decode_json_object is validation._decode_json_object
    assert utils._validate_address is validation._validate_address
