from typing import TypedDict


class Address(TypedDict):
    """The six required string fields of a successful lookup."""

    cep: str
    city: str
    uf: str
    street: str
    district: str
    complement: str
