"""Check with mypy --strict to verify downstream inference without network calls."""

from collections.abc import Mapping

from brazilcep import Address, async_get_address_from_cep, get_address_from_cep


def lookup() -> Address:
    address = get_address_from_cep("37503130")
    return address


async def async_lookup() -> Address:
    address = await async_get_address_from_cep("37503130")
    return address


def city(address: Address) -> str:
    return address["city"]


async def proxy_lookups(mapping: Mapping[str, str | None]) -> None:
    urls: dict[str, str] = {"https": "http://proxy.invalid"}
    nullable: dict[str, str | None] = {"https": None, "http": "http://proxy.invalid"}
    get_address_from_cep("37503130", proxies=mapping)
    await async_get_address_from_cep("37503130", proxies=mapping)
    get_address_from_cep("37503130", proxies=urls)
    get_address_from_cep("37503130", proxies=nullable)
    await async_get_address_from_cep("37503130", proxies=urls)
    await async_get_address_from_cep("37503130", proxies=nullable)
