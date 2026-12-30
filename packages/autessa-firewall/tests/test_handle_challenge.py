# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""handle_challenge: answer a challenge without the answer reaching anything but the verify call."""

import dataclasses
import json

import httpx
import pytest
import respx

from autessa.core import ServerError
from autessa.firewall import AsyncFirewall, ChallengeResult, Firewall, InspectResult

BASE = "https://api.test"
VERIFY = f"{BASE}/clients/aaf/challenge/verify"
ANSWER = "lantern-7731"
CHALLENGE = {"challengeId": "ch_1", "methods": ["WORD_OF_THE_DAY"], "prompt": "What is the word of the day?"}
VERDICT = {"action": "VERIFY_FIRST", "enforced": True, "reasons": ["AUTH_REQUIRED"], "challenge": CHALLENGE}


def _bodies(route):
    return [json.loads(call.request.content) for call in route.calls]


@pytest.fixture(params=["sync", "async"])
def handle(request, opts):
    """``handle_challenge`` of either client, as a coroutine."""
    fw = (Firewall if request.param == "sync" else AsyncFirewall)(**opts, firewall_id="fw_test")

    async def call(*args, **options):
        result = fw.handle_challenge(*args, **options)
        return await result if hasattr(result, "__await__") else result

    return call


@respx.mock
async def test_sends_the_answer_once_and_says_how_it_went_never_the_answer_itself(handle):
    until = "2026-12-25T22:50:55Z"
    verify = respx.post(VERIFY).mock(
        side_effect=[
            httpx.Response(200, json={"status": "PASSED"}),
            httpx.Response(200, json={"status": "FAILED", "attemptsLeft": 1}),
            httpx.Response(200, json={"status": "LOCKED", "attemptsLeft": 0, "until": until}),
            httpx.Response(404, json={"errors": ["This challenge has expired or doesn't exist."]}),
            httpx.Response(200, json={"status": "SHRUG"}),
            httpx.Response(200, json={"status": 7, "attemptsLeft": "x"}),
            httpx.Response(200, text="<html>"),
        ]
    )

    def expected(status, **more):
        base = dict(passed=False, locked=False, expired=False, attempts_left=None, until=None)
        return ChallengeResult(status=status, challenge_id="ch_1", **{**base, **more})

    results = [await handle("ch_1", ANSWER) for _ in range(7)]
    assert results == [
        expected("PASSED", passed=True),
        expected("FAILED", attempts_left=1),
        expected("LOCKED", locked=True, attempts_left=0, until=until),
        expected("EXPIRED", expired=True),
        expected("SHRUG"),
        expected("UNKNOWN"),
        expected("UNKNOWN"),
    ]
    assert _bodies(verify) == [{"challengeId": "ch_1", "answer": ANSWER}] * 7
    for result in results:
        assert ANSWER not in repr(result) and ANSWER not in json.dumps(dataclasses.asdict(result))


@respx.mock
async def test_an_answer_that_got_no_reply_is_never_sent_again_because_it_could_count_twice(handle):
    verify = respx.post(VERIFY).mock(return_value=httpx.Response(503))
    with pytest.raises(ServerError) as err:
        await handle("ch_1", ANSWER)
    assert verify.call_count == 1 and ANSWER not in str(err.value)


@respx.mock
async def test_a_spoken_answer_is_also_the_transcript_and_a_method_can_be_named(handle):
    verify = respx.post(VERIFY).mock(return_value=httpx.Response(200, json={"status": "PASSED"}))
    await handle("ch_1", "one two three", spoken=True)
    await handle("ch_1", "123456", method="AUTHENTICATOR_CODE")
    assert _bodies(verify) == [
        {"challengeId": "ch_1", "answer": "one two three", "transcript": "one two three"},
        {"challengeId": "ch_1", "answer": "123456", "method": "AUTHENTICATOR_CODE"},
    ]


@respx.mock
async def test_takes_the_result_its_challenge_a_raw_dict_or_the_id(handle):
    verify = respx.post(VERIFY).mock(return_value=httpx.Response(200, json={"status": "PASSED"}))
    verdict = InspectResult.model_validate(VERDICT)
    sources = (verdict, verdict.challenge, VERDICT, {"challenge": verdict.challenge}, CHALLENGE, {"challenge_id": "ch_1"}, "ch_1")
    for source in sources:
        assert (await handle(source, "a")).challenge_id == "ch_1"
    assert [b["challengeId"] for b in _bodies(verify)] == ["ch_1"] * len(sources)


@respx.mock
async def test_no_challenge_id_or_answer_is_refused_before_any_call_and_the_error_has_no_answer(handle):
    sources = (InspectResult.model_validate({"action": "VERIFY_FIRST"}), {"action": "BLOCK"}, {"challenge": {}}, "", "  ", None)
    for source in sources:
        with pytest.raises(ValueError) as err:
            await handle(source, ANSWER)
        assert ANSWER not in str(err.value)
    for answer in (7731, None, b"lantern", {"word": "x"}):
        with pytest.raises(TypeError) as err:
            await handle("ch_1", answer)
        assert "7731" not in str(err.value)
    assert len(respx.calls) == 0
