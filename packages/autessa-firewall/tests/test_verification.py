# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Asking the person to verify, and asking again."""

import asyncio
import contextvars
import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import httpx
import pytest

from autessa.core import AutessaError
from autessa.firewall import (
    AsyncFirewall,
    Firewall,
    VerifyAnswer,
    _verification,
    decide,
    fail_mode_applies,
    is_never_mind,
)
from autessa.firewall.testing import DOWN, ScenarioServer, says

CONVERSATION = "support-chat-42"
HELD, ALLOW = says("VERIFY_FIRST AUTH_REQUIRED"), says("ALLOW")


class Both:
    """The same calls for the sync and the async client. ``ask`` is a plain function; the async client gets a coroutine."""

    def __init__(self, kind, opts):
        self.kind, self.opts = kind, opts

    def set_up(self, answers, verify=()):
        self.server = ScenarioServer(answers, verify=verify)
        options = dict(**self.opts, firewall_id="fw_test", max_attempts=1)
        if self.kind == "sync":
            self.fw = Firewall(**options, http_client=httpx.Client(transport=self.server.transport))
        else:
            self.fw = AsyncFirewall(**options, http_client=httpx.AsyncClient(transport=self.server.transport))
        return self

    def _ask(self, ask):
        if ask is None or self.kind == "sync":
            return ask

        async def coroutine(question):
            return ask(question)

        return coroutine

    async def check(self, ask=None, call=None, **options):
        call = call or (lambda: self.fw.check_tool_call(CONVERSATION, "refund"))
        result = self.fw.check_with_verification(call, self._ask(ask), **options)
        return await result if self.kind == "async" else result

    async def run(self, run=lambda args: "done", conversation=CONVERSATION, name="refund", args=None, ask=None, **options):
        result = self.fw.run_tool(conversation, name, args, run, ask=self._ask(ask), **options)
        return await result if self.kind == "async" else result


@pytest.fixture(params=["sync", "async"])
def both(request, opts):
    return Both(request.param, opts)


@pytest.mark.parametrize("said", ["Never mind.", "nevermind", "CANCEL", " forget it! ", "cancel that", "Skip this", "skip-it"])
def test_never_mind(said):
    assert is_never_mind(said)


@pytest.mark.parametrize("said", ["lantern", "123456", "never", "cancel my order for the lamp", ""])
def test_not_never_mind(said):
    assert not is_never_mind(said)


async def test_the_question_has_what_the_app_has_to_show_and_what_changed_since_the_last_one(both):
    both.set_up([HELD, ALLOW], [{"status": "FAILED", "attemptsLeft": 1}, {"status": "PASSED"}])
    questions, said = [], ["candle", "lantern"]
    r = await both.check(lambda q: (questions.append(q), said.pop(0))[1], tool_name="refund")
    assert (r.verification, r.decision.proceed, r.verdict.action) == ("PASSED", True, "ALLOW")
    first, second = questions
    assert (first.prompt, first.methods, first.attempts_left, first.tool_name, first.again) == (
        "What is the word of the day?", ["WORD_OF_THE_DAY"], 2, "refund", None
    )
    assert first.expires_at
    assert (second.again, second.attempts_left, second.challenge_id) == ("WRONG_ANSWER", 1, first.challenge_id)
    assert first.signal.is_set() and second.signal.is_set()


async def test_a_code_that_was_used_before_the_question_says_to_wait_for_the_next_one(both):
    both.set_up([HELD, ALLOW], [{"status": "FAILED", "attemptsLeft": 1, "reason": "CODE_ALREADY_USED"}, {"status": "PASSED"}])
    questions = []
    await both.check(lambda q: (questions.append(q), "lantern")[1])
    assert (questions[1].again, questions[1].attempts_left) == ("CODE_ALREADY_USED", 1)
    assert questions[1].prompt == "That code was already used. Wait for the next one. What is the word of the day?"


async def test_spoken_answers_go_as_a_transcript_and_the_digits_from_the_keypad_do_not(both):
    both.set_up([HELD, ALLOW] * 2)
    await both.check(lambda q: "lantern", voice=True)
    await both.check(lambda q: VerifyAnswer("123456", spoken=False, method="AUTHENTICATOR_CODE"), voice=True)
    sent = [{k: v for k, v in body.items() if k != "challengeId"} for body in both.server.verified]
    assert sent == [{"answer": "lantern", "transcript": "lantern"}, {"answer": "123456", "method": "AUTHENTICATOR_CODE"}]
    assert "123456" not in repr(VerifyAnswer("123456"))


@pytest.mark.parametrize("said", [None, "", "  ", "Never mind", VerifyAnswer("cancel")])
async def test_never_mind_sends_nothing(both, said):
    both.set_up([HELD])
    r = await both.check(lambda q: said)
    assert (r.verification, r.decision.proceed, r.decision.hold) == ("DECLINED", False, None)
    assert "verify who they are first" in r.decision.tool_result
    assert both.server.sends == ["TOOL_CALL"]


