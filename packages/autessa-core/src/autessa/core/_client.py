# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""The HTTP client every Autessa package uses (sync and async)."""

from __future__ import annotations

import asyncio
import os
import random
import time
import uuid
from collections.abc import AsyncIterator, Callable, Iterator, Mapping
from typing import Any, TypeVar
from urllib.parse import quote

import httpx
from pydantic import BaseModel

from ._extra_headers import merge_headers, resolve_extra_headers
from .request_signing import RequestSigningKey, resolve_request_signing_key, sign_httpx_request
from ._version import __version__
from .errors import (
    AutessaConnectionError,
    ConfigError,
    error_from_response,
    parse_retry_after,
)
from .keys import FEATURE_KEY_PATHS, key_hint_for
from .pagination import PageStyle, next_request, page_items

__all__ = ["AutessaClient", "AsyncAutessaClient", "DEFAULT_BASE_URL", "path"]

DEFAULT_BASE_URL = "https://api.autessa.com"
DEFAULT_TIMEOUT = 30.0
DEFAULT_MAX_ATTEMPTS = 5
RETRY_STATUSES = frozenset({429, 502, 503, 504})
IDEMPOTENT_METHODS = frozenset({"GET", "HEAD", "OPTIONS", "PUT", "DELETE"})
#: Paths that need ``?resourceId=`` set to the body's tableId or agentId.
RESOURCE_ID_PREFIXES = ("/clients/autessadb/", "/clients/autessadb-drive/", "/clients/agents/")
MAX_RETRY_AFTER = 120.0

M = TypeVar("M", bound=BaseModel)


def path(template: str, **params: Any) -> str:
    """Fill a path template, URL-escaping every value.

    >>> path("/clients/call-redaction/items/{itemId}", itemId="a/b")
    '/clients/call-redaction/items/a%2Fb'
    """
    return template.format(**{k: quote(str(v), safe="") for k, v in params.items()})


def _clean(value: Any) -> Any:
    """Drop None values from dicts (recursively) so optional fields are not sent."""
    if isinstance(value, BaseModel):
        return value.model_dump(by_alias=True, exclude_none=True, mode="json")
    if isinstance(value, Mapping):
        return {k: _clean(v) for k, v in value.items() if v is not None}
    if isinstance(value, (list, tuple)):
        return [_clean(v) for v in value]
    return value


