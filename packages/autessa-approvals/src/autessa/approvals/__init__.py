# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Ask a person to approve an agent action, and wait for the answer.

It uses the agent-tools endpoints (the built-in ``request_approval`` and
``get_approval`` tools).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from autessa.core import (
    AgentToolError,
    AgentTools,
    AsyncAgentTools,
    AsyncAutessaClient,
    AsyncFeature,
    AutessaClient,
    AutessaError,
    AutessaTimeoutError,
    SyncFeature,
    async_wait_until,
    build_body,
    wait_until,
)
from autessa.core.models import ApprovalDecision, GetApprovalInput, RequestApprovalInput, RequestApprovalOutput

__version__ = "0.2.0"

__all__ = [
    "Approvals",
    "AsyncApprovals",
    "ApprovalDecision",
    "RequestApprovalOutput",
    "AgentToolError",
    "AutessaTimeoutError",
    "AutessaClient",
    "AsyncAutessaClient",
    "AutessaError",
]


def _request_body(title: str, details: str | None, approvers: Sequence[str] | None, timeout: int) -> dict[str, Any]:
    return build_body(
        RequestApprovalInput,
        title=title,
        details=details,
        approvers=list(approvers) if approvers is not None else None,
        timeout_sec=timeout,
    )


def _decided(decision: ApprovalDecision) -> bool:
    return decision.decision != "PENDING"


class Approvals(SyncFeature):
    """Ask a person to approve something, then wait for APPROVED, DENIED or EXPIRED.

    Example::

        from autessa.approvals import Approvals

        approvals = Approvals()
        ask = approvals.request("Refund $120 to order 1042?", timeout=900)
        decision = approvals.wait(ask.approval_id)
        print(decision.decision, decision.by)
    """

    feature = "approvals"

    def __init__(self, api_key: str | None = None, *, client: AutessaClient | None = None, **options: Any) -> None:
        super().__init__(api_key, client=client, **options)
        self._tools = AgentTools(client=self._client)
        self._tools.feature = self.feature

    @property
    def tools(self) -> AgentTools:
        """The agent tools this uses, on the same client, for running other agent tools."""
        return self._tools

    def request(
        self,
        title: str,
        *,
        details: str | None = None,
        approvers: Sequence[str] | None = None,
        timeout: int = 3600,
        session_id: str | None = None,
    ) -> RequestApprovalOutput:
        """Send an approval request. ``approvers`` are member emails or group names.

        The request expires after ``timeout`` seconds (then the decision is EXPIRED).
        """
        body = _request_body(title, details, approvers, timeout)
        out = self._tools.run("request_approval", body, session_id=session_id)
        return RequestApprovalOutput.model_validate(out)

    def get(self, approval_id: str) -> ApprovalDecision:
        """The current decision: PENDING, APPROVED, DENIED or EXPIRED."""
        out = self._tools.run("get_approval", build_body(GetApprovalInput, approval_id=approval_id))
        return ApprovalDecision.model_validate(out)

    def wait(self, approval_id: str, *, timeout: float | None = None, interval: float = 2.0) -> ApprovalDecision:
        """Wait until the request is decided or expires. ``timeout`` (seconds) stops waiting early."""
        return wait_until(
            lambda: self.get(approval_id),
            _decided,
            timeout=timeout,
            interval=interval,
            max_interval=15.0,
            what=f"approval {approval_id}",
        )

    def request_and_wait(
        self,
        title: str,
        *,
        details: str | None = None,
        approvers: Sequence[str] | None = None,
        timeout: int = 3600,
        session_id: str | None = None,
        wait_timeout: float | None = None,
        interval: float = 2.0,
    ) -> ApprovalDecision:
        """Send an approval request and wait for the answer, in one call.

        ``timeout`` is how long people have to answer (then the decision is EXPIRED).
        ``wait_timeout`` stops waiting earlier; the request then stays open.
        """
        ask = self.request(
            title, details=details, approvers=approvers, timeout=timeout, session_id=session_id
        )
        if not ask.approval_id:
            raise AutessaError("The server did not return an approval id.", code="INVALID_RESPONSE")
        return self.wait(ask.approval_id, timeout=wait_timeout, interval=interval)


class AsyncApprovals(AsyncFeature):
    """Async version of :class:`Approvals`."""

    feature = "approvals"

    def __init__(
        self, api_key: str | None = None, *, client: AsyncAutessaClient | None = None, **options: Any
    ) -> None:
        super().__init__(api_key, client=client, **options)
        self._tools = AsyncAgentTools(client=self._client)
        self._tools.feature = self.feature

    @property
    def tools(self) -> AsyncAgentTools:
        """The agent tools this uses, on the same client, for running other agent tools."""
        return self._tools

    async def request(
        self,
        title: str,
        *,
        details: str | None = None,
        approvers: Sequence[str] | None = None,
        timeout: int = 3600,
        session_id: str | None = None,
    ) -> RequestApprovalOutput:
        """Send an approval request (async). It expires after ``timeout`` seconds."""
        body = _request_body(title, details, approvers, timeout)
        out = await self._tools.run("request_approval", body, session_id=session_id)
        return RequestApprovalOutput.model_validate(out)

    async def get(self, approval_id: str) -> ApprovalDecision:
        """The current decision (async)."""
        out = await self._tools.run("get_approval", build_body(GetApprovalInput, approval_id=approval_id))
        return ApprovalDecision.model_validate(out)

    async def wait(self, approval_id: str, *, timeout: float | None = None, interval: float = 2.0) -> ApprovalDecision:
        """Wait until the request is decided or expires (async)."""
        return await async_wait_until(
            lambda: self.get(approval_id),
            _decided,
            timeout=timeout,
            interval=interval,
            max_interval=15.0,
            what=f"approval {approval_id}",
        )

    async def request_and_wait(
        self,
        title: str,
        *,
        details: str | None = None,
        approvers: Sequence[str] | None = None,
        timeout: int = 3600,
        session_id: str | None = None,
        wait_timeout: float | None = None,
        interval: float = 2.0,
    ) -> ApprovalDecision:
        """Send an approval request and wait for the answer, in one call (async).

        ``timeout`` is how long people have to answer (then the decision is EXPIRED).
        ``wait_timeout`` stops waiting earlier; the request then stays open.
        """
        ask = await self.request(
            title, details=details, approvers=approvers, timeout=timeout, session_id=session_id
        )
        if not ask.approval_id:
            raise AutessaError("The server did not return an approval id.", code="INVALID_RESPONSE")
        return await self.wait(ask.approval_id, timeout=wait_timeout, interval=interval)
