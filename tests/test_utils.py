import asyncio
from collections.abc import Mapping
from types import MappingProxyType
from unittest.mock import AsyncMock, MagicMock, patch

import aiohttp
import pytest
import requests
from requests_mock import Mocker

from brazilcep import (
    WebService,
    async_get_address_from_cep,
    exceptions,
    get_address_from_cep,
    utils,
)

URL = "https://api.com/99999999"


# sync tests


@pytest.mark.parametrize(
    "error",
    [
        requests.exceptions.Timeout,
        requests.exceptions.ReadTimeout,
        requests.exceptions.ConnectTimeout,
    ],
)
def test_requests_get_timeout_error(requests_mock: Mocker, error: type[Exception]) -> None:
    """
    Test requests_get with a timeout error.
    """

    original = error("timeout")
    requests_mock.get(URL, exc=original)

    with pytest.raises(exceptions.Timeout) as caught:
        utils.requests_get(URL)
    assert caught.type is exceptions.Timeout
    assert caught.value.args == (original,)
    assert caught.value.__cause__ is original


def test_connection_error(requests_mock: Mocker) -> None:
    """
    Test requests_get with a connection error.
    """
    requests_mock.get(URL, exc=requests.exceptions.ConnectionError)

    with pytest.raises(exceptions.ConnectionError) as caught:
        utils.requests_get(URL)
    assert caught.type is exceptions.ConnectionError


def test_http_error(requests_mock):
    """
    Test requests_get with a HTTP error.
    """
    requests_mock.get(URL, exc=requests.exceptions.HTTPError)

    with pytest.raises(exceptions.HTTPError):
        utils.requests_get(URL)


def test_url_required_error(requests_mock):
    """
    Test requests_get with a URL required error.
    """
    requests_mock.get(URL, exc=requests.exceptions.URLRequired)

    with pytest.raises(exceptions.URLRequired):
        utils.requests_get(URL)


def test_too_many_redirects_error(requests_mock):
    """
    Test requests_get with a too many redirects error.
    """
    requests_mock.get(URL, exc=requests.exceptions.TooManyRedirects)

    with pytest.raises(exceptions.TooManyRedirects):
        utils.requests_get(URL)


def test_general_exception_error(requests_mock: Mocker) -> None:
    """
    Test requests_get with a general_exception error.
    """
    requests_mock.get(URL, exc=Exception)

    with pytest.raises(exceptions.BrazilCEPException) as caught:
        utils.requests_get(URL)
    assert caught.type is exceptions.BrazilCEPException


# async tests


@pytest.mark.asyncio
async def test_aiohttp_get_success():
    """
    Test aiohttp_get with a successful response.
    """

    mock_response = MagicMock()
    mock_response.status = 200
    mock_response.text = AsyncMock(return_value="Success")
    mock_response.__aenter__.return_value = mock_response

    with patch("brazilcep.utils.aiohttp.ClientSession.get", return_value=mock_response):
        status, text = await utils.aiohttp_get(URL)
        assert status == 200
        assert text == "Success"


@pytest.mark.asyncio
async def test_aiohttp_get_connection_error() -> None:
    """
    Test aiohttp_get with a connection error.
    """

    with patch(
        "brazilcep.utils.aiohttp.ClientSession.get", side_effect=aiohttp.ClientConnectionError
    ):
        with pytest.raises(exceptions.ConnectionError) as caught:
            await utils.aiohttp_get(URL)
        assert caught.type is exceptions.ConnectionError


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "error",
    [
        getattr(aiohttp, "ConnectionTimeoutError", aiohttp.ServerTimeoutError)(),
        aiohttp.ServerTimeoutError(),
        asyncio.TimeoutError(),
    ],
    ids=["connect", "server", "total"],
)
async def test_aiohttp_get_timeout(error: Exception) -> None:
    with patch("brazilcep.utils.aiohttp.ClientSession.get") as get:
        get.return_value.__aenter__.side_effect = error
        with pytest.raises(exceptions.Timeout) as caught:
            await utils.aiohttp_get(URL, timeout=1)
    assert caught.type is exceptions.Timeout
    assert caught.value.args == (error,)
    assert caught.value.__cause__ is error


