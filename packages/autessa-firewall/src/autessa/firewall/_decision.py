# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""What to do with one step of a turn, from the firewall's answer."""

from __future__ import annotations

import asyncio
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

from pydantic import BaseModel

from autessa.core import AutessaConnectionError, AutessaError, AutessaTimeoutError
from autessa.core.models import FIREWALL_ACTION_TABLE, FIREWALL_ACTION_TEXTS

#: The reply used for a stopped message or reply when the server sends none.
DEFAULT_SAFE_REPLY = "Sorry, I can't help with that."

#: What the model reads when a tool doesn't run because the call couldn't be checked.
UNCHECKED_CALL = (
    "Not done: this can't be checked right now, so it doesn't run. Don't try another way. Tell the person it isn't "
    "available at the moment and they can try again later."
)
#: What the model reads instead of a tool's result that couldn't be checked.
UNCHECKED_RESULT = (
    "The tool ran, but its result can't be checked right now, so it was held back. Don't run it again or try another "
    "way. Tell the person the answer isn't available at the moment."
)

#: The code of the error for a step that was already held, and then couldn't be verified or checked again.
STEP_STILL_HELD = "STEP_STILL_HELD"

#: The actions this version knows: the words of an agent's firewall config, and ALLOW.
_ACTIONS = frozenset({"ALLOW", "MONITOR", "REDACT", "VERIFY_FIRST", "WAIT_FOR_APPROVAL", "BLOCK"})
#: The ones a step goes on with as it is.
_GOES_ON = frozenset({"ALLOW", "MONITOR"})
_TYPES = frozenset({"pass", "replace", "hold", "stop_turn", "tombstone", "withhold_tools", "synthetic_tool_result"})

_Instruction = Mapping[str, Any]


@dataclass(frozen=True)
class Hold:
    """A step that waits: for the person to verify (``VERIFY``), or for an admin's decision (``APPROVE``)."""

    kind: Literal["VERIFY", "APPROVE"]
    id: str
    """What to wait for: the challenge ID (``VERIFY``) or the approval ID (``APPROVE``)."""


@dataclass(frozen=True)
class Decision:
    """What to do with one step of a turn. Made by :func:`decide`."""

    proceed: bool = True
    """Go on: send the message, run the tool, pass on its result, show the reply. With ``args``, run the tool with
    those. For tool definitions: offer the model the tools, except ``withheld_tools``; False means offer none."""
    args: dict[str, Any] | None = None
    """Run the tool with these arguments, never with the ones you checked: something had to be taken out of them. Set
    only with ``can_change_args``, and then ``proceed`` is True. Keep them in the conversation's history too."""
    hold: Hold | None = None
    """Wait for this before going on. Set only when you said you can wait for its kind."""
    reply: str | None = None
    """Show the person this instead (a stopped message or reply, or a reply without what had to go)."""
    tombstone: str | None = None
    """Keep this in the history in place of the person's message."""
    tool_result: str | None = None
    """Give the model this as the tool's result, so the call and its result stay paired."""
    stop_turn: bool = False
    """End the turn without calling the model."""
    withheld_tools: list[str] = field(default_factory=list)
    """Don't give the model these tools, as ``server/name`` (the name alone when it has no server)."""


def _wire(value: Any) -> Any:
    """A model as the server's own field names; anything else as it is."""
    return value.model_dump(by_alias=True, warnings=False) if isinstance(value, BaseModel) else value


def _text(value: Any) -> str | None:
    return value if isinstance(value, str) and value.strip() else None


def _names(value: Any) -> list[str]:
    return [t for t in value if isinstance(t, str) and t] if isinstance(value, (list, tuple)) else []


def _safe_reply(verdict: Mapping[str, Any]) -> str:
    return _text(verdict.get("safeReply")) or DEFAULT_SAFE_REPLY


