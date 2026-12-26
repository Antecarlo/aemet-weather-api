import asyncio

import pytest

from app.services.single_flight import SingleFlight


class SlowCall:
    """Counts calls and waits until released, so callers overlap."""

    def __init__(self, result: str = "done", error: Exception | None = None) -> None:
        self.calls = 0
        self.release = asyncio.Event()
        self.result = result
        self.error = error

    async def __call__(self) -> str:
        self.calls += 1
        await self.release.wait()
        if self.error:
            raise self.error
        return self.result


async def test_concurrent_callers_with_the_same_key_share_one_call() -> None:
    flights = SingleFlight[str]()
    call = SlowCall()

    callers = [asyncio.create_task(flights.run("89064/2024-01", call)) for _ in range(5)]
    await asyncio.sleep(0)
    call.release.set()

    assert await asyncio.gather(*callers) == ["done"] * 5
    assert call.calls == 1  # 1 call, with 5 tasks, same key


async def test_different_keys_run_separately() -> None:
    flights = SingleFlight[str]()
    call = SlowCall()
    call.release.set()

    await asyncio.gather(flights.run("a", call), flights.run("b", call))

    assert call.calls == 2


async def test_a_finished_call_is_not_reused() -> None:
    flights = SingleFlight[str]()
    call = SlowCall()
    call.release.set()

    await flights.run("a", call)
    await flights.run("a", call)

    assert call.calls == 2  # a reused call would not run again and would leave 1


async def test_every_waiting_caller_gets_the_error() -> None:
    flights = SingleFlight[str]()
    call = SlowCall(error=TimeoutError("AEMET timed out"))

    callers = [asyncio.create_task(flights.run("a", call)) for _ in range(3)]
    await asyncio.sleep(0)
    call.release.set()
    outcomes = await asyncio.gather(*callers, return_exceptions=True)

    assert all(isinstance(o, TimeoutError) for o in outcomes)
    assert call.calls == 1


async def test_one_caller_cancelling_does_not_cancel_the_shared_call() -> None:
    flights = SingleFlight[str]()
    call = SlowCall()
    leaving = asyncio.create_task(flights.run("a", call))
    staying = asyncio.create_task(flights.run("a", call))
    await asyncio.sleep(0)

    leaving.cancel()
    call.release.set()

    assert await staying == "done"
    with pytest.raises(asyncio.CancelledError):
        await leaving
