"""The AEMET client against a mocked AEMET (respx): no network, real httpx and parser."""

import asyncio
import json
import logging
from collections.abc import AsyncIterator, Iterator
from dataclasses import replace
from pathlib import Path

import httpx
import pytest
import respx
from pydantic import SecretStr

from app.clients.aemet.client import AemetClient, AemetConfig
from app.clients.aemet.errors import AemetRejectedError, AemetUnavailableError
from app.clients.aemet.parser import AemetDataError
from app.processing.months import Month
from tests.factories import utc

BASE_URL = "https://opendata.aemet.es/opendata"
JANUARY_URL = (
    f"{BASE_URL}/api/antartida/datos/fechaini/2024-01-01T00:00:00UTC"
    "/fechafin/2024-02-01T00:00:00UTC/estacion/89064"
)
DATA_URL = f"{BASE_URL}/sh/datafile"
JANUARY = Month(2024, 1)
FIXTURE = Path(__file__).parent.parent / "fixtures" / "aemet" / "89064_2024-01-20_with_nan.json"

CONFIG = AemetConfig(
    base_url=BASE_URL,
    api_key=SecretStr("test-key"),
    max_retries=2,
    max_concurrency=4,
    breaker_failures=5,
    breaker_cooldown_seconds=60,
    quota_warning=50,
)

ENVELOPE_OK = {"descripcion": "exito", "estado": 200, "datos": DATA_URL}
ENVELOPE_NO_DATA = {"descripcion": "No hay datos que satisfagan esos criterios", "estado": 404}


class RecordingSleep:
    def __init__(self) -> None:
        self.delays: list[float] = []

    async def __call__(self, seconds: float) -> None:
        self.delays.append(seconds)


@pytest.fixture
def aemet() -> Iterator[respx.MockRouter]:
    with respx.mock(assert_all_called=False) as router:
        yield router


@pytest.fixture
def sleep() -> RecordingSleep:
    return RecordingSleep()


@pytest.fixture
async def client(sleep: RecordingSleep) -> AsyncIterator[AemetClient]:
    async with httpx.AsyncClient() as http:
        yield AemetClient(http, CONFIG, sleep)


def _records(*times: str) -> bytes:
    return json.dumps([{"fhora": t, "temp": -1.0, "qdato": 0} for t in times]).encode()


async def test_downloads_a_month_in_two_steps(aemet: respx.MockRouter, client: AemetClient) -> None:
    envelope = aemet.get(JANUARY_URL).respond(json=ENVELOPE_OK)
    aemet.get(DATA_URL).respond(content=FIXTURE.read_bytes())

    readings = await client.fetch_month("89064", JANUARY)

    assert len(readings) == 13
    assert readings[0].observed_at == utc("2024-01-20T17:00:00Z")
    request = envelope.calls.last.request
    assert request.headers["api_key"] == "test-key"
    assert "test-key" not in str(request.url)


async def test_first_point_of_the_next_month_is_dropped(
    aemet: respx.MockRouter, client: AemetClient
) -> None:
    aemet.get(JANUARY_URL).respond(json=ENVELOPE_OK)
    aemet.get(DATA_URL).respond(content=_records("2024-01-31T23:50:00Z", "2024-02-01T00:00:00Z"))

    readings = await client.fetch_month("89064", JANUARY)

    assert [r.observed_at for r in readings] == [utc("2024-01-31T23:50:00Z")]


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200, json=ENVELOPE_NO_DATA),
        httpx.Response(404, json=ENVELOPE_NO_DATA),
    ],
    ids=["no-data-status-in-http-200", "http-404"],
)
async def test_no_data_is_an_empty_month(
    aemet: respx.MockRouter, client: AemetClient, response: httpx.Response
) -> None:
    aemet.get(JANUARY_URL).mock(return_value=response)
    data_file = aemet.get(DATA_URL)

    assert await client.fetch_month("89064", JANUARY) == []
    assert not data_file.called


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(401, json={"descripcion": "API key invalido", "estado": 401}),
        httpx.Response(200, json={"descripcion": "rango superior a 1 mes", "estado": 400}),
    ],
    ids=["bad-api-key", "bad-request-status-in-http-200"],
)
async def test_rejections_fail_at_once_without_retrying(
    aemet: respx.MockRouter,
    client: AemetClient,
    sleep: RecordingSleep,
    response: httpx.Response,
) -> None:
    envelope = aemet.get(JANUARY_URL).mock(return_value=response)

    with pytest.raises(AemetRejectedError):
        await client.fetch_month("89064", JANUARY)

    assert envelope.call_count == 1
    assert sleep.delays == []


async def test_a_transient_failure_is_retried(
    aemet: respx.MockRouter, client: AemetClient, sleep: RecordingSleep
) -> None:
    aemet.get(JANUARY_URL).mock(
        side_effect=[httpx.Response(429), httpx.Response(200, json=ENVELOPE_OK)]
    )
    aemet.get(DATA_URL).respond(content=_records("2024-01-15T00:00:00Z"))

    readings = await client.fetch_month("89064", JANUARY)

    assert len(readings) == 1
    assert len(sleep.delays) == 1


