"""Shared lookup input and provider response validation."""

import json
import math
import re
from typing import cast

from . import exceptions
from .types import Address

NUMBERS = re.compile(r"[^0-9]")


def _validate_timeout(timeout: int | float | None) -> None:
    """Validate the timeout before dispatching a lookup."""
    if timeout is None:
        return
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
        raise TypeError("Timeout must be an integer, a float or None.")
    if timeout <= 0 or (isinstance(timeout, float) and not math.isfinite(timeout)):
        raise ValueError("Timeout must be positive and finite.")


def _format_cep(cep: str) -> str:
    """
    Keep only ASCII digits and validate the CEP length.

    Args:
        cep (str): CEP to normalize.

    Raises:
        ValueError: If the input is a non-string, empty or whitespace-only.
        exceptions.InvalidCEP: If the normalized CEP does not have eight digits.

    Returns:
        str: The eight digits, including any leading zeros.
    """
    if not isinstance(cep, str) or not cep.strip():
        raise ValueError("CEP must be a non-empty string.")

    normalized = NUMBERS.sub("", cep)
    if len(normalized) != 8:
        raise exceptions.InvalidCEP("The provided CEP is invalid.")

    return normalized


def _validate_address(address: dict[str, object], requested_cep: str) -> Address:
    """Validate a newly mapped address and normalize null optional fields in place.

    Args:
        address: The six address fields mapped by the provider.
        requested_cep: Postal code used for the lookup.

    Returns:
        The validated address containing only strings.

    Raises:
        exceptions.InvalidResponse: If a field is invalid or the CEP differs.
    """
    for field in ("cep", "city", "uf"):
        value = address[field]
        if not isinstance(value, str) or not value.strip():
            raise exceptions.InvalidResponse(f"Expected a nonblank string for {field}.")

    for field in ("street", "district", "complement"):
        value = address[field]
        if value is None:
            address[field] = ""
        elif not isinstance(value, str):
            raise exceptions.InvalidResponse(f"Expected a string or null for {field}.")

    # All six keys now contain strings. The loops cannot narrow a dict to a TypedDict.
    validated = cast(Address, address)
    digits = NUMBERS.sub("", validated["cep"])
    if len(digits) != 8 or digits != NUMBERS.sub("", requested_cep):
        raise exceptions.InvalidResponse("Returned cep must match the eight requested digits.")

    return validated


def _decode_json_object(text: str) -> dict[str, object]:
    """Decode a provider response without validating address fields.

    Args:
        text: Response body to decode.

    Returns:
        The decoded JSON object, which may be empty.

    Raises:
        exceptions.JSONLoadError: If the body is not valid JSON.
        exceptions.InvalidResponse: If the top-level value is not an object.
    """
    try:
        payload: object = json.loads(text)
    except json.JSONDecodeError as exc:
        raise exceptions.JSONLoadError("Provider returned invalid JSON.") from exc

    if not isinstance(payload, dict):
        raise exceptions.InvalidResponse("Expected a JSON object from the provider.")

    return payload
