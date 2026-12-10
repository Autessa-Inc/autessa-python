# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Send SMS and email through your Autessa message tools.

It uses the agent-tools endpoints.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from autessa.core import (
    AgentToolError,
    AsyncAgentTools,
    AsyncAutessaClient,
    AsyncFeature,
    AgentTools,
    AutessaClient,
    AutessaError,
    SyncFeature,
    build_body,
)
from autessa.core.models import SendEmailInput, SendSmsInput

__version__ = "0.1.0"

__all__ = ["Messaging", "AsyncMessaging", "AgentToolError", "AutessaClient", "AsyncAutessaClient", "AutessaError"]


def _sms(to: str, body: str, from_: str | None) -> dict[str, Any]:
    return build_body(SendSmsInput, to=to, body=body, from_=from_)


def _email(to: str | Sequence[str], subject: str, body: str, html: bool | None) -> dict[str, Any]:
    recipients = to if isinstance(to, str) else ", ".join(to)
    return build_body(SendEmailInput, to=recipients, subject=subject, body=body, html=html)


class Messaging(SyncFeature):
    """Send SMS and email from your company's Autessa numbers and addresses.

    Example::

        from autessa.messaging import Messaging

        messaging = Messaging()
        messaging.send_sms(to="+15555550123", body="Your order has shipped.")
    """

    feature = "messaging"

    def __init__(self, api_key: str | None = None, *, client: AutessaClient | None = None, **options: Any) -> None:
        super().__init__(api_key, client=client, **options)
        self._tools = AgentTools(client=self._client)
        self._tools.feature = self.feature

    @property
    def tools(self) -> AgentTools:
        """The agent tools this uses, on the same client, for running other agent tools."""
        return self._tools

    def send_sms(self, to: str, body: str, *, from_: str | None = None, session_id: str | None = None) -> Any:
        """Send a text message. ``to`` is an E.164 number like ``+15555550123``.

        Returns the tool's output. Raises :class:`AgentToolError` if sending failed.
        """
        return self._tools.run("send_sms", _sms(to, body, from_), session_id=session_id)

    def send_email(
        self,
        to: str | Sequence[str],
        subject: str,
        body: str,
        *,
        html: bool | None = None,
        session_id: str | None = None,
    ) -> Any:
        """Send an email. Set ``html=True`` when ``body`` is HTML."""
        return self._tools.run("send_email", _email(to, subject, body, html), session_id=session_id)


class AsyncMessaging(AsyncFeature):
    """Async version of :class:`Messaging`."""

    feature = "messaging"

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

    async def send_sms(self, to: str, body: str, *, from_: str | None = None, session_id: str | None = None) -> Any:
        """Send a text message (async)."""
        return await self._tools.run("send_sms", _sms(to, body, from_), session_id=session_id)

    async def send_email(
        self,
        to: str | Sequence[str],
        subject: str,
        body: str,
        *,
        html: bool | None = None,
        session_id: str | None = None,
    ) -> Any:
        """Send an email (async)."""
        return await self._tools.run("send_email", _email(to, subject, body, html), session_id=session_id)