async def test_nobody_answers_the_question_ends_and_the_step_stays_stopped(both, monkeypatch):
    monkeypatch.setattr(_verification, "MAX_WAIT", 0.05)
    both.set_up([HELD])
    questions, never = [], threading.Event()
    if both.kind == "sync":
        r = await both.check(lambda q: (questions.append(q), never.wait(5))[1])
    else:
        cancelled = []

        async def ask(q):
            questions.append(q)
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                cancelled.append(True)
                raise

        r = await both.fw.check_with_verification(lambda: both.fw.check_tool_call(CONVERSATION, "refund"), ask)
        await asyncio.sleep(0)
        assert cancelled == [True]
    never.set()
    assert (r.verification, r.decision.proceed) == ("EXPIRED", False)
    assert questions[0].signal.is_set() and both.server.verified == []


def test_a_question_is_open_until_it_expires_but_never_under_a_minute_nor_over_ten():
    def wait(expires_at):
        return _verification._wait_for(_verification.FirewallChallenge(expires_at=expires_at))

    def at(**ahead):
        return (datetime.now(timezone.utc) + timedelta(**ahead)).isoformat()

    assert wait(at(minutes=5)) == pytest.approx(300, abs=2)
    assert wait(at(minutes=5).replace("+00:00", "Z")) == pytest.approx(300, abs=2)
    assert wait("2020-01-01T00:00:00Z") == 60  # a clock that runs ahead
    assert wait("2099-01-01T00:00:00Z") == 600
    assert wait(None) == wait("soon") == 600


async def test_a_clock_that_runs_ahead_does_not_skip_the_question(both):
    past = {"action": "VERIFY_FIRST", "fields": {"challenge": {"challengeId": "ch_1", "expiresAt": "2020-01-01T00:00:00Z"}}}
    both.set_up([says(past), ALLOW])
    assert (await both.check(lambda q: "lantern")).verification == "PASSED"


def _raises(error):
    def ask(question):
        raise error

    return ask


@pytest.mark.parametrize(
    "ask",
    [_raises(TimeoutError()), _raises(ValueError("no dialog")), lambda q: 7, lambda q: VerifyAnswer(7), lambda q: {"answer": "x"}],
    ids=["gives-up", "breaks", "a-number", "a-number-inside", "a-dict"],
)
async def test_an_app_that_breaks_keeps_the_step_held_and_failing_open_does_not_count(both, ask):
    both.set_up([HELD])
    with pytest.raises(AutessaError) as err:
        await both.check(ask)
    assert err.value.code == "STEP_STILL_HELD" and not fail_mode_applies(err.value)
    both.set_up([HELD])
    ran = []
    r = await both.run(ran.append, ask=ask, fail_open=True)
    assert (r.ok, r.ran, ran, r.error.code) == (False, False, [], "STEP_STILL_HELD")
    assert both.server.verified == []


async def test_a_second_check_that_fails_keeps_the_step_held(both):
    both.set_up([HELD, DOWN])
    with pytest.raises(AutessaError) as err:
        await both.check(lambda q: "lantern")
    assert err.value.code == "STEP_STILL_HELD" and not fail_mode_applies(err.value)
    # The first check wasn't held yet, so its own error says what happened.
    both.set_up([DOWN])
    with pytest.raises(AutessaError) as err:
        await both.check(lambda q: "lantern")
    assert err.value.code == "CONNECTION_ERROR" and fail_mode_applies(err.value)


async def test_the_answer_is_in_no_log_error_or_result(both, caplog):
    caplog.set_level(logging.DEBUG)
    both.set_up([HELD, DOWN])
    r = await both.run(ask=lambda q: "lantern-7731")
    assert not r.ok and "lantern" not in repr(r) + str(r.error) + caplog.text


async def test_a_server_that_asks_forever_is_not_followed_forever(both):
    both.set_up([HELD] * 200)
    asked = []
    r = await both.check(lambda q: (asked.append(1), "lantern")[1])
    assert (r.decision.proceed, r.verification, len(asked)) == (False, "DECLINED", 25)


async def test_a_decision_never_says_to_go_ahead_just_because_somebody_passed(both):
    both.set_up([HELD, says("BLOCK TOOL_WITHHELD")])
    r = await both.check(lambda q: "lantern")
    assert not r.decision.proceed and r.decision == decide(r.verdict)


async def test_a_lockout_says_until_when(both):
    until = "2026-12-25T22:50:55Z"
    locked = says({"decision": "BLOCK AUTH_LOCKED", "cantVerify": "LOCKED_OUT"})
    both.set_up([HELD, locked], [{"status": "LOCKED", "attemptsLeft": 0, "until": until}])
    r = await both.check(lambda q: "candle")
    assert (r.verification, r.until, r.decision.proceed) == ("LOCKED_OUT", until, False)


