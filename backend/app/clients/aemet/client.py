"""Downloads one station-month from AEMET OpenData, protected against an unreliable source."""

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime
from http import HTTPStatus

import httpx
from pydantic import SecretStr

from app.clients.aemet.errors import AemetRejectedError, AemetUnavailableError
from app.clients.aemet.parser import AemetDataError, parse_readings
from app.clients.resilience import CircuitBreaker, RetryPolicy, retry
from app.processing.models import Reading
from app.processing.months import Month

logger = logging.getLogger(__name__)

# AEMET's vocabulary is Spanish; the rest of the code uses these English names.
# Path: Antarctica / data / start date / end date / station.
_ENDPOINT = "/api/antartida/datos/fechaini/{start}/fechafin/{end}/estacion/{station}"
_STATUS = "estado"  # status code of the request, also sent inside HTTP 200 answers
_DATA_FILE_URL = "datos"  # URL of the file with the records

_DATE_FORMAT = "%Y-%m-%dT%H:%M:%SUTC"
_QUOTA_HEADER = "Remaining-request-endpoint"


@dataclass(frozen=True, slots=True)
class AemetConfig:
    """How to reach AEMET and how hard to protect it; built from settings."""

    base_url: str
    api_key: SecretStr
    max_retries: int
    max_concurrency: int
    breaker_failures: int
    breaker_cooldown_seconds: float
    quota_warning: int


class _TransientError(Exception):
    """A failure that may pass on its own: rate limit, server error, expired data file."""


_RETRYABLE = (_TransientError, httpx.TransportError)


class AemetClient:
    def __init__(
        self,
        http: httpx.AsyncClient,
        config: AemetConfig,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self._http = http
        self._config = config
        self._sleep = sleep
        self._retry_policy = RetryPolicy(config.max_retries)
        self._breaker = CircuitBreaker(config.breaker_failures, config.breaker_cooldown_seconds)
        self._slots = asyncio.Semaphore(config.max_concurrency)

    async def fetch_month(self, station_id: str, month: Month) -> list[Reading]:
        """Readings in `[month.start, month.end)`; an empty list when AEMET has none.

        Raises `AemetUnavailableError` when AEMET cannot be reached, after retries or while
        the circuit is open, and `AemetRejectedError` when retrying would not help.
        """
        started = time.perf_counter()
        try:
            readings = await retry(
                lambda: self._attempt(station_id, month),
                self._retry_policy,
                _RETRYABLE,
                self._sleep,
            )
        except _RETRYABLE as error:
            raise AemetUnavailableError(
                f"AEMET unavailable: {error}",
                retry_after_seconds=self._config.breaker_cooldown_seconds,
            ) from error
        # AEMET's end date is inclusive, so the first point of the next month is dropped here.
        in_month = [r for r in readings if month.start <= r.observed_at < month.end]
        logger.info(
            "Fetched month from AEMET",
            extra={
                "station_id": station_id,
                "month": month.key,
                "records": len(in_month),
                "duration_ms": round((time.perf_counter() - started) * 1000),
            },
        )
        return in_month

    async def _attempt(self, station_id: str, month: Month) -> list[Reading]:
        # Slots are held per attempt, not across backoff waits, so a waiting retry does not
        # block other calls.
        async with self._slots:
            # Checked and counted per attempt, not per month: a year is 26 months queued behind
            # 4 slots, so counting whole months would open the circuit only after minutes of
            # timeouts, and months already queued would still call AEMET once it was open.
            wait = self._breaker.seconds_until_closed()
            if wait > 0:
                raise AemetUnavailableError("AEMET circuit is open", retry_after_seconds=wait)
            try:
                readings = await self._download(station_id, month)
            except _RETRYABLE:
                self._breaker.record_failure()
                raise
        self._breaker.record_success()
        return readings

    async def _download(self, station_id: str, month: Month) -> list[Reading]:
        data_url = await self._data_url(station_id, month)
        if data_url is None:
            return []
        response = await self._http.get(data_url)
        if response.status_code != HTTPStatus.OK:
            # The data file URL is short-lived; a new attempt asks for a fresh one.
            raise _TransientError(f"AEMET data file answered {response.status_code}")
        return parse_readings(response.content)

    async def _data_url(self, station_id: str, month: Month) -> str | None:
        path = _ENDPOINT.format(
            start=_aemet_date(month.start), end=_aemet_date(month.end), station=station_id
        )
        response = await self._http.get(
            self._config.base_url + path,
            # The key goes in a header, never the URL, so it cannot leak into logged URLs.
            headers={"api_key": self._config.api_key.get_secret_value()},
        )
        self._log_quota(response)
        if not _has_data(response.status_code):
            return None
        envelope = _envelope(response)
        # AEMET reports "no data" and invalid requests inside an HTTP 200 body.
        if not _has_data(_status_code(envelope)):
            return None
        return _data_file_url(envelope)

    def _log_quota(self, response: httpx.Response) -> None:
        remaining = response.headers.get(_QUOTA_HEADER, "")
        if not remaining.isdigit():
            return
        low = int(remaining) < self._config.quota_warning
        logger.log(
            logging.WARNING if low else logging.DEBUG,
            "AEMET request quota",
            extra={"remaining_requests": int(remaining)},
        )


def _aemet_date(instant: datetime) -> str:
    return instant.strftime(_DATE_FORMAT)


def _has_data(status: int) -> bool:
    """True when data follows, False when AEMET has none; raises for every failure."""
    if status == HTTPStatus.OK:
        return True
    if status == HTTPStatus.NOT_FOUND:
        return False
    if status == HTTPStatus.TOO_MANY_REQUESTS or status >= HTTPStatus.INTERNAL_SERVER_ERROR:
        raise _TransientError(f"AEMET answered {status}")
    raise AemetRejectedError(f"AEMET rejected the request with {status}")


def _envelope(response: httpx.Response) -> dict[str, object]:
    try:
        body = response.json()
    except ValueError as error:
        raise AemetDataError("AEMET envelope is not valid JSON") from error
    if not isinstance(body, dict):
        raise AemetDataError("AEMET envelope is not an object")
    return body


def _status_code(envelope: dict[str, object]) -> int:
    status = envelope.get(_STATUS)
    if isinstance(status, bool) or not isinstance(status, int):
        raise AemetDataError(f"AEMET envelope has no usable '{_STATUS}': {status!r}")
    return status


def _data_file_url(envelope: dict[str, object]) -> str:
    url = envelope.get(_DATA_FILE_URL)
    if not isinstance(url, str):
        raise AemetDataError(f"AEMET envelope has no '{_DATA_FILE_URL}' URL")
    return url
