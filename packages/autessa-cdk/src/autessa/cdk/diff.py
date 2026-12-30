# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Print a deploy preview so a person can review it, with access changes called out.

Every change is one line::

    + create  Table      Orders
    ~ update  Agent      OrderAgent       instructions, toolRefs
    - delete  Tool       OldLookup
    ! access  Grant      SupportUsesAgent  USE -> ADMIN  WIDENS
    $ WILL PURCHASE  PhoneNumber  OrderLine  WILL PURCHASE a +1 (415) number
    ^ ADOPT  tables  Orders  Already in this tenant under this name.
    # DELETES DATA  tables  Notes  -column old (deletes its data)

Anything that gives someone more access than before is marked ``WIDENS``,
anything that costs money (``costBearing``, today only buying a phone number)
is marked ``WILL PURCHASE``, a resource the deploy takes over is marked
``ADOPT``, and a change that deletes columns is marked ``DELETES DATA``.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

from .constructs import GRANT_LEVELS

__all__ = [
    "format_diff",
    "format_outcome",
    "widens",
    "count_widening",
    "cost_bearing",
    "count_cost_bearing",
    "adopted",
    "count_adopted",
    "destructive",
    "count_destructive",
    "change_dicts",
    "summary",
]

_SYMBOLS = {"CREATE": "+", "UPDATE": "~", "DELETE": "-", "NOOP": "="}
_WORDS = {"CREATE": "create", "UPDATE": "update", "DELETE": "delete", "NOOP": "same"}
_COLORS = {
    "CREATE": "32", "UPDATE": "33", "DELETES": "1;31", "DELETE": "31", "NOOP": "2", "ACCESS": "35", "WIDENS": "1;31",
    "PURCHASE": "1;7;33", "ADOPT": "1;33",
}
PURCHASE_MARK = "WILL PURCHASE"
ADOPT_MARK = "ADOPT"
DELETES_MARK = "DELETES DATA"
#: The server's mark in ``fields`` on an adopted resource. Printed on its own line, so left out of the field list.
ADOPT_FIELD = "ADOPT existing resource"


def _paint(text: str, code: str, color: bool) -> str:
    return f"\033[{code}m{text}\033[0m" if color else text


def _level_rank(value: Any) -> int:
    if isinstance(value, Mapping):
        value = value.get("level")
    # REVEAL (a secret's value seen, not only used) ranks above the rest.
    if isinstance(value, str) and value.upper() in GRANT_LEVELS:
        return GRANT_LEVELS.index(value.upper()) + 1
    return 0


def widens(change: Mapping[str, Any]) -> bool:
    """True if a change gives more access than before.

    Trusts the server's ``widens`` flag, and also checks the levels itself:
    a new grant, or a level that goes up (VIEW < USE < EDIT < ADMIN < REVEAL), widens.
    """
    perm = change.get("permission")
    if not isinstance(perm, Mapping):
        return False
    if perm.get("widens"):
        return True
    before, after = perm.get("before"), perm.get("after")
    if after and not before:
        return True
    return _level_rank(after) > _level_rank(before) > 0


def cost_bearing(change: Mapping[str, Any]) -> bool:
    """True if applying a change costs money: ``costBearing``, or a note that starts with WILL PURCHASE."""
    if change.get("costBearing"):
        return True
    note = change.get("note")
    return isinstance(note, str) and note.strip().upper().startswith(PURCHASE_MARK)


def adopted(change: Mapping[str, Any]) -> bool:
    """True if the deploy takes over a resource already in the tenant under this name."""
    return bool(change.get("adopted")) or ADOPT_FIELD in (change.get("fields") or [])


def destructive(change: Mapping[str, Any]) -> bool:
    """True if applying a change deletes data."""
    return bool(change.get("destructive"))


def change_dicts(preview: Any) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[str]]:
    """(changes, drifted permissions, warnings) as plain dicts, from a model or a dict."""
    if hasattr(preview, "model_dump"):
        preview = preview.model_dump(by_alias=True, exclude_none=True, mode="json")
    preview = preview or {}
    return (
        list(preview.get("changes") or []),
        list(preview.get("driftedPermissions") or []),
        list(preview.get("warnings") or []),
    )


def count_widening(preview: Any) -> int:
    """How many changes (including drift) widen access."""
    changes, drifted, _ = change_dicts(preview)
    return sum(1 for c in changes + drifted if widens(c))


def _top_flag(preview: Any, name: str) -> bool:
    if hasattr(preview, "model_dump"):
        preview = preview.model_dump(by_alias=True, exclude_none=True, mode="json")
    return bool((preview or {}).get(name))


def count_cost_bearing(preview: Any) -> int:
    """How many changes cost money (at least 1 when the preview's top-level ``costBearing`` is set)."""
    changes, _, _ = change_dicts(preview)
    count = sum(1 for c in changes if cost_bearing(c))
    return max(count, 1) if _top_flag(preview, "costBearing") else count


