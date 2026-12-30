# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Tool calls, results that wait, tool lists and Autessa's own tools."""

import asyncio
import inspect
import json
import textwrap
import threading
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import httpx
import pytest

from autessa.core import AutessaConnectionError, AutessaError
from autessa.firewall import (
    AsyncFirewall,
    RESULT_NOT_KEPT,
    UNCHECKED_CALL,
    UNCHECKED_RESULT,
    AsyncWaitingResults,
    Firewall,
    Released,
    WaitingCall,
    WaitingResults,
    _held,
    _running,
    _waiting,
    fail_mode_applies,
)
from autessa.firewall.testing import DOWN, ScenarioServer, says

ALLOW, OVER = says("ALLOW"), says({"decision": "VERIFY_FIRST DISCLOSURE_LIMIT", "waits": True})
CONVERSATION = "support-chat-42"


def make(kind, opts, transport, **options):
    options = {**opts, "firewall_id": "fw_test", **options}
    if kind == "sync":
        return Firewall(**options, http_client=httpx.Client(transport=transport))
    return AsyncFirewall(**options, http_client=httpx.AsyncClient(transport=transport))


async def done(value):
    return await value if hasattr(value, "__await__") else value


@pytest.fixture(params=["sync", "async"])
def kind(request):
    return request.param


@pytest.fixture
def set_up(kind, opts):
    def of(*answers):
        server = ScenarioServer(answers)
        return server, make(kind, opts, server.transport, max_attempts=1)

    return of


# -- results that wait ----------------------------------------------------


def call(n, conversation_id=CONVERSATION):
    return WaitingCall(conversation_id=conversation_id, tool_name="list", args={"n": n})


async def hand_out(waiting, a_call):
    if isinstance(waiting, WaitingResults):
        return waiting.release(a_call, lambda result: (True, result))

    async def ask(result):
        return True, result

    return await waiting.release(a_call, ask)


@pytest.fixture
def waiting(kind):
    return WaitingResults() if kind == "sync" else AsyncWaitingResults()


async def test_they_belong_to_one_call(waiting):
    mine = dict(conversation_id="c-1", subject_id="ana", firewall_id="fw_1", tool_server="s", tool_name="list",
                args={"a": 1, "b": [{"c": 2, "d": None}]})
    assert waiting.keep(WaitingCall(**mine), "secret")
    for other in (
        {"conversation_id": "c-2"}, {"subject_id": "ben"}, {"subject_id": None}, {"firewall_id": "fw_2"},
        {"tool_server": None}, {"tool_name": "lists"}, {"args": {"a": 1}}, {"args": None},
        {"args": {"a": "1", "b": [{"c": 2, "d": None}]}}, {"args": {"a": True, "b": [{"c": 2, "d": None}]}},
        {"args": {"a": 1, "b": [{"c": 2}]}},
    ):
        assert not waiting.has(WaitingCall(**{**mine, **other}))
    assert waiting.has(WaitingCall(**{**mine, "args": {"b": [{"d": None, "c": 2}], "a": 1}}))
    assert await hand_out(waiting, WaitingCall(**mine)) == Released("secret")
    assert not waiting.has(WaitingCall(**mine)) and await hand_out(waiting, WaitingCall(**mine)) is None


def test_they_are_few_small_and_short_lived(waiting, monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(_waiting.time, "monotonic", lambda: now[0])
    assert (_waiting.MAX_WAITING_PER_CONVERSATION, _waiting.MAX_WAITING, _waiting.MAX_WAITING_CHARS) == (10, 200, 500_000)
    assert all(waiting.keep(call(n), n) for n in range(10))
    assert not waiting.keep(call("one more"), 1)
    assert waiting.keep(call(0), "again")  # the same call is already there
    assert waiting._find(call(0)._key()).result == 0  # and the first one stays
    assert not waiting.keep(call(0, "other-chat"), "x" * 500_000)
    assert waiting.keep(call(0, "other-chat"), "x" * 499_998)  # with its quotes, just small enough
    assert not waiting.keep(call(1, "other-chat"), object())  # can't be sent, so it can't be asked about
    for n in range(200):
        waiting.keep(call(0, f"chat-{n}"), n)
    assert len(waiting._kept) == 200
    assert not waiting.has(call(0)) and not waiting.has(call(9))  # the oldest went first
    assert waiting.has(call(0, "chat-0")) and waiting.has(call(0, "chat-199"))
    now[0] += 60 * 60 - 1
    assert waiting.has(call(0, "chat-199"))
    now[0] += 1
    assert not waiting.has(call(0, "chat-199")) and waiting._kept == {}


def test_they_are_asked_about_by_one_thread_at_a_time_and_handed_out_once():
    waiting, asking = WaitingResults(), []
    waiting.keep(call(1), "r")
    together = threading.Barrier(8, timeout=5)

    def ask(result):
        asking.append(1)
        assert len(asking) == 1
        threading.Event().wait(0.02)
        asking.pop()
        return True, "handed out"

    def release(_):
        together.wait()
        return waiting.release(call(1), ask)

    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(release, range(8)))
    assert results.count(Released("handed out")) == 1 and results.count(None) == 7