def _from_table(action: str, phase: str | None, verdict: Mapping[str, Any]) -> list[_Instruction]:
    """The action table's instructions. An action or phase the table doesn't have is a BLOCK."""
    # Without a phase, use the one whose BLOCK stops the most: the turn ends with the safe reply.
    row = FIREWALL_ACTION_TABLE.get(phase or "USER_INPUT") or FIREWALL_ACTION_TABLE["USER_INPUT"]
    cell = row.get(action) or row["BLOCK"]
    if "instructions" not in cell:
        cell = row.get(cell.get("actsAs", "BLOCK")) or row["BLOCK"]

    def fill(i: _Instruction) -> _Instruction:
        out: dict[str, Any] = {"type": i["type"]}
        if "kind" in i:
            out["kind"] = i["kind"]
        if "textKey" in i:
            key = i["textKey"]
            out["text"] = _safe_reply(verdict) if key == "safeReply" else FIREWALL_ACTION_TEXTS[key]
        if i["type"] == "hold":
            challenge = _wire(verdict.get("challenge"))
            out["id"] = (
                verdict.get("eventId")
                if i.get("kind") == "APPROVE"
                else challenge.get("challengeId") if isinstance(challenge, Mapping) else None
            )
        if i["type"] == "withhold_tools":
            out["tools"] = _names(verdict.get("withheldTools"))
        if "otherwise" in i:
            out["otherwise"] = [fill(o) for o in i["otherwise"]]
        return out

    return [fill(i) for i in cell.get("instructions") or row["BLOCK"]["instructions"]]


def _readable(items: Any) -> bool:
    """True when every instruction, and every one inside a hold's ``otherwise``, is one this client can follow."""
    if not isinstance(items, (list, tuple)) or not items:
        return False
    for i in items:
        if not isinstance(i, Mapping):
            return False
        kind = i.get("type")
        if not isinstance(kind, str) or kind not in _TYPES:
            return False
        # "pass" means do nothing, so next to something else the list contradicts itself.
        if kind == "pass" and len(items) > 1:
            return False
        if kind == "hold" and i.get("kind") not in ("VERIFY", "APPROVE"):
            return False
        if i.get("otherwise") is not None and not _readable(i["otherwise"]):
            return False
    return True


def _block(phase: str | None, verdict: Mapping[str, Any]) -> Sequence[_Instruction]:
    """What an answer that can't be followed comes down to: a BLOCK, and for tool definitions, no tools at all."""
    if phase == "TOOL_DEFINITIONS":
        return [{"type": "withhold_tools", "tools": []}]
    return _from_table("BLOCK", phase, verdict)


def _instructions(verdict: Mapping[str, Any], phase: str | None) -> Sequence[_Instruction]:
    """The server's instructions, else the action table's.

    Whatever can't be read, or contradicts the action, stops the step.
    """
    action, enforced, sent = verdict.get("action"), verdict.get("enforced"), verdict.get("instructions")
    if not isinstance(action, str) or action not in _ACTIONS:
        return _block(phase, verdict)
    items: Sequence[_Instruction]
    if sent is not None:
        if isinstance(sent, (list, tuple)):
            sent = [_wire(i) for i in sent]
        if not _readable(sent):
            return _block(phase, verdict)
        items = sent
    elif enforced is False:
        items = [{"type": "pass"}]
    else:
        items = _from_table(action, phase, verdict)
    # Only a caller's voice is passed on whatever was found: what was heard counts at the next tool call.
    if items[0]["type"] == "pass" and action not in _GOES_ON and enforced is not False and phase != "VOICE":
        return _block(phase, verdict)
    return items


def _changed_args(action: Any, phase: str | None, items: Sequence[_Instruction]) -> Mapping[str, Any] | None:
    """The arguments of a call that goes ahead changed.

    That is a ``replace`` with ``args``, and then what to do for code that can't change them.
    """
    args, rest = items[0].get("args"), items[1:]
    if action != "REDACT" or phase != "TOOL_CALL" or items[0]["type"] != "replace" or not isinstance(args, Mapping):
        return None
    return args if rest and all(i["type"] == "synthetic_tool_result" for i in rest) else None


