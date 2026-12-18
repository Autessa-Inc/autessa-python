# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Search Autessa tables (AutessaDB) and Drive for retrieval-augmented generation."""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator, Mapping, Sequence
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from autessa.core import AsyncFeature, SyncFeature, build_body
from autessa.core.models import (
    DriveDownloadUrlRequest,
    DriveDownloadUrlResponse,
    DriveFindRequest,
    DriveGrepRequest,
    DriveGrepResponse,
    DriveLsRequest,
    DriveNode,
    DriveNodeRequest,
    DriveReadRequest,
    DriveReadResponse,
    DriveSearchRequest,
    DriveStatResponse,
    TableGetRowRequest,
    TableIndexRecordRequest,
    TableIndexRecordResponse,
    TableInsertRowRequest,
    TableInsertRowResponse,
    TableQueryRequest,
    TableSearchRequest,
    TableUpdateRowRequest,
    TableUpdateRowResponse,
)
from autessa.core.pagination import DRIVE, TABLE

__all__ = ["Rag", "AsyncRag", "Hit", "SearchResult", "Row", "to_column_value", "from_column_value", "row_text", "where"]

SearchMode = Literal["hybrid", "lexical", "semantic", "keyword"]
Operator = Literal[
    "EQUALS",
    "NOT_EQUALS",
    "GREATER_THAN",
    "LESS_THAN",
    "GREATER_THAN_OR_EQUAL",
    "LESS_THAN_OR_EQUAL",
    "LIKE",
    "ILIKE",
    "CONTAINS",
    "STARTS_WITH",
    "ENDS_WITH",
    "ICONTAINS",
    "IN",
    "NOT_IN",
    "BETWEEN",
    "IS_NULL",
    "IS_NOT_NULL",
]


class Hit(BaseModel):
    """One search result, the same shape for tables and Drive.

    Attributes:
        id: The row id (tables) or file node id (Drive).
        score: How well it matched (higher is better).
        text: The matching text: the searched column's value, or a Drive snippet.
        source: Where it came from: ``table:<tableId>`` or the Drive file path.
        metadata: Everything else (the row's other columns, page and line numbers).
    """

    model_config = ConfigDict(extra="allow")

    id: str
    score: float | None = None
    text: str = ""
    source: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)


class SearchResult(BaseModel):
    """What :meth:`Rag.search` returns."""

    hits: list[Hit] = Field(default_factory=list)


class Row(BaseModel):
    """One table row with plain Python values."""

    id: int | None = None
    values: dict[str, Any] = Field(default_factory=dict)
    created_at: str | None = None
    updated_at: str | None = None


def from_column_value(value: Any) -> Any:
    """Turn an AutessaDB ``ColumnValue`` into a plain Python value."""
    if not isinstance(value, Mapping) or "columnType" not in value:
        return value
    ctype = value.get("columnType")
    if ctype == "INTEGER" and value.get("integerValue") is not None:
        return value["integerValue"]
    if ctype == "FLOAT" and value.get("floatValue") is not None:
        return value["floatValue"]
    if ctype == "BOOLEAN" and value.get("booleanValue") is not None:
        return value["booleanValue"]
    if ctype == "MULTI_SELECT" and value.get("multiSelectValue") is not None:
        return list(value["multiSelectValue"])
    if ctype in ("FILE", "AUDIO", "IMAGE", "VIDEO"):
        return value.get("presignedUrl") or value.get("filePath")
    for key in ("textValue", "integerValue", "floatValue", "booleanValue", "multiSelectValue", "variableValue"):
        if value.get(key) is not None:
            return value[key]
    return None


def row_text(values: Mapping[str, Any] | None, column: str | None = None) -> str:
    """The text of a row's text columns, one per line, or of one ``column``.

    Takes ``Row.values``, or a row of raw ``ColumnValue`` objects.
    """
    plain = {k: from_column_value(v) for k, v in (values or {}).items()}
    picked = [plain.get(column)] if column else list(plain.values())
    return "\n".join(v for v in picked if isinstance(v, str) and v)


