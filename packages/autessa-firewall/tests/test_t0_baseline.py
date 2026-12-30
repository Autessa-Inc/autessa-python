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

# phase             action             enforced  outcome                         allowed  flag       stops_raw  withheld
TABLE = """
USER_INPUT        ALLOW              true      PROCEEDS                        true     -          false      -
USER_INPUT        ALLOW              false     PROCEEDS                        true     -          false      -
USER_INPUT        MONITOR            true      PROCEEDS                        true     -          false      -
USER_INPUT        MONITOR            false     PROCEEDS                        true     -          false      -
USER_INPUT        VERIFY_FIRST       true      STOPS:stops                     false    blocked    true       -  # the next tool call waits, never the message
USER_INPUT        VERIFY_FIRST       false     PROCEEDS                        true     -          false      -
USER_INPUT        WAIT_FOR_APPROVAL  true      STOPS:stops                     false    blocked    true       -  # no single step to approve
USER_INPUT        WAIT_FOR_APPROVAL  false     PROCEEDS                        true     -          false      -
USER_INPUT        BLOCK              true      STOPS:stops                     false    blocked    true       -
USER_INPUT        BLOCK              false     PROCEEDS                        true     -          false      -
USER_INPUT        REDACT             true      STOPS:stops                     false    blocked    true       -  # nothing says what it was changed to
USER_INPUT        SOMETHING_NEW      true      STOPS:stops                     false    blocked    true       -  # unknown action: stops, as a BLOCK
TOOL_CALL         ALLOW              true      PROCEEDS                        true     -          false      -
TOOL_CALL         ALLOW              false     PROCEEDS                        true     -          false      -
TOOL_CALL         MONITOR            true      PROCEEDS                        true     -          false      -
TOOL_CALL         MONITOR            false     PROCEEDS                        true     -          false      -
TOOL_CALL         VERIFY_FIRST       true      STOPS:stops                     false    blocked    true       -  # nothing says what to wait for
TOOL_CALL         VERIFY_FIRST       false     PROCEEDS                        true     -          false      -
TOOL_CALL         WAIT_FOR_APPROVAL  true      STOPS:stops                     false    blocked    true       -  # nothing says what to wait for
TOOL_CALL         WAIT_FOR_APPROVAL  false     PROCEEDS                        true     -          false      -
TOOL_CALL         BLOCK              true      STOPS:stops                     false    blocked    true       -
TOOL_CALL         BLOCK              false     PROCEEDS                        true     -          false      -
TOOL_CALL         REDACT             true      STOPS:stops                     false    blocked    true       -  # nothing says what it was changed to
TOOL_CALL         SOMETHING_NEW      true      STOPS:stops                     false    blocked    true       -  # unknown action: stops, as a BLOCK
TOOL_RESULT       ALLOW              true      PROCEEDS                        true     -          false      -
TOOL_RESULT       ALLOW              false     PROCEEDS                        true     -          false      -
TOOL_RESULT       MONITOR            true      PROCEEDS                        true     -          false      -
TOOL_RESULT       MONITOR            false     PROCEEDS                        true     -          false      -
TOOL_RESULT       VERIFY_FIRST       true      STOPS:stops                     false    blocked    true       -  # too late to verify
TOOL_RESULT       VERIFY_FIRST       false     PROCEEDS                        true     -          false      -
TOOL_RESULT       WAIT_FOR_APPROVAL  true      STOPS:stops                     false    blocked    true       -  # no single step to approve
TOOL_RESULT       WAIT_FOR_APPROVAL  false     PROCEEDS                        true     -          false      -
TOOL_RESULT       BLOCK              true      STOPS:stops                     false    blocked    true       -
TOOL_RESULT       BLOCK              false     PROCEEDS                        true     -          false      -
TOOL_RESULT       REDACT             true      STOPS:stops                     false    blocked    true       -  # nothing says what it was changed to
TOOL_RESULT       SOMETHING_NEW      true      STOPS:stops                     false    blocked    true       -  # unknown action: stops, as a BLOCK
FINAL_RESPONSE    ALLOW              true      PROCEEDS                        true     -          false      -
FINAL_RESPONSE    ALLOW              false     PROCEEDS                        true     -          false      -
FINAL_RESPONSE    MONITOR            true      PROCEEDS                        true     -          false      -
FINAL_RESPONSE    MONITOR            false     PROCEEDS                        true     -          false      -
FINAL_RESPONSE    VERIFY_FIRST       true      STOPS:stops                     false    blocked    true       -  # too late to verify
FINAL_RESPONSE    VERIFY_FIRST       false     PROCEEDS                        true     -          false      -
FINAL_RESPONSE    WAIT_FOR_APPROVAL  true      STOPS:stops                     false    blocked    true       -  # no single step to approve
FINAL_RESPONSE    WAIT_FOR_APPROVAL  false     PROCEEDS                        true     -          false      -
FINAL_RESPONSE    BLOCK              true      STOPS:stops                     false    blocked    true       -
FINAL_RESPONSE    BLOCK              false     PROCEEDS                        true     -          false      -
FINAL_RESPONSE    REDACT             true      STOPS:stops                     false    blocked    true       -  # nothing says what it was changed to
FINAL_RESPONSE    SOMETHING_NEW      true      STOPS:stops                     false    blocked    true       -  # unknown action: stops, as a BLOCK
TOOL_DEFINITIONS  ALLOW              true      PROCEEDS                        true     -          false      none
TOOL_DEFINITIONS  ALLOW              false     PROCEEDS                        true     -          false      none
TOOL_DEFINITIONS  MONITOR            true      PROCEEDS                        true     -          false      none
TOOL_DEFINITIONS  MONITOR            false     PROCEEDS                        true     -          false      none
TOOL_DEFINITIONS  VERIFY_FIRST       true      STOPS:stops                     false    blocked    true       export,lookup  # too late to verify
TOOL_DEFINITIONS  VERIFY_FIRST       false     PROCEEDS                        true     -          false      none
TOOL_DEFINITIONS  WAIT_FOR_APPROVAL  true      STOPS:stops                     false    blocked    true       export,lookup  # no single step to approve
TOOL_DEFINITIONS  WAIT_FOR_APPROVAL  false     PROCEEDS                        true     -          false      none
TOOL_DEFINITIONS  BLOCK              true      STOPS:stops                     false    blocked    true       export,lookup
TOOL_DEFINITIONS  BLOCK              false     PROCEEDS                        true     -          false      none
TOOL_DEFINITIONS  REDACT             true      STOPS:stops                     false    blocked    true       export,lookup  # nothing says what it was changed to
TOOL_DEFINITIONS  SOMETHING_NEW      true      STOPS:stops                     false    blocked    true       export,lookup  # unknown action: stops, as a BLOCK
VOICE             ALLOW              true      PROCEEDS                        true     -          false      -
VOICE             ALLOW              false     PROCEEDS                        true     -          false      -
VOICE             MONITOR            true      PROCEEDS                        true     -          false      -
VOICE             MONITOR            false     PROCEEDS                        true     -          false      -
VOICE             VERIFY_FIRST       true      PROCEEDS                        true     -          false      -  # the call goes on; the server applies it at the next protected tool
VOICE             VERIFY_FIRST       false     PROCEEDS                        true     -          false      -
VOICE             WAIT_FOR_APPROVAL  true      PROCEEDS                        true     -          false      -  # the call goes on; the server applies it at the next protected tool
VOICE             WAIT_FOR_APPROVAL  false     PROCEEDS                        true     -          false      -
VOICE             BLOCK              true      PROCEEDS                        true     -          false      -  # the call goes on; the server applies it at the next protected tool
VOICE             BLOCK              false     PROCEEDS                        true     -          false      -
VOICE             REDACT             true      PROCEEDS                        true     -          false      -  # nothing says what it was changed to
VOICE             SOMETHING_NEW      true      PROCEEDS                        true     -          false      -  # the call goes on; the server applies it at the next protected tool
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
    # MONITOR still withholds the listed tool: the list wins over the action.
    ("withhold_one_monitor", "TOOL_DEFINITIONS",
     {"action": "MONITOR", "enforced": True, "withheldTools": ["crm/export"]},
     {"outcome": "STOPS:stops", "allowed": False, "withheld": {"export"}}),
    ("withhold_one_only_recorded", "TOOL_DEFINITIONS",
     {"action": "BLOCK", "enforced": False, "withheldTools": ["crm/export"]},
     {"outcome": "PROCEEDS", "allowed": True, "withheld": set()}),
    # Nothing says which tools to withhold: none is offered, whatever the findings name.
    ("withhold_by_finding", "TOOL_DEFINITIONS",
     {"action": "BLOCK", "enforced": True, "findings": [{"code": "X", "toolName": "export", "action": "BLOCK"}]},
     {"outcome": "STOPS:stops", "allowed": False, "withheld": {"lookup", "export"}}),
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
        return Firewall(**opts, firewall_id="fw_test").inspect(SID, phase, **_call_args(phase))  # type: ignore[arg-type]
    async with AsyncFirewall(**opts, firewall_id="fw_test") as fw:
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
    actions = ("ALLOW", "MONITOR", "VERIFY_FIRST", "WAIT_FOR_APPROVAL", "BLOCK")
    for phase in phases:
        for action in actions:
            assert (phase, action, True) in seen and (phase, action, False) in seen
        assert (phase, "REDACT", True) in seen and (phase, "SOMETHING_NEW", True) in seen
    assert len(ROWS) == len(seen) == len(phases) * (len(actions) * 2 + 2)


@pytest.mark.parametrize("kind", ["sync", "async"])
@pytest.mark.parametrize(
    "phase,action,enforced,outcome,allowed,flag,stops_raw,withheld",
    ROWS,
    ids=[f"{r[0]}-{r[1]}-{'enforced' if r[2] else 'recorded'}" for r in ROWS],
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