async def test_they_are_asked_about_by_one_task_at_a_time_and_handed_out_once():
    waiting, asking = AsyncWaitingResults(), []
    waiting.keep(call(1), "r")

    async def ask(result):
        asking.append(1)
        assert len(asking) == 1
        for _ in range(3):
            await asyncio.sleep(0)
        asking.pop()
        return True, "handed out"

    results = await asyncio.gather(*(waiting.release(call(1), ask) for _ in range(5)))
    assert results.count(Released("handed out")) == 1 and results.count(None) == 4


async def test_one_that_is_refused_or_breaks_goes_on_waiting(waiting):
    waiting.keep(call(1), "r")

    def refuse(result):
        return False, "no"

    def broken(result):
        raise RuntimeError("x")

    async def later(ask):
        if isinstance(waiting, WaitingResults):
            return waiting.release(call(1), ask)

        async def coroutine(result):
            return ask(result)

        return await waiting.release(call(1), coroutine)

    assert await later(refuse) == Released("no")
    with pytest.raises(RuntimeError):
        await later(broken)
    assert await hand_out(waiting, call(1)) == Released("r")


# -- run_tool -------------------------------------------------------------


def test_the_same_call_twice_at_once_gives_a_waiting_result_out_once_in_threads(opts):
    server = ScenarioServer([ALLOW, OVER])
    fw, ran, lock = make("sync", opts, server.transport), [], threading.Lock()

    def tool(args):
        with lock:
            ran.append(1)
            return len(ran)

    assert fw.run_tool(CONVERSATION, "list", {"ward": 3}, tool).waits
    with ThreadPoolExecutor(2) as pool:
        both = [pool.submit(fw.run_tool, CONVERSATION, "list", {"ward": 3}, tool) for _ in range(2)]
        results = [r.result(timeout=10) for r in both]
    assert all(r.ok for r in results) and sorted(r.result for r in results) == [1, 2] and len(ran) == 2
    assert sorted(r.ran for r in results) == [False, True]


async def test_the_same_call_twice_at_once_gives_a_waiting_result_out_once_in_tasks(opts):
    server = ScenarioServer([ALLOW, OVER])
    fw, ran = make("async", opts, server.transport), []

    async def tool(args):
        ran.append(1)
        return len(ran)

    assert (await fw.run_tool(CONVERSATION, "list", {"ward": 3}, tool)).waits
    results = await asyncio.gather(*(fw.run_tool(CONVERSATION, "list", {"ward": 3}, tool) for _ in range(2)))
    assert all(r.ok for r in results) and sorted(r.result for r in results) == [1, 2] and len(ran) == 2


async def test_a_result_that_is_too_large_to_keep_is_held_back_and_the_model_reads_why(set_up):
    _, fw = set_up(ALLOW, OVER)
    r = await done(fw.run_tool(CONVERSATION, "list", {}, lambda a: "x" * 500_000))
    assert (r.ok, r.ran, r.waits, r.result) == (False, True, False, None) and "Ask for fewer records" in r.text


async def test_a_tool_that_changes_its_arguments_does_not_change_what_is_checked_kept_or_remembered(set_up):
    server, fw = set_up(ALLOW, OVER, ALLOW, ALLOW)

    def tool(args):
        args["ward"] = 9
        args["more"].append(1)
        return "r"

    given = {"ward": 3, "more": []}
    assert (await done(fw.run_tool(CONVERSATION, "list", given, tool))).args == {"ward": 3, "more": []}
    again = await done(fw.run_tool(CONVERSATION, "list", {"more": [], "ward": 3}, tool))
    assert (again.ok, again.ran, again.result) == (True, False, "r")
    assert [b["args"] for b in server.inspected] == [{"ward": 3, "more": []}] * 4


async def test_a_changed_call_keeps_every_argument_and_the_original_reaches_nothing(set_up):
    changed = {"note": "[REDACTED]", "cc": None, "urgent": True}
    server, fw = set_up(says({"action": "REDACT", "args": changed}), OVER)
    got = []
    r = await done(fw.run_tool(CONVERSATION, "note", {"note": "secret", "cc": None, "urgent": True}, got.append))
    assert got == [changed] and r.args == changed and r.waits
    assert "secret" not in repr(r) and "secret" not in json.dumps(server.inspected[1:])
    # The result waits for the arguments the tool ran with, however the model sends them next time.
    assert fw.waiting.has(WaitingCall(conversation_id=CONVERSATION, firewall_id="fw_test", tool_name="note", args=changed))