def to_column_value(value: Any) -> dict[str, Any]:
    """Turn a plain Python value into an AutessaDB ``ColumnValue``.

    A dict that already has ``columnType`` is sent as-is. Otherwise: bool is
    BOOLEAN, int is INTEGER, float is FLOAT, a list is MULTI_SELECT and
    anything else is SHORT_TEXT. Pass a dict to pick another type, for example
    ``{"columnType": "LONG_TEXT", "textValue": "..."}``.
    """
    if isinstance(value, Mapping) and "columnType" in value:
        return dict(value)
    if isinstance(value, bool):
        return {"columnType": "BOOLEAN", "booleanValue": value}
    if isinstance(value, int):
        return {"columnType": "INTEGER", "integerValue": value}
    if isinstance(value, float):
        return {"columnType": "FLOAT", "floatValue": value}
    if isinstance(value, (list, tuple, set)):
        return {"columnType": "MULTI_SELECT", "multiSelectValue": [str(v) for v in value]}
    return {"columnType": "SHORT_TEXT", "textValue": "" if value is None else str(value)}


def where(column: str, operator: Operator, value: Any = None) -> dict[str, Any]:
    """One query condition, for example ``where("status", "EQUALS", "open")``."""
    cond: dict[str, Any] = {"columnName": column, "operator": operator}
    if value is not None:
        cond["value"] = value
    return cond


def _row(raw: Mapping[str, Any]) -> Row:
    data = raw.get("columnData") or {}
    return Row(
        id=raw.get("id"),
        values={k: from_column_value(v) for k, v in data.items()},
        created_at=raw.get("createdAt"),
        updated_at=raw.get("updatedAt"),
    )


def _matches(values: Mapping[str, Any], filters: Mapping[str, Any] | None) -> bool:
    if not filters:
        return True
    for key, want in filters.items():
        have = values.get(key)
        if isinstance(want, (list, tuple, set)):
            if have not in want:
                return False
        elif have != want:
            return False
    return True


def _table_hits(table: str, column: str, data: Mapping[str, Any], filters: Mapping[str, Any] | None) -> SearchResult:
    hits: list[Hit] = []
    for res in data.get("results") or []:
        values = {k: from_column_value(v) for k, v in (res.get("rowData") or {}).items()}
        if not _matches(values, filters):
            continue
        text = values.get(column)
        meta = {k: v for k, v in values.items() if k != column}
        for key in ("rank", "contentHash", "createdAt", "updatedAt", "details"):
            if res.get(key) is not None:
                meta[key] = res[key]
        hits.append(
            Hit(
                id=str(res.get("recordId", "")),
                score=res.get("score"),
                text="" if text is None else str(text),
                source=f"table:{table}",
                metadata=meta,
            )
        )
    return SearchResult(hits=hits)


def _drive_hits(data: Mapping[str, Any], filters: Mapping[str, Any] | None) -> SearchResult:
    hits: list[Hit] = []
    for res in data.get("results") or []:
        meta = {k: res[k] for k in ("nodeId", "page", "lineStart", "lineEnd", "source") if res.get(k) is not None}
        if not _matches({**meta, "path": res.get("path")}, filters):
            continue
        hits.append(
            Hit(
                id=str(res.get("nodeId", "")),
                score=res.get("score"),
                text=res.get("snippet") or "",
                source=res.get("path") or "",
                metadata=meta,
            )
        )
    return SearchResult(hits=hits)


def _search_request(
    query: str,
    table: str | None,
    drive: str | None,
    column: str | None,
    top_k: int,
    score_threshold: float | None,
    mode: SearchMode | None,
    path: str | None,
    glob: str | None,
) -> tuple[str, dict[str, Any]]:
    if (table is None) == (drive is None):
        raise ValueError("Pass exactly one of table= or drive=.")
    if table is not None:
        if not column:
            raise ValueError("Table search needs column= (the text column to search).")
        return "/clients/autessadb/search", build_body(
            TableSearchRequest,
            table_id=table,
            query=query,
            column_name=column,
            limit=top_k,
            score_threshold=score_threshold,
        )
    return "/clients/autessadb-drive/search", build_body(
        DriveSearchRequest, table_id=drive, query=query, mode=mode, path=path, glob=glob, top_k=top_k
    )