async def test_the_answer_comes_in_another_request(both):
    both.set_up([HELD, ALLOW, ALLOW])
    seen = []
    first = await both.run(on_verdict=lambda v, phase: seen.append((phase, v.challenge and v.challenge.challenge_id)))
    assert (first.ok, first.ran) == (False, False) and "try the same call again" in first.text
    ((phase, challenge_id),) = seen
    assert phase == "TOOL_CALL"
    result = both.fw.handle_challenge(challenge_id, "lantern")
    assert (await result if both.kind == "async" else result).passed
    assert (await both.run()).result == "done"


# -- several at once ------------------------------------------------------


def test_two_calls_that_wait_side_by_side_ask_once_in_threads(opts):
    both = Both("sync", opts).set_up([HELD, HELD, ALLOW, ALLOW, ALLOW, ALLOW])
    asked, together = [], threading.Barrier(2, timeout=5)

    def on_verdict(verdict, phase):
        if verdict.action == "VERIFY_FIRST":
            together.wait()  # both are held before either asks

    def ask(question):
        asked.append(question)
        # Answer only once the other call waits for its turn.
        ends = time.monotonic() + 5
        while time.monotonic() < ends and not any(t.users > 1 for t in both.fw._steps._asking._turns.values()):
            threading.Event().wait(0.005)
        return "lantern"

    with ThreadPoolExecutor(2) as pool:
        runs = [
            pool.submit(
                both.fw.run_tool, CONVERSATION, "refund", {"id": n}, lambda a: a["id"], subject_id="ana", ask=ask,
                on_verdict=on_verdict,
            )
            for n in (1, 2)
        ]
        results = [r.result(timeout=10) for r in runs]
    assert sorted(r.result for r in results) == [1, 2] and len(asked) == 1
    assert both.server.sends.count("verify") == 1
    assert both.fw._steps._asking._turns == {}


async def test_two_calls_that_wait_side_by_side_ask_once_in_tasks(opts):
    both = Both("async", opts).set_up([HELD, HELD, ALLOW, ALLOW, ALLOW, ALLOW])
    asked = []

    async def ask(question):
        asked.append(question)
        await asyncio.sleep(0)
        return "lantern"

    async def run(args):
        return args["id"]

    results = await asyncio.gather(
        *(both.fw.run_tool(CONVERSATION, "refund", {"id": n}, run, subject_id="ana", ask=ask) for n in (1, 2))
    )
    assert [r.result for r in results] == [1, 2] and len(asked) == 1
    assert both.server.sends.count("verify") == 1
    assert both.fw._steps._asking._turns == {}


async def test_people_in_different_conversations_never_wait_for_each_other(both):
    both.set_up([HELD, HELD, ALLOW, ALLOW])
    if both.kind == "sync":
        asked, answer = threading.Event(), threading.Event()
        with ThreadPoolExecutor(1) as pool:
            hanging = pool.submit(
                both.fw.run_tool, "support-chat-1", "refund", {}, lambda a: 1,
                ask=lambda q: (asked.set(), answer.wait(10), None)[2],
            )
            assert asked.wait(5)
            assert (await both.run(conversation="support-chat-2", ask=lambda q: "lantern")).ok
            assert not hanging.done()
            answer.set()
            assert hanging.result(timeout=5).verification == "DECLINED"
    else:

        async def never(question):
            await asyncio.Event().wait()

        hanging = asyncio.ensure_future(both.fw.run_tool("support-chat-1", "refund", {}, lambda a: 1, ask=never))
        while not both.server.inspected:
            await asyncio.sleep(0)
        assert (await both.run(conversation="support-chat-2", ask=lambda q: "lantern")).ok
        assert not hanging.done()
        hanging.cancel()
        with pytest.raises(asyncio.CancelledError):
            await hanging
        assert both.fw._steps._asking._turns == {}


async def test_the_callers_own_timeout_around_a_held_step_is_no_reason_to_fail_open(opts):
    both = Both("async", opts).set_up([HELD])

    async def never(question):
        await asyncio.Event().wait()

    with pytest.raises(asyncio.TimeoutError) as err:
        await asyncio.wait_for(both.fw.run_tool(CONVERSATION, "refund", {}, lambda a: 1, ask=never), 0.05)
    assert not fail_mode_applies(err.value)
    # Without a held step it is.
    with pytest.raises(asyncio.TimeoutError) as err:
        await asyncio.wait_for(asyncio.Event().wait(), 0.01)
    assert fail_mode_applies(err.value)


async def test_a_dialog_that_is_cancelled_by_itself_does_not_cancel_the_caller(opts):
    both = Both("async", opts).set_up([HELD])

    async def ask(question):
        raise asyncio.CancelledError

    r = await both.fw.run_tool(CONVERSATION, "refund", {}, lambda a: 1, ask=ask)
    assert (r.ok, r.error.code) == (False, "STEP_STILL_HELD")


def test_ask_sees_the_callers_context_variables(opts):
    who = contextvars.ContextVar("who")
    who.set("ana")
    both = Both("sync", opts).set_up([HELD, ALLOW, ALLOW])
    seen = []
    both.fw.run_tool(CONVERSATION, "refund", {}, lambda a: 1, ask=lambda q: (seen.append(who.get()), "lantern")[1])
    assert seen == ["ana"]
