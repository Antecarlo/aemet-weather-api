import asyncio
import logging
from collections.abc import Sequence

import pytest

from app.core.stations import STATIONS
from app.processing.models import Station
from app.services.refresh import refresh_forever

STATION_LIST = list(STATIONS.values())


class FakeService:
    """Records each run; the runs listed in `failing_runs` raise."""

    def __init__(self, failing_runs: Sequence[int] = ()) -> None:
        self.runs: list[list[Station]] = []
        self.failing_runs = failing_runs

    async def refresh_stations(self, stations: Sequence[Station]) -> None:
        self.runs.append(list(stations))
        if len(self.runs) in self.failing_runs:
            raise RuntimeError("database is locked")


class StopAfter:
    """A sleep that records its waits and ends the loop after `runs` of them."""

    def __init__(self, runs: int) -> None:
        self.runs = runs
        self.waits: list[float] = []

    async def __call__(self, seconds: float) -> None:
        self.waits.append(seconds)
        if len(self.waits) == self.runs:
            raise asyncio.CancelledError


async def _run(service: FakeService, sleep: StopAfter) -> None:
    with pytest.raises(asyncio.CancelledError):
        await refresh_forever(service, STATION_LIST, 3600, sleep)


async def test_runs_straight_away_then_after_every_interval() -> None:
    # Forcing to run the services 3 times, ending the wait on the third sleep
    service, sleep = FakeService(), StopAfter(runs=3)

    await _run(service, sleep)

    assert service.runs == [STATION_LIST] * 3  # Check refresh times (3 runs, both stations each)
    assert sleep.waits == [3600, 3600, 3600]  # Check sleep values


async def test_a_failed_run_is_logged_and_the_loop_keeps_going(
    caplog: pytest.LogCaptureFixture,  # pytest tool to capture log messages
) -> None:
    caplog.set_level(logging.INFO)
    service, sleep = FakeService(failing_runs=[1]), StopAfter(runs=2)  # Forcing 1 failing run

    await _run(service, sleep)

    assert len(service.runs) == 2
    assert "Background refresh run failed" in caplog.messages
    assert "Background refresh run finished" in caplog.messages