@pytest.mark.asyncio
async def test_socket_read_timeout() -> None:
    error = getattr(aiohttp, "SocketTimeoutError", aiohttp.ServerTimeoutError)()
    with patch("brazilcep.utils.aiohttp.ClientSession") as session_cls:
        session = session_cls.return_value
        session.__aenter__.return_value = session
        request = session.get.return_value
        request.__aenter__.return_value.text = AsyncMock(side_effect=error)
        with pytest.raises(exceptions.Timeout) as caught:
            await utils.aiohttp_get(URL)
        request.__aexit__.assert_awaited_once()
        session.__aexit__.assert_awaited_once()
    assert caught.type is exceptions.Timeout
    assert caught.value.args == (error,)
    assert caught.value.__cause__ is error


@pytest.mark.asyncio
async def test_missing_connection_timeout_class(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delattr(aiohttp, "ConnectionTimeoutError", raising=False)
    error = aiohttp.ClientConnectionError()
    with patch("brazilcep.utils.aiohttp.ClientSession.get", side_effect=error):
        with pytest.raises(exceptions.ConnectionError) as caught:
            await utils.aiohttp_get(URL)
    assert caught.type is exceptions.ConnectionError
    assert caught.value.args == (error,)
    assert caught.value.__cause__ is error


@pytest.mark.asyncio
async def test_aiohttp_get_client_error() -> None:
    """
    Test aiohttp_get with a client error.
    """

    with patch("brazilcep.utils.aiohttp.ClientSession.get", side_effect=aiohttp.ClientError):
        with pytest.raises(exceptions.TransportError) as caught:
            await utils.aiohttp_get(URL)
        assert caught.type is exceptions.TransportError


@pytest.mark.asyncio
async def test_aiohttp_get_general_exception() -> None:
    """
    Test aiohttp_get with a general exception.
    """

    with patch("brazilcep.utils.aiohttp.ClientSession.get", side_effect=Exception):
        with pytest.raises(exceptions.BrazilCEPException) as caught:
            await utils.aiohttp_get(URL)
        assert caught.type is exceptions.BrazilCEPException


@pytest.mark.asyncio
async def test_raise_for_status() -> None:
    request_info = MagicMock(spec=aiohttp.RequestInfo, real_url=URL)
    error = aiohttp.ClientResponseError(request_info, (), status=503, message="Unavailable")
    response = MagicMock()
    response.__aenter__.return_value = response
    response.raise_for_status.side_effect = error

    with patch("brazilcep.utils.aiohttp.ClientSession.get", return_value=response):
        with pytest.raises(exceptions.HTTPError) as caught:
            await utils.aiohttp_get(URL, raise_for_status=True)
    response.raise_for_status.assert_called_once_with()
    assert caught.type is exceptions.HTTPError
    assert caught.value.args == (error,)
    assert caught.value.__cause__ is error


@pytest.mark.asyncio
@pytest.mark.parametrize("stage", ["entry", "read"])
async def test_cancellation(stage: str) -> None:
    started = asyncio.Event()

    async def suspend() -> None:
        started.set()
        await asyncio.Event().wait()

    with patch("brazilcep.utils.aiohttp.ClientSession") as session_cls:
        session = session_cls.return_value
        session.__aenter__.return_value = session
        request = session.get.return_value
        if stage == "entry":
            request.__aenter__.side_effect = suspend
        else:
            request.__aenter__.return_value.text = AsyncMock(side_effect=suspend)

        task = asyncio.create_task(utils.aiohttp_get(URL))
        try:
            await asyncio.wait_for(started.wait(), timeout=5)
        finally:
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
        assert task.cancelled()
        session.__aexit__.assert_awaited_once()
        if stage == "read":
            request.__aexit__.assert_awaited_once()
        else:
            request.__aexit__.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "service, url, body",
    [
        (
            WebService.OPENCEP,
            "https://opencep.com/v1/01001000",
            '{"cep":"01001-000","localidade":"São Paulo","uf":"SP"}',
        ),
        (
            WebService.APICEP,
            "https://cdn.apicep.com/file/apicep/01001-000.json",
            '{"code":"01001-000","city":"São Paulo","state":"SP"}',
        ),
        (
            WebService.VIACEP,
            "https://viacep.com.br/ws/01001000/json",
            '{"cep":"01001-000","localidade":"São Paulo","uf":"SP"}',
        ),
    ],
)
async def test_transport_options(service: WebService, url: str, body: str) -> None:
    proxies = {"http": "http://plain.invalid", "https": "http://secure.invalid"}
    expected = {
        "cep": "01001-000",
        "city": "São Paulo",
        "uf": "SP",
        "district": "",
        "street": "",
        "complement": "",
    }
    with patch("brazilcep.utils.requests.get") as get:
        get.return_value.status_code = 200
        get.return_value.text = body
        assert get_address_from_cep("01.001-000", service, timeout=9, proxies=proxies) == expected
        get.assert_called_once_with(url, timeout=9, proxies=proxies)
        assert get_address_from_cep("01.001-000", service) == expected
        assert get.call_args.kwargs.get("proxies") is None
        assert get.call_args.kwargs["timeout"] == 5

    with patch("brazilcep.utils.aiohttp.ClientSession.get") as async_get:
        response = async_get.return_value.__aenter__.return_value
        response.status = 200
        response.text = AsyncMock(return_value=body)
        for options, timeout in [({}, 5), ({"timeout": 9}, 9)]:
            assert await async_get_address_from_cep("01.001-000", service, **options) == expected
            assert async_get.call_args.args == (url,)
            assert async_get.call_args.kwargs["timeout"].total == timeout
            assert async_get.call_args.kwargs.get("proxy") is None


