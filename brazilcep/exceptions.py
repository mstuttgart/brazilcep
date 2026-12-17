"""
brazilcep.exceptions
~~~~~~~~~~~~~~~~~~~~

Catch specific exceptions before their parent categories. TransportError groups
recognized HTTP client failures. ProviderError covers provider status and data
errors, including InvalidResponse and its JSONLoadError subclass. InvalidCEP
and CEPNotFound remain direct subclasses of BrazilCEPException.

:copyright: (c) 2023 by Michell Stuttgart.
:license: MIT, see LICENSE for more details.
"""


class BrazilCEPException(Exception):
    """Base class for all BrazilCEP exceptions."""


class InvalidCEP(BrazilCEPException):
    """The CEP is invalid."""


class CEPNotFound(BrazilCEPException):
    """The provider could not find the CEP."""


class TransportError(BrazilCEPException):
    """The HTTP client reported a request or transport failure."""


class ConnectionError(TransportError):
    """The HTTP client could not establish or maintain a connection."""


class Timeout(TransportError):
    """The request timed out."""


class HTTPError(TransportError):
    """The HTTP client raised an HTTP response error."""


class URLRequired(TransportError):
    """The request requires a valid URL."""


class TooManyRedirects(TransportError):
    """The HTTP client reached its redirect limit."""


class ProviderError(BrazilCEPException):
    """The provider returned an unexpected status or an unusable response."""


class BlockedByFlood(ProviderError):
    """The provider rate-limited the request (HTTP 429)."""


class InvalidResponse(ProviderError):
    """The response violates the JSON or address contract."""


class JSONLoadError(InvalidResponse):
    """The response body could not be decoded as JSON."""
