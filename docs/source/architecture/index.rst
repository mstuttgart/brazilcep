Internal Architecture
=====================

BrazilCEP answers one question: what address does a provider return for a
Brazilian postal code (CEP)? Each functional lookup selects **one provider**.
OpenCEP is the default. Choosing ViaCEP or ApiCEP changes the destination
for that lookup. BrazilCEP never races providers, combines their answers
or switches services after an error.

System boundary
---------------

.. figure:: diagrams/overview.svg
   :align: center
   :alt: The registry supplies a callable to client.py, which invokes one adapter. The adapter uses local validation and shared transport to reach one external service.

   The arrows show which components use others. Validation stays local.
   The only network path runs through the HTTP transport.

The two functions form a **facade** over the provider and HTTP details.
Applications call :func:`brazilcep.get_address_from_cep` or await
:func:`brazilcep.async_get_address_from_cep`. Both take the same options
and return a dictionary or raise an exception. Keeping these functions
first-class lets a caller perform a single lookup without creating a client
object or managing a session.

The boundary follows the Unix principle of doing one thing well. BrazilCEP
checks the shape of an address and verifies that its CEP matches the request.
The provider determines whether the CEP exists. The application decides
whether the address meets its business rules, whether to store or cache it,
and whether to retry or choose another provider. These choices depend on
freshness, privacy, deadlines and provider policies that vary by application.

Modules and imports
-------------------

.. figure:: diagrams/modules.svg
   :align: center
   :alt: Importers on the left point to source modules on the right. Solid arrows show dependencies and dashed arrows identify re-exports.

   Selected imports within the package. Read each row independently.
   A re-export gives the same object another import path.

**Public interface.** ``brazilcep/__init__.py`` exposes the two functions and
:class:`brazilcep.WebService` through ``client.py``. It imports
:class:`brazilcep.Address` from ``types.py`` and the version from
``__version__.py``. It also makes ``utils`` available for compatibility.

**Selection.** ``providers/registry.py`` defines the enum and two dictionaries
keyed by its members. For example, ``services[WebService.VIACEP]`` holds
``providers.viacep.fetch_address`` and the corresponding entry in
``async_services`` holds ``providers.viacep.async_fetch_address``. This
resembles the strategy pattern: the client selects a callable, with no
provider class hierarchy. The registry stores references. The client
invokes the chosen function.

**Adapters.** Each module under ``providers/`` for OpenCEP, ViaCEP or ApiCEP
adapts a different HTTP interface to the same lookup contract. Its two
entry points share a response handler. Keeping URL construction, status
rules and field names together prevents a change in one service from
altering the others.

**Shared code.** ``transport.py`` returns a status and response text or
translates a client failure. ``validation.py`` supplies local checks for
both the client and the adapters. These modules use ``exceptions.py`` to
report failures consistently. Sharing these checks keeps the synchronous
and asynchronous paths aligned.

Compatibility boundaries
~~~~~~~~~~~~~~~~~~~~~~~~

The original ``brazilcep.opencep``, ``brazilcep.viacep`` and
``brazilcep.apicep`` modules import the matching implementations from
``brazilcep.providers``. They also expose the shared modules and address
type. The client retains the old provider names. ``utils.py`` re-exports
transport and validation helpers and exposes the two HTTP libraries.
See the :ref:`direct adapter interfaces <webservices>`
for differences in input handling and timeout defaults.

The package, client and registry expose the same enum object. The registry
sets ``WebService.__module__`` to ``brazilcep.client`` so existing pickles
can still resolve the class and new pickles use the historical path.
The member values remain ``VIACEP = 1``, ``APICEP = 2`` and ``OPENCEP = 3``.

The identity checks in ``tests/test_compatibility.py`` cover these aliases
and serialization. Rebinding an alias later does not update references
already stored elsewhere. For example, replacing a legacy module's
``fetch_address`` attribute leaves the registry's existing entry intact.

Request lifecycle
-----------------

.. figure:: diagrams/request-lifecycle.svg
   :align: center
   :alt: Thirteen steps trace one lookup from timeout validation and provider selection to HTTP status handling, JSON decoding, mapping and a validated dictionary.

   Follow the numbered path for success. The amber notes identify where
   transport failures are translated and where the client logs failures.

Before dispatch
~~~~~~~~~~~~~~~

The client validates the timeout first, then indexes the registry for
the chosen mode. Only then does it strip everything except ASCII digits
from the CEP and require eight digits. This order determines which error
a caller sees when multiple arguments are invalid. For example, a missing
registry key fails before CEP normalization.

After those checks, ``_log_lookup`` emits the provider selection diagnostic.
The client calls or awaits the selected adapter. Given ``"01001-000"``,
all three adapters receive ``"01001000"`` from the client. ApiCEP inserts
the hyphen again for its URL. The others use the digits directly.

