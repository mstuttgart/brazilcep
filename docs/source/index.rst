
BrazilCEP: Query CEP Easily™
============================

.. image:: https://static.pepy.tech/badge/brazilcep/month
    :target: https://pepy.tech/project/brazilcep/
    :alt: BrazilCEP Downloads Per Month Badge

.. image:: https://img.shields.io/pypi/l/brazilcep.svg
    :target: https://pypi.org/project/brazilcep/
    :alt: License Badge

.. image:: https://img.shields.io/pypi/v/brazilcep.svg
    :target: https://pypi.org/project/brazilcep/
    :alt: BrazilCEP Version Badge

.. image:: https://img.shields.io/pypi/pyversions/brazilcep.svg
    :target: https://pypi.org/project/brazilcep/
    :alt: Python Version Support Badge

BrazilCEP looks up Brazilian addresses by postal code (CEP). Use
:func:`brazilcep.get_address_from_cep` for synchronous requests or await
:func:`brazilcep.async_get_address_from_cep` in asynchronous code.

Quick Example
-------------

.. code-block:: python

    import brazilcep

    address = brazilcep.get_address_from_cep("37503-130")
    print(address["city"], address["uf"])

Supported CEP APIs
------------------

Both lookup functions use OpenCEP by default. BrazilCEP sends requests
to these provider hosts:

- `OpenCEP <https://opencep.com/>`_ uses ``opencep.com``.
- `ViaCEP <https://viacep.com.br>`_ uses ``viacep.com.br``.
- `ApiCEP <https://apicep.com>`_ uses ``cdn.apicep.com``, a subdomain of ``apicep.com``.

The commercial service at ``apicep.com.br`` is unrelated to the supported
ApiCEP service. BrazilCEP has no provider for that domain.

What is CEP?
------------

**CEP** or **Código de Endereçamento Postal** (*Postal Address Code*) is a system of numeric codes created, maintained, and organized by *Correios do Brasil* to streamline address organization and the delivery of letters and parcels.

Documentation Overview
----------------------

User Guide
~~~~~~~~~~

.. toctree::
   :maxdepth: 2

   user/install
   user/quickstart

.. _api-documentation:

API Reference
~~~~~~~~~~~~~

.. toctree::
   :maxdepth: 2

   api

.. _contributor-guide:

Developer Guide
~~~~~~~~~~~~~~~

.. toctree::
   :maxdepth: 2

   contributing

Internal Architecture
~~~~~~~~~~~~~~~~~~~~~

.. toctree::
   :maxdepth: 2

   architecture/index

.. _release-history:

Changelog
~~~~~~~~~

.. toctree::
   :maxdepth: 1

   changes
