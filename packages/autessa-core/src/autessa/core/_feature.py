# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Shared plumbing for the feature packages."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pydantic

from ._client import AsyncAutessaClient, AutessaClient
from .errors import ValidationError

if TYPE_CHECKING:
    from typing_extensions import Self

__all__ = ["SyncFeature", "AsyncFeature", "build_body"]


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
