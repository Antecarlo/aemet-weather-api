"""Collapses concurrent identical calls into one."""

import asyncio
from collections.abc import Callable, Coroutine, Hashable
from typing import Any


class SingleFlight[T]:
    """Runs one call per key at a time; callers that arrive meanwhile share its result.

    If 50 requests need the same AEMET month at once, only the first one calls AEMET; the
    other 49 wait for that call and get the same readings, or the same error.
    """

    def __init__(self) -> None:
        self._calls: dict[Hashable, asyncio.Task[T]] = {}

    async def run(self, key: Hashable, operation: Callable[[], Coroutine[Any, Any, T]]) -> T:
        task = self._calls.get(key)
        if task is None:
            task = asyncio.create_task(operation())
            self._calls[key] = task
            task.add_done_callback(lambda _: self._calls.pop(key, None))
        # Shielded so that one caller giving up (e.g. a client disconnecting) does not cancel
        # the call the other callers are waiting for.
        return await asyncio.shield(task)
