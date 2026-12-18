import asyncio
import logging
from contextlib import nullcontext
from unittest.mock import AsyncMock, MagicMock, patch

import aiohttp
import pytest
import requests
from requests_mock import Mocker

from brazilcep import WebService, async_get_address_from_cep, exceptions, get_address_from_cep

URL = "https://viacep.com.br/ws/37503130/json"
PROXY = "https://user:secret@proxy.example"
BODY = '{"cep":"37503-130","localidade":"Private City","uf":"MG"}'


@pytest.mark.asyncio
@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize(
    ("status", "body", "error", "level", "events"),
    [
        (200, BODY, None, logging.DEBUG, ["HTTP status 200"]),
        (200, BODY, None, logging.INFO, []),
        (
            429,
            "secret",
            exceptions.BlockedByFlood,
            logging.DEBUG,
            ["HTTP status 429 (rate limited)"],
        ),
        (
            200,
            "secret",
            exceptions.JSONLoadError,
            logging.DEBUG,
            ["HTTP status 200", "Invalid provider response from VIACEP"],
        ),
        (
            200,
            "{}",
            exceptions.InvalidResponse,
            logging.DEBUG,
            ["HTTP status 200", "Invalid provider response from VIACEP"],
        ),
    ],
)
async def test_response_diagnostics(
    caplog: pytest.LogCaptureFixture,
    requests_mock: Mocker,
    asynchronous: bool,
    status: int,
    body: str,
    error: type[Exception] | None,
    level: int,
    events: list[str],
) -> None:
    caplog.set_level(level, logger="brazilcep")
    requests_mock.get(URL, status_code=status, text=body, headers={"X-Key": "secret"})
    response = MagicMock(status=status)
    response.text = AsyncMock(return_value=body)
    response.__aenter__.return_value = response
    proxies = {"https": PROXY}
    with (
        patch("aiohttp.ClientSession.get", return_value=response),
        pytest.raises(error) if error else nullcontext(),
    ):
        if asynchronous:
            address = await async_get_address_from_cep(
                "37503130", WebService.VIACEP, proxies=proxies
            )
        else:
            address = get_address_from_cep("37503130", WebService.VIACEP, proxies=proxies)
        assert address["city"] == "Private City"

    expected = ["Selected provider VIACEP", *events] if level == logging.DEBUG else []
    _assert_records(caplog, expected)


@pytest.mark.asyncio
@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize(
    ("sync_error", "async_error", "translated", "event"),
    [
        (requests.Timeout, asyncio.TimeoutError, exceptions.Timeout, "HTTP timeout"),
        (
            requests.ConnectionError,
            aiohttp.ClientConnectionError,
            exceptions.ConnectionError,
            "HTTP transport failure",
        ),
        (
            requests.RequestException,
            aiohttp.ClientError,
            exceptions.TransportError,
            "HTTP transport failure",
        ),
    ],
)
async def test_failure_diagnostics(
    caplog: pytest.LogCaptureFixture,
    requests_mock: Mocker,
    asynchronous: bool,
    sync_error: type[Exception],
    async_error: type[Exception],
    translated: type[Exception],
    event: str,
) -> None:
    caplog.set_level(logging.DEBUG, logger="brazilcep")
    cause = (async_error if asynchronous else sync_error)(f"secret {URL} {PROXY}")
    requests_mock.get("https://opencep.com/v1/37503130", exc=cause)
    with patch("aiohttp.ClientSession.get", side_effect=cause), pytest.raises(translated) as caught:
        if asynchronous:
            await async_get_address_from_cep("37503130")
        else:
            get_address_from_cep("37503130")
    assert caught.value.__cause__ is cause
    assert str(caught.value) == str(cause)
    _assert_records(caplog, ["Selected provider OPENCEP", f"{event} for OPENCEP"])


def _assert_records(caplog: pytest.LogCaptureFixture, expected: list[str]) -> None:
    records = [r for r in caplog.records if r.name.split(".")[0] == "brazilcep"]
    assert [r.getMessage() for r in records] == expected
    for record in records:
        assert record.levelno == logging.DEBUG
        assert record.exc_info is record.exc_text is record.stack_info is None
        assert record.args in (("OPENCEP",), ("VIACEP",), (200,), (429,))
        for private in ("37503130", "37503-130", "Private City", "secret", "https://", "X-Key"):
            assert private not in repr(vars(record))