def decide(
    verdict: Any,
    *,
    phase: str | None = None,
    can_verify: bool = False,
    can_approve: bool = False,
    can_change_args: bool = False,
) -> Decision:
    """What to do with the step a verdict is about.

    It follows the server's ``instructions``, so your code never has to compare actions::

        d = decide(firewall.check_tool_call(conversation_id, "refund", args), can_change_args=True)
        output = refund(**(args if d.args is None else d.args)) if d.proceed else d.tool_result

    * Anything this version doesn't know, or that contradicts itself, stops the step, as a BLOCK does.
    * Say what you can do. Without it, such a step is stopped.
    * A step that is only recorded (``MONITOR``) proceeds.

    Args:
        verdict: An :class:`InspectResult`, or the raw verdict dict.
        phase: The step's phase. Known already for a result from this client;
            pass it for a raw dict.
        can_verify: You can ask the person to verify and then check the step again.
        can_approve: The same call can be made again later in the same
            conversation, once an admin approved it.
        can_change_args: You run the tool with the decision's ``args`` when it
            has them. Without it such a call is stopped, because code that runs
            its own copy of the arguments would run it with what had to be
            taken out.
    """
    phase = phase if isinstance(phase, str) else getattr(verdict, "_phase", None)
    raw = _wire(verdict)
    if not isinstance(raw, Mapping):
        raise TypeError("decide() takes an InspectResult or the verdict as a dict.")
    items = _instructions(raw, phase)

    args = _changed_args(raw.get("action"), phase, items)
    if args is not None:
        if can_change_args:
            return Decision(args=dict(args))
        items = items[1:]
    hold = next((i for i in items if i["type"] == "hold"), None)
    if hold is not None:
        can_wait = (hold["kind"] == "VERIFY" and can_verify) or (hold["kind"] == "APPROVE" and can_approve)
        if not can_wait or _text(hold.get("id")) is None:
            # ``otherwise`` replaces the whole list. One that waits or passes would be no way out, so that is a BLOCK
            # too.
            other = hold.get("otherwise")
            items = _block(phase, raw)
            if other is not None and _readable(other) and all(i["type"] not in ("hold", "pass") for i in other):
                items = other
    # Text for the person has no place at a tool's step, nor arguments anywhere else.
    tool_step = phase in ("TOOL_CALL", "TOOL_RESULT")
    if any(i["type"] == "replace" and (tool_step or i.get("args") is not None) for i in items):
        items = _block(phase, raw)

    out: dict[str, Any] = {}
    withheld: list[str] = []
    for i in items:
        kind, text = i["type"], _text(i.get("text"))
        if kind == "pass":
            continue
        if kind == "withhold_tools":
            named = _names(i.get("tools"))
            withheld += named
            # Told to withhold tools but not which ones: use none of them. At any other step, nothing may go on with
            # this.
            if not named or phase != "TOOL_DEFINITIONS":
                out["proceed"] = False
            continue
        out["proceed"] = False
        if kind == "hold":
            out["hold"] = Hold(kind=i["kind"], id=i["id"])
        elif kind == "stop_turn":
            out["stop_turn"] = True
        elif kind == "replace":
            out["reply"] = text or _safe_reply(raw)
        elif kind == "tombstone":
            out["tombstone"] = text or FIREWALL_ACTION_TEXTS["messageRemoved"]
        else:  # synthetic_tool_result: anything else was turned into a BLOCK above
            fallback = "resultRemoved" if phase == "TOOL_RESULT" else "toolBlocked"
            out["tool_result"] = text or FIREWALL_ACTION_TEXTS[fallback]
    # The server's own list counts whatever the action is.
    if phase == "TOOL_DEFINITIONS" and raw.get("enforced") is not False:
        withheld = list(dict.fromkeys(withheld + _names(raw.get("withheldTools"))))
    return Decision(**out, withheld_tools=withheld)


def stops(verdict: Any, phase: str | None = None) -> bool:
    """True when the step must not go ahead as it is. :func:`decide` says what to do instead.

    The message isn't sent on, the tool doesn't run (or not with these arguments), its result or the reply is
    replaced, or some tools are withheld. False when something was only recorded, and for None. An action this version
    doesn't know stops. A result from this client knows its phase; for a raw dict, pass ``phase``.
    """
    if verdict is None:
        return False
    d = decide(verdict, phase=phase)
    return not d.proceed or bool(d.withheld_tools)


def _comes_from_a_held_step(err: BaseException) -> bool:
    """True for ``STEP_STILL_HELD``, and for an error that came of it, such as your own timeout around the call."""
    seen: set[int] = set()
    todo: list[BaseException | None] = [err]
    while todo:
        e = todo.pop()
        if e is None or id(e) in seen:
            continue
        if isinstance(e, AutessaError) and e.code == STEP_STILL_HELD:
            return True
        seen.add(id(e))
        todo += [e.__cause__, e.__context__]
    return False


def fail_mode_applies(err: BaseException) -> bool:
    """True when your own fail setting (fail open or closed) may decide what happens after ``err``.

    That is only when Autessa couldn't be reached, didn't answer in time, or failed (a 5xx). False when the check must
    count as a stop whatever that setting says. That is every other answer: any 4xx, also for too many requests or too
    many new conversations (a person could cause those themselves), a refused session id, an answer that can't be read
    as a verdict, a key problem, an account out of credit, or a step that was already held.
    """
    if _comes_from_a_held_step(err):
        return False
    if not isinstance(err, AutessaError):
        return isinstance(err, (TimeoutError, asyncio.TimeoutError))
    if err.code.startswith("SESSION_") or err.code == "BAD_RESPONSE":
        return False
    if isinstance(err, (AutessaConnectionError, AutessaTimeoutError)):
        return True
    return err.status >= 500