async def test_every_request_says_which_agent_person_server_and_phone_call_it_is_about(set_up):
    server, fw = set_up(says({"action": "REDACT", "args": {"note": "[REDACTED]"}}), ALLOW)
    verdicts = []
    await done(fw.run_tool(
        CONVERSATION, "note", {"note": "secret"}, lambda a: {"ok": 1}, subject_id="ana", tool_server="crm", call_id="CA1",
        voice=True, on_verdict=lambda v, phase: verdicts.append((phase, v.action)),
    ))
    about = {"firewallId": "fw_test", "subjectId": "ana", "toolServer": "crm", "callId": "CA1", "voice": True, "toolName": "note"}
    assert [{k: v for k, v in b.items() if k != "sessionId"} for b in server.inspected] == [
        {**about, "phase": "TOOL_CALL", "args": {"note": "secret"}},
        {**about, "phase": "TOOL_RESULT", "args": {"note": "[REDACTED]"}, "result": {"ok": 1}},
    ]
    assert verdicts == [("TOOL_CALL", "REDACT"), ("TOOL_RESULT", "ALLOW")]


async def test_the_tools_own_error_is_passed_on_and_nothing_waits(set_up):
    _, fw = set_up(ALLOW)

    def broken(args):
        raise RuntimeError("the database is down")

    with pytest.raises(RuntimeError, match="the database is down"):
        await done(fw.run_tool(CONVERSATION, "list", {}, broken))
    assert fw.waiting._kept == {}


async def test_a_result_that_cannot_be_sent_is_never_given_out_even_when_failing_open(set_up):
    _, fw = set_up(ALLOW)
    r = await done(fw.run_tool(CONVERSATION, "list", {}, lambda a: object(), fail_open=True))
    assert (r.ok, r.ran, r.waits, r.result) == (False, True, False, None) and r.error is not None


async def test_a_result_whose_check_failed_waits_for_the_same_call(set_up):
    server, fw = set_up(ALLOW, DOWN, ALLOW, ALLOW)
    ran = []
    first = await done(fw.run_tool(CONVERSATION, "list", {}, lambda a: ran.append(1) or "r"))
    assert (first.ok, first.ran, first.waits) == (False, True, True) and "can't be checked right now" in first.text
    second = await done(fw.run_tool(CONVERSATION, "list", {}, lambda a: ran.append(1) or "r"))
    assert (second.ok, second.ran, second.result, ran) == (True, False, "r", [1])


async def test_an_async_run_and_on_verdict_are_awaited(opts):
    fw, seen = make("async", opts, ScenarioServer().transport), []

    async def tool(args):
        return "r"

    async def on_verdict(verdict, phase):
        seen.append(phase)

    assert (await fw.run_tool(CONVERSATION, "list", {}, tool, on_verdict=on_verdict)).result == "r"
    assert seen == ["TOOL_CALL", "TOOL_RESULT"]


# -- giving up during a check, with fail_open ------------------------------


class GivesUp(httpx.AsyncBaseTransport):
    """Answers ``checks`` checks, and then does ``then`` in place of the next one."""

    def __init__(self, checks, then):
        self.server, self.checks, self.then = ScenarioServer(), checks, then

    async def handle_async_request(self, request):
        if request.url.path == "/clients/aaf/inspect":
            if self.checks == 0:
                self.checks = -1
                await self.then()
            self.checks -= self.checks > 0
        return self.server.transport.handle_request(httpx.Request(request.method, request.url, content=await request.aread()))


async def _hangs():
    await asyncio.Event().wait()


async def _cancelled_as_the_connection_drops():
    asyncio.current_task().cancel()
    raise httpx.ConnectError("down")


async def _cancellation_that_comes_out_as_a_lost_connection():
    try:
        await asyncio.Event().wait()
    except asyncio.CancelledError:
        raise httpx.ConnectError("down") from None


GIVING_UP = [_hangs, _cancelled_as_the_connection_drops, _cancellation_that_comes_out_as_a_lost_connection]


@pytest.mark.parametrize("own_timeout", [False, True], ids=["cancelled", "wait_for"])
@pytest.mark.parametrize("then", GIVING_UP)
@pytest.mark.parametrize("checks", [0, 1], ids=["the-call", "the-result"])
async def test_a_cancelled_caller_never_fails_open(opts, checks, then, own_timeout):
    if then is _cancellation_that_comes_out_as_a_lost_connection and not hasattr(asyncio.Task, "cancelling"):
        pytest.skip("Python 3.10 can't tell")
    fw = make("async", opts, None, max_attempts=1)
    fw._client._http = httpx.AsyncClient(transport=GivesUp(checks, then))
    ran, came = [], None

    async def call(**options):
        return await fw.run_tool(CONVERSATION, "refund", {"id": 1}, lambda a: ran.append(1) or "done", **options)

    task = asyncio.ensure_future(call(fail_open=True))
    try:
        if own_timeout:
            came = await asyncio.wait_for(task, 0.05)
        else:
            await asyncio.wait({task}, timeout=0.05)
            task.cancel()
            came = await task
    except (asyncio.CancelledError, asyncio.TimeoutError):
        pass
    assert came is None or (came.ok, came.result) == (False, None)
    assert len(ran) == checks
    # The result that is there waits: the same call gets it after a check, and the tool doesn't run again.
    again = await call()
    assert (again.ok, again.result, again.ran, len(ran)) == (True, "done", checks == 0, 1)


