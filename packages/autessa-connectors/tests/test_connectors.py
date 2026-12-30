# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
import json

import httpx
import pytest
import respx

from autessa.connectors import AsyncConnectors, AutessaError, Connectors

ROOT = "https://api.test/autessa_poweruser/connectors"
CUSTOM = f"{ROOT}/custom-api"
CONNECTION = {"connectorId": "cn_1", "connectorName": "NinjaOne", "isActive": True, "needsReconnect": False}
SETUP = {"providerId": "p_1", "name": "NinjaOne", "method": "CLIENT_CREDENTIALS", "isOwner": True}


def _ok(body):
    return httpx.Response(200, json=body)


def _body(route):
    return json.loads(route.calls.last.request.content)


@respx.mock
def test_creates_a_setup_shares_it_connects_and_calls_the_service(opts):
    create = respx.post(f"{CUSTOM}/setup-create").mock(return_value=_ok({"provider": SETUP}))
    access = respx.post(f"{CUSTOM}/set-access").mock(return_value=_ok({"applied": True}))
    connect = respx.post(f"{CUSTOM}/connect").mock(return_value=_ok({"connector": CONNECTION}))
    request = respx.post(f"{CUSTOM}/request").mock(return_value=_ok({"status": 200, "headers": {}, "body": '[{"id": 1}]'}))
    connectors = Connectors(**opts)

    setup = connectors.setups.create(name="NinjaOne", method="CLIENT_CREDENTIALS", api_base_url="https://x.example", secret="s")
    connectors.setups.share(setup.provider_id, [{"type": "TEAM", "id": "t_1", "level": "READ"}, {"type": "COMPANY", "level": None}])
    result = connectors.connect(setup.provider_id, name="Main")
    res = connectors.request(result.connection.connector_id, "/v2/devices", query={"pageSize": 5})

    assert result.authorization_url is None and res.ok and res.data() == [{"id": 1}]
    assert _body(create) == {"name": "NinjaOne", "method": "CLIENT_CREDENTIALS", "apiBaseUrl": "https://x.example", "secret": "s"}
    assert _body(access) == {"providerId": "p_1", "mode": "MERGE", "changes": [
        {"principal": {"type": "TEAM", "id": "t_1"}, "level": "READ"}, {"principal": {"type": "COMPANY"}, "level": None}]}
    assert _body(connect) == {"providerId": "p_1", "connectorName": "Main"}
    assert _body(request) == {"connectorId": "cn_1", "method": "GET", "path": "/v2/devices", "query": {"pageSize": 5}}


@respx.mock
def test_gives_back_the_services_own_error_and_never_sends_twice(opts):
    route = respx.post(f"{CUSTOM}/request").mock(side_effect=[
        _ok({"status": 404, "headers": {}, "body": "nope"}), httpx.Response(502, json={"errors": ["No answer."]})])
    connectors = Connectors(**opts)
    res = connectors.request("cn_1", "/x")
    assert (res.ok, res.status, res.body) == (False, 404, "nope")
    with pytest.raises(AutessaError):
        connectors.request("cn_1", "/orders", method="POST", json={"assignee": None})
    assert route.call_count == 2
    assert _body(route)["body"] == {"assignee": None}


@respx.mock
def test_sends_files_and_forms_and_gives_a_file_back(opts):
    route = respx.post(f"{CUSTOM}/request").mock(side_effect=[
        _ok({"status": 200, "headers": {}, "body": "AAH/", "bodyEncoding": "base64"}), _ok({"status": 200, "body": "ok"})])
    connectors = Connectors(**opts)
    res = connectors.request("cn_1", "/files", method="POST", file=b"\x00\x01\xff", binary=True)
    assert res.content == b"\x00\x01\xff"
    assert _body(route) == {"connectorId": "cn_1", "method": "POST", "path": "/files", "bodyBase64": "AAH/",
                            "responseEncoding": "base64"}
    form = [{"name": "note", "value": "hi"}, {"name": "doc", "file_name": "a.txt", "content": b"hello"}]
    connectors.request("cn_1", "/upload", method="POST", form=form)
    assert _body(route)["form"] == [{"name": "note", "value": "hi"},
                                    {"name": "doc", "fileName": "a.txt", "contentBase64": "aGVsbG8="}]


@respx.mock
def test_connects_with_the_persons_own_key(opts):
    connect = respx.post(f"{CUSTOM}/connect").mock(return_value=_ok({"connector": CONNECTION}))
    again = respx.post(f"{CUSTOM}/reconnect").mock(return_value=_ok({"connector": CONNECTION}))
    connectors = Connectors(**opts)
    connectors.connect("p_1", client_id="me", secret="mine")
    connectors.reconnect("cn_1", secret="new")
    assert _body(connect) == {"providerId": "p_1", "clientId": "me", "secret": "mine"}
    assert _body(again) == {"connectorId": "cn_1", "secret": "new"}


@respx.mock
def test_lists_reads_and_deletes_with_the_connector_type(opts):
    every = respx.post(f"{ROOT}/all").mock(return_value=_ok({"connectors": [CONNECTION]}))
    get = respx.post(f"{ROOT}/get").mock(return_value=_ok({"connector": CONNECTION}))
    delete = respx.post(f"{ROOT}/delete").mock(return_value=_ok({"message": "ok"}))
    connectors = Connectors(**opts)
    assert connectors.list()[0].connector_id == connectors.get(" cn_1 ").connector_id == "cn_1"
    connectors.delete("cn_1")
    assert _body(every) == {"connectorType": "CUSTOM_API"}
    assert _body(get) == _body(delete) == {"connectorType": "CUSTOM_API", "connectorId": "cn_1"}


def test_refuses_a_missing_id_and_an_unknown_setting(opts):
    connectors = Connectors(**opts)
    with pytest.raises(ValueError, match="connector_id is required"):
        connectors.request(" ")
    with pytest.raises(TypeError, match="tokenUrl"):
        connectors.setups.create(name="x", method="API_KEY", tokenUrl="https://x.example")


@respx.mock
async def test_async_has_the_same_calls(opts):
    respx.post(f"{CUSTOM}/connect").mock(return_value=_ok({"authorizationUrl": "https://login.example.com"}))
    respx.post(f"{CUSTOM}/setup-list").mock(return_value=_ok({"providers": [SETUP], "redirectUrl": "https://api.test/cb"}))
    async with AsyncConnectors(**opts) as connectors:
        result = await connectors.connect("p_1")
        assert (result.authorization_url, result.connection) == ("https://login.example.com", None)
        assert (await connectors.setups.list())[0].is_owner
        assert await connectors.setups.redirect_url() == "https://api.test/cb"


def test_sync_and_async_match():
    def names(cls):
        return {n for n in vars(cls) if not n.startswith("_")}

    assert names(Connectors) == names(AsyncConnectors)
    assert names(type(Connectors(api_key="k:s").setups)) == names(type(AsyncConnectors(api_key="k:s").setups))
