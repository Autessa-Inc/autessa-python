# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
import json

import httpx
import pytest
import respx

from autessa.messaging import AgentToolError, AsyncMessaging, Messaging

BASE = "https://api.test"


@respx.mock
def test_send_sms(opts):
    route = respx.post(f"{BASE}/clients/agent-tools/send_sms/invoke").mock(
        return_value=httpx.Response(200, json={"output": {"messageId": "msg_1", "status": "QUEUED"}, "isError": False})
    )
    out = Messaging(**opts).send_sms("+15555550123", "Your order has shipped.", from_="+15555550100", session_id="s1")
    assert out == {"messageId": "msg_1", "status": "QUEUED"}
    assert json.loads(route.calls.last.request.content) == {
        "input": {"to": "+15555550123", "body": "Your order has shipped.", "from": "+15555550100"},
        "sessionId": "s1",
    }
    assert route.calls.last.request.headers["User-Agent"].endswith("(messaging)")


@respx.mock
def test_send_email_with_several_recipients(opts):
    route = respx.post(f"{BASE}/clients/agent-tools/send_email/invoke").mock(return_value=httpx.Response(200, json={"output": {"ok": True}}))
    Messaging(**opts).send_email(["a@example.com", "b@example.com"], "Receipt", "<p>Thanks</p>", html=True)
    assert json.loads(route.calls.last.request.content)["input"] == {
        "to": "a@example.com, b@example.com", "subject": "Receipt", "body": "<p>Thanks</p>", "html": True,
    }


@respx.mock
def test_tool_error_raises(opts):
    respx.post(f"{BASE}/clients/agent-tools/send_sms/invoke").mock(return_value=httpx.Response(200, json={"output": "Number is not allowed.", "isError": True}))
    with pytest.raises(AgentToolError, match="Number is not allowed"):
        Messaging(**opts).send_sms("+15555550123", "hi")


@respx.mock
async def test_async_messaging(opts):
    respx.post(f"{BASE}/clients/agent-tools/send_sms/invoke").mock(return_value=httpx.Response(200, json={"output": {"ok": 1}}))
    respx.post(f"{BASE}/clients/agent-tools/send_email/invoke").mock(return_value=httpx.Response(200, json={"output": {"ok": 2}}))
    async with AsyncMessaging(**opts) as m:
        assert await m.send_sms("+15555550123", "hi") == {"ok": 1}
        assert await m.send_email("a@example.com", "s", "b") == {"ok": 2}


def test_messaging_reaches_other_tools_through_tools(opts):
    from autessa.core import AgentTools

    messaging = Messaging(**opts)
    assert not hasattr(messaging, "list") and isinstance(messaging.tools, AgentTools)
    assert messaging.tools.client is messaging.client
