# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
import json

import httpx
import pytest
import respx

from autessa.agents import AgentError, Agents, AsyncAgents, Upload
from autessa.core import ConfigError, ValidationError

BASE = "https://api.test"
A = "agt_7Qk2"


def _reply(text, **extra):
    return httpx.Response(200, json={"output": [{"outputType": "TEXT", "content": text}], "agentName": "Helper", **extra})


def _body(route, i=-1):
    return json.loads(route.calls[i].request.content)


@respx.mock
def test_start_creates_then_sends(opts):
    create = respx.post(f"{BASE}/clients/agents/execute-create").mock(return_value=httpx.Response(200, json={"conversationId": "c1"}))
    execute = respx.post(f"{BASE}/clients/agents/execute").mock(return_value=_reply("Order A1 shipped."))
    reply = Agents(**opts).start(A, "Where is order A1?", external_id="ticket-9", metadata={"channel": "web"})
    assert reply.conversation_id == "c1" and reply.reply == "Order A1 shipped." and reply.agent_name == "Helper"
    assert create.calls.last.request.url.params["resourceId"] == A
    assert _body(create) == {"agentId": A}
    assert execute.calls.last.request.url.params["resourceId"] == A
    assert _body(execute) == {
        "agentId": A, "conversationId": "c1", "input": [{"inputType": "TEXT", "content": "Where is order A1?"}],
        "environmentVariables": {"channel": "web", "externalId": "ticket-9"},
    }
    assert execute.calls.last.request.headers["User-Agent"].endswith("(agents)")


@respx.mock
def test_send_remembers_the_agent_and_joins_text_parts(opts):
    respx.post(f"{BASE}/clients/agents/execute-create").mock(return_value=httpx.Response(200, json={"conversationId": "c1"}))
    execute = respx.post(f"{BASE}/clients/agents/execute").mock(
        return_value=httpx.Response(200, json={"output": [
            {"outputType": "TEXT", "content": "One."}, {"outputType": "AUDIO", "base64Audio": "AAAA"},
            {"outputType": "TEXT", "content": "Two."}]})
    )
    agents = Agents(**opts)
    agents.start(A, "hi")
    assert agents.send("c1", "more", prompt_variables={"tier": "gold"}).reply == "One.\nTwo."
    assert _body(execute)["promptTemplateVariables"] == {"tier": "gold"}
    with pytest.raises(ConfigError, match="agent_id"):
        agents.send("unknown", "hi")
    assert agents.send("other", "hi", agent_id="agt_2").conversation_id == "other"
    assert execute.calls.last.request.url.params["resourceId"] == "agt_2"


@respx.mock
def test_what_the_firewall_did_and_every_way_to_verify(opts):
    respx.post(f"{BASE}/clients/agents/execute").mock(return_value=_reply(
        "Sorry.",
        firewall={"messageBlocked": True, "waitingForApproval": [{"eventId": "ev_1", "toolName": "refund", "since": "now"}]},
        authChallengeRequest={"challengeId": "ch_1", "methods": ["WORD_OF_THE_DAY", "BY_LETTER"], "prompt": "Your word?"},
    ))
    reply = Agents(**opts).send("c1", "hi", agent_id=A)
    assert reply.firewall.message_blocked and reply.firewall.waiting_for_approval[0].tool_name == "refund"
    assert reply.auth_challenge_request.methods == ["WORD_OF_THE_DAY", "BY_LETTER"]


