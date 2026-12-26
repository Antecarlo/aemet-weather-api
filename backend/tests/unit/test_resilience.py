import pytest

from app.clients.resilience import CircuitBreaker, RetryPolicy, retry


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


class RecordingSleep:
    def __init__(self) -> None:
        self.delays: list[float] = []

    async def __call__(self, seconds: float) -> None:
        self.delays.append(seconds)


class FlakyOperation:
    """Fails with `error` the first `failures` times, then returns "ok"."""

    def __init__(self, failures: int, error: Exception) -> None:
        self.failures = failures
        self.error = error
        self.calls = 0

    async def __call__(self) -> str:
        self.calls += 1
        if self.calls <= self.failures:
            raise self.error
        return "ok"


@pytest.mark.parametrize("attempt", [0, 1, 2, 3])
def test_backoff_doubles_and_adds_bounded_jitter(attempt: int) -> None:
    policy = RetryPolicy(max_retries=5, base_delay_seconds=0.5)
    backoff = 0.5 * 2**attempt

    delay = policy.delay(attempt)

    assert backoff <= delay <= backoff + 0.5


async def test_retry_recovers_from_transient_failures() -> None:
    operation = FlakyOperation(failures=2, error=TimeoutError())
    sleep = RecordingSleep()

    result = await retry(operation, RetryPolicy(max_retries=3), (TimeoutError,), sleep)

    assert result == "ok"
    assert operation.calls == 3
    assert len(sleep.delays) == 2


async def test_retry_gives_up_after_max_retries() -> None:
    operation = FlakyOperation(failures=10, error=TimeoutError())
    sleep = RecordingSleep()

    with pytest.raises(TimeoutError):
        await retry(operation, RetryPolicy(max_retries=2), (TimeoutError,), sleep)

    assert operation.calls == 3
    assert len(sleep.delays) == 2


async def test_retry_does_not_retry_other_errors() -> None:
    operation = FlakyOperation(failures=1, error=KeyError("bug"))
    sleep = RecordingSleep()

    with pytest.raises(KeyError):
        await retry(operation, RetryPolicy(max_retries=3), (TimeoutError,), sleep)

    assert operation.calls == 1
    assert sleep.delays == []


def _breaker(clock: FakeClock) -> CircuitBreaker:
    return CircuitBreaker(failure_threshold=3, cooldown_seconds=60, clock=clock)


def test_breaker_opens_after_threshold_failures_in_a_row() -> None:
    clock = FakeClock()
    breaker = _breaker(clock)

    for _ in range(2):
        breaker.record_failure()
    assert breaker.seconds_until_closed() == 0

    breaker.record_failure()
    assert breaker.seconds_until_closed() == 60


def test_success_resets_the_failure_count() -> None:
    breaker = _breaker(FakeClock())

    breaker.record_failure()
    breaker.record_failure()
    breaker.record_failure()

    assert breaker.seconds_until_closed() == 60

    breaker.record_success()
    breaker.record_failure()

    assert breaker.seconds_until_closed() == 0


def test_breaker_allows_calls_again_after_the_cooldown() -> None:
    clock = FakeClock()
    breaker = _breaker(clock)
    for _ in range(3):
        breaker.record_failure()

    clock.now = 45
    assert breaker.seconds_until_closed() == 15
    clock.now = 60
    assert breaker.seconds_until_closed() == 0


def test_one_failure_after_the_cooldown_reopens_the_breaker() -> None:
    clock = FakeClock()
    breaker = _breaker(clock)
    for _ in range(3):
        breaker.record_failure()
    clock.now = 60

    breaker.record_failure()

    assert breaker.seconds_until_closed() == 60
