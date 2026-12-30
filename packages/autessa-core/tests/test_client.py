# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
import json
import threading
import time
import uuid

import httpx
import pytest
import respx

from autessa.core import (
    AsyncAutessaClient,
    AutessaClient,
    AutessaConnectionError,
    ConfigError,
    RateLimitError,
    ServerError,
    __version__,
    path,
)
from autessa.core.models import VerificationSettings

BASE = "https://api.test"


def test_no_key_is_a_clear_error():
    with pytest.raises(ConfigError) as exc:
        AutessaClient()
    assert "AUTESSA_API_KEY" in str(exc.value)


def test_key_and_base_url_from_env(monkeypatch):
    monkeypatch.setenv("AUTESSA_API_KEY", "kid:sec")
    monkeypatch.setenv("AUTESSA_BASE_URL", "https://example.test/")
    c = AutessaClient()
    assert c.api_key == "kid:sec"
    assert c.base_url == "https://example.test"


def test_default_base_url():
    assert AutessaClient("k:s").base_url == "https://api.autessa.com"


@respx.mock
def test_auth_header_has_no_bearer_and_user_agent(opts):
    route = respx.get(f"{BASE}/clients/aaf/events").mock(return_value=httpx.Response(200, json={"events": []}))
    AutessaClient(**opts, feature="firewall").request("GET", "/clients/aaf/events")
    req = route.calls.last.request
    assert req.headers["Authorization"] == "kid_test:secret_test"
    assert req.headers["User-Agent"] == f"autessa-python/{__version__} (firewall)"
    assert "Idempotency-Key" not in req.headers
    assert "@" not in req.headers["User-Agent"]


@respx.mock
def test_post_gets_uuid_idempotency_key(opts):
    route = respx.post(f"{BASE}/clients/aaf/inspect").mock(return_value=httpx.Response(200, json={}))
    AutessaClient(**opts).request("POST", "/clients/aaf/inspect", json={"a": 1, "b": None})
    req = route.calls.last.request
    uuid.UUID(req.headers["Idempotency-Key"], version=4)
    assert json.loads(req.content) == {"a": 1}  # None values are not sent


@respx.mock
def test_resource_id_is_added_from_table_or_agent_id(opts):
    t = respx.post(f"{BASE}/clients/autessadb/query").mock(return_value=httpx.Response(200, json={}))
    a = respx.post(f"{BASE}/clients/agents/execute").mock(return_value=httpx.Response(200, json={}))
    d = respx.post(f"{BASE}/clients/autessadb-drive/read").mock(return_value=httpx.Response(200, json={}))
    c = AutessaClient(**opts)
    c.request("POST", "/clients/autessadb/query", json={"tableId": "tbl1"})
    c.request("POST", "/clients/agents/execute", json={"agentId": "ag1"})
    c.request("POST", "/clients/autessadb-drive/read", json={"tableId": "drv1"})
    assert t.calls.last.request.url.params["resourceId"] == "tbl1"
    assert a.calls.last.request.url.params["resourceId"] == "ag1"
    assert d.calls.last.request.url.params["resourceId"] == "drv1"


@respx.mock
def test_resource_id_not_added_elsewhere(opts):
    r = respx.post(f"{BASE}/clients/aaf/inspect").mock(return_value=httpx.Response(200, json={}))
    AutessaClient(**opts).request("POST", "/clients/aaf/inspect", json={"tableId": "x"})
    assert "resourceId" not in r.calls.last.request.url.params


@respx.mock
def test_retries_429_and_honors_retry_after(opts, sleeps):
    route = respx.get(f"{BASE}/x").mock(
        side_effect=[
            httpx.Response(429, headers={"Retry-After": "3"}, json={"errors": ["slow down"]}),
            httpx.Response(200, json={"ok": True}),
        ]
    )
    assert AutessaClient(**opts).request("GET", "/x") == {"ok": True}
    assert route.call_count == 2
    assert sleeps == [3.0]


@respx.mock
@pytest.mark.parametrize("status", [502, 503, 504])
def test_retries_gateway_errors_with_backoff(opts, sleeps, status):
    route = respx.get(f"{BASE}/x").mock(
        side_effect=[httpx.Response(status), httpx.Response(status), httpx.Response(200, json={})]
    )
    AutessaClient(**opts).request("GET", "/x")
    assert route.call_count == 3
    assert len(sleeps) == 2
    assert 0.25 <= sleeps[0] <= 0.5 and 0.5 <= sleeps[1] <= 1.0  # exponential, with jitter


@respx.mock
def test_gives_up_after_max_attempts(opts):
    route = respx.get(f"{BASE}/x").mock(return_value=httpx.Response(503, json={"errors": ["busy"]}))
    with pytest.raises(ServerError) as exc:
        AutessaClient(**opts, max_attempts=5).request("GET", "/x")
    assert route.call_count == 5
    assert exc.value.status == 503


@respx.mock
@pytest.mark.parametrize("kind", ["sync", "async"])
async def test_total_timeout_covers_every_try_and_the_waits_between_them(kind):
    tries = []

    def silent(request):
        wait = request.extensions["timeout"]["read"]
        tries.append(wait)
        threading.Event().wait(wait)  # a real wait: time.sleep is a stand-in here
        raise httpx.ReadTimeout("timed out")

    options = dict(api_key="k:s", base_url=BASE, timeout=0.05, max_attempts=100, backoff_base=0.01)
    transport = httpx.MockTransport(silent)
    began = time.monotonic()
    with pytest.raises(AutessaConnectionError):
        if kind == "sync":
            AutessaClient(**options, http_client=httpx.Client(transport=transport)).request("GET", "/x", total_timeout=0.3)
        else:
            client = AsyncAutessaClient(**options, http_client=httpx.AsyncClient(transport=transport))
            await client.request("GET", "/x", total_timeout=0.3)
    assert time.monotonic() - began < 1
    assert len(tries) > 1 and max(tries) <= 0.05


