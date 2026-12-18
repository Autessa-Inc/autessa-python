# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
import json

import httpx
import pytest
import respx

from autessa.core import AuthError
from autessa.rag import AsyncRag, Rag, from_column_value, row_text, to_column_value, where

BASE = "https://api.test"
TABLE_RESULTS = {
    "results": [
        {
            "recordId": 7,
            "score": 0.91,
            "rank": 1,
            "rowData": {
                "answer": {"columnType": "LONG_TEXT", "textValue": "Reset your PIN in Settings > Security."},
                "status": {"columnType": "SINGLE_SELECT", "textValue": "published"},
                "views": {"columnType": "INTEGER", "integerValue": 42},
            },
        },
        {
            "recordId": 8,
            "score": 0.55,
            "rowData": {
                "answer": {"columnType": "LONG_TEXT", "textValue": "Old answer."},
                "status": {"columnType": "SINGLE_SELECT", "textValue": "draft"},
            },
        },
    ]
}


def _body(route):
    return json.loads(route.calls.last.request.content)


@respx.mock
def test_table_search_builds_hits(opts):
    route = respx.post(f"{BASE}/clients/autessadb/search").mock(return_value=httpx.Response(200, json=TABLE_RESULTS))
    result = Rag(**opts).search("reset pin", table="tbl_faq", column="answer", top_k=3, filters={"status": "published"})
    assert route.calls.last.request.url.params["resourceId"] == "tbl_faq"
    assert _body(route) == {"tableId": "tbl_faq", "query": "reset pin", "columnName": "answer", "limit": 3}
    assert len(result.hits) == 1
    hit = result.hits[0]
    assert (hit.id, hit.score, hit.source) == ("7", 0.91, "table:tbl_faq")
    assert hit.text.startswith("Reset your PIN")
    assert hit.metadata == {"status": "published", "views": 42, "rank": 1}


@respx.mock
def test_drive_search_builds_hits(opts):
    route = respx.post(f"{BASE}/clients/autessadb-drive/search").mock(
        return_value=httpx.Response(
            200,
            json={"results": [{"nodeId": "n1", "path": "/Policies/pin.pdf", "page": 2, "score": 0.8, "snippet": "Your PIN can be reset", "source": "semantic"}]},
        )
    )
    result = Rag(**opts).search("reset pin", drive="drv_1", mode="hybrid", glob="*.pdf")
    assert route.calls.last.request.url.params["resourceId"] == "drv_1"
    assert _body(route) == {"tableId": "drv_1", "query": "reset pin", "mode": "hybrid", "glob": "*.pdf", "topK": 5}
    hit = result.hits[0]
    assert (hit.id, hit.text, hit.source, hit.metadata["page"]) == ("n1", "Your PIN can be reset", "/Policies/pin.pdf", 2)


def test_search_argument_checks(opts):
    rag = Rag(**opts)
    with pytest.raises(ValueError):
        rag.search("q")
    with pytest.raises(ValueError):
        rag.search("q", table="t", drive="d")
    with pytest.raises(ValueError):
        rag.search("q", table="t")  # needs column


@respx.mock
def test_table_401_hint(opts):
    respx.post(f"{BASE}/clients/autessadb/search").mock(return_value=httpx.Response(401, json={"errors": ["Invalid API Key"]}))
    with pytest.raises(AuthError) as exc:
        Rag(**opts).search("q", table="t", column="c")
    assert "reaches only the tables you can open" in exc.value.hint
    assert exc.value.message == "Invalid API Key"


@respx.mock
def test_query_filter_order_and_pages(opts):
    route = respx.post(f"{BASE}/clients/autessadb/query").mock(
        side_effect=[
            httpx.Response(200, json={"rows": [{"id": 1, "columnData": {"status": {"columnType": "SHORT_TEXT", "textValue": "open"}}}], "nextCursor": "c1", "hasMore": True}),
            httpx.Response(200, json={"rows": [{"id": 2, "columnData": {"total": {"columnType": "FLOAT", "floatValue": 120.5}}}], "hasMore": False}),
        ]
    )
    rows = list(
        Rag(**opts).query(
            "tbl_orders",
            filter={"status": "open", "region": ["west", "east"], "closedAt": None},
            where=[where("total", "GREATER_THAN", 100)],
            order_by=["-createdAt"],
            page_size=1,
        )
    )
    assert [r.id for r in rows] == [1, 2] and rows[0].values == {"status": "open"} and rows[1].values["total"] == 120.5
    first = json.loads(route.calls[0].request.content)
    assert first["whereGroups"] == [
        {
            "logicalOperator": "AND",
            "conditions": [
                {"columnName": "status", "operator": "EQUALS", "value": "open"},
                {"columnName": "region", "operator": "IN", "value": ["west", "east"]},
                {"columnName": "closedAt", "operator": "IS_NULL"},
                {"columnName": "total", "operator": "GREATER_THAN", "value": 100},
            ],
        }
    ]
    assert first["orderBy"] == [{"columnName": "createdAt", "direction": "DESC"}]
    assert first["pageSize"] == 1
    assert json.loads(route.calls[1].request.content)["cursor"] == "c1"


