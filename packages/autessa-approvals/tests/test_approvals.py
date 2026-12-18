# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
import json

import httpx
import pytest
import respx

from autessa.approvals import Approvals, AsyncApprovals, AutessaTimeoutError

BASE = "https://api.test"


def _decision(value, by=None):
    out = {"approvalId": "apr_1", "decision": value}
    if by:
        out.update({"by": by, "at": "2026-11-04T10:00:00Z"})
    return httpx.Response(200, json={"output": out, "isError": False})


@respx.mock
def test_request_and_wait(opts, sleeps):
    req = respx.post(f"{BASE}/clients/agent-tools/request_approval/invoke").mock(
        return_value=httpx.Response(200, json={"output": {"approvalId": "apr_1"}, "isError": False})
    )
    get = respx.post(f"{BASE}/clients/agent-tools/get_approval/invoke").mock(
        side_effect=[_decision("PENDING"), _decision("PENDING"), _decision("APPROVED", "Supervisor")]
    )
    approvals = Approvals(**opts)
    ask = approvals.request("Refund $120 to order 1042?", details="Customer says the box arrived damaged.", approvers=["Supervisors"], timeout=900)
    assert ask.approval_id == "apr_1"
    assert json.loads(req.calls.last.request.content)["input"] == {
        "title": "Refund $120 to order 1042?",
        "details": "Customer says the box arrived damaged.",
        "approvers": ["Supervisors"],
        "timeoutSec": 900,
    }
    decision = approvals.wait("apr_1")
    assert decision.decision == "APPROVED" and decision.by == "Supervisor"
    assert get.call_count == 3 and json.loads(get.calls.last.request.content)["input"] == {"approvalId": "apr_1"}
    assert len(sleeps) == 2


@respx.mock
def test_denied_and_expired_end_the_wait(opts):
    respx.post(f"{BASE}/clients/agent-tools/get_approval/invoke").mock(side_effect=[_decision("DENIED"), _decision("EXPIRED")])
    a = Approvals(**opts)
    assert a.wait("apr_1").decision == "DENIED"
    assert a.get("apr_1").decision == "EXPIRED"


@respx.mock
def test_wait_timeout(opts):
    respx.post(f"{BASE}/clients/agent-tools/get_approval/invoke").mock(return_value=_decision("PENDING"))
    with pytest.raises(AutessaTimeoutError):
        Approvals(**opts).wait("apr_1", timeout=1, interval=5)


@respx.mock
async def test_async_approvals(opts):
    respx.post(f"{BASE}/clients/agent-tools/request_approval/invoke").mock(return_value=httpx.Response(200, json={"output": {"approvalId": "apr_2"}}))
    respx.post(f"{BASE}/clients/agent-tools/get_approval/invoke").mock(side_effect=[_decision("PENDING"), _decision("APPROVED")])
    async with AsyncApprovals(**opts) as a:
        ask = await a.request("Ship it?")
        assert ask.approval_id == "apr_2"
        assert (await a.wait("apr_1", interval=0.01)).decision == "APPROVED"


@respx.mock
def test_approvals_is_not_an_agent_tools_list(opts):
    from autessa.core import AgentTools

    approvals = Approvals(**opts)
    assert not hasattr(approvals, "list") and not hasattr(approvals, "run")
    assert isinstance(approvals.tools, AgentTools) and approvals.tools.client is approvals.client
    respx.get(f"{BASE}/clients/agent-tools").mock(return_value=httpx.Response(200, json={"tools": [{"name": "get_approval", "description": "d", "inputSchema": {}, "source": "BUILTIN"}]}))
    assert [t.name for t in approvals.tools.list()] == ["get_approval"]
    assert "(approvals)" in respx.calls.last.request.headers["User-Agent"]


@respx.mock
def test_request_and_wait_in_one_call(opts):
    req = respx.post(f"{BASE}/clients/agent-tools/request_approval/invoke").mock(
        return_value=httpx.Response(200, json={"output": {"approvalId": "apr_1"}, "isError": False})
    )
    respx.post(f"{BASE}/clients/agent-tools/get_approval/invoke").mock(side_effect=[_decision("PENDING"), _decision("APPROVED", "Dana")])
    decision = Approvals(**opts).request_and_wait("Refund?", timeout=900)
    assert (decision.decision, decision.by) == ("APPROVED", "Dana")
    assert json.loads(req.calls.last.request.content)["input"] == {"title": "Refund?", "timeoutSec": 900}


@respx.mock
async def test_async_request_and_wait(opts):
    respx.post(f"{BASE}/clients/agent-tools/request_approval/invoke").mock(
        return_value=httpx.Response(200, json={"output": {"approvalId": "apr_1"}, "isError": False})
    )
    respx.post(f"{BASE}/clients/agent-tools/get_approval/invoke").mock(return_value=_decision("DENIED"))
    async with AsyncApprovals(**opts) as a:
        assert (await a.request_and_wait("Refund?")).decision == "DENIED"
