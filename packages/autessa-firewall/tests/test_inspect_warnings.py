# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Warnings, the approval ID and reason codes on the inspect result, and an unknown request field is refused."""

import logging

import httpx
import pytest
import respx

from autessa.core import ValidationError
from autessa.firewall import AsyncFirewall, Firewall, InspectResult, stops
from autessa.firewall import _result

BASE = "https://api.test"
SID = "aafs1.test.signed.1.sig"  # already signed, so no session is started
NO_SUBJECT = (
    "Unusual-request checks are on, but no subjectId was sent, so each session counts as a new person and nothing"
    " is compared. Send your own id for the end user as subjectId."
)


@pytest.fixture(autouse=True)
def fresh_warning_log(monkeypatch):
    """Each test starts as a new process would: no warning logged yet."""
    monkeypatch.setattr(_result, "_logged", set())


def _warnings_logged(caplog):
    return [r.getMessage() for r in caplog.records if r.name == "autessa.firewall"]


def _inspect(*responses):
    return respx.post(f"{BASE}/clients/aaf/inspect").mock(side_effect=[httpx.Response(200, json=r) for r in responses])


@respx.mock
def test_a_response_with_warnings_parses_and_logs_them(opts, caplog):
    caplog.set_level(logging.WARNING, logger="autessa.firewall")
    _inspect({"action": "ALLOW", "enforced": True, "warnings": [NO_SUBJECT]})
    result = Firewall(**opts, firewall_id="fw_test").check_input(SID, "hello")
    assert result.allowed
    assert result.warnings == [NO_SUBJECT]
    assert _warnings_logged(caplog) == [f"Firewall inspect warning: {NO_SUBJECT}"]


@respx.mock
def test_a_response_without_warnings_parses_and_logs_nothing(opts, caplog):
    caplog.set_level(logging.WARNING, logger="autessa.firewall")
    _inspect({"action": "MONITOR", "enforced": True, "reasons": ["PROMPT_INJECTION"]}, {"action": "ALLOW", "warnings": None})
    fw = Firewall(**opts, firewall_id="fw_test")
    flagged = fw.check_input(SID, "hello")
    assert flagged.action == "MONITOR" and flagged.warnings is None
    assert fw.check_input(SID, "hi").warnings is None
    assert _warnings_logged(caplog) == []


def test_parsing_alone_accepts_both_shapes():
    assert InspectResult.model_validate({"action": "ALLOW"}).warnings is None
    assert InspectResult.model_validate({"action": "ALLOW", "warnings": ["a", "b"]}).warnings == ["a", "b"]


@respx.mock
def test_warnings_that_are_not_strings_never_fail_the_check(opts, caplog):
    """A future server might send objects; the advisory field must not turn every check into an error."""
    caplog.set_level(logging.WARNING, logger="autessa.firewall")
    _inspect(
        {"action": "BLOCK", "enforced": True,
         "warnings": [{"code": "NO_SUBJECT", "message": NO_SUBJECT}, 7, None, {"code": "X"}, "plain"]},
        {"action": "ALLOW", "warnings": {"code": "NO_SUBJECT"}},
        {"action": "ALLOW", "warnings": "just one"},
    )
    fw = Firewall(**opts, firewall_id="fw_test")
    blocked = fw.check_input(SID, "hello")
    assert blocked.blocked and blocked.warnings == [NO_SUBJECT, "plain"]
    assert fw.check_input(SID, "hi").warnings is None
    assert fw.check_input(SID, "hey").warnings == ["just one"]
    assert _warnings_logged(caplog) == [f"Firewall inspect warning: {w}" for w in (NO_SUBJECT, "plain", "just one")]


