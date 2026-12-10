# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
import json

import httpx
import respx

from autessa.core import AsyncAutessaClient, AutessaClient
from autessa.core.pagination import AFTER, CURSOR, DRIVE, PAGE, TABLE

BASE = "https://api.test"


@respx.mock
def test_cursor_style(opts):
    route = respx.get(f"{BASE}/clients/phone/numbers").mock(
        side_effect=[
            httpx.Response(200, json={"items": [{"n": 1}, {"n": 2}], "nextCursor": "c2"}),
            httpx.Response(200, json={"items": [{"n": 3}], "nextCursor": None}),
        ]
    )
    items = list(AutessaClient(**opts).paginate("GET", "/clients/phone/numbers", style=CURSOR, page_size=2))
    assert [i["n"] for i in items] == [1, 2, 3]
    assert "cursor" not in route.calls[0].request.url.params
    assert route.calls[1].request.url.params["cursor"] == "c2"
    assert route.calls[0].request.url.params["limit"] == "2"


@respx.mock
def test_after_style_with_jobs_key(opts):
    route = respx.get(f"{BASE}/clients/call-redaction/jobs").mock(
        side_effect=[
            httpx.Response(200, json={"jobs": [{"jobId": "j1"}], "next": "j1"}),
            httpx.Response(200, json={"jobs": [{"jobId": "j2"}], "next": None}),
        ]
    )
    items = list(AutessaClient(**opts).paginate("GET", "/clients/call-redaction/jobs", style=AFTER, items_key="jobs"))
    assert [i["jobId"] for i in items] == ["j1", "j2"]
    assert route.calls[1].request.url.params["after"] == "j1"


@respx.mock
def test_page_style_zero_based(opts):
    route = respx.get(f"{BASE}/clients/evaluations/jobs").mock(
        side_effect=[
            httpx.Response(200, json={"jobs": [{"jobId": "a"}, {"jobId": "b"}], "page": 0, "pageSize": 2, "totalCount": 3}),
            httpx.Response(200, json={"jobs": [{"jobId": "c"}], "page": 1, "pageSize": 2, "totalCount": 3}),
        ]
    )
    items = list(AutessaClient(**opts).paginate("GET", "/clients/evaluations/jobs", style=PAGE, items_key="jobs", page_size=2))
    assert [i["jobId"] for i in items] == ["a", "b", "c"]
    assert "page" not in route.calls[0].request.url.params
    assert route.calls[1].request.url.params["page"] == "1"
    assert route.call_count == 2


@respx.mock
def test_table_style_cursor_in_body_and_has_more(opts):
    route = respx.post(f"{BASE}/clients/autessadb/query").mock(
        side_effect=[
            httpx.Response(200, json={"rows": [{"id": 1}], "nextCursor": "n1", "hasMore": True}),
            httpx.Response(200, json={"rows": [{"id": 2}], "nextCursor": "n2", "hasMore": False}),
        ]
    )
    rows = list(
        AutessaClient(**opts).paginate(
            "POST", "/clients/autessadb/query", style=TABLE, items_key="rows", json={"tableId": "t"}, page_size=1
        )
    )
    assert [r["id"] for r in rows] == [1, 2]
    second = json.loads(route.calls[1].request.content)
    assert second == {"tableId": "t", "pageSize": 1, "cursor": "n1"}
    assert route.calls[1].request.url.params["resourceId"] == "t"


@respx.mock
def test_limit_stops_early(opts):
    route = respx.post(f"{BASE}/clients/autessadb-drive/find").mock(
        return_value=httpx.Response(200, json={"items": [{"i": 1}, {"i": 2}, {"i": 3}], "nextCursor": "more", "hasMore": True})
    )
    items = list(
        AutessaClient(**opts).paginate("POST", "/clients/autessadb-drive/find", style=DRIVE, json={"tableId": "d"}, limit=2)
    )
    assert len(items) == 2 and route.call_count == 1


@respx.mock
def test_same_cursor_twice_stops(opts):
    respx.get(f"{BASE}/x").mock(return_value=httpx.Response(200, json={"items": [{"a": 1}], "nextCursor": "same"}))
    # first page has no cursor in state, the second returns the same cursor: stop
    items = list(AutessaClient(**opts).paginate("GET", "/x", style=CURSOR))
    assert len(items) == 2


@respx.mock
async def test_async_paginate(opts):
    respx.get(f"{BASE}/clients/call-redaction/review").mock(
        side_effect=[
            httpx.Response(200, json={"items": [{"itemId": "i1"}], "next": "i1"}),
            httpx.Response(200, json={"items": [{"itemId": "i2"}], "next": None}),
        ]
    )
    async with AsyncAutessaClient(**opts) as c:
        got = [i["itemId"] async for i in c.paginate("GET", "/clients/call-redaction/review", style=AFTER)]
    assert got == ["i1", "i2"]