def count_adopted(preview: Any) -> int:
    """How many changes take over an existing resource (at least 1 when the preview's ``adopts`` is set)."""
    changes, _, _ = change_dicts(preview)
    count = sum(1 for c in changes if adopted(c))
    return max(count, 1) if _top_flag(preview, "adopts") else count


def count_destructive(preview: Any) -> int:
    """How many changes delete data (at least 1 when the preview's ``destructive`` is set)."""
    changes, _, _ = change_dicts(preview)
    count = sum(1 for c in changes if destructive(c))
    return max(count, 1) if _top_flag(preview, "destructive") else count


def _describe(value: Any) -> str:
    if value is None or value == {} or value == "":
        return "none"
    if isinstance(value, str):
        return value
    if isinstance(value, Mapping):
        if set(value) <= {"level"}:
            return str(value.get("level"))
        principal = value.get("principal")
        if isinstance(principal, Mapping) and "level" in value:
            return f"{principal.get('kind', '')}:{principal.get('ref', '')} {value['level']}".strip()
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def _access(change: Mapping[str, Any]) -> Mapping[str, Any] | None:
    """The change's permission when access actually changes. The preview also reports a permission it leaves as
    it is (a role kept because prune is off: the same before and after), which is no access change."""
    perm = change.get("permission")
    if not isinstance(perm, Mapping):
        return None
    if perm.get("before") == perm.get("after") and not widens(change):
        return None
    return perm


def _line(change: Mapping[str, Any], color: bool) -> list[str]:
    action = str(change.get("action", "UPDATE")).upper()
    kind = str(change.get("kind", ""))
    lid = str(change.get("logicalId", ""))
    lines = []
    if action != "NOOP" or not _access(change):
        fields = ", ".join(f for f in change.get("fields") or [] if f != ADOPT_FIELD)
        text = f"{_SYMBOLS.get(action, '?')} {_WORDS.get(action, action.lower()):<6}  {kind:<16} {lid}"
        if fields:
            text += f"  ({fields})"
        lines.append(_paint(text, _COLORS.get(action, "0"), color))
    if cost_bearing(change):
        note = str(change.get("note") or "").strip()
        if not note.upper().startswith(PURCHASE_MARK):
            note = f"{PURCHASE_MARK} {note}".strip()
        lines.append(_paint(f"$ {PURCHASE_MARK}  {kind:<16} {lid}  {note}", _COLORS["PURCHASE"], color))
    if adopted(change):
        note = str(change.get("note") or "Already in this tenant under this name.").strip()
        lines.append(_paint(f"^ {ADOPT_MARK}  {kind:<16} {lid}  {note}", _COLORS["ADOPT"], color))
    if destructive(change):
        columns = [f for f in change.get("fields") or [] if str(f).startswith("-column ")]
        lines.append(_paint(f"# {DELETES_MARK}  {kind:<16} {lid}  {', '.join(columns)}".rstrip(), _COLORS["DELETES"], color))
    perm = _access(change)
    if perm is not None:
        who = f"  {perm['subject']}" if perm.get("subject") else ""
        text = f"! access  {kind:<16} {lid}{who}  {_describe(perm.get('before'))} -> {_describe(perm.get('after'))}"
        line = _paint(text, _COLORS["ACCESS"], color)
        if widens(change):
            line += "  " + _paint("WIDENS", _COLORS["WIDENS"], color)
        lines.append(line)
    return lines


def summary(preview: Any) -> dict[str, int]:
    """Counts: create, update, delete, unchanged, access, widens, drift."""
    changes, drifted, _ = change_dicts(preview)
    out = {
        "create": 0, "update": 0, "delete": 0, "unchanged": 0, "access": 0, "widens": 0, "purchases": 0,
        "adopts": 0, "destructive": 0, "drift": len(drifted),
    }
    for c in changes:
        action = str(c.get("action", "")).upper()
        key = {"CREATE": "create", "UPDATE": "update", "DELETE": "delete", "NOOP": "unchanged"}.get(action)
        if key:
            out[key] += 1
        if _access(c):
            out["access"] += 1
    out["widens"] = count_widening(preview)
    out["purchases"] = count_cost_bearing(preview)
    out["adopts"] = count_adopted(preview)
    out["destructive"] = count_destructive(preview)
    return out


