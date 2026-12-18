.. _quickstart:

Quickstart
==========

.. module:: brazilcep.client

After :ref:`installation <install>`, choose the synchronous or asynchronous
function to suit your application.

Make a CEP Request
------------------

.. code-block:: python

    import brazilcep

    address = brazilcep.get_address_from_cep("37503-130")
    print(address)

An illustrative result for this lookup is shown below. The provider controls
the address text and CEP formatting.

.. code-block:: json

    {
        "cep": "37503-130",
        "street": "Rua Geraldino Campista",
        "district": "Santo Antônio",
        "city": "Itajubá",
        "uf": "MG",
        "complement": "até 214/215"
    }

Address fields
--------------

Both lookup functions return exactly six strings. BrazilCEP ignores extra
provider fields.

* ``cep``, ``city`` and ``uf`` must be present and contain non-whitespace text.
  The returned CEP must have the same eight ASCII digits as the request.
  BrazilCEP preserves the provider's formatting, including leading zeros.
* Missing or null ``street``, ``district`` and ``complement`` values become empty
  strings. Empty strings and whitespace-only strings are preserved. OpenCEP
  and ViaCEP map ``complemento`` to ``complement``. ApiCEP returns an empty complement.
  ApiCEP keeps the street text before the first ``" - até"``.

Invalid required values, incompatible field types and mismatched CEPs raise
:exc:`~brazilcep.exceptions.InvalidResponse`. Callers that previously received
incomplete addresses or values such as numbers and booleans should handle this
exception. These checks do not verify geographic accuracy.

CEP format and validation
-------------------------

Both lookup functions keep only ASCII digits (0–9) and preserve leading zeros.
For example, ``"CEP: 01001-000"`` and ``"abc01001000xyz"`` both become ``"01001000"``.

BrazilCEP rejects invalid input before contacting a provider.

* Non-string values, empty strings and whitespace-only strings raise ``ValueError``.
* Any other string that leaves fewer or more than eight ASCII digits raises
  ``brazilcep.exceptions.InvalidCEP``. This includes strings containing only
  letters, punctuation or non-ASCII digits.

Eight digits satisfy the local format check. For example, ``"00000000"`` reaches
the provider, which determines whether the CEP exists.

Asynchronous Requests with BrazilCEP
------------------------------------

Await :func:`brazilcep.async_get_address_from_cep` inside a coroutine.
This example runs as a standalone script.

.. code-block:: python

    import asyncio

    import brazilcep

    async def main() -> None:
        address = await brazilcep.async_get_address_from_cep("37503-130")
        print(address)

    asyncio.run(main())

.. _quickstart-timeouts:

Timeouts
--------

Both lookup functions default to 5 seconds. Pass a positive finite integer or float
such as ``timeout=0.5``, or use ``timeout=None`` to disable timeouts. Zero, negative
values, NaN and infinities raise ``ValueError``. Booleans and unsupported types
raise ``TypeError`` before any request is sent.

Requests applies the synchronous timeout separately to connecting and waiting
between reads. A response that keeps sending data can take longer than the
configured interval. For asynchronous lookups, aiohttp applies a total timeout
to the entire request.

.. _quickstart-proxy:

Proxy
-----

Both lookup functions accept mappings of protocol names to proxy URLs or
``None``. The caller's mapping stays unchanged. Synchronous lookups pass a
copy to Requests. An entry such as ``{"https": None}`` removes the matching key
when Requests merges proxy settings. Other keys can still apply.

All providers use HTTPS, so asynchronous lookups use only the ``https`` entry.
If it is missing or ``None``, aiohttp receives no explicit proxy.

Replace the example proxy URL with your own before running this code.

.. code-block:: python

    from brazilcep import async_get_address_from_cep, get_address_from_cep

    proxies = {"https": "http://proxy.example:8080"}
    address = get_address_from_cep("37503-130", proxies=proxies)

    async def lookup():
        return await async_get_address_from_cep("37503-130", proxies=proxies)

For more details, refer to the official `requests documentation <https://requests.readthedocs.io/en/latest/user/advanced/#proxies>`_.

.. _using-different-apis:

Choosing a provider
-------------------

Both functions default to OpenCEP. Pass a :class:`brazilcep.WebService`
member as the ``webservice`` argument to select a different provider.

.. code-block:: python

    from brazilcep import WebService, get_address_from_cep

    address = get_address_from_cep("37503-130", webservice=WebService.APICEP)
    print(address)

Use BrazilCEP for on-demand lookups. Check the terms of each provider
before sending requests. BrazilCEP cannot guarantee third-party availability.

.. _quickstart-errors-and-exceptions:

Errors and Exceptions
---------------------

Catch the most specific errors first. For example, a timeout is a
``TransportError``, and a malformed address raises ``InvalidResponse``, a
``ProviderError``. The same handlers work around an awaited lookup.

.. code-block:: python

    from brazilcep import exceptions, get_address_from_cep

    try:
        address = get_address_from_cep("37503130")
    except exceptions.Timeout:
        print("The request timed out.")
    except exceptions.TransportError:
        print("HTTP client failure")
    except exceptions.InvalidResponse:
        print("Invalid provider data")
    except exceptions.ProviderError:
        print("Provider error")
    except exceptions.BrazilCEPException:
        print("Lookup failed")

Printing raw exception objects can expose request URLs, postal codes or
other details that BrazilCEP excludes from its diagnostic logs. Use fixed
messages when the output may be shared.

``TransportError`` groups recognized HTTP client failures. A response error
raised by the client becomes ``HTTPError``. When a provider returns an HTTP
status, BrazilCEP applies that provider's mapping. HTTP 429 raises
``BlockedByFlood``. Unexpected statuses raise ``ProviderError``. ``InvalidCEP``
and ``CEPNotFound`` remain direct subclasses of ``BrazilCEPException``.

For HTTP 200 responses, both lookup functions check JSON syntax first.
Malformed JSON, an empty body or whitespace alone raises
:exc:`~brazilcep.exceptions.JSONLoadError`. Its ``__cause__`` is the original
``json.JSONDecodeError``. You can catch ``JSONLoadError`` through
``InvalidResponse``, ``ProviderError`` or ``BrazilCEPException``.

A valid JSON value must also be an object. Arrays, strings, numbers, booleans
and ``null`` raise :exc:`~brazilcep.exceptions.InvalidResponse`. An empty
object (``{}``) passes JSON decoding but fails address validation because the
required fields are missing.

For HTTP errors, BrazilCEP uses the provider's status mapping even when the
response body is plain text or malformed JSON.

.. _quickstart-diagnostic-logging:

Diagnostic logging
------------------

To see provider selection, HTTP status codes and lookup failures, enable
``DEBUG`` for the ``brazilcep`` logger in your application::

    import logging

    logging.basicConfig(level=logging.WARNING)
    logging.getLogger("brazilcep").setLevel(logging.DEBUG)

BrazilCEP does not configure logging output. Your application controls
handlers and levels. If logging is already configured, set the logger level
and ensure your handler accepts ``DEBUG`` records. HTTP libraries have their
own loggers and may include request URLs in their output.
