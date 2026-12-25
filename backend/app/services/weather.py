"""Answers weather requests from the database, fetching from AEMET only what is missing."""

import asyncio
import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol

from app.clients.aemet.errors import AemetError, AemetUnavailableError
from app.db.repository import WeatherRepository
from app.processing.aggregation import OutputOptions, SeriesRequest, build_series
from app.processing.models import Reading, SeriesPoint, Station
from app.processing.months import FreshnessPolicy, Month, months_covering, needs_fetch
from app.services.single_flight import SingleFlight

logger = logging.getLogger(__name__)


class MonthSource(Protocol):
    """Where months come from; the AEMET client in production, a fake in tests."""

    async def fetch_month(self, station_id: str, month: Month) -> list[Reading]: ...


@dataclass(frozen=True, slots=True)
class StationSeries:
    station: Station
    points: list[SeriesPoint]


@dataclass(frozen=True, slots=True)
class WeatherResult:
    """`stale` is true when AEMET could not be reached and stored data was served instead."""

    stale: bool
    series: list[StationSeries]


def _utc_now() -> datetime:
    return datetime.now(UTC)


class WeatherService:
    def __init__(
        self,
        repository: WeatherRepository,
        source: MonthSource,
        policy: FreshnessPolicy,
        options: OutputOptions,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._repository = repository
        self._source = source
        self._policy = policy
        self._options = options
        self._clock = clock
        self._flights = SingleFlight[None]()

    async def weather(self, stations: Sequence[Station], request: SeriesRequest) -> WeatherResult:
        """One series per station, in the order given.

        When AEMET fails, stored copies are served and the result is marked stale. Only a
        needed month that was never stored raises: `AemetUnavailableError` when AEMET is
        down, `AemetRejectedError` when it refuses the request.
        """
        months = months_covering(request.start, request.end)
        stale = await asyncio.gather(*(self._ensure_stored(s.station_id, months) for s in stations))
        series = []
        for station in stations:
            readings = await self._repository.readings(
                station.station_id, request.start, request.end
            )
            series.append(StationSeries(station, build_series(readings, request, self._options)))
        return WeatherResult(stale=any(stale), series=series)

    async def refresh_stations(self, stations: Sequence[Station]) -> None:
        """Bring every month that can still change up to date: the background task's job.

        That is each stored month that is not final, plus the current month. Failures are
        logged, never raised: the next run tries again.
        """
        for station in stations:
            before = await self._repository.latest_observed_at(station.station_id)
            await self._refresh_changing_months(station.station_id)
            after = await self._repository.latest_observed_at(station.station_id)
            if after is not None and (before is None or after > before):
                # Shows when AEMET actually publishes, to tune the refresh interval.
                logger.info(
                    "New AEMET data found",
                    extra={"station_id": station.station_id, "latest": after.isoformat()},
                )

    async def refresh_month(self, station_id: str, month: Month) -> None:
        """Fetch a month from AEMET and store it; concurrent calls for it share one fetch."""
        await self._flights.run(
            (station_id, month), lambda: self._fetch_and_save(station_id, month)
        )

    async def _ensure_stored(self, station_id: str, months: Sequence[Month]) -> bool:
        """Bring the months up to date; returns whether a stored copy had to be served stale."""
        fetched_at = await self._repository.fetched_at(station_id, months)
        due = self._due(months, fetched_at)
        outcomes = await asyncio.gather(
            *(self.refresh_month(station_id, m) for m in due), return_exceptions=True
        )
        stale = False
        for month, outcome in zip(due, outcomes, strict=True):
            if isinstance(outcome, AemetError) and month in fetched_at:
                # A rejection (e.g. an expired key) is our fault, so it is logged as an error,
                # but callers still get the data we hold: staying available comes first.
                level = (
                    logging.WARNING if isinstance(outcome, AemetUnavailableError) else logging.ERROR
                )
                logger.log(
                    level,
                    "AEMET failed, serving the stored copy",
                    extra={"station_id": station_id, "month": month.key, "error": str(outcome)},
                )
                stale = True
            elif isinstance(outcome, BaseException):
                raise outcome
        return stale

    async def _refresh_changing_months(self, station_id: str) -> None:
        fetched_at = await self._repository.fetched_at(station_id)
        months = sorted(set(fetched_at) | {Month.containing(self._clock())})
        due = self._due(months, fetched_at)
        outcomes = await asyncio.gather(
            *(self.refresh_month(station_id, m) for m in due), return_exceptions=True
        )
        for month, outcome in zip(due, outcomes, strict=True):
            if isinstance(outcome, Exception):
                logger.warning(
                    "Background refresh of a month failed",
                    extra={"station_id": station_id, "month": month.key, "error": str(outcome)},
                )

    def _due(self, months: Sequence[Month], fetched_at: dict[Month, datetime]) -> list[Month]:
        now = self._clock()
        return [m for m in months if needs_fetch(m, fetched_at.get(m), now, self._policy)]

    async def _fetch_and_save(self, station_id: str, month: Month) -> None:
        readings = await self._source.fetch_month(station_id, month)
        await self._repository.save_month(station_id, month, readings, self._clock())