@pytest.mark.asyncio
@pytest.mark.parametrize("timeout", [None, 2, 0.25])
async def test_timeout_settings(timeout: int | float | None) -> None:
    body = '{"cep":"01001-000","localidade":"São Paulo","uf":"SP"}'
    with patch("brazilcep.utils.requests.get") as get:
        get.return_value.status_code = 200
        get.return_value.text = body
        get_address_from_cep("01001000", timeout=timeout)
        assert get.call_args.kwargs["timeout"] == timeout

    with patch("brazilcep.utils.aiohttp.ClientSession.get") as async_get:
        response = async_get.return_value.__aenter__.return_value
        response.status = 200
        response.text = AsyncMock(return_value=body)
        await async_get_address_from_cep("01001000", timeout=timeout)
        config = async_get.call_args.kwargs["timeout"]
        assert isinstance(config, aiohttp.ClientTimeout)
        assert config.total == timeout
        assert config.connect is config.sock_connect is config.sock_read is None


@pytest.mark.asyncio
@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize(
    "timeout, error",
    [
        (0, ValueError),
        (-1, ValueError),
        (-0.5, ValueError),
        (float("nan"), ValueError),
        (float("inf"), ValueError),
        (float("-inf"), ValueError),
        (True, TypeError),
        (False, TypeError),
        ("5", TypeError),
        ((1, 2), TypeError),
    ],
)
async def test_invalid_timeout(asynchronous: bool, timeout: object, error: type[Exception]) -> None:
    with (
        patch("brazilcep.utils.requests.get", side_effect=AssertionError) as get,
        patch("brazilcep.utils.aiohttp.ClientSession", side_effect=AssertionError) as session,
    ):
        with pytest.raises(error) as caught:
            if asynchronous:
                await async_get_address_from_cep("01001000", timeout=timeout)
            else:
                get_address_from_cep("01001000", timeout=timeout)
        assert caught.type is error
        get.assert_not_called()
        session.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("service", list(WebService))
