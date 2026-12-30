# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Shared plumbing for the feature packages."""

from __future__ import annotations

import json
import math
from typing import TYPE_CHECKING, Any

import pydantic
import pydantic_core

from ._client import AsyncAutessaClient, AutessaClient
from .errors import ValidationError

if TYPE_CHECKING:
    from typing_extensions import Self

__all__ = ["SyncFeature", "AsyncFeature", "build_body", "json_content", "to_json_value"]


def build_body(model: type[pydantic.BaseModel], **fields: Any) -> dict[str, Any]:
    """Check request fields against the spec's model and return the camelCase JSON body.

    Fields set to None are left out. A bad field raises :class:`ValidationError`
    before anything is sent.
    """
    try:
        obj = model.model_validate({k: v for k, v in fields.items() if v is not None})
    except pydantic.ValidationError as exc:
        problems = "; ".join(
            f"{'.'.join(str(p) for p in err['loc'])}: {err['msg']}" for err in exc.errors()
        )
        raise ValidationError(
            f"Invalid {model.__name__}: {problems}",
            code="INVALID_REQUEST",
            details={"errors": exc.errors(include_url=False, include_context=False)},
        ) from None
    return obj.model_dump(by_alias=True, exclude_none=True, exclude_unset=True, mode="json")


def _finite(value: Any) -> Any:
    """``value`` with None for each NaN and infinity, which JSON doesn't have."""
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, list):
        return [_finite(v) for v in value]
    if isinstance(value, dict):
        return {k: _finite(v) for k, v in value.items()}
    return value


def to_json_value(value: Any, name: str = "value") -> Any:
    """``value`` as plain JSON: dicts, lists, text, numbers, True, False and None. Every None stays.

    Models, dataclasses, dates and the like become what they are in JSON. Raises :class:`ValidationError` (400) for
    something that has no JSON form.
    """
    try:
        return _finite(pydantic_core.to_jsonable_python(value, by_alias=True))
    except (ValueError, TypeError, RecursionError) as exc:
        raise ValidationError(
            f"The {name} can't be sent as JSON ({type(exc).__name__}).", status=400, code="INVALID_REQUEST"
        ) from exc


def json_content(body: Any) -> dict[str, Any]:
    """The request arguments that send ``body`` as it is, for tool arguments and results::

        client.request("POST", "/path", **json_content({"args": {"cc": None}}))
    """
    return {"content": json.dumps(body).encode("ascii"), "headers": {"Content-Type": "application/json"}}


class SyncFeature:
    """Base for a synchronous feature client. Makes an :class:`AutessaClient` unless given one."""

    feature = "core"

    def __init__(self, api_key: str | None = None, *, client: AutessaClient | None = None, **options: Any) -> None:
        self._owns_client = client is None
        self._client = client or AutessaClient(api_key, feature=self.feature, **options)

    @property
    def client(self) -> AutessaClient:
        """The underlying :class:`AutessaClient`."""
        return self._client

    def _request(self, method: str, url_path: str, **kwargs: Any) -> Any:
        kwargs.setdefault("feature", self.feature)
        return self._client.request(method, url_path, **kwargs)

    def close(self) -> None:
        """Close the HTTP connections (only if this object made the client)."""
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


class AsyncFeature:
    """Base for an asyncio feature client. Makes an :class:`AsyncAutessaClient` unless given one."""

    feature = "core"

    def __init__(
        self, api_key: str | None = None, *, client: AsyncAutessaClient | None = None, **options: Any
    ) -> None:
        self._owns_client = client is None
        self._client = client or AsyncAutessaClient(api_key, feature=self.feature, **options)

    @property
    def client(self) -> AsyncAutessaClient:
        """The underlying :class:`AsyncAutessaClient`."""
        return self._client

    async def _request(self, method: str, url_path: str, **kwargs: Any) -> Any:
        kwargs.setdefault("feature", self.feature)
        return await self._client.request(method, url_path, **kwargs)

    async def aclose(self) -> None:
        """Close the HTTP connections (only if this object made the client)."""
        if self._owns_client:
            await self._client.aclose()

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.aclose()