def _query_body(
    table: str,
    filter: Mapping[str, Any] | None,
    where_: Sequence[Mapping[str, Any]] | None,
    match: Literal["all", "any"],
    order_by: Sequence[Mapping[str, Any] | str] | None,
) -> dict[str, Any]:
    conditions: list[dict[str, Any]] = []
    for key, value in (filter or {}).items():
        if isinstance(value, (list, tuple, set)):
            conditions.append(where(key, "IN", list(value)))
        elif value is None:
            conditions.append(where(key, "IS_NULL"))
        else:
            conditions.append(where(key, "EQUALS", value))
    conditions.extend(dict(c) for c in (where_ or []))
    op = "AND" if match == "all" else "OR"
    groups = [{"logicalOperator": op, "conditions": conditions}] if conditions else None
    orders = None
    if order_by:
        orders = []
        for o in order_by:
            if isinstance(o, str):
                desc = o.startswith("-")
                orders.append({"columnName": o.lstrip("-"), "direction": "DESC" if desc else "ASC"})
            else:
                orders.append(dict(o))
    return build_body(TableQueryRequest, table_id=table, where_groups=groups, order_by=orders)


def _node(path: str | None, node_id: int | str | None) -> dict[str, Any]:
    if path is None and node_id is None:
        raise ValueError("Pass path= or node_id=.")
    return {"path": path, "node_id": node_id}


class _Drive:
    def __init__(self, owner: Rag) -> None:
        self._o = owner

    def _post(self, url: str, body: dict[str, Any]) -> Any:
        return self._o._request("POST", url, json=body)

    def ls(self, drive: str, path: str | None = None, *, page_size: int | None = None, **options: Any) -> Iterator[DriveNode]:
        """Every file and folder in a folder (default: the drive's root)."""
        body = build_body(DriveLsRequest, table_id=drive, path=path, **options)
        for raw in self._o.client.paginate(
            "POST", "/clients/autessadb-drive/ls", style=DRIVE, json=body, page_size=page_size, feature="rag"
        ):
            yield DriveNode.model_validate(raw)

    def find(
        self,
        drive: str,
        *,
        path: str | None = None,
        glob: str | None = None,
        name_regex: str | None = None,
        type: Literal["FILE", "FOLDER"] | None = None,
        page_size: int | None = None,
        limit: int | None = None,
        **options: Any,
    ) -> Iterator[DriveNode]:
        """Find files by name, type, size or date (all pages)."""
        body = build_body(
            DriveFindRequest, table_id=drive, path=path, glob=glob, name_regex=name_regex, type=type, **options
        )
        for raw in self._o.client.paginate(
            "POST", "/clients/autessadb-drive/find", style=DRIVE, json=body, page_size=page_size, limit=limit,
            feature="rag",
        ):
            yield DriveNode.model_validate(raw)

    def stat(self, drive: str, *, path: str | None = None, node_id: int | str | None = None) -> DriveStatResponse:
        """Details for one file or folder."""
        body = build_body(DriveNodeRequest, table_id=drive, **_node(path, node_id))
        return DriveStatResponse.model_validate(self._post("/clients/autessadb-drive/stat", body))

    def grep(self, drive: str, pattern: str, **options: Any) -> DriveGrepResponse:
        """Search file text for a word or regex (``regex=True``). One page; pass ``cursor=`` for more."""
        body = build_body(DriveGrepRequest, table_id=drive, pattern=pattern, **options)
        return DriveGrepResponse.model_validate(self._post("/clients/autessadb-drive/grep", body))

    def read(
        self,
        drive: str,
        *,
        path: str | None = None,
        node_id: int | str | None = None,
        pages: str | None = None,
        lines: str | None = None,
        max_chars: int | None = None,
    ) -> DriveReadResponse:
        """Read a file's text. ``pages="1-3"`` or ``lines="10-40"`` reads part of it."""
        body = build_body(
            DriveReadRequest, table_id=drive, pages=pages, lines=lines, max_chars=max_chars, **_node(path, node_id)
        )
        return DriveReadResponse.model_validate(self._post("/clients/autessadb-drive/read", body))

    def search(self, drive: str, query: str, *, top_k: int = 5, mode: SearchMode | None = None, **options: Any) -> SearchResult:
        """Search Drive files by meaning and keywords. Same as ``rag.search(query, drive=...)``."""
        return self._o.search(query, drive=drive, top_k=top_k, mode=mode, **options)

    def download_url(
        self, drive: str, *, path: str | None = None, node_id: int | str | None = None, version: int | None = None
    ) -> DriveDownloadUrlResponse:
        """A short-lived link to download a file."""
        body = build_body(DriveDownloadUrlRequest, table_id=drive, version=version, **_node(path, node_id))
        return DriveDownloadUrlResponse.model_validate(self._post("/clients/autessadb-drive/download-url", body))


