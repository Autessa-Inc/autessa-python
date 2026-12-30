# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""One piece of code for the sync and the async client, so what they decide can't drift apart.

A flow is a generator that yields each thing that takes time (a request, a question, the tool itself) as a function to
call, and gets back what came of it. :func:`run` calls it. :func:`run_async` also awaits it.
"""

from __future__ import annotations

import inspect
from collections.abc import Callable, Generator
from typing import Any, TypeVar

T = TypeVar("T")
Flow = Generator[Callable[[], Any], Any, T]


def run(flow: Flow[T]) -> T:
    try:
        step = next(flow)
        while True:
            try:
                value = step()
            except BaseException as err:  # noqa: BLE001 - the flow decides what an error means
                step = flow.throw(err)
            else:
                step = flow.send(value)
    except StopIteration as done:
        return done.value  # type: ignore[no-any-return]


async def run_async(flow: Flow[T]) -> T:
    try:
        step = next(flow)
        while True:
            try:
                value = step()
                if inspect.isawaitable(value):
                    value = await value
            except BaseException as err:  # noqa: BLE001 - also a cancelled task, so that the flow cleans up
                step = flow.throw(err)
            else:
                step = flow.send(value)
    except StopIteration as done:
        return done.value  # type: ignore[no-any-return]
