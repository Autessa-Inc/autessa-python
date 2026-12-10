# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Wait for a long job to finish by checking on it now and then."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from typing import TypeVar

from .errors import AutessaTimeoutError

__all__ = ["wait_until", "async_wait_until"]

T = TypeVar("T")


def _next_interval(interval: float, max_interval: float) -> float:
    return min(max_interval, interval * 1.5)


def wait_until(
    fetch: Callable[[], T],
    done: Callable[[T], bool],
    *,
    timeout: float | None = 600.0,
    interval: float = 1.0,
    max_interval: float = 10.0,
    what: str = "the job",
    sleep: Callable[[float], None] | None = None,
    clock: Callable[[], float] = time.monotonic,
) -> T:
    """Call ``fetch`` until ``done(result)`` is true, waiting longer each time.

    Raises:
        AutessaTimeoutError: if ``timeout`` seconds pass first. ``None`` waits forever.
    """
    start = clock()
    wait = interval
    while True:
        result = fetch()
        if done(result):
            return result
        if timeout is not None and clock() - start + wait > timeout:
            raise AutessaTimeoutError(
                f"Gave up waiting for {what} after {timeout:g} seconds.", code="WAIT_TIMEOUT"
            )
        (sleep or time.sleep)(wait)
        wait = _next_interval(wait, max_interval)


async def async_wait_until(
    fetch: Callable[[], Awaitable[T]],
    done: Callable[[T], bool],
    *,
    timeout: float | None = 600.0,
    interval: float = 1.0,
    max_interval: float = 10.0,
    what: str = "the job",
    sleep: Callable[[float], Awaitable[None]] | None = None,
    clock: Callable[[], float] = time.monotonic,
) -> T:
    """Async version of :func:`wait_until`."""
    start = clock()
    wait = interval
    while True:
        result = await fetch()
        if done(result):
            return result
        if timeout is not None and clock() - start + wait > timeout:
            raise AutessaTimeoutError(
                f"Gave up waiting for {what} after {timeout:g} seconds.", code="WAIT_TIMEOUT"
            )
        await (sleep or asyncio.sleep)(wait)
        wait = _next_interval(wait, max_interval)