class Rag(SyncFeature):
    """Search your Autessa tables and Drive files.

    Example::

        from autessa.rag import Rag

        rag = Rag()
        result = rag.search("How do I reset my PIN?", drive="<drive id>", top_k=3)
        for hit in result.hits:
            print(round(hit.score, 2), hit.source, hit.text[:60])
    """

    feature = "rag"

    def __init__(self, api_key: str | None = None, **options: Any) -> None:
        super().__init__(api_key, **options)
        self.drive = _Drive(self)
        """Drive files: ``ls``, ``find``, ``stat``, ``grep``, ``read``, ``search``, ``download_url``."""

    def search(
        self,
        query: str,
        *,
        table: str | None = None,
        drive: str | None = None,
        column: str | None = None,
        top_k: int = 5,
        filters: Mapping[str, Any] | None = None,
        score_threshold: float | None = None,
        mode: SearchMode | None = None,
        path: str | None = None,
        glob: str | None = None,
    ) -> SearchResult:
        """Search a table or a drive and get ``{hits: [{id, score, text, source, metadata}]}``.

        Args:
            query: What to look for, in plain words.
            table: A table id. Needs ``column``, the text column to search.
            drive: A drive id (instead of ``table``).
            top_k: How many hits to return (default 5).
            filters: Keep only hits whose values match, for example
                ``{"status": "published"}`` (a list means "any of these").
            mode: Drive only: ``hybrid`` (default), ``lexical``, ``semantic`` or ``keyword``.
            path, glob: Drive only: limit the search to a folder or file pattern.
        """
        url, body = _search_request(query, table, drive, column, top_k, score_threshold, mode, path, glob)
        data = self._request("POST", url, json=body)
        if table is not None:
            return _table_hits(table, column or "", data, filters)
        return _drive_hits(data, filters)

    def query(
        self,
        table: str,
        *,
        filter: Mapping[str, Any] | None = None,
        where: Sequence[Mapping[str, Any]] | None = None,
        match: Literal["all", "any"] = "all",
        order_by: Sequence[Mapping[str, Any] | str] | None = None,
        page_size: int | None = 100,
        limit: int | None = None,
    ) -> Iterator[Row]:
        """Rows that match a filter, across all pages.

        Args:
            filter: Column equals value, for example ``{"status": "open"}``.
                A list value means "any of these"; None means "is empty".
            where: More conditions, made with :func:`where`, for example
                ``[where("total", "GREATER_THAN", 100)]``.
            match: ``all`` conditions (default) or ``any``.
            order_by: Column names; put ``-`` in front for newest/largest first.
        """
        body = _query_body(table, filter, where, match, order_by)
        for raw in self._client.paginate(
            "POST", "/clients/autessadb/query", style=TABLE, items_key="rows", json=body,
            page_size=page_size, limit=limit, feature=self.feature,
        ):
            yield _row(raw)

    def get_row(self, table: str, row_id: int) -> Row:
        """One row by id."""
        data = self._request(
            "POST", "/clients/autessadb/get-single-row", json=build_body(TableGetRowRequest, table_id=table, row_id=row_id)
        )
        return _row(data.get("row") or {})

    def insert_row(self, table: str, values: Mapping[str, Any]) -> TableInsertRowResponse:
        """Add a row. ``values`` are plain values (see :func:`to_column_value`)."""
        body = build_body(TableInsertRowRequest, table_id=table, values={k: to_column_value(v) for k, v in values.items()})
        return TableInsertRowResponse.model_validate(self._request("POST", "/clients/autessadb/insert", json=body))

    def update_row(self, table: str, row_id: int, values: Mapping[str, Any]) -> TableUpdateRowResponse:
        """Change some columns of a row."""
        body = build_body(
            TableUpdateRowRequest, table_id=table, row_id=row_id, values={k: to_column_value(v) for k, v in values.items()}
        )
        return TableUpdateRowResponse.model_validate(self._request("POST", "/clients/autessadb/update", json=body))

    def index_record(self, table: str, row_id: int) -> TableIndexRecordResponse:
        """Re-index one row for search now."""
        body = build_body(TableIndexRecordRequest, table_id=table, row_id=row_id)
        return TableIndexRecordResponse.model_validate(self._request("POST", "/clients/autessadb/index-record", json=body))


