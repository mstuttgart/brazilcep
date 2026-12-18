"""Compatibility imports for brazilcep.providers.viacep."""

from . import exceptions as exceptions
from . import transport as transport
from . import validation as validation
from .providers.viacep import URL as URL
from .providers.viacep import __format_response as __format_response
from .providers.viacep import __handle_response as __handle_response
from .providers.viacep import async_fetch_address as async_fetch_address
from .providers.viacep import fetch_address as fetch_address
from .types import Address as Address
