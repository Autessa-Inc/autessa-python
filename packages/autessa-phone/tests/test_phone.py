# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
import json

import httpx
import pytest
import respx

from autessa.core import NotFoundError, PermissionDeniedError
from autessa.phone import AsyncPhone, Phone, external_agent_routing, protocol

BASE = "https://api.test"
NUMBER = {"numberId": "num_1", "phoneNumber": "+14155550142", "country": "US", "areaCode": "415"}


def _body(route):
    return json.loads(route.calls.last.request.content)


@respx.mock
def test_setup_assistant_with_external_agent(opts):
    search = respx.post(f"{BASE}/clients/phone/numbers/search").mock(
        return_value=httpx.Response(200, json={"available": [{"phoneNumber": "+14155550142", "areaCode": "415"}]})
    )
    buy = respx.post(f"{BASE}/clients/phone/numbers/purchase").mock(return_value=httpx.Response(200, json=NUMBER))
    number = Phone(**opts).setup_assistant(
        external_agent={"url": "wss://agent.example.com/call", "mode": "TEXT", "firewall_id": "fw_support"}, area_code="415", greeting="Hi!"
    )
    assert number.phone_number == "+14155550142"
    assert _body(search) == {"country": "US", "areaCode": "415", "capabilities": ["VOICE"], "limit": 5}
    assert _body(buy) == {
        "phoneNumber": "+14155550142",
        "routing": {
            "routingType": "EXTERNAL_AGENT",
            "externalAgent": {"url": "wss://agent.example.com/call", "mode": "TEXT", "greeting": "Hi!", "firewallId": "fw_support"},
        },
    }


@respx.mock
def test_setup_assistant_with_agent_and_no_numbers(opts):
    respx.post(f"{BASE}/clients/phone/numbers/search").mock(return_value=httpx.Response(200, json={"available": []}))
    with pytest.raises(NotFoundError, match="area code 212"):
        Phone(**opts).setup_assistant(agent_id="ag_1", area_code="212")


def test_routing_checks(opts):
    p = Phone(**opts)
    with pytest.raises(ValueError):
        p.setup_assistant()
    with pytest.raises(ValueError):
        external_agent_routing("https://not-a-websocket.example.com")


@respx.mock
def test_connect_external_agent_and_list(opts):
    route = respx.post(f"{BASE}/clients/phone/numbers/num_1/routing").mock(return_value=httpx.Response(200, json=NUMBER))
    respx.get(f"{BASE}/clients/phone/numbers").mock(
        side_effect=[httpx.Response(200, json={"items": [NUMBER], "nextCursor": "c"}), httpx.Response(200, json={"items": [{**NUMBER, "numberId": "num_2"}]})]
    )
    p = Phone(**opts)
    p.connect_external_agent("num_1", "wss://agent.example.com/call", redact_after_call=True, auth_secret_name="agent-ws-secret")
    assert _body(route) == {
        "routingType": "EXTERNAL_AGENT",
        "externalAgent": {"url": "wss://agent.example.com/call", "mode": "AUDIO", "authSecretName": "agent-ws-secret", "redactAfterCall": True},
    }
    assert [n.number_id for n in p.list_numbers()] == ["num_1", "num_2"]


@respx.mock
def test_purchase_needs_permission(opts):
    respx.post(f"{BASE}/clients/phone/numbers/purchase").mock(return_value=httpx.Response(403, json={"error": {"code": "FORBIDDEN", "message": "Needs PHONE_MANAGE."}}))
    with pytest.raises(PermissionDeniedError):
        Phone(**opts).purchase_number("+14155550142")


