from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable


async def run_periodic(task: Callable[[], Awaitable[None]], interval_sec: int) -> None:
    while True:
        await task()
        await asyncio.sleep(interval_sec)
