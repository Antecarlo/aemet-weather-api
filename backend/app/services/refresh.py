"""Background refresh: keeps recent months fresh so requests rarely wait for AEMET."""

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable, Sequence
from typing import Protocol

from app.processing.models import Station

logger = logging.getLogger(__name__)


class StationRefresher(Protocol):
    """What the loop needs: the weather service in production, a fake in tests."""

    async def refresh_stations(self, stations: Sequence[Station]) -> None: ...


async def refresh_forever(
    service: StationRefresher,
    stations: Sequence[Station],
    interval_seconds: float,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
) -> None:
    """Refresh, sleep, repeat, for as long as the app runs; stopped by cancelling the task.

    The first run happens straight away, which also fills an empty database at startup.
    """
    while True:
        started = time.perf_counter()
        try:
            await service.refresh_stations(stations)
        except Exception:
            # One failed run (e.g. the database briefly locked) must not stop future runs.
            logger.exception("Background refresh run failed")
        else:
            logger.info(
                "Background refresh run finished",
                extra={"duration_ms": round((time.perf_counter() - started) * 1000)},
            )
        await sleep(interval_seconds)