def test_protocol_parse_and_build():
    start = protocol.parse_message('{"event":"start","callId":"call_1","numberId":"num_1","from":"+15555550123","to":"+14155550142","sampleRateHz":8000,"encoding":"mulaw","auth":"s3cret"}')
    assert start["callId"] == "call_1"
    assert protocol.check_auth(start, "s3cret") and not protocol.check_auth(start, "other") and protocol.check_auth(start, None)
    assert protocol.parse_message('{"event":"mark","name":"greeting-done"}')["name"] == "greeting-done"
    media = protocol.parse_message({"event": "media", "seq": 1, "payloadB64": "//8="})
    assert protocol.decode_media(media) == b"\xff\xff"
    for bad in ("not json", '{"event":"nope"}', '{"event":"media"}', "[1]"):
        with pytest.raises(protocol.ProtocolError):
            protocol.parse_message(bad)
    assert json.loads(protocol.media_bytes(b"\xff")) == {"event": "media", "payloadB64": "/w=="}
    assert json.loads(protocol.clear()) == {"event": "clear"}
    assert json.loads(protocol.mark("m1")) == {"event": "mark", "name": "m1"}
    assert json.loads(protocol.transfer("+15555550199")) == {"event": "transfer", "to": "+15555550199"}
    assert json.loads(protocol.hangup()) == {"event": "hangup"}
    assert json.loads(protocol.text("Hello", final=False)) == {"event": "text", "text": "Hello", "final": False}


def test_protocol_transfer_not_allowed_error():
    raw = '{"event":"error","code":"TRANSFER_NOT_ALLOWED","message":"That number is not on the transfer list.","to":"+15555550199"}'
    msg = protocol.parse_message(raw)
    event = protocol.error_event(msg)
    assert isinstance(event, protocol.ErrorEvent)
    assert event.code == protocol.TRANSFER_NOT_ALLOWED and event.transfer_not_allowed
    assert event.message == "That number is not on the transfer list." and event.to == "+15555550199"
    assert protocol.is_transfer_refused(msg)
    assert protocol.error_event({"event": "media", "payloadB64": "//8="}) is None
    other = protocol.error_event(protocol.parse_message({"event": "error", "code": "RATE_LIMITED"}))
    assert other is not None and not other.transfer_not_allowed and "RATE_LIMITED" in other.message
    assert protocol.error_event({"event": "error", "code": "TRANSFER_NOT_ALLOWED"}).message == "The transfer was not allowed."
    with pytest.raises(protocol.ProtocolError):
        protocol.parse_message('{"event":"error"}')


@respx.mock
async def test_async_phone(opts):
    respx.post(f"{BASE}/clients/phone/numbers/search").mock(return_value=httpx.Response(200, json={"available": [{"phoneNumber": "+14155550142"}]}))
    respx.post(f"{BASE}/clients/phone/numbers/purchase").mock(return_value=httpx.Response(200, json=NUMBER))
    respx.post(f"{BASE}/clients/phone/numbers/num_1/routing").mock(return_value=httpx.Response(200, json=NUMBER))
    respx.get(f"{BASE}/clients/phone/numbers").mock(return_value=httpx.Response(200, json={"items": [NUMBER]}))
    async with AsyncPhone(**opts) as p:
        assert (await p.setup_assistant(agent_id="ag_1")).number_id == "num_1"
        assert (await p.connect_external_agent("num_1", "wss://a.example.com")).number_id == "num_1"
        assert [n.number_id async for n in p.list_numbers()] == ["num_1"]


async def test_message_handler_routes_each_event():
    seen = []

    async def on_prompt(m):
        seen.append(("prompt", m["text"]))

    handle = protocol.message_handler(
        on_start=lambda m: seen.append(("start", m["callId"])),
        on_prompt=on_prompt,
        on_transfer_not_allowed=lambda m: seen.append(("refused", m["code"])),
        on_error=lambda m: seen.append(("error", m["code"])),
    )
    assert (await handle('{"event":"start","callId":"c1"}'))["callId"] == "c1"
    await handle({"event": "prompt", "text": "hi"})
    await handle({"event": "error", "code": "TRANSFER_NOT_ALLOWED"})
    await handle({"event": "error", "code": "OTHER"})
    await handle({"event": "dtmf", "digit": "1"})  # no callback: ignored
    assert seen == [("start", "c1"), ("prompt", "hi"), ("refused", "TRANSFER_NOT_ALLOWED"), ("error", "OTHER")]


async def test_a_refused_transfer_goes_to_on_error_without_its_own_callback():
    seen = []
    await protocol.message_handler(on_error=seen.append)({"event": "error", "code": "TRANSFER_NOT_ALLOWED"})
    assert len(seen) == 1
