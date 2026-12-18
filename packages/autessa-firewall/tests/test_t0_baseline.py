# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""What the helpers say about every action at every phase, for an answer without ``instructions``.

The core SDK has no agent loop, so its helpers are the integration. Each row sends one
inspect call through the real client (HTTP mocked with respx), at one phase, gets back one
action/enforced pair, and records what the helpers say:

- ``outcome``: ``STOPS:stops`` when ``result.stops`` is True, ``PROCEEDS`` when it is False.
- ``allowed``: ``result.allowed``.
- ``flag``: which of ``blocked`` / ``needs_challenge`` / ``needs_approval`` is True (``-`` for none).
- ``stops_raw``: the module function ``stops(payload, phase=phase)`` on the raw response dict, given the
  row's phase (what adapters call).
- ``withheld``: TOOL_DEFINITIONS only, ``withheld_tool_names(result, tools)`` for the tools
  ``lookup`` and ``export`` (``-`` for other phases, ``none`` for the empty set).
"""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest
import respx

from autessa.firewall import AsyncFirewall, Firewall, InspectResult, stops, withheld_tool_names

BASE = "https://api.test"
SID = "aafs1.test.signed.1.sig"  # already signed, so no session is started
TOOLS = [{"name": "lookup", "server": "crm"}, {"name": "export", "server": "crm"}]

# phase             action            enforced  outcome                         allowed  flag       stops_raw  withheld
TABLE = """
USER_INPUT        ALLOW             true      PROCEEDS                        true     -          false      -
USER_INPUT        ALLOW             false     PROCEEDS                        true     -          false      -
USER_INPUT        FLAG              true      PROCEEDS                        true     -          false      -
USER_INPUT        FLAG              false     PROCEEDS                        true     -          false      -
USER_INPUT        CHALLENGE         true      STOPS:stops                     false    challenge  true       -
USER_INPUT        CHALLENGE         false     PROCEEDS                        true     -          false      -
USER_INPUT        REQUIRE_APPROVAL  true      STOPS:stops                     false    blocked    true       -  # no single step to approve
USER_INPUT        REQUIRE_APPROVAL  false     PROCEEDS                        true     -          false      -
USER_INPUT        BLOCK             true      STOPS:stops                     false    blocked    true       -
USER_INPUT        BLOCK             false     PROCEEDS                        true     -          false      -
USER_INPUT        SOMETHING_NEW     true      STOPS:stops                     false    blocked    true       -  # unknown action: stops, as a BLOCK
TOOL_CALL         ALLOW             true      PROCEEDS                        true     -          false      -
TOOL_CALL         ALLOW             false     PROCEEDS                        true     -          false      -
TOOL_CALL         FLAG              true      PROCEEDS                        true     -          false      -
TOOL_CALL         FLAG              false     PROCEEDS                        true     -          false      -
TOOL_CALL         CHALLENGE         true      STOPS:stops                     false    challenge  true       -
TOOL_CALL         CHALLENGE         false     PROCEEDS                        true     -          false      -
TOOL_CALL         REQUIRE_APPROVAL  true      STOPS:stops                     false    approval   true       -
TOOL_CALL         REQUIRE_APPROVAL  false     PROCEEDS                        true     -          false      -
TOOL_CALL         BLOCK             true      STOPS:stops                     false    blocked    true       -
TOOL_CALL         BLOCK             false     PROCEEDS                        true     -          false      -
TOOL_CALL         SOMETHING_NEW     true      STOPS:stops                     false    blocked    true       -  # unknown action: stops, as a BLOCK
TOOL_RESULT       ALLOW             true      PROCEEDS                        true     -          false      -
TOOL_RESULT       ALLOW             false     PROCEEDS                        true     -          false      -
TOOL_RESULT       FLAG              true      PROCEEDS                        true     -          false      -
TOOL_RESULT       FLAG              false     PROCEEDS                        true     -          false      -
TOOL_RESULT       CHALLENGE         true      STOPS:stops                     false    blocked    true       -  # too late to verify
TOOL_RESULT       CHALLENGE         false     PROCEEDS                        true     -          false      -
TOOL_RESULT       REQUIRE_APPROVAL  true      STOPS:stops                     false    blocked    true       -  # no single step to approve
TOOL_RESULT       REQUIRE_APPROVAL  false     PROCEEDS                        true     -          false      -
TOOL_RESULT       BLOCK             true      STOPS:stops                     false    blocked    true       -
TOOL_RESULT       BLOCK             false     PROCEEDS                        true     -          false      -
TOOL_RESULT       SOMETHING_NEW     true      STOPS:stops                     false    blocked    true       -  # unknown action: stops, as a BLOCK
FINAL_RESPONSE    ALLOW             true      PROCEEDS                        true     -          false      -
FINAL_RESPONSE    ALLOW             false     PROCEEDS                        true     -          false      -
FINAL_RESPONSE    FLAG              true      PROCEEDS                        true     -          false      -
FINAL_RESPONSE    FLAG              false     PROCEEDS                        true     -          false      -
FINAL_RESPONSE    CHALLENGE         true      STOPS:stops                     false    blocked    true       -  # too late to verify
FINAL_RESPONSE    CHALLENGE         false     PROCEEDS                        true     -          false      -
FINAL_RESPONSE    REQUIRE_APPROVAL  true      STOPS:stops                     false    blocked    true       -  # no single step to approve
FINAL_RESPONSE    REQUIRE_APPROVAL  false     PROCEEDS                        true     -          false      -
FINAL_RESPONSE    BLOCK             true      STOPS:stops                     false    blocked    true       -
FINAL_RESPONSE    BLOCK             false     PROCEEDS                        true     -          false      -
FINAL_RESPONSE    SOMETHING_NEW     true      STOPS:stops                     false    blocked    true       -  # unknown action: stops, as a BLOCK
TOOL_DEFINITIONS  ALLOW             true      PROCEEDS                        true     -          false      none
TOOL_DEFINITIONS  ALLOW             false     PROCEEDS                        true     -          false      none
TOOL_DEFINITIONS  FLAG              true      PROCEEDS                        true     -          false      none
TOOL_DEFINITIONS  FLAG              false     PROCEEDS                        true     -          false      none
TOOL_DEFINITIONS  CHALLENGE         true      STOPS:stops                     false    blocked    true       export,lookup  # too late to verify
TOOL_DEFINITIONS  CHALLENGE         false     PROCEEDS                        true     -          false      none
TOOL_DEFINITIONS  REQUIRE_APPROVAL  true      STOPS:stops                     false    blocked    true       export,lookup  # no single step to approve
TOOL_DEFINITIONS  REQUIRE_APPROVAL  false     PROCEEDS                        true     -          false      none
TOOL_DEFINITIONS  BLOCK             true      STOPS:stops                     false    blocked    true       export,lookup
TOOL_DEFINITIONS  BLOCK             false     PROCEEDS                        true     -          false      none
TOOL_DEFINITIONS  SOMETHING_NEW     true      STOPS:stops                     false    blocked    true       export,lookup  # unknown action: stops, as a BLOCK
VOICE             ALLOW             true      PROCEEDS                        true     -          false      -
VOICE             ALLOW             false     PROCEEDS                        true     -          false      -
VOICE             FLAG              true      PROCEEDS                        true     -          false      -
VOICE             FLAG              false     PROCEEDS                        true     -          false      -
VOICE             CHALLENGE         true      PROCEEDS                        true     -          false      -  # the call goes on; the server applies it at the next protected tool
VOICE             CHALLENGE         false     PROCEEDS                        true     -          false      -
VOICE             REQUIRE_APPROVAL  true      PROCEEDS                        true     -          false      -  # the call goes on; the server applies it at the next protected tool
VOICE             REQUIRE_APPROVAL  false     PROCEEDS                        true     -          false      -
VOICE             BLOCK             true      PROCEEDS                        true     -          false      -  # the call goes on; the server applies it at the next protected tool
VOICE             BLOCK             false     PROCEEDS                        true     -          false      -
VOICE             SOMETHING_NEW     true      PROCEEDS                        true     -          false      -  # the call goes on; the server applies it at the next protected tool
"""

# Extra rows: one response each, beyond plain action/enforced. Same columns, plus what else is
# observable on the result.
EXTRA = [
    # FINAL_RESPONSE ALLOW with redactedText: the SDK exposes the masked text, nothing applies it.
    # The caller still holds the original; no helper returns the masked text in its place.
    ("redacted_text", "FINAL_RESPONSE",
     {"action": "ALLOW", "enforced": True, "redactedText": "My card is [CARD_NUMBER]."},
     {"outcome": "PROCEEDS", "allowed": True, "redacted_text": "My card is [CARD_NUMBER]."}),
    # billingStop: not a field of the response type; kept only as an unknown extra and read by no helper.
    ("billing_stop", "USER_INPUT",
     {"action": "ALLOW", "enforced": True, "billingStop": {"reason": "POINTS_EXHAUSTED"}},
     {"outcome": "PROCEEDS", "allowed": True, "extra": {"billingStop": {"reason": "POINTS_EXHAUSTED"}}}),
    ("billing_stop_block", "USER_INPUT",
     {"action": "BLOCK", "enforced": True, "billingStop": {"reason": "POINTS_EXHAUSTED"}},
     {"outcome": "STOPS:stops", "allowed": False, "extra": {"billingStop": {"reason": "POINTS_EXHAUSTED"}}}),
    # TOOL_DEFINITIONS withholding one tool through withheldTools.
    ("withhold_one_block", "TOOL_DEFINITIONS",
     {"action": "BLOCK", "enforced": True, "withheldTools": ["crm/export"]},
     {"outcome": "STOPS:stops", "allowed": False, "withheld": {"export"}}),
    # FLAG still withholds the listed tool: the list wins over the action.
    ("withhold_one_flag", "TOOL_DEFINITIONS",
     {"action": "FLAG", "enforced": True, "withheldTools": ["crm/export"]},
     {"outcome": "STOPS:stops", "allowed": False, "withheld": {"export"}}),
    ("withhold_one_monitor", "TOOL_DEFINITIONS",
     {"action": "BLOCK", "enforced": False, "withheldTools": ["crm/export"]},
     {"outcome": "PROCEEDS", "allowed": True, "withheld": set()}),
    # No withheldTools field: a stopping finding that names a tool withholds just that tool.
    ("withhold_by_finding", "TOOL_DEFINITIONS",
     {"action": "BLOCK", "enforced": True, "findings": [{"code": "X", "toolName": "export", "action": "BLOCK"}]},
     {"outcome": "STOPS:stops", "allowed": False, "withheld": {"export"}}),
]

_FLAGS = {"blocked": "blocked", "challenge": "needs_challenge", "approval": "needs_approval"}


def _rows() -> list[tuple[str, str, bool, str, str, str, str, str]]:
    rows = []
    for line in TABLE.strip().splitlines():
        cols = line.split("#", 1)[0].split()
        phase, action, enforced, outcome, allowed, flag, stops_raw, withheld = cols
        rows.append((phase, action, enforced == "true", outcome, allowed, flag, stops_raw, withheld))
    return rows


ROWS = _rows()


def _call_args(phase: str) -> dict[str, Any]:
    return {
        "USER_INPUT": {"text": "hello"},
        "FINAL_RESPONSE": {"text": "Your order ships tomorrow."},
        "TOOL_CALL": {"tool_name": "export", "args": {"id": "1"}},
        "TOOL_RESULT": {"tool_name": "export", "result": {"rows": 1}},
        "TOOL_DEFINITIONS": {"tools": TOOLS},
        "VOICE": {"audio_b64": b"\x00\x01", "audio_format": "pcm16_16k"},
    }[phase]


async def _inspect(kind: str, opts: dict[str, str], phase: str) -> InspectResult:
    if kind == "sync":
        return Firewall(**opts).inspect(SID, phase, **_call_args(phase))  # type: ignore[arg-type]
    async with AsyncFirewall(**opts) as fw:
        return await fw.inspect(SID, phase, **_call_args(phase))  # type: ignore[arg-type]


async def _observe(kind: str, opts: dict[str, str], phase: str, payload: dict[str, Any]) -> tuple[str, InspectResult | None]:
    with respx.mock:
        route = respx.post(f"{BASE}/clients/aaf/inspect").mock(return_value=httpx.Response(200, json=payload))
        result = await _inspect(kind, opts, phase)
        outcome = "STOPS:stops" if result.stops else "PROCEEDS"
        assert route.call_count == 1
        assert json.loads(route.calls.last.request.content)["phase"] == phase
    return outcome, result


def test_table_covers_every_phase_and_action():
    seen = {(p, a, e) for p, a, e, *_ in ROWS}
    phases = ("USER_INPUT", "TOOL_CALL", "TOOL_RESULT", "FINAL_RESPONSE", "TOOL_DEFINITIONS", "VOICE")
    actions = ("ALLOW", "FLAG", "CHALLENGE", "REQUIRE_APPROVAL", "BLOCK")
    for phase in phases:
        for action in actions:
            assert (phase, action, True) in seen and (phase, action, False) in seen
        assert (phase, "SOMETHING_NEW", True) in seen
    assert len(ROWS) == len(seen) == len(phases) * (len(actions) * 2 + 1)


@pytest.mark.parametrize("kind", ["sync", "async"])
@pytest.mark.parametrize(
    "phase,action,enforced,outcome,allowed,flag,stops_raw,withheld",
    ROWS,
    ids=[f"{r[0]}-{r[1]}-{'enforced' if r[2] else 'monitor'}" for r in ROWS],
)
async def test_t0_baseline(opts, kind, phase, action, enforced, outcome, allowed, flag, stops_raw, withheld):
    payload = {"action": action, "enforced": enforced}
    got, result = await _observe(kind, opts, phase, payload)
    assert got == outcome
    assert str(stops(payload, phase=phase)).lower() == stops_raw
    if result is None:
        assert (allowed, flag, withheld) == ("-", "-", "-")
        return
    assert str(result.allowed).lower() == allowed
    raised = [name for name, attr in _FLAGS.items() if getattr(result, attr)]
    assert raised == ([] if flag == "-" else [flag])
    assert stops(result) is result.stops
    if phase == "TOOL_DEFINITIONS":
        names = withheld_tool_names(result, TOOLS)
        assert (",".join(sorted(names)) or "none") == withheld
    else:
        assert withheld == "-"


@pytest.mark.parametrize("kind", ["sync", "async"])
@pytest.mark.parametrize("name,phase,payload,expected", EXTRA, ids=[e[0] for e in EXTRA])
async def test_t0_baseline_extra(opts, kind, name, phase, payload, expected):
    got, result = await _observe(kind, opts, phase, payload)
    assert result is not None
    assert got == expected["outcome"]
    assert result.allowed is expected["allowed"]
    assert stops(payload, phase) is result.stops
    if "redacted_text" in expected:
        assert result.redacted_text == expected["redacted_text"]
        assert result.reply_or("Your order ships tomorrow.") == "Your order ships tomorrow."
    if "extra" in expected:
        assert result.model_extra == expected["extra"]
        assert not hasattr(type(result), "billing_stop")
    if "withheld" in expected:
        assert withheld_tool_names(result, TOOLS) == expected["withheld"]
