# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Agent tools: the built-in Autessa tools (search, messages, approvals) plus your own tools."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from ._client import path
from ._feature import AsyncFeature, SyncFeature, json_content, to_json_value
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


def _invoke_request(
    name: str,
    input: Mapping[str, Any] | None,
    session_id: str | None,
    firewall_id: str | None,
    subject_id: str | None,
    voice: bool,
    timeout: float | None,
    max_attempts: int | None,
) -> dict[str, Any]:
    body: dict[str, Any] = {"input": to_json_value(dict(input or {}), "input")}
    if session_id:
        body["sessionId"] = session_id
    if firewall_id:
        body["firewallId"] = firewall_id
    if subject_id:
        body["subjectId"] = subject_id
    if voice:
        body["voice"] = True
    return {
        "method": "POST",
        "url_path": path("/clients/agent-tools/{name}/invoke", name=name),
        "timeout": timeout,
        "max_attempts": max_attempts,
        **json_content(body),
    }


def _check(name: str, result: AgentToolInvokeResponse) -> Any:
    if result.is_error or result.stopped is not None:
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
            stopped=result.stopped,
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
        self,
        name: str,
        input: Mapping[str, Any] | None = None,
        *,
        session_id: str | None = None,
        firewall_id: str | None = None,
        subject_id: str | None = None,
        voice: bool = False,
        timeout: float | None = None,
        max_attempts: int | None = None,
    ) -> AgentToolInvokeResponse:
        """Run a tool and return ``{output, is_error, stopped}`` without raising on a tool error.

        When ``stopped`` is set, never use ``output`` as a result.

        Args:
            name: The tool's name.
            input: The tool's arguments.
            session_id: Ties the call to a conversation, for history. With a ``firewall_id``, or for a tool that needs
                a verified person, it is the signed session id: ``Firewall.run_autessa_tool`` in ``autessa-firewall``
                gets one and asks the person for you.
            firewall_id: Which external agent runs the tool: its firewall config decides, on Autessa's side. Without it
                there is no firewall.
            subject_id: Your own id for the person, exactly as the session was started with. From your server's
                sign-in, never from the browser or the model.
            voice: The person speaks their answers, as on a phone call.
            timeout: Seconds to wait for this call.
            max_attempts: Tries for this call. 1 never runs a tool a second time.
        """
        request = _invoke_request(name, input, session_id, firewall_id, subject_id, voice, timeout, max_attempts)
        return AgentToolInvokeResponse.model_validate(self._request(**request))

    def run(
        self,
        name: str,
        input: Mapping[str, Any] | None = None,
        *,
        session_id: str | None = None,
        firewall_id: str | None = None,
        subject_id: str | None = None,
        voice: bool = False,
        timeout: float | None = None,
        max_attempts: int | None = None,
    ) -> Any:
        """Run a tool and return its output. Same options as :meth:`invoke`.

        Raises :class:`AgentToolError` if the tool fails or the call was stopped (``error.stopped`` says why).
        """
        return _check(
            name,
            self.invoke(
                name, input, session_id=session_id, firewall_id=firewall_id, subject_id=subject_id, voice=voice,
                timeout=timeout, max_attempts=max_attempts,
            ),
        )


class AsyncAgentTools(AsyncFeature):
    """Async version of :class:`AgentTools`."""

    feature = "agent-tools"

    async def list(self, include: Sequence[str] = ("builtin", "tenant")) -> list[AgentTool]:
        """Return the tools this key may run."""
        data = await self._request("GET", "/clients/agent-tools", params={"include": list(include)})
        return list(AgentToolsListResponse.model_validate(data).tools or [])

    async def invoke(
        self,
        name: str,
        input: Mapping[str, Any] | None = None,
        *,
        session_id: str | None = None,
        firewall_id: str | None = None,
        subject_id: str | None = None,
        voice: bool = False,
        timeout: float | None = None,
        max_attempts: int | None = None,
    ) -> AgentToolInvokeResponse:
        """Run a tool and return ``{output, is_error, stopped}``. See :meth:`AgentTools.invoke`."""
        request = _invoke_request(name, input, session_id, firewall_id, subject_id, voice, timeout, max_attempts)
        return AgentToolInvokeResponse.model_validate(await self._request(**request))

    async def run(
        self,
        name: str,
        input: Mapping[str, Any] | None = None,
        *,
        session_id: str | None = None,
        firewall_id: str | None = None,
        subject_id: str | None = None,
        voice: bool = False,
        timeout: float | None = None,
        max_attempts: int | None = None,
    ) -> Any:
        """Run a tool and return its output. Raises :class:`AgentToolError` if it fails or was stopped."""
        return _check(
            name,
            await self.invoke(
                name, input, session_id=session_id, firewall_id=firewall_id, subject_id=subject_id, voice=voice,
                timeout=timeout, max_attempts=max_attempts,
            ),
        )
