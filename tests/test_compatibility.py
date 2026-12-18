import pickle

import brazilcep
from brazilcep import WebService, client, transport, utils, validation
from brazilcep.providers import apicep, opencep, registry, viacep


def test_legacy_transport_imports() -> None:
    assert utils.requests_get is transport.requests_get
    assert utils.aiohttp_get is transport.aiohttp_get


def test_legacy_validation_imports() -> None:
    assert client._format_cep is validation._format_cep
    assert client._validate_timeout is validation._validate_timeout
    assert client.NUMBERS is utils.NUMBERS is validation.NUMBERS
    assert utils._decode_json_object is validation._decode_json_object
    assert utils._validate_address is validation._validate_address


def test_provider_aliases_and_registry_identity() -> None:
    assert client.services is registry.services
    assert client.async_services is registry.async_services
    for service, legacy, canonical in (
        (WebService.VIACEP, brazilcep.viacep, viacep),
        (WebService.APICEP, brazilcep.apicep, apicep),
        (WebService.OPENCEP, brazilcep.opencep, opencep),
    ):
        assert legacy.URL == canonical.URL
        assert legacy.fetch_address is canonical.fetch_address is registry.services[service]
        assert (
            legacy.async_fetch_address
            is canonical.async_fetch_address
            is registry.async_services[service]
        )


def test_webservice_pickle_compatibility() -> None:
    assert WebService is client.WebService is registry.WebService
    assert [(s.name, s.value) for s in WebService] == [
        ("VIACEP", 1),
        ("APICEP", 2),
        ("OPENCEP", 3),
    ]
    for service in WebService:
        legacy = b"cbrazilcep.client\nWebService\np0\n(I%d\ntp1\nRp2\n." % service.value
        assert pickle.loads(legacy) is service
        assert b"brazilcep.client" in pickle.dumps(service)
