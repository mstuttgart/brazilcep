"""Compatibility imports for helpers now defined in transport and validation."""

import aiohttp as aiohttp
import requests as requests

from .transport import aiohttp_get as aiohttp_get
from .transport import requests_get as requests_get
from .validation import NUMBERS as NUMBERS
from .validation import _decode_json_object as _decode_json_object
from .validation import _validate_address as _validate_address
