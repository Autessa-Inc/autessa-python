# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""decide(), fail_mode_applies() and answers that aren't a verdict."""

import asyncio

import httpx
import pytest
import respx

from autessa.core import (
    AuthError,
    AutessaConnectionError,
    AutessaError,
    BudgetError,
    ConfigError,
    PermissionDeniedError,
    RateLimitError,
    ServerError,
    ValidationError,
)
from autessa.firewall import AsyncFirewall, Decision, Firewall, Hold, InspectResult, decide, fail_mode_applies, stops

BASE = "https://api.test"
SID = "aafs1.test.signed.1.sig"
BLOCKED_TOOL = [{"type": "synthetic_tool_result", "text": "This can't be done."}]


def hold(kind, **extra):
    return {"type": "hold", "kind": kind, "id": "h_1", "otherwise": BLOCKED_TOOL, **extra}


def verdict(action, *instructions, **extra):
    return {"action": action, "enforced": True, "instructions": list(instructions), **extra}


def test_a_blocked_message_is_removed_answered_and_ends_the_turn():
    sent = verdict("BLOCK", {"type": "tombstone", "text": "[gone]"}, {"type": "replace", "text": "No."}, {"type": "stop_turn"})
    expected = Decision(proceed=False, stop_turn=True, tombstone="[gone]", reply="No.")
    assert decide(sent, phase="USER_INPUT") == expected
    assert decide(InspectResult.model_validate(sent)) == expected


def test_instructions_win_over_the_action():
    assert decide(verdict("BLOCK", {"type": "pass"}), phase="VOICE").proceed
    assert not decide(verdict("ALLOW", {"type": "stop_turn"})).proceed


def test_a_hold_waits_only_for_what_the_caller_can_wait_for():
    approval = verdict("WAIT_FOR_APPROVAL", hold("APPROVE"), {"type": "synthetic_tool_result", "text": "Waiting."})
    waits = decide(approval, phase="TOOL_CALL", can_approve=True)
    assert (waits.proceed, waits.hold, waits.tool_result) == (False, Hold("APPROVE", "h_1"), "Waiting.")
    for options in ({}, {"can_verify": True}):
        # The fallback replaces the whole list.
        assert decide(approval, phase="TOOL_CALL", **options) == Decision(proceed=False, tool_result="This can't be done.")
    verify = verdict("VERIFY_FIRST", hold("VERIFY"))
    assert decide(verify, phase="TOOL_CALL", can_verify=True).hold == Hold("VERIFY", "h_1")
    assert decide(verify, phase="TOOL_CALL", can_approve=True).hold is None


@pytest.mark.parametrize(
    "instructions",
    [
        [{"type": "pass"}, {"type": "teleport"}],
        [hold("VERIFY", otherwise=[{"type": "teleport"}])],
        [],
        "pass",
        [None],
        [{"type": ["pass"]}],
        [hold("WAIT_FOR_MOON", otherwise=None)],
        [hold("WAIT_FOR_MOON", otherwise=[{"type": "pass"}])],
        [hold("WAIT_FOR_MOON", otherwise=[hold("VERIFY")])],
    ],
    ids=["unknown", "unknown-inside", "empty", "text", "null", "odd-type", "no-fallback", "fallback-passes", "fallback-holds"],
)
def test_a_list_this_client_cannot_follow_is_a_block(instructions):
    sent = {"action": "ALLOW", "enforced": True, "instructions": instructions}
    d = decide(sent, phase="TOOL_CALL", can_verify=True, can_approve=True)
    assert d == Decision(proceed=False, tool_result="This can't be done.")


def test_withheld_tools_are_left_out_and_the_turn_goes_on():
    def of(tools):
        return verdict("BLOCK", {"type": "withhold_tools", "tools": tools})

    d = decide(of(["a/b"]), phase="TOOL_DEFINITIONS")
    assert d.proceed and d.withheld_tools == ["a/b"] and stops(of(["a/b"]), "TOOL_DEFINITIONS")
    assert not decide(of([]), phase="TOOL_DEFINITIONS").proceed  # told to withhold, but not which: use none