@pytest.mark.parametrize("checks", [0, 1], ids=["the-call", "the-result"])
async def test_the_callers_own_timeout_error_during_a_check_never_fails_open(set_up, checks):
    """Such as one that a signal handler raises. The client's own timeouts are AutessaErrors."""
    _, fw = set_up()
    ran, phases = [], []

    def on_verdict(verdict, phase):
        phases.append(phase)
        if len(phases) == checks + 1:
            raise TimeoutError("too slow")

    r = await done(fw.run_tool(CONVERSATION, "refund", {}, lambda a: ran.append(1) or "done", fail_open=True, on_verdict=on_verdict))
    assert (r.ok, r.ran, r.waits, r.result, len(ran)) == (False, checks == 1, checks == 1, None, checks)
    assert isinstance(r.error, TimeoutError)


def test_ctrl_c_during_the_check_of_a_result_leaves_it_waiting(opts):
    fw, ran = make("sync", opts, ScenarioServer().transport), []

    def on_verdict(verdict, phase):
        if phase == "TOOL_RESULT":
            raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        fw.run_tool(CONVERSATION, "refund", {}, lambda a: ran.append(1) or "done", fail_open=True, on_verdict=on_verdict)
    again = fw.run_tool(CONVERSATION, "refund", {}, lambda a: ran.append(1) or "done")
    assert (again.ok, again.ran, again.result, ran) == (True, False, "done", [1])


# -- tools_to_offer -------------------------------------------------------

TOOLS = [{"name": "search", "server": "web"}, {"name": "search", "server": "files"}, {"name": "hours", "extra": "kept"}]


async def test_leaves_out_only_the_withheld_one_by_server_and_name_and_gives_back_your_own_objects(set_up):
    server, fw = set_up(says({"action": "BLOCK", "withheld": ["web/search"]}))
    offered = await done(fw.tools_to_offer(CONVERSATION, TOOLS))
    assert [id(t) for t in offered] == [id(TOOLS[1]), id(TOOLS[2])]
    assert server.inspected[0]["tools"] == [{"name": "search", "server": "web"}, {"name": "search", "server": "files"}, {"name": "hours"}]
    _, other = set_up(says({"action": "BLOCK", "withheld": ["search"]}))
    assert await done(other.tools_to_offer(CONVERSATION, TOOLS)) == [TOOLS[2]]  # no server: every tool of that name
    assert await done(other.tools_to_offer(CONVERSATION, [])) == []


async def test_sends_the_list_again_only_for_a_new_conversation_a_changed_list_or_changed_settings(set_up):
    def at(version, **more):
        return says({"action": "ALLOW", "fields": {"configVersion": version}, **more})

    server, fw = set_up(at(1), at(1), at(1), at(1), at(1), at(2), at(2, action="BLOCK", withheld=["hours"]))

    async def offered(tools=TOOLS, conversation=CONVERSATION, **options):
        names = [t["name"] for t in await done(fw.tools_to_offer(conversation, tools, **options))]
        return names, server.sends.count("TOOL_DEFINITIONS")

    assert await offered() == (["search", "search", "hours"], 1)
    assert await offered() == (["search", "search", "hours"], 1)
    assert (await offered(conversation="support-chat-43"))[1] == 2
    assert (await offered(subject_id="ana"))[1] == 3
    assert (await offered(TOOLS[1:]))[1] == 4
    await done(fw.check_input(CONVERSATION, "hi"))
    assert (await offered(TOOLS[1:]))[1] == 4
    await done(fw.check_input(CONVERSATION, "the settings changed meanwhile"))
    assert await offered(TOOLS[1:]) == (["search"], 5)
    assert await offered(TOOLS[1:]) == (["search"], 5)


async def test_splits_a_long_list_and_offers_nothing_when_any_part_is_not_understood(set_up):
    many = [{"name": f"t{n}"} for n in range(450)]
    server, fw = set_up(ALLOW, says({"action": "BLOCK", "withheld": ["t250"]}), ALLOW)
    assert len(await done(fw.tools_to_offer(CONVERSATION, many))) == 449
    assert [len(b["tools"]) for b in server.inspected] == [200, 200, 50]
    _, odd = set_up(ALLOW, (200, {"action": "HM", "enforced": True, "withheldTools": ["t1"]}), ALLOW)
    assert await done(odd.tools_to_offer(CONVERSATION, many)) == []