@respx.mock
def test_gives_up_with_the_last_answer_when_there_is_no_time_left_to_wait(opts, sleeps):
    respx.get(f"{BASE}/x").mock(return_value=httpx.Response(503, json={"errors": ["busy"]}, headers={"Retry-After": "20"}))
    with pytest.raises(ServerError, match="busy"):
        AutessaClient(**opts).request("GET", "/x", total_timeout=5)
    assert sleeps == []


@respx.mock
def test_post_with_idempotency_key_is_retried_and_keeps_the_same_key(opts):
    route = respx.post(f"{BASE}/x").mock(side_effect=[httpx.Response(502), httpx.Response(200, json={})])
    AutessaClient(**opts).request("POST", "/x", json={})
    keys = {c.request.headers["Idempotency-Key"] for c in route.calls}
    assert route.call_count == 2 and len(keys) == 1


@respx.mock
def test_post_without_idempotency_key_is_never_retried(opts):
    route = respx.post(f"{BASE}/x").mock(return_value=httpx.Response(503))
    with pytest.raises(ServerError):
        AutessaClient(**opts).request("POST", "/x", json={}, idempotency_key=False)
    assert route.call_count == 1


@respx.mock
def test_400_is_not_retried(opts):
    route = respx.get(f"{BASE}/x").mock(return_value=httpx.Response(400, json={"errors": ["bad"]}))
    with pytest.raises(Exception):
        AutessaClient(**opts).request("GET", "/x")
    assert route.call_count == 1


@respx.mock
def test_network_errors_retry_then_raise_connection_error(opts):
    route = respx.get(f"{BASE}/x").mock(side_effect=httpx.ConnectError("down"))
    with pytest.raises(AutessaConnectionError):
        AutessaClient(**opts, max_attempts=3).request("GET", "/x")
    assert route.call_count == 3


@respx.mock
def test_network_error_then_success(opts):
    respx.get(f"{BASE}/x").mock(side_effect=[httpx.ReadTimeout("slow"), httpx.Response(200, json={"a": 1})])
    assert AutessaClient(**opts).request("GET", "/x") == {"a": 1}


@respx.mock
def test_absolute_urls_and_no_auth(opts):
    r = respx.get("https://files.test/t.json").mock(return_value=httpx.Response(200, json={"t": 1}))
    assert AutessaClient(**opts).request("GET", "https://files.test/t.json", auth=False) == {"t": 1}
    assert "Authorization" not in r.calls.last.request.headers


@respx.mock
def test_binary_and_empty_bodies(opts):
    respx.get(f"{BASE}/pdf").mock(return_value=httpx.Response(200, content=b"%PDF-1.7", headers={"content-type": "application/pdf"}))
    respx.delete(f"{BASE}/gone").mock(return_value=httpx.Response(204))
    c = AutessaClient(**opts)
    assert c.request("GET", "/pdf") == b"%PDF-1.7"
    assert c.request("DELETE", "/gone") == {}


@respx.mock
def test_list_and_bool_query_params(opts):
    r = respx.get(f"{BASE}/x").mock(return_value=httpx.Response(200, json={}))
    AutessaClient(**opts).request("GET", "/x", params={"include": ["builtin", "tenant"], "flag": True, "skip": None})
    params = r.calls.last.request.url.params
    assert params["include"] == "builtin,tenant" and params["flag"] == "true" and "skip" not in params


def test_path_escapes_values():
    assert path("/a/{id}", id="x/y z") == "/a/x%2Fy%20z"


@respx.mock
async def test_async_client_retries_and_raises(opts, sleeps):
    route = respx.get(f"{BASE}/x").mock(
        side_effect=[httpx.Response(429, headers={"Retry-After": "1"}), httpx.Response(429, json={"errors": ["no"]})]
    )
    async with AsyncAutessaClient(**opts, max_attempts=2) as c:
        with pytest.raises(RateLimitError):
            await c.request("GET", "/x")
    assert route.call_count == 2 and sleeps[0] == 1.0


@respx.mock
async def test_async_client_sends_key_and_resource_id(opts):
    r = respx.post(f"{BASE}/clients/autessadb/search").mock(return_value=httpx.Response(200, json={"ok": 1}))
    async with AsyncAutessaClient(**opts) as c:
        assert await c.request("POST", "/clients/autessadb/search", json={"tableId": "t9"}) == {"ok": 1}
    req = r.calls.last.request
    assert req.headers["Authorization"] == "kid_test:secret_test"
    assert req.url.params["resourceId"] == "t9"


@respx.mock
def test_a_firewall_config_nobody_saved_and_words_from_a_newer_server_are_read():
    config = {
        "autessaAgentId": "a1", "settings": {}, "effective": {"status": "OFF"}, "version": 0,
        "companyVerificationMethods": ["AUTHENTICATOR_CODE", "BY_LETTER"], "warnings": [{"code": "NEW_ONE"}], "later": 1,
    }
    respx.post(f"{BASE}/clients/aaf/configs/get").mock(return_value=httpx.Response(200, json={"config": config}))
    client = AutessaClient("k:s", base_url=BASE)
    assert client.request("POST", "/clients/aaf/configs/get", json={"autessaAgentId": "a1"}) == {"config": config}
    settings = VerificationSettings.model_validate({"methods": ["BY_LETTER"], "later": 1})
    assert settings.methods == ["BY_LETTER"]
