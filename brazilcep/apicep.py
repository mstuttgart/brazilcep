"""Compatibility imports for brazilcep.providers.apicep."""

from . import exceptions as exceptions
from . import transport as transport
from . import validation as validation
from .providers.apicep import URL as URL
from .providers.apicep import __format_response as __format_response
from .providers.apicep import __handle_response as __handle_response
from .providers.apicep import async_fetch_address as async_fetch_address
from .providers.apicep import fetch_address as fetch_address
from .types import Address as Address