async def test_a_long_list_is_sent_again_when_the_settings_changed_between_two_parts_of_it(set_up):
    def at(version, **more):
        return says({"action": "ALLOW", "fields": {"configVersion": version}, **more})

    many = [{"name": f"t{n}"} for n in range(201)]
    server, fw = set_up(at(1), at(2), at(2, action="BLOCK", withheld=["t0"]), at(2))
    assert [len(await done(fw.tools_to_offer(CONVERSATION, many))) for _ in range(3)] == [201, 200, 200]
    assert server.sends == ["TOOL_DEFINITIONS"] * 4


async def test_a_list_that_could_not_be_checked_is_not_remembered(set_up):
    _, fw = set_up(DOWN, ALLOW)
    with pytest.raises(AutessaConnectionError):
        await done(fw.tools_to_offer(CONVERSATION, TOOLS))
    assert len(await done(fw.tools_to_offer(CONVERSATION, TOOLS))) == 3


async def test_only_so_many_lists_are_remembered(set_up, monkeypatch):
    monkeypatch.setattr(_running, "MAX_LISTS", 2)
    server, fw = set_up()
    for n in (1, 2, 1, 3, 1, 2):
        await done(fw.tools_to_offer(f"support-chat-{n}", TOOLS))
    assert server.sends.count("TOOL_DEFINITIONS") == 4  # 2 was used least recently when 3 came


async def test_the_same_list_asked_for_at_once_is_sent_once(kind, set_up):
    server, fw = set_up()
    if kind == "sync":
        with ThreadPoolExecutor(6) as pool:
            offered = list(pool.map(lambda _: fw.tools_to_offer(CONVERSATION, TOOLS), range(6)))
    else:
        offered = await asyncio.gather(*(fw.tools_to_offer(CONVERSATION, TOOLS) for _ in range(6)))
    assert offered == [TOOLS] * 6 and server.sends == ["TOOL_DEFINITIONS"]


# -- run_autessa_tool -----------------------------------------------------

ASKS = {
    "action": "VERIFY_FIRST", "phase": "TOOL_CALL",
    "challenge": {"challengeId": "ch_1", "prompt": "The word?", "methods": ["WORD_OF_THE_DAY"]},
}


class Tools:
    """Autessa's tools: answers each request in turn, after the session."""

    def __init__(self, *responses):
        self.responses, self.calls = list(responses), []
        self.transport = httpx.MockTransport(self.handle)

    def handle(self, request):
        body = json.loads(request.content)
        if request.url.path == "/clients/aaf/session/start":
            return httpx.Response(200, json={"sessionId": "aafs1.k.r.1.s", "expiresAt": "2099-01-01T00:00:00Z"})
        self.calls.append((request.url.path, body, request.extensions["timeout"]["read"]))
        status, answer = self.responses.pop(0)
        return httpx.Response(status, json=answer)


def stopped(more, error="Not done."):
    return 200, {"output": {"error": error}, "isError": True, "stopped": more}


@pytest.fixture
def tools(kind, opts):
    def of(*responses):
        server = Tools(*responses)
        return server, make(kind, opts, server.transport)

    return of


async def test_an_autessa_tool_is_sent_with_its_agent_conversation_and_person(tools):
    server, fw = tools((200, {"output": {"messageId": "m1"}, "isError": False}))
    r = await done(fw.run_autessa_tool(CONVERSATION, "send_email", {"to": "a@example.com", "cc": None}, subject_id="ana"))
    assert (r.ok, r.result, r.args, r.ran, r.waits, r.is_error) == (
        True, {"messageId": "m1"}, {"to": "a@example.com", "cc": None}, True, False, False
    )
    ((path, body, timeout),) = server.calls
    assert path == "/clients/agent-tools/send_email/invoke" and timeout == pytest.approx(120, abs=1)
    assert body == {
        "input": {"to": "a@example.com", "cc": None}, "sessionId": "aafs1.k.r.1.s", "firewallId": "fw_test", "subjectId": "ana"
    }


def test_the_example_of_an_autessa_tool_sends_a_whole_email(opts):
    server = Tools((200, {"output": {"messageId": "m1"}, "isError": False}))
    firewall = make("sync", opts, server.transport)
    paragraphs = inspect.cleandoc(Firewall.run_autessa_tool.__doc__).split("\n\n")
    (example,) = [textwrap.dedent(p) for p in paragraphs if "firewall.run_autessa_tool(" in p]
    names = {
        "firewall": firewall, "cid": CONVERSATION, "user": SimpleNamespace(id="ana"), "ask": None,
        "to": "a@example.com", "subject": "Your order", "body": "It shipped.",
    }
    exec(example, names)  # noqa: S102 - our own docstring
    assert names["r"].ok
    assert server.calls[0][1]["input"] == {"to": "a@example.com", "subject": "Your order", "body": "It shipped."}