class _Base:
    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str | None = None,
        timeout: float = DEFAULT_TIMEOUT,
        max_attempts: int = DEFAULT_MAX_ATTEMPTS,
        backoff_base: float = 0.5,
        backoff_max: float = 8.0,
        headers: Mapping[str, str] | None = None,
        feature: str = "core",
        api_key_env: str = "AUTESSA_API_KEY",
        request_signing_key: RequestSigningKey | str | os.PathLike[str] | None = None,
    ) -> None:
        key = api_key if api_key is not None else os.environ.get(api_key_env)
        if not key:
            raise ConfigError(
                f"No API key found. Set the {api_key_env} environment variable or pass api_key=.",
                code="NO_API_KEY",
                hint=key_hint_for(FEATURE_KEY_PATHS.get(feature), "missing"),
            )
        if max_attempts < 1:
            raise ConfigError("max_attempts must be at least 1.", code="BAD_CONFIG")
        self.api_key = key.strip()
        self.base_url = (base_url or os.environ.get("AUTESSA_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        self.timeout = timeout
        self.max_attempts = max_attempts
        self.backoff_base = backoff_base
        self.backoff_max = backoff_max
        self.feature = feature
        self._extra_headers = resolve_extra_headers(headers)
        self._signing_key = resolve_request_signing_key(request_signing_key)

    # -- request building -------------------------------------------------

    def user_agent(self, feature: str | None = None) -> str:
        return f"autessa-python/{__version__} ({feature or self.feature})"

    def _build(
        self,
        method: str,
        url_path: str,
        *,
        params: Mapping[str, Any] | None,
        json: Any,
        content: bytes | None,
        files: Any,
        data: Mapping[str, Any] | None,
        headers: Mapping[str, str] | None,
        resource_id: str | None,
        idempotency_key: str | None | bool,
        feature: str | None,
        auth: bool,
    ) -> tuple[str, dict[str, Any], dict[str, str], bool]:
        method = method.upper()
        query: dict[str, Any] = {k: v for k, v in (params or {}).items() if v is not None}
        body = _clean(json) if json is not None else None
        if resource_id is None and url_path.startswith(RESOURCE_ID_PREFIXES) and isinstance(body, dict):
            resource_id = body.get("tableId") or body.get("agentId")
        if resource_id is not None and "resourceId" not in query:
            query["resourceId"] = resource_id
        for k, v in list(query.items()):
            if isinstance(v, bool):
                query[k] = "true" if v else "false"
            elif isinstance(v, (list, tuple)):
                query[k] = ",".join(str(x) for x in v)
        hdrs = merge_headers(
            {"User-Agent": self.user_agent(feature), "Accept": "application/json"},
            # A call that doesn't sign in goes to a storage link, not to the API.
            self._extra_headers if auth else {},
        )
        if auth:
            # The key goes in as-is: no "Bearer" prefix.
            hdrs["Authorization"] = self.api_key
        if method == "POST" and idempotency_key is not False:
            hdrs["Idempotency-Key"] = str(idempotency_key or uuid.uuid4())
        if headers:
            hdrs = merge_headers(hdrs, headers)
        retriable = method in IDEMPOTENT_METHODS or any(k.lower() == "idempotency-key" for k in hdrs)
        # Empty params would replace a query string already in the URL (a presigned link's signature).
        kwargs: dict[str, Any] = {"params": query} if query else {}
        if body is not None:
            kwargs["json"] = body
        if content is not None:
            kwargs["content"] = content
        if files is not None:
            kwargs["files"] = files
        if data is not None:
            kwargs["data"] = data
        return method, kwargs, hdrs, retriable

    @staticmethod
    def _left(ends: float | None, timeout: float) -> float:
        """Seconds for the next try: ``timeout``, or what is left until ``ends``."""
        return timeout if ends is None else max(0.001, min(timeout, ends - time.monotonic()))

    @staticmethod
    def _in_time(ends: float | None, delay: float) -> bool:
        """Whether there is time left to try again after waiting ``delay`` seconds."""
        return ends is None or time.monotonic() + delay < ends

    def _delay(self, attempt: int, response: httpx.Response | None) -> float:
        if response is not None:
            after = parse_retry_after(response.headers.get("retry-after"))
            if after is not None:
                return min(after, MAX_RETRY_AFTER)
        cap = min(self.backoff_max, self.backoff_base * (2 ** (attempt - 1)))
        return cap / 2 + random.uniform(0, cap / 2)

    @staticmethod
    def _parse(response: httpx.Response) -> Any:
        if response.status_code == 204 or not response.content:
            return {}
        ctype = response.headers.get("content-type", "")
        if "json" in ctype or response.content[:1] in (b"{", b"["):
            try:
                return response.json()
            except ValueError:
                return response.text
        return response.content

    def _url(self, url_path: str) -> str:
        if url_path.startswith(("http://", "https://")):
            return url_path
        return self.base_url + (url_path if url_path.startswith("/") else "/" + url_path)


class AutessaClient(_Base):
    """A synchronous Autessa API client.

    You rarely need this directly: every feature package (``Firewall``,
    ``Redact`` and so on) makes one for you. Share one client between features
    to reuse connections::

        from autessa.core import AutessaClient
        from autessa.firewall import Firewall
        from autessa.rag import Rag

        client = AutessaClient()          # reads AUTESSA_API_KEY
        firewall = Firewall(client=client)
        rag = Rag(client=client)

    Args:
        api_key: Your Autessa key (``<keyId>:<secret>`` or a temporary
            credential). Defaults to the ``AUTESSA_API_KEY`` environment variable.
        base_url: Defaults to ``AUTESSA_BASE_URL`` or ``https://api.autessa.com``.
        timeout: Seconds per request (default 30).
        max_attempts: Tries per request, counting the first (default 5).
            Retries happen on 429, 502, 503, 504 and network errors, with
            backoff and jitter, and honor ``Retry-After``.
        headers: Extra headers on every request to Autessa, for example for a
            proxy in front of it. Added to the ones in ``AUTESSA_EXTRA_HEADERS``
            (a JSON object of names to values); for the same header, this option
            wins. They can't set ``Authorization`` or the headers the client sets
            for each request, such as ``Content-Type``.
        request_signing_key: Signs every request with this ``sig-b1`` key (RFC 9421, Autessa
            Identity "Request signatures"): the key's JSON text, the path of a file
            holding it, or a ``RequestSigningKey``. Defaults to the
            ``AUTESSA_REQUEST_SIGNING_KEY`` environment variable. Unset, requests are
            sent exactly as before. Register the key's public key for your API key first
            (``autessa api-keys signing-key``). Needs the ``signing`` extra.
        http_client: An ``httpx.Client`` to use instead of making one.
    """

    def __init__(self, api_key: str | None = None, *, http_client: httpx.Client | None = None, **options: Any) -> None:
        super().__init__(api_key, **options)
        self._owns_http = http_client is None
        self._http = http_client or httpx.Client(timeout=self.timeout)
        self._sleep: Callable[[float], None] = lambda seconds: time.sleep(seconds)

    def close(self) -> None:
        """Close the connection pool (only if this client made it)."""
        if self._owns_http:
            self._http.close()

    def __enter__(self) -> AutessaClient:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def request(
        self,
        method: str,
        url_path: str,
        *,
        params: Mapping[str, Any] | None = None,
        json: Any = None,
        content: bytes | None = None,
        files: Any = None,
        data: Mapping[str, Any] | None = None,
        headers: Mapping[str, str] | None = None,
        resource_id: str | None = None,
        idempotency_key: str | None | bool = None,
        timeout: float | None = None,
        max_attempts: int | None = None,
        total_timeout: float | None = None,
        feature: str | None = None,
        auth: bool = True,
        raw: bool = False,
    ) -> Any:
        """Send one request and return the parsed JSON body.

        ``timeout`` (for one try) and ``max_attempts`` are for this request only; the client's own when left out.
        ``total_timeout`` limits all of it, with the tries and the waits between them. There is no such limit by default.
        A None in ``json`` is left out, also deep inside. To send JSON as it is, pass
        ``**json_content(body)`` instead (:func:`autessa.core.json_content`).

        Raises:
            AutessaError: (or a subtype) when the call fails.
        """
        method, kwargs, hdrs, retriable = self._build(
            method,
            url_path,
            params=params,
            json=json,
            content=content,
            files=files,
            data=data,
            headers=headers,
            resource_id=resource_id,
            idempotency_key=idempotency_key,
            feature=feature,
            auth=auth,
        )
        url = self._url(url_path)
        attempts = self.max_attempts if max_attempts is None else max_attempts
        ends = None if total_timeout is None else time.monotonic() + total_timeout
        attempt = 0
        while True:
            attempt += 1
            wait = self._left(ends, timeout or self.timeout)
            try:
                if self._signing_key is not None and auth:
                    # Signed per attempt (fresh nonce and time), over the exact bytes sent.
                    req = self._http.build_request(method, url, headers=hdrs, timeout=wait, **kwargs)
                    sign_httpx_request(self._signing_key, req)
                    response = self._http.send(req)
                else:
                    response = self._http.request(method, url, headers=hdrs, timeout=wait, **kwargs)
            except httpx.TransportError as exc:
                delay = self._delay(attempt, None)
                if retriable and attempt < attempts and self._in_time(ends, delay):
                    self._sleep(delay)
                    continue
                raise AutessaConnectionError(
                    f"Could not reach Autessa: {exc}", code="CONNECTION_ERROR"
                ) from exc
            if response.status_code in RETRY_STATUSES and retriable and attempt < attempts:
                delay = self._delay(attempt, response)
                if self._in_time(ends, delay):
                    self._sleep(delay)
                    continue
            if response.status_code >= 400:
                raise error_from_response(response, path=url_path)
            return response if raw else self._parse(response)

    def call(self, method: str, url_path: str, model: type[M], **kwargs: Any) -> M:
        """Like :meth:`request`, but parse the body into ``model``."""
        return model.model_validate(self.request(method, url_path, **kwargs))

    def paginate(
        self,
        method: str,
        url_path: str,
        *,
        style: PageStyle,
        items_key: str = "items",
        params: Mapping[str, Any] | None = None,
        json: Any = None,
        page_size: int | None = None,
        limit: int | None = None,
        **kwargs: Any,
    ) -> Iterator[dict[str, Any]]:
        """Yield every item across pages, whatever page shape the API uses.

        Args:
            style: How this API pages (see :class:`~autessa.core.pagination.PageStyle`).
            items_key: The list field in each page (``items``, ``jobs``, ``rows``...).
            page_size: Items per page to ask for.
            limit: Stop after this many items in total.
        """
        seen = 0
        req_params = dict(params or {})
        req_json = dict(json) if isinstance(json, Mapping) else json
        state = None
        while True:
            req_params, req_json = next_request(style, req_params, req_json, state, page_size)
            page = self.request(method, url_path, params=req_params, json=req_json, **kwargs)
            items, state = page_items(style, page, items_key, state)
            for item in items:
                yield item
                seen += 1
                if limit is not None and seen >= limit:
                    return
            if state is None:
                return


class AsyncAutessaClient(_Base):
    """An asyncio Autessa API client. Same options as :class:`AutessaClient`."""

    def __init__(
        self, api_key: str | None = None, *, http_client: httpx.AsyncClient | None = None, **options: Any
    ) -> None:
        super().__init__(api_key, **options)
        self._owns_http = http_client is None
        self._http = http_client or httpx.AsyncClient(timeout=self.timeout)
        self._sleep: Callable[[float], Any] = lambda seconds: asyncio.sleep(seconds)

    async def aclose(self) -> None:
        """Close the connection pool (only if this client made it)."""
        if self._owns_http:
            await self._http.aclose()

    async def __aenter__(self) -> AsyncAutessaClient:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.aclose()

    async def request(
        self,
        method: str,
        url_path: str,
        *,
        params: Mapping[str, Any] | None = None,
        json: Any = None,
        content: bytes | None = None,
        files: Any = None,
        data: Mapping[str, Any] | None = None,
        headers: Mapping[str, str] | None = None,
        resource_id: str | None = None,
        idempotency_key: str | None | bool = None,
        timeout: float | None = None,
        max_attempts: int | None = None,
        total_timeout: float | None = None,
        feature: str | None = None,
        auth: bool = True,
        raw: bool = False,
    ) -> Any:
        """Send one request and return the parsed JSON body (async). See :meth:`AutessaClient.request`."""
        method, kwargs, hdrs, retriable = self._build(
            method,
            url_path,
            params=params,
            json=json,
            content=content,
            files=files,
            data=data,
            headers=headers,
            resource_id=resource_id,
            idempotency_key=idempotency_key,
            feature=feature,
            auth=auth,
        )
        url = self._url(url_path)
        attempts = self.max_attempts if max_attempts is None else max_attempts
        ends = None if total_timeout is None else time.monotonic() + total_timeout
        attempt = 0
        while True:
            attempt += 1
            wait = self._left(ends, timeout or self.timeout)
            try:
                if self._signing_key is not None and auth:
                    # Signed per attempt (fresh nonce and time), over the exact bytes sent.
                    req = self._http.build_request(method, url, headers=hdrs, timeout=wait, **kwargs)
                    await req.aread()
                    sign_httpx_request(self._signing_key, req)
                    response = await self._http.send(req)
                else:
                    response = await self._http.request(method, url, headers=hdrs, timeout=wait, **kwargs)
            except httpx.TransportError as exc:
                delay = self._delay(attempt, None)
                if retriable and attempt < attempts and self._in_time(ends, delay):
                    await self._sleep(delay)
                    continue
                raise AutessaConnectionError(
                    f"Could not reach Autessa: {exc}", code="CONNECTION_ERROR"
                ) from exc
            if response.status_code in RETRY_STATUSES and retriable and attempt < attempts:
                delay = self._delay(attempt, response)
                if self._in_time(ends, delay):
                    await self._sleep(delay)
                    continue
            if response.status_code >= 400:
                raise error_from_response(response, path=url_path)
            return response if raw else self._parse(response)

    async def call(self, method: str, url_path: str, model: type[M], **kwargs: Any) -> M:
        """Like :meth:`request`, but parse the body into ``model``."""
        return model.model_validate(await self.request(method, url_path, **kwargs))

    async def paginate(
        self,
        method: str,
        url_path: str,
        *,
        style: PageStyle,
        items_key: str = "items",
        params: Mapping[str, Any] | None = None,
        json: Any = None,
        page_size: int | None = None,
        limit: int | None = None,
        **kwargs: Any,
    ) -> AsyncIterator[dict[str, Any]]:
        """Async version of :meth:`AutessaClient.paginate`."""
        seen = 0
        req_params = dict(params or {})
        req_json = dict(json) if isinstance(json, Mapping) else json
        state = None
        while True:
            req_params, req_json = next_request(style, req_params, req_json, state, page_size)
            page = await self.request(method, url_path, params=req_params, json=req_json, **kwargs)
            items, state = page_items(style, page, items_key, state)
            for item in items:
                yield item
                seen += 1
                if limit is not None and seen >= limit:
                    return
            if state is None:
                return