def test_without_instructions_the_action_table_decides():
    d = decide({"action": "BLOCK", "enforced": True, "safeReply": "Policy reply."}, phase="USER_INPUT")
    assert (d.reply, d.tombstone, d.stop_turn) == ("Policy reply.", "[message removed by policy]", True)
    challenge = {"action": "VERIFY_FIRST", "challenge": {"challengeId": "ch"}}
    assert decide(challenge, phase="TOOL_CALL", can_verify=True).hold == Hold("VERIFY", "ch")
    assert decide(challenge, phase="TOOL_RESULT", can_verify=True).tool_result == "Result removed by policy."
    approval = {"action": "WAIT_FOR_APPROVAL", "eventId": "ap"}
    assert decide(approval, phase="TOOL_CALL", can_approve=True).hold == Hold("APPROVE", "ap")
    assert decide({"action": "MONITOR", "withheldTools": ["a"]}, phase="TOOL_DEFINITIONS").withheld_tools == ["a"]
    assert decide({"action": "BLOCK", "enforced": False}, phase="TOOL_CALL").proceed
    with pytest.raises(TypeError):
        decide(None)


@pytest.mark.parametrize(
    "err,applies",
    [
        (AutessaConnectionError("x", code="CONNECTION_ERROR"), True),
        (ServerError("x", status=500, code="SERVER_ERROR"), True),
        (RateLimitError("x", status=429, code="SESSION_RATE_LIMITED"), False),
        (RateLimitError("x", status=429, code="RATE_LIMITED"), False),
        (AutessaError("x", status=408, code="REQUEST_TIMEOUT"), False),
        (TimeoutError(), True),
        (asyncio.TimeoutError(), True),
        (ServerError("x", status=503, code="SESSION_CHECK_UNAVAILABLE"), False),
        (PermissionDeniedError("x", status=403, code="SESSION_INVALID"), False),
        (AutessaError("x", status=200, code="BAD_RESPONSE"), False),
        (ServerError("x", status=503, code="STEP_STILL_HELD"), False),
        (ValidationError("x", status=400, code="FIREWALL_ID_MISSING"), False),
        (BudgetError("x", status=402, code="BUDGET_EXCEEDED"), False),
        (AuthError("x", status=401, code="UNAUTHORIZED"), False),
        (ConfigError("x", code="SESSION_SECRET_INVALID"), False),
        (ConfigError("x", code="NO_API_KEY"), False),
        (ValueError("x"), False),
    ],
    ids=lambda v: getattr(v, "code", type(v).__name__),
)
def test_fail_mode_applies(err, applies):
    assert fail_mode_applies(err) is applies


@pytest.mark.parametrize("kind", ["sync", "async"])
@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200),
        httpx.Response(204),
        httpx.Response(200, json={}),
        httpx.Response(200, json=None),
        httpx.Response(200, json=["ALLOW"]),
        httpx.Response(200, text="<html>ALLOW</html>"),
        httpx.Response(200, text="{not json", headers={"content-type": "application/json"}),
        httpx.Response(200, json={"enforced": True, "reasons": []}),
        httpx.Response(200, json={"action": 7}),
        httpx.Response(200, json={"action": "ALLOW", "errors": ["upstream failed"]}),
        httpx.Response(200, json={"errors": ["x"], "secretField": "do-not-leak"}),
    ],
)
@respx.mock
async def test_an_answer_that_is_not_a_verdict_raises(opts, kind, response):
    respx.post(f"{BASE}/clients/aaf/inspect").mock(return_value=response)
    with pytest.raises(AutessaError) as err:
        if kind == "sync":
            Firewall(**opts, firewall_id="fw_test").check_input(SID, "hello")
        else:
            await AsyncFirewall(**opts, firewall_id="fw_test").check_input(SID, "hello")
    assert err.value.code == "BAD_RESPONSE" and not fail_mode_applies(err.value)
    assert "AUTESSA_BASE_URL" in str(err.value) and "do-not-leak" not in str(err.value)


@respx.mock
def test_an_empty_errors_list_is_no_error(opts):
    respx.post(f"{BASE}/clients/aaf/inspect").mock(return_value=httpx.Response(200, json={"action": "ALLOW", "errors": []}))
    assert Firewall(**opts, firewall_id="fw_test").check_input(SID, "hello").allowed