async def test_an_autessa_tool_asks_the_person_and_sends_the_same_call_again(tools):
    server, fw = tools(
        stopped(ASKS), (200, {"status": "PASSED"}),
        (200, {"output": 1, "isError": False, "changed": {"input": {"note": "[REDACTED]"}}}),
    )
    r = await done(fw.run_autessa_tool(CONVERSATION, "note", {"note": "key"}, subject_id="ana", voice=True, ask=lambda q: "lantern"))
    assert (r.ok, r.result, r.verification, r.args) == (True, 1, "PASSED", {"note": "[REDACTED]"})
    assert server.calls[2][:2] == server.calls[0][:2] and server.calls[0][1]["voice"] is True
    assert server.calls[1][1] == {"challengeId": "ch_1", "answer": "lantern", "transcript": "lantern"}


async def test_a_stopped_call_is_never_a_result_whatever_the_action_is_called(tools):
    held = {"action": "VERIFY_FIRST", "phase": "TOOL_RESULT", "challenge": ASKS["challenge"]}
    _, fw = tools(
        stopped(ASKS, "Ask them to verify."),
        stopped(held, "It waits."),
        stopped({"action": "VERIFY_FIRST", "phase": "TOOL_RESULT", "cantVerify": {"code": "NO_METHOD", "message": ""}}),
        stopped({"action": "HM", "phase": "TOOL_CALL"}),
        (200, {"output": {"rows": [1]}, "isError": False, "stopped": {"action": "BLOCK", "phase": "TOOL_RESULT"}}),
        (200, {"output": {"rows": [1]}, "isError": False, "stopped": {}}),
        (200, {"output": {"rows": [1]}, "isError": False, "stopped": "yes"}),
    )

    async def run():
        r = await done(fw.run_autessa_tool(CONVERSATION, "list", {}))
        assert not r.ok and r.result is None
        return r

    first, waits, nobody, odd, blocked, empty, text = [await run() for _ in range(7)]
    assert (first.ran, first.waits, first.text) == (False, False, "Ask them to verify.")
    assert (waits.ran, waits.waits, waits.text) == (True, True, "It waits.")
    assert (nobody.waits, nobody.cant_verify.code) == (False, "NO_METHOD")
    assert odd.ran is False
    assert (blocked.ran, blocked.waits, blocked.text) == (True, False, "Result removed by policy.")
    assert (empty.text, text.text) == ("This can't be done.",) * 2


async def test_an_autessa_tool_says_how_far_it_got_when_the_person_could_not_be_asked(tools):
    def gone(question):
        raise RuntimeError("the chat is gone")

    async def run(ask, *responses):
        _, fw = tools(*responses)
        return await done(fw.run_autessa_tool(CONVERSATION, "note", {"note": "key"}, ask=ask))

    before = await run(gone, stopped(ASKS))
    assert (before.ok, before.ran, before.waits, before.text) == (False, False, False, UNCHECKED_CALL)
    held = stopped({**ASKS, "phase": "TOOL_RESULT"})
    held[1]["changed"] = {"input": {"note": "[REDACTED]"}}
    after = await run(gone, held)
    assert (after.ok, after.ran, after.waits, after.text) == (False, True, True, UNCHECKED_RESULT)
    assert after.args == {"note": "[REDACTED]"} and after.result is None
    assert before.error.code == after.error.code == "STEP_STILL_HELD"
    # The answer couldn't be checked: still no request to run the tool is open.
    unchecked = await run(lambda q: "lantern", stopped(ASKS), (503, {}))
    assert (unchecked.ran, unchecked.text) == (False, UNCHECKED_CALL)
    again = await run(lambda q: "lantern", stopped(ASKS), (200, {"status": "PASSED"}), (503, {}))
    assert (again.ok, again.ran, again.waits) == (False, True, False) and "isn't known whether this was done" in again.text
    refused = await run(lambda q: "lantern", stopped(ASKS), (200, {"status": "PASSED"}), (403, {}))
    assert (refused.ok, refused.ran, refused.text) == (False, False, UNCHECKED_CALL)


async def test_an_autessa_tool_did_not_run_when_no_session_could_be_started(kind, opts):
    fw = make(kind, opts, httpx.MockTransport(lambda request: httpx.Response(503)), max_attempts=1)
    r = await done(fw.run_autessa_tool(CONVERSATION, "note", {}))
    assert (r.ok, r.ran, r.text, r.error.status) == (False, False, UNCHECKED_CALL, 503)


