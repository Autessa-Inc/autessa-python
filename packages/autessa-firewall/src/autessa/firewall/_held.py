# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""The calls and results that the firewall held until the person verifies."""

from __future__ import annotations

import threading
from collections import OrderedDict
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from autessa.core import AutessaError

from ._decision import decide, fail_mode_applies
from ._result import InspectResult
from ._waiting import WaitingCall

#: Conversations with a held step that are remembered. The least recently used goes first.
MAX_HELD_CONVERSATIONS = 10_000
#: How much is remembered of one conversation, in characters. Past it, every step of that conversation counts as held.
MAX_HELD_CHARS = 10_000

#: What the firewall answers when a step waits for somebody, also when there is nobody to wait for.
_HOLDS = frozenset({"VERIFY_FIRST", "WAIT_FOR_APPROVAL"})

#: A check of a tool call, or of what the tool returned: its phase, and the call.
HeldStep = tuple[str, WaitingCall]


@dataclass
class _Held:
    steps: set[tuple[Any, ...]] = field(default_factory=set)
    chars: int = 0
    #: There were too many to remember one by one.
    every: bool = False


def held_step(body: Mapping[str, Any]) -> HeldStep | None:
    """The tool call that a request to check is about; None for any other check."""
    phase, name = body.get("phase"), body.get("toolName")
    if phase not in ("TOOL_CALL", "TOOL_RESULT") or not name:
        return None
    return phase, WaitingCall(
        conversation_id=body["sessionId"],
        tool_name=name,
        args=body.get("args"),
        subject_id=body.get("subjectId"),
        firewall_id=body.get("firewallId"),
        tool_server=body.get("toolServer"),
    )


class HeldSteps:
    """Kept in this process, so that no fail setting lets the same step go ahead when Autessa can't be reached.

    Only an answer that lets it go ahead ends that.
    """

    def __init__(self) -> None:
        self._conversations: OrderedDict[tuple[str, str, str], _Held] = OrderedDict()
        self._guard = threading.Lock()

    def hold(self, step: HeldStep) -> None:
        phase, call = step
        key = (phase, *call._step())
        with self._guard:
            held = self._conversations.setdefault(call._conversation(), _Held())
            self._conversations.move_to_end(call._conversation())
            if len(self._conversations) > MAX_HELD_CONVERSATIONS:
                self._conversations.popitem(last=False)
            if held.every or key in held.steps:
                return
            held.steps.add(key)
            held.chars += _size(key)
            if held.chars > MAX_HELD_CHARS:
                held.every = True
                held.steps.clear()

    def has(self, step: HeldStep) -> bool:
        phase, call = step
        with self._guard:
            held = self._conversations.get(call._conversation())
            return held is not None and (held.every or (phase, *call._step()) in held.steps)

    def release(self, step: HeldStep) -> None:
        """The firewall let this step go ahead."""
        phase, call = step
        key = (phase, *call._step())
        with self._guard:
            held = self._conversations.get(call._conversation())
            if held is None or key not in held.steps:
                return
            held.steps.remove(key)
            held.chars -= _size(key)
            if not held.steps:
                del self._conversations[call._conversation()]

    def learn(self, step: HeldStep | None, verdict: InspectResult) -> None:
        """Remember what a check said about this step."""
        if step is None:
            return
        d = decide(verdict, phase=step[0], can_verify=True, can_change_args=True)
        if d.proceed:
            self.release(step)
        elif d.hold is not None or verdict.action in _HOLDS:
            self.hold(step)

    def stops(self, step: HeldStep | None, err: BaseException) -> bool:
        """Whether this step stays stopped, although ``err`` says that Autessa couldn't be reached."""
        return step is not None and isinstance(err, AutessaError) and fail_mode_applies(err) and self.has(step)


def _size(key: tuple[Any, ...]) -> int:
    return sum(len(part) for part in key)
