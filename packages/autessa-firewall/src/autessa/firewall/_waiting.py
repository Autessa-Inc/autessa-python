# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Results of tools that already ran, and wait until the person has verified."""

from __future__ import annotations

import asyncio
import json
import threading
import time
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from typing import Any, Generic, TypeVar

from autessa.core import ValidationError, to_json_value

from ._flow import Flow, run, run_async

T = TypeVar("T")

#: Most results kept for one conversation, and in all. The oldest go first when there are too many in all.
MAX_WAITING_PER_CONVERSATION = 10
MAX_WAITING = 200
#: The longest result that is kept, in characters of JSON.
MAX_WAITING_CHARS = 500_000
#: How long a result is kept, in seconds. After that, the same call runs the tool again.
WAITING_SECONDS = 60 * 60.0


@dataclass(frozen=True)
class WaitingCall:
    """What a result belongs to: one call, in one conversation, by one person."""

    conversation_id: str
    tool_name: str
    args: Mapping[str, Any] | None = None
    """The arguments the tool ran with."""
    subject_id: str | None = None
    firewall_id: str | None = None
    tool_server: str | None = None
    """The server the tool is on, as you name it in every check."""

    def _conversation(self) -> tuple[str, str, str]:
        return self.firewall_id or "", self.conversation_id, self.subject_id or ""

    def _step(self) -> tuple[str, str, str]:
        return self.tool_server or "", self.tool_name, canonical_json(self.args or {})

    def _key(self) -> tuple[Any, ...]:
        return (*self._conversation(), *self._step())


@dataclass(frozen=True)
class Released(Generic[T]):
    """What came of asking about a result that waited."""

    value: T


def canonical_json(value: Any) -> str:
    """The same text for the same JSON value, whatever order its fields are in."""
    return json.dumps(to_json_value(value), sort_keys=True, separators=(",", ":"))


class _Waiting:
    def __init__(self, conversation: tuple[str, str, str], result: Any, until: float, lock: Any) -> None:
        self.conversation = conversation
        self.result = result
        self.until = until
        #: Held by whoever asks about this result now.
        self.lock = lock


class _Results:
    """What the sync and async versions share."""

    _new_lock: Callable[[], Any]

    def __init__(self) -> None:
        self._kept: dict[tuple[Any, ...], _Waiting] = {}
        self._guard = threading.Lock()

    def keep(self, call: WaitingCall, result: Any) -> bool:
        """Keep a result. False when it is too large, or the conversation has too many waiting already."""
        key, conversation = call._key(), call._conversation()
        with self._guard:
            self._drop_old()
            if key in self._kept:
                return True  # the first one stays
        try:
            size = len(json.dumps(to_json_value(result), ensure_ascii=False, separators=(",", ":")))
        except ValidationError:
            return False
        if size > MAX_WAITING_CHARS:
            return False
        with self._guard:
            if key in self._kept:
                return True
            if sum(w.conversation == conversation for w in self._kept.values()) >= MAX_WAITING_PER_CONVERSATION:
                return False
            until = time.monotonic() + WAITING_SECONDS
            self._kept[key] = _Waiting(conversation, result, until, type(self)._new_lock())
            while len(self._kept) > MAX_WAITING:
                del self._kept[next(iter(self._kept))]
        return True

    def has(self, call: WaitingCall) -> bool:
        """Whether the result of this same call waits."""
        return self._find(call._key()) is not None

    def _find(self, key: tuple[Any, ...]) -> _Waiting | None:
        with self._guard:
            self._drop_old()
            return self._kept.get(key)

    def _drop_old(self) -> None:
        now = time.monotonic()
        for key in [k for k, w in self._kept.items() if w.until <= now]:
            del self._kept[key]

    def _release(self, call: WaitingCall, ask: Callable[[Any], Flow[tuple[bool, T]]]) -> Flow[Released[T] | None]:
        key = call._key()
        while True:
            waiting = self._find(key)
            if waiting is None:
                return None
            yield waiting.lock.acquire
            try:
                if self._find(key) is not waiting:
                    continue  # someone else was first
                released, value = yield from ask(waiting.result)
                if released:
                    with self._guard:
                        if self._kept.get(key) is waiting:
                            del self._kept[key]
                return Released(value)
            finally:
                waiting.lock.release()


class WaitingResults(_Results):
    """Results of tools that already ran, kept until the firewall says that the model may have them.

    So the tool never runs a second time for the same call. They are in this process's memory only: nothing is written
    to disk, and a restart forgets them. The same call then runs the tool again.
    """

    _new_lock = threading.Lock

    def release(self, call: WaitingCall, ask: Callable[[Any], tuple[bool, T]]) -> Released[T] | None:
        """Ask about the kept result of this call, one caller at a time.

        ``ask`` gets the result and returns whether it was handed out, and a value for you. A result that was handed
        out is forgotten; otherwise it goes on waiting, also when ``ask`` raises. None when nothing waits for this
        call.
        """

        def asked(result: Any) -> Flow[tuple[bool, T]]:
            answer: tuple[bool, T] = yield lambda: ask(result)
            return answer

        return run(self._release(call, asked))


class AsyncWaitingResults(_Results):
    """Async version of :class:`WaitingResults`."""

    _new_lock = asyncio.Lock

    async def release(
        self, call: WaitingCall, ask: Callable[[Any], Awaitable[tuple[bool, T]]]
    ) -> Released[T] | None:
        """Ask about the kept result of this call, one caller at a time. See :meth:`WaitingResults.release`."""

        def asked(result: Any) -> Flow[tuple[bool, T]]:
            answer: tuple[bool, T] = yield lambda: ask(result)
            return answer

        return await run_async(self._release(call, asked))