HTTP and resource lifetime
~~~~~~~~~~~~~~~~~~~~~~~~~~

* **Synchronous.** ``requests_get`` calls ``requests.get`` and blocks the
  calling thread. Requests manages the session for that call. The timeout
  applies separately to connection establishment and read inactivity.
* **Asynchronous.** ``aiohttp_get`` creates an ``aiohttp.ClientSession`` per
  request and uses nested async context managers for session and response.
  The coroutine yields while awaiting I/O. The timeout covers the total
  request. Task cancellation propagates because ``asyncio.CancelledError``
  bypasses the transport's ``Exception`` handlers. Entered contexts unwind
  as the task exits.

Keeping Requests and aiohttp preserves their respective blocking and
awaitable interfaces and their established timeout and proxy semantics.
Neither path retains a session or an address between lookups. See
:ref:`Timeouts <quickstart-timeouts>` and
:ref:`Proxy <quickstart-proxy>` for configuration details.

Both helpers log the status before accessing response text. A 429 produces
one rate-limit status diagnostic. The adapter receives the status and text
and checks the status **before JSON decoding**. This preserves the meaning
of a 429 even when the error body is HTML or empty.

From response to dictionary
~~~~~~~~~~~~~~~~~~~~~~~~~~~

Only HTTP 200 enters ``_decode_json_object``, which parses JSON and requires
an object. The adapters then handle their differences.

* OpenCEP maps ``logradouro``, ``bairro``, ``localidade`` and ``complemento``
  to ``street``, ``district``, ``city`` and ``complement``.
* ViaCEP first tests the decoded object's ``erro`` value. A truthy value
  raises ``CEPNotFound``. Otherwise it uses the same field mapping as OpenCEP.
* ApiCEP maps ``code``, ``address`` and ``state`` to ``cep``, ``street`` and
  ``uf``, keeps ``city`` and ``district``, and supplies an empty complement.

All adapters **map first, then validate**. The shared ``_validate_address``
checks that ``cep``, ``city`` and ``uf`` are nonblank strings. It replaces
missing or null optional values with empty strings, rejects other non-string
values and compares the returned CEP digits with the requested digits.
ApiCEP then keeps the street text before the first ``" - até"``. Doing this
last ensures that the split operates on a string.

The resulting ``Address`` has six required string fields. A ``TypedDict``
lets type checkers verify key names and value types while existing programs
continue to receive an ordinary dictionary. Runtime guarantees come from
the checks above. Callers can still mutate their own result.

Failures and diagnostics
------------------------

.. figure:: diagrams/exceptions.svg
   :align: center
   :alt: The root has four direct subclasses, InvalidCEP, CEPNotFound, TransportError and ProviderError. JSONLoadError belongs under InvalidResponse.

   Each arrow points from a base exception to a direct subclass.
   Catching a parent also catches its descendants.

**Input and CEP failures.** Public argument checks can raise the built-in
``TypeError``, ``ValueError`` or ``KeyError`` outside this tree. A nonblank
CEP with the wrong number of digits raises ``InvalidCEP``. ViaCEP also uses
``InvalidCEP`` for HTTP 400. OpenCEP and ApiCEP turn HTTP 404 into
``CEPNotFound``. Both CEP exceptions inherit directly from ``BrazilCEPException``.

**Transport failures.** The helpers translate known client failures into
``TransportError`` or its subclasses. For example, both timeout handlers
use ``raise exceptions.Timeout(exc) from exc``. The original error remains
available as ``__cause__``. A translated ``HTTPError`` represents an HTTP
library failure. Returned status codes follow the adapter rules instead.
Other unexpected exceptions caught by the helpers are chained into
``BrazilCEPException``.

**Provider failures.** All adapters raise ``BlockedByFlood`` for HTTP 429
and ``ProviderError`` for unrecognized statuses. A non-object JSON value or
invalid mapped address raises ``InvalidResponse``. Invalid JSON raises its
subclass ``JSONLoadError``, explicitly chained from ``json.JSONDecodeError``.
See the :ref:`exception reference <exceptions>` for all
classes and the :ref:`handling example <quickstart-errors-and-exceptions>`.

**Logging.** During dispatch, the client logs timeouts separately from
other transport errors and logs invalid responses, including invalid JSON.
It re-raises each exception unchanged. Other failures such as a missing
CEP have no dedicated failure event. Only provider names and numeric
statuses enter DEBUG message arguments. This keeps addresses, request
details and raw exceptions out of BrazilCEP logs. Applications control
levels, handlers and destinations as described in
:ref:`Diagnostic logging <quickstart-diagnostic-logging>`.