@respx.mock
def test_conversation_calls(opts):
    respx.post(f"{BASE}/clients/agents/execute-create").mock(return_value=httpx.Response(200, json={"conversationId": "c1"}))
    respx.post(f"{BASE}/clients/agents/execute").mock(return_value=_reply("hello"))
    get = respx.post(f"{BASE}/clients/agents/conversation").mock(
        return_value=httpx.Response(200, json={"conversation": {"conversationId": "c1", "channel": "API"}}))
    status = respx.post(f"{BASE}/clients/agents/conversation-status").mock(
        return_value=httpx.Response(200, json={"conversationId": "c1", "status": "IN_PROGRESS"}))
    revive = respx.post(f"{BASE}/clients/agents/revive-conversation").mock(
        return_value=httpx.Response(200, json={"conversationId": "c1", "status": "IN_PROGRESS"}))
    close = respx.post(f"{BASE}/clients/agents/execute-close").mock(return_value=httpx.Response(200, json={}))
    with Agents(**opts).conversation(A) as c:
        assert c.id == "c1"
        assert c.send("hi").reply == "hello"
        assert c.get().conversation.channel == "API"
        assert c.status() == "IN_PROGRESS"
        assert c.revive().status == "IN_PROGRESS"
    for route in (get, status, revive, close):
        assert _body(route) == {"agentId": A, "conversationId": "c1"}
        assert route.calls.last.request.url.params["resourceId"] == A
    assert close.call_count == 1


@respx.mock
def test_errors_in_a_200_raise(opts):
    respx.post(f"{BASE}/clients/agents/execute").mock(return_value=httpx.Response(200, json={"errors": ["Agent is disabled"]}))
    with pytest.raises(AgentError, match="Agent is disabled") as exc:
        Agents(**opts).send("c1", "hi", agent_id=A)
    assert exc.value.code == "AGENT_ERROR"
    with pytest.raises(ValidationError):
        Agents(**opts).send("c1", "  ", agent_id=A)


@respx.mock
def test_uploads_put_with_the_expected_content_type(opts, tmp_path):
    link = respx.post(f"{BASE}/clients/agents/generate-file-upload-link").mock(
        return_value=httpx.Response(200, json={"uploadUrl": "https://files.example.test/up?sig=1", "s3Uri": "s3://b/k.pdf",
                                               "mimeType": "application/pdf"}))
    image_link = respx.post(f"{BASE}/clients/agents/generate-image-upload-link").mock(
        return_value=httpx.Response(200, json={"uploadUrl": "https://files.example.test/img?sig=2", "s3Uri": "s3://b/i.png"}))
    audio_link = respx.post(f"{BASE}/clients/agents/generate-audio-upload-link").mock(
        return_value=httpx.Response(200, json={"uploadUrl": "https://files.example.test/aud?sig=3", "s3Uri": "s3://b/a.wav"}))
    put = respx.put(url__startswith="https://files.example.test/").mock(return_value=httpx.Response(200))
    execute = respx.post(f"{BASE}/clients/agents/execute").mock(return_value=_reply("Got it."))
    doc = tmp_path / "claim.pdf"
    doc.write_bytes(b"%PDF-1.4 synthetic")
    agents = Agents(**opts)

    up = agents.upload_file(A, doc)
    assert up == Upload("FILE", "s3://b/k.pdf", "application/pdf", file_name="claim.pdf")
    assert _body(link) == {"fileExtension": "pdf"} and link.calls.last.request.url.params["resourceId"] == A
    assert put.calls[0].request.headers["Content-Type"] == "application/pdf"
    assert "Authorization" not in put.calls[0].request.headers
    assert put.calls[0].request.url.params["sig"] == "1"

    img = agents.upload_image(A, b"\x89PNG synthetic", extension="PNG")
    assert _body(image_link) == {"fileExtension": "png"}
    assert put.calls[1].request.headers["Content-Type"] == "image/png"

    audio = agents.upload_audio(A, b"RIFF synthetic", sample_rate=16000)
    assert audio_link.calls.last.request.url.params["resourceId"] == A
    assert put.calls[2].request.headers["Content-Type"] == "audio/wav"

    agents.send("c1", "Read these.", agent_id=A, attachments=[up, img, audio])
    inputs = _body(execute)["input"]
    assert inputs[1] == {"inputType": "FILE", "s3Uri": "s3://b/k.pdf", "mimeType": "application/pdf", "fileName": "claim.pdf"}
    assert inputs[2] == {"inputType": "IMAGE", "s3Uri": "s3://b/i.png", "mimeType": "image/png"}
    assert inputs[3]["audioFormat"]["sampleRate"] == 16000

    with pytest.raises(ValidationError, match="extension"):
        agents.upload_file(A, b"no name")


