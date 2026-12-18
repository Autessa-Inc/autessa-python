# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""handle_challenge: answer a challenge without the answer reaching the model, then rerun the original request."""

import dataclasses
import json

import httpx
import pytest
import respx

from autessa.core import NotFoundError
from autessa.firewall import AsyncFirewall, ChallengeResult, Firewall, InspectResult

BASE = "https://api.test"
SID = "aafs1.test.signed.1.sig"  # already signed, so no session is started
ANSWER = "lantern-7731"
CHALLENGE = {"challengeId": "ch_1", "methods": ["WORD_OF_DAY"], "prompt": "What is the word of the day?"}
CHALLENGE_VERDICT = {
    "action": "CHALLENGE",
    "enforced": True,
    "reasons": ["VERIFICATION_REQUIRED"],
    "challenge": CHALLENGE,
    "eventId": "evt_1",
}


def _bodies(route):
    return [json.loads(call.request.content) for call in route.calls]


def _paths():
    return [call.request.url.path for call in respx.calls]


@respx.mock
def test_user_input_verify_gets_the_answer_and_the_rerun_is_allowed(opts):
    inspect = respx.post(f"{BASE}/clients/aaf/inspect").mock(
        side_effect=[httpx.Response(200, json=CHALLENGE_VERDICT), httpx.Response(200, json={"action": "ALLOW"})]
    )
    verify = respx.post(f"{BASE}/clients/aaf/challenge/verify").mock(
        return_value=httpx.Response(200, json={"status": "PASSED", "attemptsLeft": 3})
    )
    fw = Firewall(**opts)
    result = fw.check_input(SID, "What is my balance?", subject_id="member-1")
    assert result.needs_challenge

    outcome = fw.handle_challenge(result, ANSWER)
    assert outcome == ChallengeResult(
        passed=True, status="PASSED", locked=False, pending=False, attempts_left=3, challenge_id="ch_1"
    )
    assert outcome.passed
    assert ANSWER not in repr(outcome)
    assert ANSWER not in json.dumps(dataclasses.asdict(outcome))

    rerun = fw.check_input(SID, "What is my balance?", subject_id="member-1")
    assert rerun.allowed

    assert _paths() == ["/clients/aaf/inspect", "/clients/aaf/challenge/verify", "/clients/aaf/inspect"]
    assert _bodies(verify) == [{"challengeId": "ch_1", "answer": ANSWER}]
    first, again = _bodies(inspect)
    assert again == first
    assert ANSWER not in json.dumps(first) and ANSWER not in json.dumps(again)


@respx.mock
def test_tool_call_is_checked_again_after_a_pass_with_the_same_name_and_args(opts):
    inspect = respx.post(f"{BASE}/clients/aaf/inspect").mock(
        side_effect=[httpx.Response(200, json=CHALLENGE_VERDICT), httpx.Response(200, json={"action": "ALLOW"})]
    )
    respx.post(f"{BASE}/clients/aaf/challenge/verify").mock(
        return_value=httpx.Response(200, json={"status": "PASSED", "attemptsLeft": 3})
    )
    fw = Firewall(**opts)
    args = {"orderId": "o-1", "amount": 40}
    result = fw.check_tool_call(SID, "refund", args)
    assert fw.handle_challenge(result, ANSWER).passed
    assert fw.check_tool_call(SID, "refund", args).allowed

    first, again = _bodies(inspect)
    assert first == {"sessionId": SID, "phase": "TOOL_CALL", "toolName": "refund", "args": args}
    assert again == first
    assert len(respx.calls) == 3


@respx.mock
def test_wrong_answer_reports_tries_left_and_a_lock_says_stop(opts):
    respx.post(f"{BASE}/clients/aaf/challenge/verify").mock(
        side_effect=[
            httpx.Response(200, json={"status": "FAILED", "attemptsLeft": 1}),
            httpx.Response(200, json={"status": "LOCKED", "attemptsLeft": 0}),
        ]
    )
    fw = Firewall(**opts)
    verdict = InspectResult.model_validate(CHALLENGE_VERDICT)
    failed = fw.handle_challenge(verdict, "wrong")
    assert (failed.passed, failed.status, failed.locked, failed.attempts_left) == (False, "FAILED", False, 1)
    assert not failed.passed
    locked = fw.handle_challenge(verdict, "wrong again")
    assert (locked.passed, locked.status, locked.locked, locked.attempts_left) == (False, "LOCKED", True, 0)
    assert not locked.passed