async def test_an_autessa_tool_is_never_run_a_second_time_after_no_answer(tools):
    server, fw = tools((503, {}))
    r = await done(fw.run_autessa_tool(CONVERSATION, "send_email", {}))
    assert (r.ok, r.ran, r.error.status) == (False, True, 503) and "isn't known whether this was done" in r.text
    assert len(server.calls) == 1
    _, fw = tools((404, {"errors": ['No agent tool named "x".']}))
    refused = await done(fw.run_autessa_tool(CONVERSATION, "x", {}))
    assert (refused.ok, refused.ran) == (False, False) and "it doesn't run" in refused.text
    _, fw = tools((200, {}))
    assert (await done(fw.run_autessa_tool(CONVERSATION, "x", {}))).error.code == "BAD_RESPONSE"
    _, fw = tools()
    assert (await done(fw.run_autessa_tool(CONVERSATION, "x", {"a": object()}))).ran is False


async def test_the_model_reads_what_was_wrong_with_the_arguments_of_an_autessa_tool(tools):
    async def run(*response):
        _, fw = tools(response)
        return await done(fw.run_autessa_tool(CONVERSATION, "autessadb_search", {"query": "x"}))

    r = await run(400, {"errors": ["table is required."]})
    assert (r.ok, r.ran, r.error.status) == (False, False, 400)
    assert r.text == "Not done: table is required. Correct the arguments and make the call again."
    assert (await run(400, {"errorCode": "SESSION_INVALID", "errors": ["x"]})).text == UNCHECKED_CALL
    assert (await run(403, {"errors": ["No"]})).text == UNCHECKED_CALL


async def test_a_tool_error_is_a_result_the_model_reads(tools):
    _, fw = tools((200, {"output": {"error": "No such table."}, "isError": True}))
    r = await done(fw.run_autessa_tool(CONVERSATION, "autessadb_search", {}))
    assert (r.ok, r.is_error, r.result) == (True, True, {"error": "No such table."})


# -- a step that was held ------------------------------------------------------


def test_a_held_step_is_one_call():
    mine = dict(conversation_id="c-1", subject_id="ana", firewall_id="fw_1", tool_server="s", tool_name="refund", args={"a": 1, "b": 2})
    held = _held.HeldSteps()
    step = ("TOOL_CALL", WaitingCall(**mine))
    held.hold(step)
    assert held.has(("TOOL_CALL", WaitingCall(**{**mine, "args": {"b": 2, "a": 1}})))
    assert not held.has(("TOOL_RESULT", WaitingCall(**mine)))
    for other in (
        {"conversation_id": "c-2"}, {"subject_id": "ben"}, {"firewall_id": "fw_2"}, {"tool_server": None},
        {"tool_name": "refunds"}, {"args": {"a": 1}},
    ):
        assert not held.has(("TOOL_CALL", WaitingCall(**{**mine, **other})))
    held.release(step)
    assert not held.has(step)


