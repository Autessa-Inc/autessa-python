# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""One iterator over every page shape the Autessa API uses.

Different APIs page differently today:

* new endpoints: ``{items, nextCursor}`` with ``?cursor=`` (:data:`CURSOR`)
* call redaction: ``{jobs|items, next}`` with ``?after=`` (:data:`AFTER`)
* evaluations: ``page`` / ``pageSize`` / ``totalCount``, pages start at 0 (:data:`PAGE`)
* AutessaDB queries: ``nextCursor`` and ``hasMore``, cursor in the body (:data:`TABLE`)
* Drive: ``nextCursor`` and ``hasMore``, cursor in the body (:data:`DRIVE`)

``client.paginate(...)`` hides the difference: it yields items until there are
no more pages.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal

__all__ = ["PageStyle", "CURSOR", "AFTER", "PAGE", "TABLE", "DRIVE", "next_request", "page_items"]


@dataclass(frozen=True)
class PageStyle:
    """How one API pages.

    Attributes:
        kind: ``cursor`` (an opaque token) or ``page`` (a page number).
        request_field: Where the next cursor or page number goes in the request.
        next_field: The response field with the next cursor (or the total count for ``page``).
        size_field: The request field for the page size.
        in_body: True when the cursor and size go in the JSON body (POST APIs).
        has_more_field: A response flag that says whether more pages exist.
    """

    kind: Literal["cursor", "page"]
    request_field: str
    next_field: str
    size_field: str
    in_body: bool = False
    has_more_field: str | None = None


CURSOR = PageStyle("cursor", "cursor", "nextCursor", "limit")
AFTER = PageStyle("cursor", "after", "next", "limit")
PAGE = PageStyle("page", "page", "totalCount", "pageSize")
TABLE = PageStyle("cursor", "cursor", "nextCursor", "pageSize", in_body=True, has_more_field="hasMore")
DRIVE = PageStyle("cursor", "cursor", "nextCursor", "limit", in_body=True, has_more_field="hasMore")


def next_request(
    style: PageStyle,
    params: dict[str, Any],
    json: Any,
    state: Any,
    page_size: int | None,
) -> tuple[dict[str, Any], Any]:
    """Return (params, json) for the next page request."""
    params = dict(params)
    body = dict(json) if isinstance(json, Mapping) else json
    target = body if style.in_body and isinstance(body, dict) else params
    if page_size is not None:
        target.setdefault(style.size_field, page_size)
    if state is not None:
        target[style.request_field] = state
    return params, body


def page_items(style: PageStyle, page: Any, items_key: str, state: Any) -> tuple[list[Any], Any]:
    """Return (items, next_state). ``next_state`` is None when this was the last page."""
    if not isinstance(page, Mapping):
        return [], None
    items = page.get(items_key) or []
    if not isinstance(items, list):
        items = []
    if style.kind == "page":
        current = page.get("page")
        if current is None:
            current = state if state is not None else 0
        size = page.get("pageSize") or len(items)
        total = page.get(style.next_field)
        if not items or not size:
            return items, None
        if total is not None and (int(current) + 1) * int(size) >= int(total):
            return items, None
        if total is None and len(items) < int(size):
            return items, None
        return items, int(current) + 1
    nxt = page.get(style.next_field)
    if style.has_more_field and page.get(style.has_more_field) is False:
        return items, None
    if not nxt or nxt == state:
        return items, None
    return items, nxt
