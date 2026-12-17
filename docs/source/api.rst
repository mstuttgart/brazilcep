.. _api:

=============
API Reference
=============

.. module:: brazilcep

This section of the documentation provides details about all the interfaces of BrazilCEP.

Client
------

The primary functionality of BrazilCEP can be accessed through the following function:

.. autofunction:: get_address_from_cep
.. autofunction:: async_get_address_from_cep

Address
-------

Both lookup functions return ordinary dictionaries. The asynchronous function
provides the same result when awaited.

.. code-block:: python

    from brazilcep import Address, get_address_from_cep

    address: Address = get_address_from_cep("37503130")

The public ``Address`` TypedDict requires six string keys with string values:
``cep``, ``city``, ``uf``, ``street``, ``district`` and ``complement``. Optional provider
values still have required output keys. Type checkers can detect missing keys
and incompatible values in consumer code. BrazilCEP validates provider data
separately at runtime. The annotation does not enforce later dictionary edits.

Exceptions
----------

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

Webservices
-----------

BrazilCEP supports the following webservice integrations:

.. autofunction:: brazilcep.apicep.fetch_address
.. autofunction:: brazilcep.opencep.fetch_address
.. autofunction:: brazilcep.viacep.fetch_address

Migration from PyCEPCorreios
----------------------------

**BrazilCEP** is the new name for the former **PyCEPCorreios**. Migrating your code is simple and requires minimal changes.

1. Update the `import` statements from:

  .. code-block:: python

    import pycepcorreios

  to:

  .. code-block:: python

    import brazilcep

2. Adjust the *keys* in the query results returned by the `get_address_from_cep` function.

  The keys have been translated to English. Below is an example of the old and new formats:

  Old format:

  .. code-block:: python

    get_address_from_cep('37503-130')
    {
       'bairro': 'rua abc',
       'cep': '37503130',
       'cidade': 'city ABC',
       'logradouro': 'str',
       'uf': 'str',
       'complemento': 'str',
    }

  New format:

  .. code-block:: python

    get_address_from_cep('37503-130')
    {
       'district': 'rua abc',
       'cep': '37503130',
       'city': 'city ABC',
       'street': 'str',
       'uf': 'str',
       'complement': 'str',
    }

3. Note that the following exception has been removed:

  * `BaseException`