@respx.mock
async def test_async_agents(opts):
    respx.post(f"{BASE}/clients/agents/execute-create").mock(return_value=httpx.Response(200, json={"conversationId": "c9"}))
    respx.post(f"{BASE}/clients/agents/execute").mock(return_value=_reply("async hello"))
    close = respx.post(f"{BASE}/clients/agents/execute-close").mock(return_value=httpx.Response(200, json={}))
    status = respx.post(f"{BASE}/clients/agents/conversation-status").mock(
        return_value=httpx.Response(200, json={"status": "CLOSED"}))
    async with AsyncAgents(**opts) as agents:
        first = await agents.start(A, "hi")
        assert first.reply == "async hello" and first.conversation_id == "c9"
        async with await agents.conversation(A) as c:
            assert (await c.send("again")).reply == "async hello"
        assert await agents.status("c9") == "CLOSED"
    assert close.call_count == 1 and status.call_count == 1


WHO = {"agentId": A, "subjectId": "customer-42"}


@respx.mock
def test_who_uses_the_agent_is_said_when_the_conversation_starts_and_only_then(opts):
    create = respx.post(f"{BASE}/clients/agents/execute-create").mock(return_value=httpx.Response(200, json={"conversationId": "c1"}))
    execute = respx.post(f"{BASE}/clients/agents/execute").mock(return_value=_reply("ok"))
    agents = Agents(**opts)
    agents.start(A, "hi", subject_id="customer-42", external_id="ticket-9")
    agents.create(A, subject_id="customer-42")
    agents.conversation(A, subject_id="customer-42")
    agents.create(A)
    agents.start(A, "hi", subject_id=None)
    assert [_body(create, i) for i in range(5)] == [WHO, WHO, WHO, {"agentId": A}, {"agentId": A}]
    assert "subjectId" not in _body(execute, 0) and _body(execute, 0)["environmentVariables"] == {"externalId": "ticket-9"}


@respx.mock
async def test_async_who_uses_the_agent(opts):
    create = respx.post(f"{BASE}/clients/agents/execute-create").mock(return_value=httpx.Response(200, json={"conversationId": "c1"}))
    respx.post(f"{BASE}/clients/agents/execute").mock(return_value=_reply("ok"))
    async with AsyncAgents(**opts) as agents:
        await agents.start(A, "hi", subject_id="customer-42")
        await agents.create(A, subject_id="customer-42")
        await agents.conversation(A, subject_id="customer-42")
        await agents.start(A, "hi")
    assert [_body(create, i) for i in range(4)] == [WHO, WHO, WHO, {"agentId": A}]


@respx.mock
def test_conversation_sends_your_id_once_and_turn_options(opts):
    respx.post(f"{BASE}/clients/agents/execute-create").mock(return_value=httpx.Response(200, json={"conversationId": "c1"}))
    execute = respx.post(f"{BASE}/clients/agents/execute").mock(return_value=_reply("ok"))
    c = Agents(**opts).conversation(A, external_id="ticket-9", metadata={"vip": True})
    c.send("one", environment_variables={"region": "west"}, output_mode="TEXT", prompt_variables={"tone": "brief"})
    c.send("two")
    assert _body(execute, 0)["environmentVariables"] == {"vip": "true", "externalId": "ticket-9", "region": "west"}
    assert _body(execute, 0)["executionOutputMode"] == "TEXT"
    assert _body(execute, 0)["promptTemplateVariables"] == {"tone": "brief"}
    assert "environmentVariables" not in _body(execute, 1) and "executionOutputMode" not in _body(execute, 1)


@respx.mock
async def test_async_conversation_sends_your_id(opts):
    respx.post(f"{BASE}/clients/agents/execute-create").mock(return_value=httpx.Response(200, json={"conversationId": "c1"}))
    execute = respx.post(f"{BASE}/clients/agents/execute").mock(return_value=_reply("ok"))
    async with AsyncAgents(**opts) as agents:
        await agents.start(A, "hi", external_id="ticket-9", output_mode="TEXT")
    assert _body(execute)["environmentVariables"] == {"externalId": "ticket-9"}
    assert _body(execute)["executionOutputMode"] == "TEXT"
