"""Protections for calls to an unreliable remote service: retries and a circuit breaker."""

import logging
import random
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class RetryPolicy:
    max_retries: int
    base_delay_seconds: float = 0.5

    def delay(self, attempt: int) -> float:
        """Wait before retry number `attempt + 1`: exponential backoff plus jitter.

        Jitter keeps many callers that failed together from retrying in lockstep.
        """
        backoff = self.base_delay_seconds * 2.0**attempt
        return backoff + random.uniform(0, self.base_delay_seconds)  # noqa: S311 - timing, not security


async def retry[T](
    operation: Callable[[], Awaitable[T]],
    policy: RetryPolicy,
    retry_on: tuple[type[Exception], ...],
    sleep: Callable[[float], Awaitable[None]],
) -> T:
    """Run `operation`, retrying `retry_on` failures; the last failure propagates."""
    for attempt in range(policy.max_retries):
        try:
            return await operation()
        except retry_on as error:
            delay = policy.delay(attempt)
            logger.warning(
                "Transient failure, retrying",
                extra={"attempt": attempt + 1, "delay_s": round(delay, 2), "error": str(error)},
            )
            await sleep(delay)
    return await operation()


class CircuitBreaker:
    """Stops calling a failing service for a cool-down instead of piling up retries on it.

    After `failure_threshold` failures in a row the circuit opens. When the cool-down has
    passed, calls go through again; a single further failure re-opens it straight away.
    """

    def __init__(
        self,
        failure_threshold: int,
        cooldown_seconds: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._threshold = failure_threshold
        self._cooldown = cooldown_seconds
        self._clock = clock
        self._failures = 0
        self._opened_at: float | None = None

    def seconds_until_closed(self) -> float:
        """Zero when calls are allowed; otherwise how much of the cool-down is left."""
        if self._opened_at is None:
            return 0.0
        return max(0.0, self._opened_at + self._cooldown - self._clock())

    def record_success(self) -> None:
        self._failures = 0
        self._opened_at = None

    def record_failure(self) -> None:
        self._failures += 1
        if self._failures >= self._threshold:
            self._opened_at = self._clock()