def format_diff(preview: Any, *, stage: str | None = None, color: bool = False, show_unchanged: bool = False) -> str:
    """The preview as text for people. Widening changes are listed again at the end."""
    changes, drifted, warnings = change_dicts(preview)
    out: list[str] = []
    title = f"Changes for stage {stage}" if stage else "Changes"
    out.append(_paint(title, "1", color))
    shown = [
        c for c in changes
        if show_unchanged or str(c.get("action", "")).upper() != "NOOP" or _access(c) or cost_bearing(c)
    ]
    order = {"DELETE": 0, "UPDATE": 1, "CREATE": 2, "NOOP": 3}
    shown.sort(key=lambda c: (order.get(str(c.get("action", "")).upper(), 9), str(c.get("kind")), str(c.get("logicalId"))))
    if not shown:
        out.append("  No changes.")
    for c in shown:
        out.extend("  " + line for line in _line(c, color))
    kept = [
        c for c in changes
        if str(c.get("action", "")).upper() == "NOOP" and "kept because prune is off" in str(c.get("note") or "").lower()
    ]
    if kept:
        out.append("")
        out.append(_paint(
            "Taken out of the project, but still in Autessa. deploy deletes them only with --prune:", "1", color))
        out.extend(f"  - {c.get('kind', '')} {c.get('logicalId', '')}" for c in kept)
    if drifted:
        out.append("")
        out.append(_paint("Permissions changed in the tenant outside this project (drift):", "1", color))
        for c in drifted:
            if c.get("permission"):
                out.extend("  " + line for line in _line(c, color))
                continue
            who = f" {c['subject']}" if c.get("subject") else ""
            how = f" ({str(c['resolution']).lower()})" if c.get("resolution") else ""
            out.append("  " + _paint(f"! drift   {c.get('logicalId', '')}{who} {c.get('level') or ''}{how}".rstrip(),
                                     _COLORS["ACCESS"], color))
    if warnings:
        out.append("")
        out.append(_paint("Warnings:", "1", color))
        out.extend(f"  - {w}" for w in warnings)
    counts = summary(preview)
    out.append("")
    line = (
        f"{counts['create']} to create, {counts['update']} to update, {counts['delete']} to delete, "
        f"{counts['access']} access change(s)"
    )
    if counts["widens"]:
        n = counts["widens"]
        phrase = "1 change WIDENS access" if n == 1 else f"{n} changes WIDEN access"
        line += ", " + _paint(phrase, _COLORS["WIDENS"], color)
    if counts["purchases"]:
        n = counts["purchases"]
        phrase = f"1 change {PURCHASE_MARK}" if n == 1 else f"{n} changes {PURCHASE_MARK}"
        line += ", " + _paint(phrase, _COLORS["PURCHASE"], color)
    if counts["adopts"]:
        line += ", " + _paint(f"{counts['adopts']} {ADOPT_MARK}", _COLORS["ADOPT"], color)
    if counts["destructive"]:
        line += ", " + _paint(f"{counts['destructive']} {DELETES_MARK}", _COLORS["DELETES"], color)
    if counts["drift"]:
        line += f", {counts['drift']} drifted"
    out.append(line + ".")
    buying = [c for c in changes if cost_bearing(c)]
    if counts["purchases"]:
        out.append(_paint(f"{PURCHASE_MARK}: these changes cost money. deploy needs --allow-purchase:", _COLORS["PURCHASE"], color))
        out.extend(f"  - {c.get('kind')} {c.get('logicalId')}: {c.get('note') or PURCHASE_MARK}" for c in buying)
        if not buying:
            out.append(f"  - the preview is marked costBearing ({PURCHASE_MARK})")
    if counts["adopts"]:
        out.append(_paint(
            f"{ADOPT_MARK}: these already exist in the tenant, and the project's version replaces them. deploy needs --adopt:",
            _COLORS["ADOPT"], color,
        ))
        out.extend(f"  - {c.get('kind')} {c.get('logicalId')}" for c in changes if adopted(c))
    if counts["destructive"]:
        out.append(_paint(
            f"{DELETES_MARK}: these delete columns and their data. deploy needs --allow-destructive:",
            _COLORS["DELETES"], color,
        ))
        out.extend(f"  - {c.get('kind')} {c.get('logicalId')}" for c in changes if destructive(c))
    widening = [c for c in changes + drifted if widens(c)]
    if widening:
        out.append(_paint("Review before you deploy. These give more access than before:", _COLORS["WIDENS"], color))
        out.extend(f"  - {c.get('kind')} {c.get('logicalId')}" for c in widening)
    return "\n".join(out)


def format_outcome(deployment: Any, preview: Any = None) -> list[str]:
    """What a finished deployment has to say, one line each: what Autessa made (an external agent's ``firewallId``), and
    warnings that the preview couldn't give yet."""
    said = change_dicts(preview)[2]
    out: list[str] = []
    for change in change_dicts(deployment)[0]:
        lid = str(change.get("logicalId") or "")
        out.extend(f"{lid}: {name} {value}" for name, value in (change.get("outputs") or {}).items())
        out.extend(
            f"warning: {lid}: {w}"
            for w in change.get("warnings") or []
            if not any(f'"{lid}"' in s and s.endswith(w) for s in said)
        )
    return out
