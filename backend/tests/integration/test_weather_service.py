"""The weather service with a real SQLite database and a fake AEMET."""

import asyncio
import logging
from datetime import datetime, timedelta

import pytest

from app.clients.aemet.errors import AemetRejectedError, AemetUnavailableError
from app.core.stations import STATIONS
from app.db.repository import WeatherRepository
from app.processing.aggregation import SeriesRequest
from app.processing.models import Aggregation, Field, Reading
from app.processing.months import FreshnessPolicy, Month
from app.services.weather import WeatherService
from tests.factories import DEFAULT_OPTIONS, reading, utc

JCI, GDC = STATIONS["89064"], STATIONS["89070"]
JANUARY = Month(2024, 1)
POLICY = FreshnessPolicy(refresh_interval=timedelta(hours=1), final_after=timedelta(days=400))
# 15 January 2024, 00:00 to 01:00 in UTC.
ONE_HOUR = SeriesRequest(
    utc("2024-01-15T00:00:00Z"),
    utc("2024-01-15T01:00:00Z"),
    Aggregation.HOURLY,
    (Field.TEMPERATURE,),
)


class FakeAemet:
    """Serves one reading per month, or fails when told to; counts the calls."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, Month]] = []
        self.error: Exception | None = None
        self.release = asyncio.Event()
        self.release.set()

    async def fetch_month(self, station_id: str, month: Month) -> list[Reading]:
        self.calls.append((station_id, month))
        await self.release.wait()
        if self.error:
            raise self.error
        return [reading("2024-01-15T00:10:00Z", temperature=-2.0)]


class Clock:
    def __init__(self, now: str) -> None:
        self.now = utc(now)

    def __call__(self) -> datetime:
        return self.now


@pytest.fixture
def aemet() -> FakeAemet:
    return FakeAemet()


@pytest.fixture
def clock() -> Clock:
    # Shortly after January 2024 ended, so that month can still change.
    return Clock("2024-02-10T12:00:00Z")


@pytest.fixture
def service(repository: WeatherRepository, aemet: FakeAemet, clock: Clock) -> WeatherService:
    return WeatherService(repository, aemet, POLICY, DEFAULT_OPTIONS, clock)


async def test_a_missing_month_is_fetched_stored_and_aggregated(
    service: WeatherService, aemet: FakeAemet
) -> None:
    result = await service.weather([JCI], ONE_HOUR)

    assert aemet.calls == [("89064", JANUARY)]
    assert result.stale is False
    [series] = result.series
    assert series.station == JCI
    assert [(p.values[Field.TEMPERATURE], p.count) for p in series.points] == [(-2.0, 1)]


async def test_a_fresh_stored_month_is_served_without_calling_aemet(
    service: WeatherService, aemet: FakeAemet, clock: Clock
) -> None:
    await service.weather([JCI], ONE_HOUR)
    clock.now += timedelta(minutes=59)

    await service.weather([JCI], ONE_HOUR)

    assert len(aemet.calls) == 1


async def test_an_outdated_month_is_fetched_again(
    service: WeatherService, aemet: FakeAemet, clock: Clock
) -> None:
    await service.weather([JCI], ONE_HOUR)
    clock.now += timedelta(hours=1)

    await service.weather([JCI], ONE_HOUR)

    assert len(aemet.calls) == 2


async def test_a_final_month_is_never_fetched_again(
    service: WeatherService, aemet: FakeAemet, clock: Clock
) -> None:
    clock.now = utc("2025-06-01T00:00:00Z")  # more than 400 days after January 2024 ended
    await service.weather([JCI], ONE_HOUR)
    clock.now += timedelta(days=365)

    await service.weather([JCI], ONE_HOUR)

    assert len(aemet.calls) == 1


async def test_each_station_gets_its_own_series_in_order(
    service: WeatherService, aemet: FakeAemet
) -> None:
    result = await service.weather([GDC, JCI], ONE_HOUR)

    assert [s.station for s in result.series] == [GDC, JCI]
    assert sorted(aemet.calls) == [("89064", JANUARY), ("89070", JANUARY)]


async def test_aemet_down_with_a_stored_copy_serves_it_as_stale(
    service: WeatherService, aemet: FakeAemet, clock: Clock
) -> None:
    await service.weather([JCI], ONE_HOUR)
    clock.now += timedelta(hours=2)
    aemet.error = AemetUnavailableError("down", retry_after_seconds=60)

    result = await service.weather([JCI], ONE_HOUR)

    assert result.stale is True
    assert result.series[0].points[0].values[Field.TEMPERATURE] == -2.0


async def test_aemet_down_with_nothing_stored_is_an_error(
    service: WeatherService, aemet: FakeAemet
) -> None:
    aemet.error = AemetUnavailableError("down", retry_after_seconds=60)

    with pytest.raises(AemetUnavailableError):
        await service.weather([JCI], ONE_HOUR)


async def test_a_rejection_with_a_stored_copy_serves_it_and_logs_an_error(
    service: WeatherService, aemet: FakeAemet, clock: Clock, caplog: pytest.LogCaptureFixture
) -> None:
    await service.weather([JCI], ONE_HOUR)
    clock.now += timedelta(hours=2)
    aemet.error = AemetRejectedError("bad key")

    result = await service.weather([JCI], ONE_HOUR)

    assert result.stale is True
    assert result.series[0].points[0].values[Field.TEMPERATURE] == -2.0
    [record] = [r for r in caplog.records if r.message == "AEMET failed, serving the stored copy"]
    assert record.levelno == logging.ERROR


async def test_a_rejection_with_nothing_stored_is_an_error(
    service: WeatherService, aemet: FakeAemet
) -> None:
    aemet.error = AemetRejectedError("bad key")

    with pytest.raises(AemetRejectedError):
        await service.weather([JCI], ONE_HOUR)


async def test_concurrent_requests_for_the_same_month_share_one_aemet_call(
    service: WeatherService, aemet: FakeAemet
) -> None:
    aemet.release.clear()
    requests = [asyncio.create_task(service.weather([JCI], ONE_HOUR)) for _ in range(10)]
    await asyncio.sleep(0.05)
    aemet.release.set()

    results = await asyncio.gather(*requests)

    assert len(aemet.calls) == 1
    assert all(r.series[0].points[0].count == 1 for r in results)


async def test_refresh_fetches_the_current_month_and_stored_months_that_can_change(
    service: WeatherService, aemet: FakeAemet, clock: Clock
) -> None:
    await service.weather([JCI], ONE_HOUR)
    clock.now += timedelta(hours=2)

    await service.refresh_stations([JCI])

    assert aemet.calls[1:] == [("89064", JANUARY), ("89064", Month(2024, 2))]


async def test_refresh_skips_final_and_fresh_months(
    service: WeatherService, aemet: FakeAemet, clock: Clock
) -> None:
    clock.now = utc("2025-06-01T00:00:00Z")  # January 2024 is final by now
    await service.weather([JCI], ONE_HOUR)

    await service.refresh_stations([JCI])
    await service.refresh_stations([JCI])  # the current month is now fresh

    assert aemet.calls == [("89064", JANUARY), ("89064", Month(2025, 6))]


async def test_a_refresh_failure_is_logged_and_not_raised(
    service: WeatherService, aemet: FakeAemet, caplog: pytest.LogCaptureFixture
) -> None:
    aemet.error = AemetUnavailableError("down", retry_after_seconds=60)

    await service.refresh_stations([JCI, GDC])

    failures = [r for r in caplog.records if r.message == "Background refresh of a month failed"]
    assert [r.__dict__["station_id"] for r in failures] == ["89064", "89070"]


async def test_refresh_logs_when_newer_data_appears(
    service: WeatherService, clock: Clock, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)

    await service.refresh_stations([JCI])
    clock.now += timedelta(hours=2)
    await service.refresh_stations([JCI])  # same data again: nothing new

    [found] = [r for r in caplog.records if r.message == "New AEMET data found"]
    assert found.__dict__["latest"] == "2024-01-15T00:10:00+00:00"