@respx.mock
def test_push_approve_waiting_is_pending(opts):
    verify = respx.post(f"{BASE}/clients/aaf/challenge/verify").mock(
        return_value=httpx.Response(200, json={"status": "PENDING"})
    )
    outcome = Firewall(**opts).handle_challenge(CHALLENGE, "", method="PUSH_APPROVE")
    assert (outcome.passed, outcome.pending, outcome.locked, outcome.attempts_left) == (False, True, False, None)
    assert not outcome.passed
    assert _bodies(verify) == [{"challengeId": "ch_1", "answer": "", "method": "PUSH_APPROVE"}]


@respx.mock
def test_a_pass_does_not_allow_the_step_by_itself(opts):
    """The second check can still stop the step, and its answer is the one that counts."""
    respx.post(f"{BASE}/clients/aaf/inspect").mock(
        side_effect=[
            httpx.Response(200, json=CHALLENGE_VERDICT),
            httpx.Response(200, json={"action": "BLOCK", "enforced": True}),
        ]
    )
    respx.post(f"{BASE}/clients/aaf/challenge/verify").mock(
        return_value=httpx.Response(200, json={"status": "PASSED", "attemptsLeft": 3})
    )
    fw = Firewall(**opts)
    result = fw.check_tool_call(SID, "refund", {"orderId": "o-1"})
    outcome = fw.handle_challenge(result, "harbor")
    assert outcome.passed
    again = fw.check_tool_call(SID, "refund", {"orderId": "o-1"}).decide(can_verify=True)
    assert not again.proceed and again.hold is None and again.tool_result == "This can't be done."


@respx.mock
def test_spoken_answer_is_also_the_transcript(opts):
    verify = respx.post(f"{BASE}/clients/aaf/challenge/verify").mock(
        return_value=httpx.Response(200, json={"status": "PASSED"})
    )
    Firewall(**opts).handle_challenge(CHALLENGE, "lantern", spoken=True)
    assert _bodies(verify) == [{"challengeId": "ch_1", "answer": "lantern", "transcript": "lantern"}]


@respx.mock
def test_takes_the_result_its_challenge_a_raw_dict_or_the_id(opts):
    verify = respx.post(f"{BASE}/clients/aaf/challenge/verify").mock(
        return_value=httpx.Response(200, json={"status": "PASSED"})
    )
    fw = Firewall(**opts)
    verdict = InspectResult.model_validate(CHALLENGE_VERDICT)
    for source in (verdict, verdict.challenge, CHALLENGE_VERDICT, CHALLENGE, {"challenge_id": "ch_1"}, "ch_1"):
        assert fw.handle_challenge(source, "a").challenge_id == "ch_1"
    assert [b["challengeId"] for b in _bodies(verify)] == ["ch_1"] * 6


@respx.mock
def test_no_challenge_id_is_refused_before_any_call_and_the_error_has_no_answer(opts):
    fw = Firewall(**opts)
    sources = (InspectResult.model_validate({"action": "CHALLENGE"}), {"action": "CHALLENGE"}, {"challenge": {}}, "", "  ")
    for source in sources:
        with pytest.raises(ValueError) as err:
            fw.handle_challenge(source, ANSWER)
        assert ANSWER not in str(err.value)
    for answer in (7731, None, b"lantern", {"word": "x"}):
        with pytest.raises(TypeError) as err:
            fw.handle_challenge("ch_1", answer)  # type: ignore[arg-type]
        assert "7731" not in str(err.value)
    assert len(respx.calls) == 0


@respx.mock
def test_expired_challenge_raises_not_found_without_the_answer(opts):
    respx.post(f"{BASE}/clients/aaf/challenge/verify").mock(
        return_value=httpx.Response(404, json={"errors": ["This challenge has expired or doesn't exist. Start a new one."]})
    )
    with pytest.raises(NotFoundError) as err:
        Firewall(**opts).handle_challenge("ch_old", ANSWER)
    assert ANSWER not in str(err.value) and ANSWER not in repr(err.value)


@respx.mock
async def test_async_tool_call_flow(opts):
    inspect = respx.post(f"{BASE}/clients/aaf/inspect").mock(
        side_effect=[httpx.Response(200, json=CHALLENGE_VERDICT), httpx.Response(200, json={"action": "ALLOW"})]
    )
    verify = respx.post(f"{BASE}/clients/aaf/challenge/verify").mock(
        return_value=httpx.Response(200, json={"status": "PASSED", "attemptsLeft": 2})
    )
    fw = AsyncFirewall(**opts)
    result = await fw.check_tool_call(SID, "refund", {"amount": 40})
    outcome = await fw.handle_challenge(result, ANSWER, spoken=True)
    assert outcome.passed and outcome.attempts_left == 2
    assert (await fw.check_tool_call(SID, "refund", {"amount": 40})).allowed
    assert _bodies(verify) == [{"challengeId": "ch_1", "answer": ANSWER, "transcript": ANSWER}]
    first, again = _bodies(inspect)
    assert again == first and ANSWER not in json.dumps(again)
