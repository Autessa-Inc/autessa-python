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

#: The reply used for a stopped message or reply when neither the server nor the policy gives one.
DEFAULT_SAFE_REPLY = "Sorry, I can't help with that."

_KNOWN = frozenset(
    {"pass", "replace", "hold", "stop_turn", "tombstone", "withhold_tools", "synthetic_tool_result"}
)


@dataclass(frozen=True)
class Hold:
    """A step that waits: for the person to verify (``VERIFY``), or for an admin's decision (``APPROVE``)."""

    kind: Literal["VERIFY", "APPROVE"]
    id: str | None = None
    """What to wait for: the challenge ID (``VERIFY``) or the approval ID (``APPROVE``)."""


@dataclass(frozen=True)
class Decision:
    """What to do with one step of a turn. Made by :func:`decide`."""

    proceed: bool = True
    """Use the original: send the message, run the tool, pass on its result, show the reply. For tool definitions:
    offer the model the tools, except ``withheld_tools``; False means offer none of them."""
    hold: Hold | None = None
    """Wait for this before going on. Set only when you said you can wait for its kind."""
    reply: str | None = None
    """Show the person this instead (a stopped message or reply)."""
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
    return value.model_dump(by_alias=True) if isinstance(value, BaseModel) else value


def _text(value: Any) -> str | None:
    return value if isinstance(value, str) and value.strip() else None


def _safe_reply(verdict: Mapping[str, Any]) -> str:
    return _text(verdict.get("safeReply")) or DEFAULT_SAFE_REPLY


def _tools(verdict: Mapping[str, Any]) -> list[str]:
    tools = verdict.get("withheldTools")
    return [str(t) for t in tools] if isinstance(tools, (list, tuple)) else []


