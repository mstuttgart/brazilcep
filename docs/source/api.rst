.. _api:

=============
API Reference
=============

.. module:: brazilcep

.. _client:

Functional API
--------------

Use these two functions for CEP lookups. Both normalize the CEP, validate
the timeout and return the same address fields. See the :ref:`quickstart`
for examples and the differences between synchronous and asynchronous
timeouts and proxies.

.. autofunction:: get_address_from_cep
.. autofunction:: async_get_address_from_cep

WebService enum
---------------

.. py:class:: WebService

   Import this enum from ``brazilcep`` and pass a member as ``webservice``
   to either lookup function. Both use ``WebService.OPENCEP`` by default.

   .. py:attribute:: VIACEP

      Select ViaCEP.

   .. py:attribute:: APICEP

      Select ApiCEP.

   .. py:attribute:: OPENCEP

      Select OpenCEP.

.. _address:

Address TypedDict
-----------------

.. py:class:: Address

   A ``TypedDict`` describing the six required string fields returned by
   both lookup functions. The result is an ordinary dictionary at runtime.

.. code-block:: python

    from brazilcep import Address, get_address_from_cep

    address: Address = get_address_from_cep("37503130")

The public ``Address`` TypedDict requires six string keys with string values:
``cep``, ``city``, ``uf``, ``street``, ``district`` and ``complement``. Optional provider
values still have required output keys. Type checkers can detect missing keys
and incompatible values in consumer code. BrazilCEP validates provider data
separately at runtime. The annotation does not enforce later dictionary edits.

.. _exceptions:

Exception hierarchy
-------------------

Existing imports from ``brazilcep.exceptions`` remain valid. Synchronous and
asynchronous lookups use the same hierarchy.

.. code-block:: text

    BrazilCEPException
    ├── InvalidCEP
    ├── CEPNotFound
    ├── TransportError
    │   ├── ConnectionError
    │   ├── Timeout
    │   ├── HTTPError
    │   ├── URLRequired
    │   └── TooManyRedirects
    └── ProviderError
        ├── BlockedByFlood
        └── InvalidResponse
            └── JSONLoadError

Catching ``BrazilCEPException`` still handles every library exception. Code that
checks exact types or direct bases may need updating. Use ``except`` or
``isinstance`` to include subclasses. Public input checks can still raise
``ValueError``, ``TypeError`` and ``KeyError`` independently.

.. autoexception:: brazilcep.exceptions.BrazilCEPException
.. autoexception:: brazilcep.exceptions.InvalidCEP
.. autoexception:: brazilcep.exceptions.CEPNotFound
.. autoexception:: brazilcep.exceptions.TransportError
.. autoexception:: brazilcep.exceptions.ConnectionError
.. autoexception:: brazilcep.exceptions.Timeout
.. autoexception:: brazilcep.exceptions.HTTPError
.. autoexception:: brazilcep.exceptions.URLRequired
.. autoexception:: brazilcep.exceptions.TooManyRedirects
.. autoexception:: brazilcep.exceptions.ProviderError
.. autoexception:: brazilcep.exceptions.BlockedByFlood
.. autoexception:: brazilcep.exceptions.InvalidResponse
.. autoexception:: brazilcep.exceptions.JSONLoadError

.. _webservices:

Compatibility interfaces
------------------------

The provider modules retain their direct lookup functions for existing
callers. For new code, use :func:`get_address_from_cep` or
:func:`async_get_address_from_cep` with a :class:`WebService` member.

Direct adapters skip the functional API's CEP normalization and timeout
validation. Pass eight ASCII digits without punctuation. ApiCEP inserts
a hyphen after the fifth digit. OpenCEP and ViaCEP use the supplied text
in the URL. Direct calls default to ``timeout=None`` (no timeout), while
the functional API defaults to five seconds. Both paths validate provider
responses.

OpenCEP
~~~~~~~

.. autofunction:: brazilcep.opencep.fetch_address
.. autofunction:: brazilcep.opencep.async_fetch_address

ViaCEP
~~~~~~

.. autofunction:: brazilcep.viacep.fetch_address
.. autofunction:: brazilcep.viacep.async_fetch_address

ApiCEP
~~~~~~

.. autofunction:: brazilcep.apicep.fetch_address
.. autofunction:: brazilcep.apicep.async_fetch_address

.. _migration-to-8:

Migration to 8.0.0
------------------

BrazilCEP 8.0.0 raises the minimum supported Python version to 3.10. The
currently tested range is Python 3.10 through 3.14, with no upper version
restriction stated by the package metadata.

The minimum runtime requirements are:

.. list-table::
   :header-rows: 1

   * - Dependency
     - Minimum version
   * - ``requests``
     - 2.34.2
   * - ``aiohttp``
     - 3.14.5
   * - ``certifi``
     - 2026.10.18
   * - ``idna``
     - 3.15
   * - ``urllib3``
     - 2.8.0
   * - ``frozenlist``
     - 1.4.1

Installing BrazilCEP normally installs these requirements through package
metadata; consumers do not need to install each dependency separately. The
transitive floors are declared explicitly to ensure compatible and patched
versions are selected when resolving the HTTP clients' dependency graph.

The functional API, public import paths and compatibility interfaces remain
available. Both lookup functions still return the same ordinary dictionary;
``Address`` adds a static ``TypedDict`` contract without wrapping that result
in a runtime model. These are backward-compatible additions and typing help.

Input and response validation is stricter. CEP input is normalized and must
contain exactly eight ASCII digits after normalization. Timeout values are
validated before lookup. Requests uses connect/read inactivity timeouts,
whereas aiohttp uses a total timeout; see the :ref:`quickstart` for details.
Malformed or inconsistent provider data now raises the appropriate
``BrazilCEPException`` subclass instead of being passed through. Exception
classification is more specific, so callers that test exact exception types
or direct base classes may need to update their handlers. Public argument
validation can also raise built-in ``TypeError``, ``ValueError`` or
``KeyError`` exceptions.

Minimal diagnostic records are available at DEBUG level through Python's
standard logging module. The library does not configure logging output; the
consuming application controls levels and handlers. See
:ref:`the diagnostic logging guide <quickstart-diagnostic-logging>`.

For example, the asynchronous functional API remains usable as before:

.. code-block:: python

    import asyncio
    from brazilcep import async_get_address_from_cep

    async def main() -> None:
        address = await async_get_address_from_cep("37503-130")
        print(address["city"])

    asyncio.run(main())

.. _migration-from-pycepcorreios:

Migration from PyCEPCorreios
----------------------------

Replace ``import pycepcorreios`` with ``import brazilcep`` and update calls
to use the new module name.

.. code-block:: python

    import brazilcep

    address = brazilcep.get_address_from_cep("37503-130")
    print(address["city"])

Update dictionary access to use the current keys.

.. list-table::
   :header-rows: 1

   * - PyCEPCorreios
     - BrazilCEP
   * - ``bairro``
     - ``district``
   * - ``cidade``
     - ``city``
   * - ``logradouro``
     - ``street``
   * - ``complemento``
     - ``complement``
   * - ``cep``
     - ``cep``
   * - ``uf``
     - ``uf``

The former library-specific ``BaseException`` was removed. To handle all
BrazilCEP exceptions, catch :exc:`brazilcep.exceptions.BrazilCEPException`.
Python's built-in ``BaseException`` is a separate class.