@pytest.mark.parametrize(
    "proxies, expected",
    [
        (None, None),
        ({}, None),
        ({"http": "http://plain.invalid"}, None),
        ({"https": "http://secure.invalid"}, "http://secure.invalid"),
        ({"http": "http://plain.invalid", "https": None}, None),
        (
            MappingProxyType({"http": None, "https": "http://secure.invalid"}),
            "http://secure.invalid",
        ),
        (
            {"http": "http://plain.invalid", "https": "http://secure.invalid"},
            "http://secure.invalid",
        ),
    ],
)
async def test_proxy_settings(
    service: WebService, proxies: Mapping[str, str | None] | None, expected: str | None
) -> None:
    original = None if proxies is None else dict(proxies)
    with patch("brazilcep.utils.requests.get", side_effect=requests.ConnectionError) as get:
        with pytest.raises(exceptions.ConnectionError):
            get_address_from_cep("01001000", service, proxies=proxies)
        assert get.call_args.kwargs["proxies"] == original
        assert proxies == original

    with patch(
        "brazilcep.utils.aiohttp.ClientSession.get", side_effect=aiohttp.ClientConnectionError
    ) as async_get:
        with pytest.raises(exceptions.ConnectionError):
            await async_get_address_from_cep("01001000", service, proxies=proxies)
        assert async_get.call_args.kwargs.get("proxy") == expected
        assert proxies == original


def test_requests_environment_proxies_preserve_input(requests_mock: Mocker) -> None:
    proxies = {"https": "http://secure.invalid"}
    requests_mock.get(
        "https://opencep.com/v1/01001000",
        json={"cep": "01001-000", "localidade": "São Paulo", "uf": "SP"},
    )
    with patch(
        "requests.sessions.get_environ_proxies", return_value={"http": "http://env.invalid"}
    ):
        get_address_from_cep("01001000", proxies=proxies)
    assert proxies == {"https": "http://secure.invalid"}


@pytest.mark.asyncio
async def test_transports_return_rate_limit_response(requests_mock: Mocker) -> None:
    body = "Too many requests"
    requests_mock.get(URL, status_code=429, text=body)
    assert utils.requests_get(URL) == (429, body)

    with patch("brazilcep.utils.aiohttp.ClientSession.get") as get:
        response = get.return_value.__aenter__.return_value
        response.status = 429
        response.text = AsyncMock(return_value=body)
        assert await utils.aiohttp_get(URL) == (429, body)
        response.raise_for_status.assert_not_called()


def test_none_proxy_excludes_matching_environment_entry(requests_mock: Mocker) -> None:
    proxies = {"https": None}
    environment = {"https": "http://secure.invalid", "http": "http://plain.invalid"}
    requests_mock.get(URL, text="ok")
    with patch("requests.sessions.get_environ_proxies", return_value=environment):
        assert utils.requests_get(URL, proxies=proxies) == (200, "ok")
    assert requests_mock.last_request.proxies == {"http": "http://plain.invalid"}
    assert proxies == {"https": None}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "sync_error, async_error, expected",
    [
        (
            requests.RequestException("failure"),
            aiohttp.ClientError("failure"),
            exceptions.TransportError,
        ),
        (
            requests.HTTPError("failure"),
            aiohttp.ClientResponseError(MagicMock(real_url=URL), (), status=500),
            exceptions.HTTPError,
        ),
        (
            requests.TooManyRedirects("failure"),
            aiohttp.TooManyRedirects(MagicMock(real_url=URL), ()),
            exceptions.TooManyRedirects,
        ),
        (TypeError("bug"), TypeError("bug"), exceptions.BrazilCEPException),
    ],
)
async def test_transport_exception_parity(
    sync_error: Exception, async_error: Exception, expected: type[Exception]
) -> None:
    with patch("brazilcep.utils.requests.get", side_effect=sync_error):
        with pytest.raises(expected) as sync_caught:
            utils.requests_get(URL)
    with patch("brazilcep.utils.aiohttp.ClientSession.get", side_effect=async_error):
        with pytest.raises(expected) as async_caught:
            await utils.aiohttp_get(URL)
    for caught, original in ((sync_caught, sync_error), (async_caught, async_error)):
        assert caught.type is expected
        assert caught.value.args == (original,)
        assert str(caught.value) == str(original)
        assert caught.value.__cause__ is original