@respx.mock
def test_rows_insert_update_index(opts):
    respx.post(f"{BASE}/clients/autessadb/get-single-row").mock(
        return_value=httpx.Response(200, json={"row": {"id": 5, "columnData": {"ok": {"columnType": "BOOLEAN", "booleanValue": True}}}})
    )
    ins = respx.post(f"{BASE}/clients/autessadb/insert").mock(return_value=httpx.Response(200, json={"insertedId": 9}))
    upd = respx.post(f"{BASE}/clients/autessadb/update").mock(return_value=httpx.Response(200, json={"updatedId": 9}))
    idx = respx.post(f"{BASE}/clients/autessadb/index-record").mock(return_value=httpx.Response(200, json={"recordId": 9, "vectorsCreated": 3}))
    rag = Rag(**opts)
    assert rag.get_row("t", 5).values == {"ok": True}
    assert rag.insert_row("t", {"name": "Ana", "qty": 2, "tags": ["a"], "note": {"columnType": "LONG_TEXT", "textValue": "long"}}).inserted_id == 9
    assert _body(ins)["values"] == {
        "name": {"columnType": "SHORT_TEXT", "textValue": "Ana"},
        "qty": {"columnType": "INTEGER", "integerValue": 2},
        "tags": {"columnType": "MULTI_SELECT", "multiSelectValue": ["a"]},
        "note": {"columnType": "LONG_TEXT", "textValue": "long"},
    }
    assert rag.update_row("t", 9, {"done": False}).updated_id == 9
    assert _body(upd) == {"tableId": "t", "rowId": 9, "values": {"done": {"columnType": "BOOLEAN", "booleanValue": False}}}
    assert rag.index_record("t", 9).vectors_created == 3
    assert idx.calls.last.request.url.params["resourceId"] == "t"


def test_column_value_round_trip():
    for value in ("text", 3, 2.5, True, ["x", "y"]):
        assert from_column_value(to_column_value(value)) == value
    assert from_column_value({"columnType": "FILE", "filePath": "a/b.pdf", "presignedUrl": "https://files.test/b"}) == "https://files.test/b"
    assert from_column_value("plain") == "plain"


@respx.mock
def test_drive_calls(opts):
    respx.post(f"{BASE}/clients/autessadb-drive/ls").mock(return_value=httpx.Response(200, json={"items": [{"nodeId": "1", "name": "a.pdf"}], "hasMore": False}))
    find = respx.post(f"{BASE}/clients/autessadb-drive/find").mock(
        side_effect=[
            httpx.Response(200, json={"items": [{"nodeId": "1"}], "nextCursor": "x", "hasMore": True}),
            httpx.Response(200, json={"items": [{"nodeId": "2"}], "hasMore": False}),
        ]
    )
    respx.post(f"{BASE}/clients/autessadb-drive/stat").mock(return_value=httpx.Response(200, json={"nodeId": "1", "versionsCount": 2}))
    grep = respx.post(f"{BASE}/clients/autessadb-drive/grep").mock(return_value=httpx.Response(200, json={"matches": [{"path": "/a.txt", "line": 3, "text": "PIN"}]}))
    read = respx.post(f"{BASE}/clients/autessadb-drive/read").mock(return_value=httpx.Response(200, json={"text": "Page one", "totalPages": 4}))
    respx.post(f"{BASE}/clients/autessadb-drive/download-url").mock(return_value=httpx.Response(200, json={"url": "https://files.test/dl"}))
    respx.post(f"{BASE}/clients/autessadb-drive/search").mock(return_value=httpx.Response(200, json={"results": []}))
    d = Rag(**opts).drive
    assert [n.name for n in d.ls("drv", "/")] == ["a.pdf"]
    assert [n.node_id for n in d.find("drv", glob="*.pdf", type="FILE")] == ["1", "2"]
    assert json.loads(find.calls[1].request.content) == {"tableId": "drv", "glob": "*.pdf", "type": "FILE", "cursor": "x"}
    assert d.stat("drv", path="/a.pdf").versions_count == 2
    assert d.grep("drv", "PIN", case_insensitive=True).matches[0].line == 3
    assert _body(grep) == {"tableId": "drv", "pattern": "PIN", "caseInsensitive": True}
    assert d.read("drv", node_id=1, pages="1").text == "Page one"
    assert _body(read) == {"tableId": "drv", "nodeId": 1, "pages": "1"}
    assert d.download_url("drv", path="/a.pdf").url == "https://files.test/dl"
    assert d.search("drv", "pin").hits == []
    with pytest.raises(ValueError):
        d.read("drv")


@respx.mock
async def test_async_rag(opts):
    respx.post(f"{BASE}/clients/autessadb/search").mock(return_value=httpx.Response(200, json=TABLE_RESULTS))
    respx.post(f"{BASE}/clients/autessadb/query").mock(return_value=httpx.Response(200, json={"rows": [{"id": 1, "columnData": {}}], "hasMore": False}))
    respx.post(f"{BASE}/clients/autessadb-drive/read").mock(return_value=httpx.Response(200, json={"text": "hi"}))
    respx.post(f"{BASE}/clients/autessadb-drive/find").mock(return_value=httpx.Response(200, json={"items": [{"nodeId": "9"}]}))
    async with AsyncRag(**opts) as rag:
        assert len((await rag.search("q", table="t", column="answer")).hits) == 2
        assert [r.id async for r in rag.query("t", filter={"a": 1})] == [1]
        assert (await rag.drive.read("d", path="/x")).text == "hi"
        assert [n.node_id async for n in rag.drive.find("d")] == ["9"]


def test_row_text():
    row = {"title": {"columnType": "SHORT_TEXT", "textValue": "Refunds"}, "views": {"columnType": "INTEGER", "integerValue": 3},
           "body": "Within 30 days."}
    assert row_text(row) == "Refunds\nWithin 30 days."
    assert row_text(row, "body") == "Within 30 days." and row_text(row, "views") == "" and row_text(row, "nope") == "" and row_text(None) == ""
