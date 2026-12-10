# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Agent tools: the built-in Autessa tools (search, messages, approvals) plus your own tools."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from ._client import path
from ._feature import AsyncFeature, SyncFeature
from ._generated.models import AgentTool, AgentToolInvokeResponse, AgentToolsListResponse
from .errors import AgentToolError

__all__ = ["AgentTools", "AsyncAgentTools", "BUILTIN_TOOLS"]

#: The built-in tools (``transfer_call`` only appears in phone sessions).
BUILTIN_TOOLS = (
    "autessadb_search",
    "drive_search",
    "drive_read",
    "send_sms",
    "send_email",
    "request_approval",
    "get_approval",
    "transfer_call",
)


def _invoke_body(input: Mapping[str, Any] | None, session_id: str | None) -> dict[str, Any]:
    body: dict[str, Any] = {"input": dict(input or {})}
    if session_id:
        body["sessionId"] = session_id
    return body


def _check(name: str, result: AgentToolInvokeResponse) -> Any:
    if result.is_error:
        output = result.output
        message = None
        if isinstance(output, str):
            message = output
        elif isinstance(output, dict):
            message = output.get("message") or output.get("error")
        raise AgentToolError(
            f"The tool {name} reported an error: {message or output!r}",
            code="TOOL_ERROR",
            details={"tool": name, "output": output},
        )
    return result.output


class AgentTools(SyncFeature):
    """List and run agent tools.

    Example::

        tools = AgentTools()
        for tool in tools.list():
            print(tool.name, "-", tool.description)
        print(tools.run("drive_search", {"query": "refund policy"}))
    """

    feature = "agent-tools"

    def list(self, include: Sequence[str] = ("builtin", "tenant")) -> list[AgentTool]:
        """Return the tools this key may run. ``include`` picks ``builtin`` and/or ``tenant`` tools."""
        data = self._request("GET", "/clients/agent-tools", params={"include": list(include)})
        return list(AgentToolsListResponse.model_validate(data).tools or [])

    def invoke(
        self, name: str, input: Mapping[str, Any] | None = None, *, session_id: str | None = None
    ) -> AgentToolInvokeResponse:
        """Run a tool and return ``{output, is_error}`` without raising on a tool error."""
        data = self._request(
            "POST", path("/clients/agent-tools/{name}/invoke", name=name), json=_invoke_body(input, session_id)
        )
        return AgentToolInvokeResponse.model_validate(data)

    def run(self, name: str, input: Mapping[str, Any] | None = None, *, session_id: str | None = None) -> Any:
        """Run a tool and return its output. Raises :class:`AgentToolError` if the tool fails."""
        return _check(name, self.invoke(name, input, session_id=session_id))


class AsyncAgentTools(AsyncFeature):
    """Async version of :class:`AgentTools`."""

    feature = "agent-tools"

    async def list(self, include: Sequence[str] = ("builtin", "tenant")) -> list[AgentTool]:
        """Return the tools this key may run."""
        data = await self._request("GET", "/clients/agent-tools", params={"include": list(include)})
        return list(AgentToolsListResponse.model_validate(data).tools or [])

    async def invoke(
        self, name: str, input: Mapping[str, Any] | None = None, *, session_id: str | None = None
    ) -> AgentToolInvokeResponse:
        """Run a tool and return ``{output, is_error}``."""
        data = await self._request(
            "POST", path("/clients/agent-tools/{name}/invoke", name=name), json=_invoke_body(input, session_id)
        )
        return AgentToolInvokeResponse.model_validate(data)

    async def run(self, name: str, input: Mapping[str, Any] | None = None, *, session_id: str | None = None) -> Any:
        """Run a tool and return its output. Raises :class:`AgentToolError` if the tool fails."""
        return _check(name, await self.invoke(name, input, session_id=session_id))
