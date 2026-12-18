from collections.abc import Iterator
from unittest.mock import AsyncMock, Mock, patch

import pytest


@pytest.fixture
def transports() -> Iterator[tuple[Mock, AsyncMock]]:
    """Mock both HTTP helpers while keeping provider JSON decoding active."""
    with (
        patch("brazilcep.transport.requests_get") as sync_get,
        patch("brazilcep.transport.aiohttp_get") as async_get,
    ):
        yield sync_get, async_get
