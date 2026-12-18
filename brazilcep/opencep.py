"""Compatibility imports for brazilcep.providers.opencep."""

from . import exceptions as exceptions
from . import transport as transport
from . import validation as validation
from .providers.opencep import URL as URL
from .providers.opencep import __format_response as __format_response
from .providers.opencep import __handle_response as __handle_response
from .providers.opencep import async_fetch_address as async_fetch_address
from .providers.opencep import fetch_address as fetch_address
from .types import Address as Address