class _AsyncDrive:
    def __init__(self, owner: AsyncRag) -> None:
        self._o = owner

    async def _post(self, url: str, body: dict[str, Any]) -> Any:
        return await self._o._request("POST", url, json=body)

    async def ls(
        self, drive: str, path: str | None = None, *, page_size: int | None = None, **options: Any
    ) -> AsyncIterator[DriveNode]:
        """Every file and folder in a folder (async iterator)."""
        body = build_body(DriveLsRequest, table_id=drive, path=path, **options)
        async for raw in self._o.client.paginate(
            "POST", "/clients/autessadb-drive/ls", style=DRIVE, json=body, page_size=page_size, feature="rag"
        ):
            yield DriveNode.model_validate(raw)

    async def find(
        self,
        drive: str,
        *,
        path: str | None = None,
        glob: str | None = None,
        name_regex: str | None = None,
        type: Literal["FILE", "FOLDER"] | None = None,
        page_size: int | None = None,
        limit: int | None = None,
        **options: Any,
    ) -> AsyncIterator[DriveNode]:
        """Find files (async iterator)."""
        body = build_body(
            DriveFindRequest, table_id=drive, path=path, glob=glob, name_regex=name_regex, type=type, **options
        )
        async for raw in self._o.client.paginate(
            "POST", "/clients/autessadb-drive/find", style=DRIVE, json=body, page_size=page_size, limit=limit,
            feature="rag",
        ):
            yield DriveNode.model_validate(raw)

    async def stat(self, drive: str, *, path: str | None = None, node_id: int | str | None = None) -> DriveStatResponse:
        """Details for one file or folder (async)."""
        body = build_body(DriveNodeRequest, table_id=drive, **_node(path, node_id))
        return DriveStatResponse.model_validate(await self._post("/clients/autessadb-drive/stat", body))

    async def grep(self, drive: str, pattern: str, **options: Any) -> DriveGrepResponse:
        """Search file text (async)."""
        body = build_body(DriveGrepRequest, table_id=drive, pattern=pattern, **options)
        return DriveGrepResponse.model_validate(await self._post("/clients/autessadb-drive/grep", body))

    async def read(
        self,
        drive: str,
        *,
        path: str | None = None,
        node_id: int | str | None = None,
        pages: str | None = None,
        lines: str | None = None,
        max_chars: int | None = None,
    ) -> DriveReadResponse:
        """Read a file's text (async)."""
        body = build_body(
            DriveReadRequest, table_id=drive, pages=pages, lines=lines, max_chars=max_chars, **_node(path, node_id)
        )
        return DriveReadResponse.model_validate(await self._post("/clients/autessadb-drive/read", body))

    async def search(
        self, drive: str, query: str, *, top_k: int = 5, mode: SearchMode | None = None, **options: Any
    ) -> SearchResult:
        """Search Drive files (async)."""
        return await self._o.search(query, drive=drive, top_k=top_k, mode=mode, **options)

    async def download_url(
        self, drive: str, *, path: str | None = None, node_id: int | str | None = None, version: int | None = None
    ) -> DriveDownloadUrlResponse:
        """A short-lived download link (async)."""
        body = build_body(DriveDownloadUrlRequest, table_id=drive, version=version, **_node(path, node_id))
        return DriveDownloadUrlResponse.model_validate(await self._post("/clients/autessadb-drive/download-url", body))