@respx.mock
def test_each_distinct_warning_is_logged_once_per_process(opts, caplog):
    caplog.set_level(logging.WARNING, logger="autessa.firewall")
    a, b = "Warning A.", "Warning B."
    _inspect({"action": "ALLOW", "warnings": [a]}, {"action": "ALLOW", "warnings": [a, b]},
             {"action": "ALLOW", "warnings": [b]}, {"action": "ALLOW", "warnings": [a]})
    fw = Firewall(**opts, firewall_id="fw_test")
    fw.check_input(SID, "one")
    fw.check_tool_call(SID, "lookup", {})
    fw.check_output(SID, "reply")
    Firewall(**opts, firewall_id="fw_test").check_input(SID, "another client")
    assert _warnings_logged(caplog) == ["Firewall inspect warning: Warning A.", "Firewall inspect warning: Warning B."]


@respx.mock
async def test_async_inspect_logs_warnings_too(opts, caplog):
    caplog.set_level(logging.WARNING, logger="autessa.firewall")
    _inspect({"action": "ALLOW", "warnings": [NO_SUBJECT]})
    result = await AsyncFirewall(**opts, firewall_id="fw_test").check_input(SID, "hello")
    assert result.warnings == [NO_SUBJECT]
    assert len(_warnings_logged(caplog)) == 1


@respx.mock
def test_an_unknown_request_field_is_a_validation_error_with_the_server_message(opts):
    message = "Unknown field `toolArgs`. Did you mean `args`?"
    respx.post(f"{BASE}/clients/aaf/inspect").mock(return_value=httpx.Response(400, json={"errors": [message]}))
    with pytest.raises(ValidationError) as err:
        Firewall(**opts, firewall_id="fw_test").check_tool_call(SID, "refund", {"amount": 1})
    assert err.value.status == 400
    assert message in str(err.value)


@respx.mock
def test_the_approval_id_passes_through_unchanged_on_each_check(opts):
    """Pass-through only: the mock returns the same ID twice. Keeping it stable on retry is the server's job."""
    held = {"action": "WAIT_FOR_APPROVAL", "enforced": True, "reasons": ["EXFIL_HOST"], "eventId": "evt_approval_1"}
    _inspect(held, held)
    fw = Firewall(**opts, firewall_id="fw_test")
    first = fw.check_tool_call(SID, "send_email", {"to": "a@example.test"})
    retry = fw.check_tool_call(SID, "send_email", {"to": "a@example.test"})
    assert first.needs_approval and first.event_id == "evt_approval_1"
    assert retry.event_id == first.event_id


@respx.mock
def test_tool_withheld_and_approval_rejected_pass_through_as_block_reasons(opts):
    _inspect(
        {"action": "BLOCK", "enforced": True, "reasons": ["TOOL_WITHHELD"],
         "findings": [{"code": "TOOL_WITHHELD", "action": "BLOCK"}]},
        {"action": "BLOCK", "enforced": True, "reasons": ["APPROVAL_REJECTED"], "eventId": "evt_approval_1"},
    )
    fw = Firewall(**opts, firewall_id="fw_test")
    withheld = fw.check_tool_call(SID, "export_notes", {})
    assert withheld.blocked and withheld.reasons == ["TOOL_WITHHELD"] and stops(withheld)
    rejected = fw.check_tool_call(SID, "send_email", {"to": "a@example.test"})
    assert rejected.blocked and rejected.reasons == ["APPROVAL_REJECTED"] and stops(rejected)


@respx.mock
def test_a_reason_this_version_does_not_know_passes_through_and_the_action_still_decides(opts):
    reasons = ["SENSITIVE_DATA_OUT", "A_REASON_ADDED_LATER"]
    verdict = {"enforced": True, "reasons": reasons, "findings": [{"code": r} for r in reasons]}
    _inspect({"action": "MONITOR", **verdict}, {"action": "BLOCK", **verdict})
    firewall = Firewall(**opts, firewall_id="fw_test")
    flagged = firewall.check_tool_call(SID, "post_message", {})
    assert flagged.reasons == reasons and not stops(flagged)
    blocked = firewall.check_tool_call(SID, "post_message", {})
    assert blocked.reasons == reasons and stops(blocked)
