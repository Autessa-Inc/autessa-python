# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
import traceback

import httpx
import pytest
import respx

from autessa.core import (
    EXTRA_HEADERS_ENV,
    AsyncAutessaClient,
    AutessaClient,
    ConfigError,
    extra_headers_from_env,
    merge_headers,
)

BASE = "https://api.test"

#: Same cases in the JavaScript and Java SDKs.
REFUSED = [
    "secret",
    '["secret"]',
    '"secret"',
    "null",
    '{"X-A": "secret"',
    '{"X A": "secret"}',
    '{"X-A\\r\\nX-B": "secret"}',
    '{"": "secret"}',
    '{"X-A": "secret\\r\\nAuthorization: x"}',
    '{"X-A": "secret\\n"}',
    '{"X-A": "secr\\u0000et"}',
    '{"X-A": " secret"}',
    '{"X-A": ""}',
    '{"X-A": ["secret"]}',
    '{"X-A": 1}',
    '{"X-A": "secr\\u00e9t"}',
    '{"X-A": "secret", "x-a": "secret"}',
    '{"authorization": "secret"}',
    '{"Proxy-Authorization": "secret"}',
    '{"Host": "secret"}',
    '{"Content-Type": "secret"}',
    '{"Content-Length": "secret"}',
    '{"Transfer-Encoding": "secret"}',
    '{"Idempotency-Key": "secret"}',
    '{"X-Autessa-Api-Key": "secret"}',
    '{"Sec-WebSocket-Key": "secret"}',
]


def test_reads_a_json_object_of_names_to_values():
    assert extra_headers_from_env({}) == {}
    assert extra_headers_from_env({EXTRA_HEADERS_ENV: "  "}) == {}
    assert extra_headers_from_env({EXTRA_HEADERS_ENV: '{"X-Example": "a b", "x-two": "2"}'}) == {
        "X-Example": "a b",
        "x-two": "2",
    }


@pytest.mark.parametrize("text", REFUSED)
def test_refuses_without_showing_the_value(monkeypatch, text):
    monkeypatch.setenv(EXTRA_HEADERS_ENV, text)
    with pytest.raises(ConfigError) as exc:
        AutessaClient("k:s")
    assert exc.value.code == "INVALID_HEADERS"
    assert EXTRA_HEADERS_ENV in str(exc.value)
    assert "secr" not in str(exc.value)
    chained = exc.value.__context__ or exc.value.__cause__
    assert "secr" not in "".join(traceback.format_exception_only(chained) if chained else [])


@pytest.mark.parametrize("headers", [{"Authorization": "secret"}, {"X-A": "secret\r\nX-B: 1"}])
def test_the_option_is_checked_the_same_way(headers):
    with pytest.raises(ConfigError) as exc:
        AutessaClient("k:s", headers=headers)
    assert "The headers option" in str(exc.value) and "secret" not in str(exc.value)


@respx.mock
def test_sent_on_every_request_and_retry_option_over_env_and_the_key_stays(monkeypatch):
    monkeypatch.setenv(EXTRA_HEADERS_ENV, '{"X-Example": "env", "X-Env": "1"}')
    route = respx.route(host="api.test").mock(
        side_effect=[httpx.Response(503), httpx.Response(200, json={}), httpx.Response(200, json={})]
    )
    c = AutessaClient("k:s", base_url=BASE, headers={"x-example": "option"}, backoff_base=0)
    c.request("GET", "/clients/a")
    c.request("POST", "/clients/b", json={}, headers={"X-EXAMPLE": "request"})
    sent = [call.request.headers for call in route.calls]
    assert [h.get_list("x-example") for h in sent] == [["option"], ["option"], ["request"]]
    assert all(h["x-env"] == "1" and h.get_list("authorization") == ["k:s"] for h in sent)


@respx.mock
async def test_async_sends_them_too(monkeypatch):
    monkeypatch.setenv(EXTRA_HEADERS_ENV, '{"X-Example": "on"}')
    route = respx.get(f"{BASE}/x").mock(return_value=httpx.Response(200, json={}))
    async with AsyncAutessaClient("k:s", base_url=BASE) as c:
        await c.request("GET", "/x")
    assert route.calls.last.request.headers["x-example"] == "on"


@respx.mock
def test_a_storage_link_gets_neither_the_key_nor_the_extra_headers():
    route = respx.put("https://storage.test/file").mock(return_value=httpx.Response(200))
    c = AutessaClient("k:s", base_url=BASE, headers={"X-Example": "on"})
    c.request("PUT", "https://storage.test/file", content=b"x", headers={"Content-Type": "text/plain"}, auth=False)
    sent = route.calls.last.request.headers
    assert "x-example" not in sent and "authorization" not in sent and sent["content-type"] == "text/plain"


def test_merges_by_name_in_any_letter_case():
    assert merge_headers({"X-A": "1", "b": "2"}, {"x-a": "3"}) == {"x-a": "3", "b": "2"}