class AsyncRag(AsyncFeature):
    """Async version of :class:`Rag`."""

    feature = "rag"

    def __init__(self, api_key: str | None = None, **options: Any) -> None:
        super().__init__(api_key, **options)
        self.drive = _AsyncDrive(self)

    async def search(
        self,
        query: str,
        *,
        table: str | None = None,
        drive: str | None = None,
        column: str | None = None,
        top_k: int = 5,
        filters: Mapping[str, Any] | None = None,
        score_threshold: float | None = None,
        mode: SearchMode | None = None,
        path: str | None = None,
        glob: str | None = None,
    ) -> SearchResult:
        """Search a table or a drive (async). See :meth:`Rag.search`."""
        url, body = _search_request(query, table, drive, column, top_k, score_threshold, mode, path, glob)
        data = await self._request("POST", url, json=body)
        if table is not None:
            return _table_hits(table, column or "", data, filters)
        return _drive_hits(data, filters)

    async def query(
        self,
        table: str,
        *,
        filter: Mapping[str, Any] | None = None,
        where: Sequence[Mapping[str, Any]] | None = None,
        match: Literal["all", "any"] = "all",
        order_by: Sequence[Mapping[str, Any] | str] | None = None,
        page_size: int | None = 100,
        limit: int | None = None,
    ) -> AsyncIterator[Row]:
        """Rows that match a filter (async iterator)."""
        body = _query_body(table, filter, where, match, order_by)
        async for raw in self._client.paginate(
            "POST", "/clients/autessadb/query", style=TABLE, items_key="rows", json=body,
            page_size=page_size, limit=limit, feature=self.feature,
        ):
            yield _row(raw)

    async def get_row(self, table: str, row_id: int) -> Row:
        """One row by id (async)."""
        data = await self._request(
            "POST", "/clients/autessadb/get-single-row", json=build_body(TableGetRowRequest, table_id=table, row_id=row_id)
        )
        return _row(data.get("row") or {})

    async def insert_row(self, table: str, values: Mapping[str, Any]) -> TableInsertRowResponse:
        """Add a row (async)."""
        body = build_body(TableInsertRowRequest, table_id=table, values={k: to_column_value(v) for k, v in values.items()})
        return TableInsertRowResponse.model_validate(await self._request("POST", "/clients/autessadb/insert", json=body))

    async def update_row(self, table: str, row_id: int, values: Mapping[str, Any]) -> TableUpdateRowResponse:
        """Change some columns of a row (async)."""
        body = build_body(
            TableUpdateRowRequest, table_id=table, row_id=row_id, values={k: to_column_value(v) for k, v in values.items()}
        )
        return TableUpdateRowResponse.model_validate(await self._request("POST", "/clients/autessadb/update", json=body))

    async def index_record(self, table: str, row_id: int) -> TableIndexRecordResponse:
        """Re-index one row for search now (async)."""
        body = build_body(TableIndexRecordRequest, table_id=table, row_id=row_id)
        return TableIndexRecordResponse.model_validate(
            await self._request("POST", "/clients/autessadb/index-record", json=body)
        )