def _from_table(action: str, phase: str | None, verdict: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The action table's instructions. An action or phase the table doesn't have is a BLOCK."""
    # Without a phase, use the one whose BLOCK stops the most: the turn ends with the safe reply. Its ALLOW and FLAG
    # pass.
    row = FIREWALL_ACTION_TABLE.get(phase or "USER_INPUT") or FIREWALL_ACTION_TABLE["USER_INPUT"]
    cell = row.get(action) or row["BLOCK"]
    if "instructions" not in cell:
        cell = row.get(cell.get("actsAs", "BLOCK")) or row["BLOCK"]

    def fill(i: Mapping[str, Any]) -> dict[str, Any]:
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
            out["tools"] = _tools(verdict)
        if "otherwise" in i:
            out["otherwise"] = [fill(o) for o in i["otherwise"]]
        return out

    return [fill(i) for i in cell["instructions"]]


def _readable(items: Any) -> bool:
    """True when every instruction, and every one inside a hold's ``otherwise``, is one this client can follow."""
    return (
        isinstance(items, (list, tuple))
        and len(items) > 0
        and all(
            isinstance(i, Mapping)
            and isinstance(i.get("type"), str)
            and i["type"] in _KNOWN
            and (i.get("otherwise") is None or _readable(i["otherwise"]))
            for i in items
        )
    )


def _instructions(verdict: Mapping[str, Any], phase: str | None) -> Sequence[Mapping[str, Any]]:
    """The server's instructions, else the action table's. A list with anything unknown in it is a BLOCK."""
    sent = verdict.get("instructions")
    if sent is not None:
        if isinstance(sent, (list, tuple)):
            sent = [_wire(i) for i in sent]
        return sent if _readable(sent) else _from_table("BLOCK", phase, verdict)
    if verdict.get("enforced") is False:
        return [{"type": "pass"}]
    action = verdict.get("action")
    items = _from_table(action if isinstance(action, str) and action else "BLOCK", phase, verdict)
    # The server can withhold a tool on a milder action too, so its list counts whatever the action is.
    if phase == "TOOL_DEFINITIONS" and _tools(verdict) and all(i["type"] != "withhold_tools" for i in items):
        return _from_table("BLOCK", phase, verdict)
    return items


def decide(
    verdict: Any, *, phase: str | None = None, can_verify: bool = False, can_approve: bool = False
) -> Decision:
    """What to do with the step a verdict is about.

    It follows the server's ``instructions``, so your code never has to compare actions::

        d = decide(firewall.check_tool_call(conversation_id, "refund", args))
        output = refund(**args) if d.proceed else d.tool_result

    * An instruction or action this version doesn't know stops the step, as a BLOCK does.
    * In monitor mode everything proceeds.

    Args:
        verdict: An :class:`InspectResult`, or the raw verdict dict.
        phase: The step's phase. Known already for a result from this client;
            pass it for a raw dict.
        can_verify: You can ask the person to verify and then check the step
            again. A hold you can't wait for is a BLOCK.
        can_approve: The same call can be made again later in the same
            session, once an admin approved it.
    """
    phase = phase if isinstance(phase, str) else getattr(verdict, "_phase", None)
    raw = _wire(verdict)
    if not isinstance(raw, Mapping):
        raise TypeError("decide() takes an InspectResult or the verdict as a dict.")
    items = _instructions(raw, phase)
    hold = next((i for i in items if i["type"] == "hold"), None)
    if hold is not None:
        can_wait = (hold.get("kind") == "VERIFY" and can_verify) or (hold.get("kind") == "APPROVE" and can_approve)
        if not can_wait:
            # ``otherwise`` replaces the whole list. A hold inside it would be no way out, so that is a BLOCK too.
            other = hold.get("otherwise")
            usable = _readable(other) and all(i["type"] not in ("hold", "pass") for i in other)
            items = other if usable else _from_table("BLOCK", phase, raw)
    out: dict[str, Any] = {"withheld_tools": []}
    for i in items:
        kind, text = i["type"], _text(i.get("text"))
        if kind == "pass":
            continue
        if kind == "withhold_tools":
            tools = i.get("tools")
            named = [str(t) for t in tools] if isinstance(tools, (list, tuple)) else []
            out["withheld_tools"] += named
            if named:
                continue
            # Told to withhold tools but not which ones: use none of them.
        elif kind == "hold":
            out["hold"] = Hold(kind=i["kind"], id=i.get("id") or None)
        elif kind == "stop_turn":
            out["stop_turn"] = True
        elif kind == "replace":
            out["reply"] = text or _safe_reply(raw)
        elif kind == "tombstone":
            out["tombstone"] = text or FIREWALL_ACTION_TEXTS["messageRemoved"]
        else:  # synthetic_tool_result: anything else was turned into a BLOCK above
            fallback = "resultRemoved" if phase == "TOOL_RESULT" else "toolBlocked"
            out["tool_result"] = text or FIREWALL_ACTION_TEXTS[fallback]
        out["proceed"] = False
    return Decision(**out)


def stops(verdict: Any, phase: str | None = None) -> bool:
    """True when the step must not go ahead as it is. :func:`decide` says what to do instead.

    The message isn't sent on, the tool doesn't run, its result or the reply is replaced, or some tools are withheld.
    False in monitor mode and for None. An action this version doesn't know stops. A result from this client knows its
    phase; for a raw dict, pass ``phase``.
    """
    if verdict is None:
        return False
    d = decide(verdict, phase=phase)
    return not d.proceed or bool(d.withheld_tools)


def fail_mode_applies(err: BaseException) -> bool:
    """True when your own fail setting (fail open or closed) may decide what happens after ``err``.

    That is only when Autessa couldn't be reached, timed out, was overloaded, or failed. False when the check must
    count as a stop whatever that setting says: a refused session id, an answer that can't be read as a verdict, a
    key or request problem, or an account out of credit.
    """
    if not isinstance(err, AutessaError):
        return isinstance(err, (TimeoutError, asyncio.TimeoutError))
    if err.code == "SESSION_RATE_LIMITED":
        return True
    if err.code.startswith("SESSION_") or err.code == "BAD_RESPONSE":
        return False
    if isinstance(err, (AutessaConnectionError, AutessaTimeoutError)):
        return True
    return err.status in (408, 429) or err.status >= 500
