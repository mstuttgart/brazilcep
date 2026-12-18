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