def test_held_steps_take_little_memory():
    held = _held.HeldSteps()

    def step(n, conversation_id="c-1", tool_name="refund"):
        return "TOOL_CALL", WaitingCall(conversation_id, tool_name, {"n": n, "long": "x" * (_held.MAX_HELD_CHARS // 4)})

    for n in range(5):
        held.hold(step(n))
    # Too many to remember one by one: every step of that conversation counts as held.
    assert held.has(step(9, tool_name="another")) and not held.has(step(1, "c-2"))
    held.release(step(1))
    assert held.has(step(1))
    for n in range(_held.MAX_HELD_CONVERSATIONS):
        held.hold(("TOOL_CALL", WaitingCall(f"chat-{n}", "refund")))
    assert not held.has(step(1)) and held.has(("TOOL_CALL", WaitingCall("chat-0", "refund")))


async def test_no_fail_setting_counts_for_a_held_step_whoever_checks_it(set_up):
    _, firewall = set_up(says("VERIFY_FIRST"), DOWN, DOWN)

    async def check(amount):
        return await done(firewall.check_tool_call(CONVERSATION, "refund", {"amount": amount}, subject_id="ana"))

    await check(1)
    with pytest.raises(AutessaError) as err:
        await check(1)
    assert err.value.code == "STEP_STILL_HELD" and not fail_mode_applies(err.value)
    with pytest.raises(AutessaConnectionError) as err:
        await check(2)
    assert fail_mode_applies(err.value)


async def test_running_out_of_the_apps_own_time_does_not_free_a_held_step(opts):
    server = ScenarioServer([says("VERIFY_FIRST")])
    silent = False

    async def handle(request):
        if silent:
            await asyncio.Event().wait()
        return server.transport.handle_request(request)

    firewall = make("async", opts, httpx.MockTransport(handle))
    await firewall.check_tool_call(CONVERSATION, "refund", {"amount": 1}, subject_id="ana")
    silent = True
    for amount, open_ in ((1, False), (2, True)):
        with pytest.raises(asyncio.TimeoutError) as err:
            await asyncio.wait_for(
                firewall.check_tool_call(CONVERSATION, "refund", {"amount": amount}, subject_id="ana"), 0.05
            )
        assert fail_mode_applies(err.value) is open_


# -- a call that was checked before, and what a list was answered ------------


async def check_before(firewall, args, ask=None):
    return await done(
        firewall.check_with_verification(
            lambda: firewall.check_tool_call(CONVERSATION, "send", args), ask, can_change_args=True,
            conversation_id=CONVERSATION, tool_name="send",
        )
    )


@pytest.mark.parametrize("before, ran_with", [("ALLOW", {"n": "key"}), ({"action": "REDACT", "args": {"n": "[X]"}}, {"n": "[X]"})])
async def test_a_call_that_was_checked_is_not_checked_again(set_up, before, ran_with):
    server, firewall = set_up(says(before), ALLOW)
    ran, seen = [], []
    checked = await check_before(firewall, {"n": "key"})
    out = await done(
        firewall.run_tool(
            CONVERSATION, "send", {"n": "key"}, lambda a: ran.append(a) or "sent", checked=checked,
            on_verdict=lambda verdict, phase: seen.append(phase),
        )
    )
    assert (out.ok, out.result, out.args, ran) == (True, "sent", ran_with, [ran_with]) and seen == ["TOOL_RESULT"]
    assert [(b["phase"], b["args"]) for b in server.inspected] == [("TOOL_CALL", {"n": "key"}), ("TOOL_RESULT", ran_with)]


@pytest.mark.parametrize("answers, ask, verification", [
    (["BLOCK"], None, None),
    (["VERIFY_FIRST"], None, None),
    (["VERIFY_FIRST"], lambda q: None, "DECLINED"),
    (["VERIFY_FIRST", "BLOCK"], lambda q: "harbor", "PASSED"),
    ([{"action": "VERIFY_FIRST", "cantVerify": "NO_METHOD"}], None, None),
])
async def test_a_call_that_was_stopped_before_stays_stopped(set_up, answers, ask, verification):
    server, firewall = set_up(*map(says, answers))
    checked = await check_before(firewall, {}, ask)
    ran, asked = [], []
    out = await done(
        firewall.run_tool(CONVERSATION, "send", {}, ran.append, checked=checked, ask=asked.append, fail_open=True)
    )
    assert (out.ok, out.ran, out.waits, ran, asked) == (False, False, False, [], [])
    if verification == "DECLINED":
        assert "they chose not to" in out.text  # so the model doesn't ask again at once
    else:
        assert out.text == checked.decision.tool_result
    assert out.error is None
    assert (out.verification, out.cant_verify) == (verification, checked.verdict.cant_verify)
    assert len(server.inspected) == len(answers)


async def test_how_verifying_ended_before_is_passed_on(set_up):
    server, firewall = set_up(says("VERIFY_FIRST"), ALLOW, OVER)
    checked = await check_before(firewall, {}, lambda q: "harbor")
    out = await done(firewall.run_tool(CONVERSATION, "send", {}, lambda a: "x" * 500_001, checked=checked))
    assert (out.verification, out.waits, out.text) == ("PASSED", False, RESULT_NOT_KEPT)


async def test_anything_else_as_checked_stops_the_call(set_up):
    server, firewall = set_up(ALLOW)
    ran = []
    verdict = await done(firewall.check_tool_call(CONVERSATION, "send", {}))
    out = await done(firewall.run_tool(CONVERSATION, "send", {}, ran.append, checked=verdict, fail_open=True))
    assert (out.ok, out.text, ran) == (False, UNCHECKED_CALL, [])


async def test_what_each_list_that_is_sent_was_answered(set_up):
    server, firewall = set_up(says("ALLOW"), says({"action": "BLOCK", "withheld": ["t200"]}))
    seen = []
    tools = [{"name": f"t{n}"} for n in range(201)]
    for _ in range(2):
        offered = await done(
            firewall.tools_to_offer(CONVERSATION, tools, on_verdict=lambda v, phase: seen.append((v.action, phase)))
        )
        assert len(offered) == 200
    assert seen == [("ALLOW", "TOOL_DEFINITIONS"), ("BLOCK", "TOOL_DEFINITIONS")]


async def test_in_the_async_client_on_verdict_can_be_a_coroutine(opts):
    seen = []

    async def on_verdict(verdict, phase):
        await asyncio.sleep(0)
        seen.append(phase)

    firewall = make("async", opts, ScenarioServer().transport)
    await firewall.tools_to_offer(CONVERSATION, [{"name": "a"}], on_verdict=on_verdict)
    assert seen == ["TOOL_DEFINITIONS"]