@pytest.mark.parametrize(
    "failure",
    [
        httpx.Response(500),
        httpx.Response(429),
        httpx.Response(200, json={"descripcion": "limite superado", "estado": 429}),
        httpx.ConnectTimeout("timed out"),
    ],
    ids=["server-error", "rate-limit", "rate-limit-status-in-http-200", "timeout"],
)
async def test_persistent_transient_failures_make_aemet_unavailable(
    aemet: respx.MockRouter,
    client: AemetClient,
    sleep: RecordingSleep,
    failure: httpx.Response | Exception,
) -> None:
    route = aemet.get(JANUARY_URL)
    if isinstance(failure, Exception):
        route.mock(side_effect=failure)
    else:
        route.mock(return_value=failure)

    with pytest.raises(AemetUnavailableError) as caught:
        await client.fetch_month("89064", JANUARY)

    assert route.call_count == CONFIG.max_retries + 1
    assert len(sleep.delays) == CONFIG.max_retries
    assert caught.value.retry_after_seconds == CONFIG.breaker_cooldown_seconds


async def test_an_expired_data_file_asks_for_a_new_envelope(
    aemet: respx.MockRouter, client: AemetClient
) -> None:
    envelope = aemet.get(JANUARY_URL).respond(json=ENVELOPE_OK)
    aemet.get(DATA_URL).respond(404)

    with pytest.raises(AemetUnavailableError):
        await client.fetch_month("89064", JANUARY)

    assert envelope.call_count == CONFIG.max_retries + 1


async def test_open_circuit_fails_fast_without_calling_aemet(
    aemet: respx.MockRouter, client: AemetClient
) -> None:
    envelope = aemet.get(JANUARY_URL).respond(503)
    for _ in range(CONFIG.breaker_failures):
        with pytest.raises(AemetUnavailableError):
            await client.fetch_month("89064", JANUARY)
    calls_before = envelope.call_count

    with pytest.raises(AemetUnavailableError, match="circuit is open") as caught:
        await client.fetch_month("89064", JANUARY)

    assert envelope.call_count == calls_before
    assert 0 < caught.value.retry_after_seconds <= CONFIG.breaker_cooldown_seconds


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200, content=b"<html>not json</html>"),
        httpx.Response(200, json=["not", "an", "object"]),
        httpx.Response(200, json={"descripcion": "exito"}),
        httpx.Response(200, json={"descripcion": "exito", "estado": 200}),
    ],
    ids=["not-json", "not-an-object", "no-status", "no-data-file-url"],
)
async def test_unusable_envelopes_are_rejected(
    aemet: respx.MockRouter, client: AemetClient, response: httpx.Response
) -> None:
    aemet.get(JANUARY_URL).mock(return_value=response)

    with pytest.raises(AemetDataError):
        await client.fetch_month("89064", JANUARY)


@pytest.mark.parametrize(
    ("remaining", "level"),
    [("10", logging.WARNING), ("400", logging.DEBUG)],
)
async def test_low_request_quota_is_logged_as_a_warning(
    aemet: respx.MockRouter,
    client: AemetClient,
    caplog: pytest.LogCaptureFixture,
    remaining: str,
    level: int,
) -> None:
    aemet.get(JANUARY_URL).respond(
        json=ENVELOPE_NO_DATA, headers={"Remaining-request-endpoint": remaining}
    )
    caplog.set_level(logging.DEBUG, logger="app.clients.aemet.client")

    await client.fetch_month("89064", JANUARY)

    [record] = [r for r in caplog.records if r.message == "AEMET request quota"]
    assert record.levelno == level
    assert record.__dict__["remaining_requests"] == int(remaining)


async def test_concurrent_calls_are_limited(aemet: respx.MockRouter, sleep: RecordingSleep) -> None:
    in_flight = 0
    peak = 0

    async def slow_no_data(_: httpx.Request) -> httpx.Response:
        nonlocal in_flight, peak
        in_flight += 1
        peak = max(peak, in_flight)
        await asyncio.sleep(0.01)
        in_flight -= 1
        return httpx.Response(200, json=ENVELOPE_NO_DATA)

    aemet.get(url__startswith=f"{BASE_URL}/api/antartida/").mock(side_effect=slow_no_data)
    config = replace(CONFIG, max_concurrency=2)

    async with httpx.AsyncClient() as http:
        client = AemetClient(http, config, sleep)
        await asyncio.gather(*(client.fetch_month("89064", Month(2024, m)) for m in range(1, 7)))

    assert peak == 2


async def test_retries_stop_once_the_circuit_opens(
    aemet: respx.MockRouter, sleep: RecordingSleep
) -> None:
    route = aemet.get(JANUARY_URL).respond(503)
    config = replace(CONFIG, max_retries=3, breaker_failures=2)

    async with httpx.AsyncClient() as http:
        client = AemetClient(http, config, sleep)
        with pytest.raises(AemetUnavailableError, match="circuit is open"):
            await client.fetch_month("89064", JANUARY)

    assert route.call_count == config.breaker_failures


async def test_calls_waiting_for_a_slot_stop_once_the_circuit_opens(
    aemet: respx.MockRouter, sleep: RecordingSleep
) -> None:
    async def slow_failure(_: httpx.Request) -> httpx.Response:
        await asyncio.sleep(0.01)
        return httpx.Response(503)

    route = aemet.get(url__startswith=f"{BASE_URL}/api/antartida/").mock(side_effect=slow_failure)
    config = replace(CONFIG, max_concurrency=1, max_retries=0, breaker_failures=1)

    async with httpx.AsyncClient() as http:
        client = AemetClient(http, config, sleep)
        outcomes = await asyncio.gather(
            *(client.fetch_month("89064", Month(2024, m)) for m in (1, 2, 3)),
            return_exceptions=True,
        )

    assert route.call_count == 1
    assert all(isinstance(outcome, AemetUnavailableError) for outcome in outcomes)
