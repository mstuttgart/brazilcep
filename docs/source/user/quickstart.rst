.. _quickstart:

Quickstart
==========

.. module:: brazilcep.client

Eager to get started? This page provides a quick introduction to using BrazilCEP.

First, ensure that:

* BrazilCEP is :ref:`installed <install>`

Let's dive into some simple examples.

Make a CEP Request
------------------

Making a request with BrazilCEP is straightforward.

Start by importing the BrazilCEP module::

    >>> import brazilcep

Next, use the `get_address_from_cep` function to query any CEP::

    >>> address = brazilcep.get_address_from_cep('37503-130')

The result is a *dict* object called ``address``. You can retrieve all the address information you need from this object::

    >>> address
    {
        'district': 'rua abc',
        'cep': '37503130',
        'city': 'city ABC',
        'street': 'str',
        'uf': 'str',
        'complement': 'até 214/215',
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

BrazilCEP (version >= 7.0.0) also supports asynchronous operations , allowing you to retrieve address information for a given CEP without blocking your application. This is particularly useful for web applications or services that require high responsiveness.

To perform an asynchronous request, use the `async_get_address_from_cep` function:

.. code-block:: python

    import asyncio
    import brazilcep

    async def main():
    address = await brazilcep.async_get_address_from_cep('37503-130')
    print(address)

    asyncio.run(main())

.. note::

    - This function is asynchronous and must be awaited when called.
    - Ensure that your environment supports asynchronous programming before using this function.

By leveraging asynchronous requests, you can improve the performance and scalability of your applications when working with CEP data.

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

Proxy
-----

Both lookup functions accept mappings of protocol names to proxy URLs or
``None``. The caller's mapping stays unchanged. Synchronous lookups pass a
copy to Requests. An entry such as ``{"https": None}`` removes the matching key
when Requests merges proxy settings. Other keys can still apply.

All providers use HTTPS, so asynchronous lookups use only the ``https`` entry.
If it is missing or ``None``, aiohttp receives no explicit proxy.

.. code-block:: python

    from brazilcep import async_get_address_from_cep, get_address_from_cep

    proxies = {"https": "http://proxy.example:8080"}
    address = get_address_from_cep("37503-130", proxies=proxies)

    async def lookup():
        return await async_get_address_from_cep("37503-130", proxies=proxies)

For more details, refer to the official `requests documentation <https://requests.readthedocs.io/en/latest/user/advanced/#proxies>`_.

Using Different APIs
---------------------

.. note::

    BrazilCEP is designed for on-demand queries, such as integration into web pages. Bulk querying of CEPs through scripts or other means is not recommended.

.. note::

    BrazilCEP is not responsible for the functionality, availability, or support of any third-party query APIs. This library simply provides a centralized way to search for CEPs using these services.

By default, BrazilCEP uses the API provided by the `OpenCEP <https://opencep.com>`_ service.

To use other services, specify the desired service when calling the `get_address_from_cep` function.

Start by importing the BrazilCEP `WebService` class::

    >>> from brazilcep import get_address_from_cep, WebService

Then, call the `get_address_from_cep` method with the `webservice` parameter::

    >>> get_address_from_cep('37503-130', webservice=WebService.APICEP)
    {
      'district': 'rua abc',
      'cep': '37503130',
      'city': 'city ABC',
      'street': 'str',
      'uf': 'str',
      'complement': '',
    }

The possible values for the `webservice` parameter are:

* `WebService.APICEP`
* `WebService.VIACEP`
* `WebService.OPENCEP`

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
    except exceptions.TransportError as error:
        print("HTTP client failure", error)
    except exceptions.InvalidResponse as error:
        print("Invalid provider data", error)
    except exceptions.ProviderError as error:
        print("Provider error", error)
    except exceptions.BrazilCEPException as error:
        print("Lookup failed", error)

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
