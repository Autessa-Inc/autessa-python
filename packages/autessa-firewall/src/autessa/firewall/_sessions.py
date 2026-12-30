# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Turn your conversation ids into signed firewall session ids, and keep them until shortly before they end."""

from __future__ import annotations

import os
import threading
import time
from collections import OrderedDict
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import Any, Literal

from autessa.core import AutessaError, PermissionDeniedError, RateLimitError

from ._conversation import check_conversation_id
from ._decision import fail_mode_applies
from .signing import sign_conversation

Environment = Literal["PRODUCTION", "SANDBOX"]

_PATH = "/clients/aaf/session/start"
_MAX_AGE = 8 * 24 * 60 * 60.0
#: A new id is fetched this long before the old one ends.
_RENEW_BEFORE = 60 * 60.0
#: Ids kept in memory; the least recently used goes first. A dropped one is started again when needed.
_MAX_KEPT = 10_000

_Key = tuple[str, str]
_Kept = tuple[str, float]


def is_signed_session_id(value: Any) -> bool:
    """True for an id made by ``session/start`` or signed by your server, rather than your own conversation id."""
    return isinstance(value, str) and value.startswith("aafs1.")


class _Sessions:
    """What the sync and async versions share: the ids in memory, signing here, and reading the server's answer."""

    def __init__(self, secret: str | None, environment: Environment | None, timeout: float) -> None:
        self._secret = secret
        #: The longest to wait for a new id, retries included.
        self._timeout = timeout
        self._environment = environment
        self._kept: OrderedDict[_Key, _Kept] = OrderedDict()
        self._lock = threading.Lock()

    def _find(self, key: _Key) -> _Kept | None:
        with self._lock:
            kept = self._kept.get(key)
            if kept is not None:
                self._kept.move_to_end(key)
            return kept

    def _keep(self, key: _Key, kept: _Kept) -> str:
        with self._lock:
            self._kept[key] = kept
            self._kept.move_to_end(key)
            if len(self._kept) > _MAX_KEPT:
                self._kept.popitem(last=False)
        return kept[0]

    def _signed_here(self, conversation_id: str, subject_id: str | None) -> _Kept | None:
        secret = self._secret if self._secret is not None else (os.environ.get("AUTESSA_SESSION_SECRET") or None)
        if secret is None:
            return None
        return sign_conversation(secret, conversation_id, subject_id), time.time() + _MAX_AGE

    def _body(self, conversation_id: str, subject_id: str | None) -> dict[str, Any]:
        body: dict[str, Any] = {"conversationId": conversation_id}
        if subject_id:
            body["subjectId"] = subject_id
        if self._environment:
            body["environment"] = self._environment
        return body

    @staticmethod
    def _read(answer: Any) -> _Kept:
        session_id = answer.get("sessionId") if isinstance(answer, dict) else None
        if not is_signed_session_id(session_id):
            raise AutessaError(
                "session/start returned no session id. Check AUTESSA_BASE_URL and any proxy in between.",
                status=200,
                code="BAD_RESPONSE",
            )
        try:
            ends = datetime.fromisoformat(str(answer.get("expiresAt")).replace("Z", "+00:00"))
            if ends.tzinfo is None:
                ends = ends.replace(tzinfo=timezone.utc)
            return session_id, ends.timestamp()
        except ValueError:
            return session_id, time.time() + _MAX_AGE

    @staticmethod
    def _still_works(kept: _Kept | None, now: float, err: AutessaError) -> bool:
        """Whether the old id can be used: it hasn't ended, and there is no new one right now."""
        return (
            kept is not None and now < kept[1] and (fail_mode_applies(err) or isinstance(err, RateLimitError))
        )

    def _limits(self, timeout: float | None) -> dict[str, float]:
        longest = self._timeout if timeout is None else timeout
        return {"timeout": longest, "total_timeout": longest}

    @staticmethod
    def _explain(err: PermissionDeniedError) -> PermissionDeniedError:
        if err.code.startswith("SESSION_"):
            return err
        return PermissionDeniedError(
            "This API key can't start firewall sessions: it needs the AAF_SESSION_START permission. "
            f"({err.message})",
            status=err.status,
            code="SESSION_START_NOT_ALLOWED",
            request_id=err.request_id,
            details=err.details,
            hint="Add AAF_SESSION_START to the key in Autessa, or set AUTESSA_SESSION_SECRET to sign session ids on "
            "your own server.",
        )


class FirewallSessions(_Sessions):
    """Turns your conversation ids into signed session ids and keeps them in memory.

    :class:`Firewall` uses it on every check, so you only need it to hand a browser the signed id.
    """

    def __init__(
        self,
        request: Callable[..., Any],
        secret: str | None = None,
        environment: Environment | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(secret, environment, timeout)
        self._request = request

    def get(self, conversation_id: str, subject_id: str | None = None, *, timeout: float | None = None) -> str:
        """The signed id for a conversation and the person in it.

        Send the same ``subject_id`` with every check of the conversation. An id that is already signed is returned
        as it is. ``timeout`` is the longest to wait for a new one; the firewall's own when left out.
        """
        if is_signed_session_id(conversation_id):
            return conversation_id
        key = (check_conversation_id(conversation_id), subject_id or "")
        kept, now = self._find(key), time.time()
        if kept is not None and now < kept[1] - _RENEW_BEFORE:
            return kept[0]
        try:
            return self._start(key, timeout)
        except AutessaError as err:
            if kept is not None and self._still_works(kept, now, err):
                return kept[0]
            raise

    def renew(
        self, conversation_id: str, subject_id: str | None, used: str, *, timeout: float | None = None
    ) -> str:
        """A new id after ``SESSION_EXPIRED``. ``used`` is the id that was refused."""
        key = (conversation_id, subject_id or "")
        kept = self._find(key)
        # Another check may have renewed it already.
        return kept[0] if kept is not None and kept[0] != used else self._start(key, timeout)

    def _start(self, key: _Key, timeout: float | None) -> str:
        conversation_id, subject_id = key
        kept = self._signed_here(conversation_id, subject_id)
        if kept is None:
            try:
                body = self._body(conversation_id, subject_id)
                kept = self._read(self._request("POST", _PATH, json=body, **self._limits(timeout)))
            except PermissionDeniedError as err:
                raise self._explain(err) from err
        return self._keep(key, kept)


class AsyncFirewallSessions(_Sessions):
    """Async version of :class:`FirewallSessions`."""

    def __init__(
        self,
        request: Callable[..., Awaitable[Any]],
        secret: str | None = None,
        environment: Environment | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(secret, environment, timeout)
        self._request = request

    async def get(self, conversation_id: str, subject_id: str | None = None, *, timeout: float | None = None) -> str:
        """The signed id for a conversation and the person in it. See :meth:`FirewallSessions.get`."""
        if is_signed_session_id(conversation_id):
            return conversation_id
        key = (check_conversation_id(conversation_id), subject_id or "")
        kept, now = self._find(key), time.time()
        if kept is not None and now < kept[1] - _RENEW_BEFORE:
            return kept[0]
        try:
            return await self._start(key, timeout)
        except AutessaError as err:
            if kept is not None and self._still_works(kept, now, err):
                return kept[0]
            raise

    async def renew(
        self, conversation_id: str, subject_id: str | None, used: str, *, timeout: float | None = None
    ) -> str:
        """A new id after ``SESSION_EXPIRED``. ``used`` is the id that was refused."""
        key = (conversation_id, subject_id or "")
        kept = self._find(key)
        return kept[0] if kept is not None and kept[0] != used else await self._start(key, timeout)

    async def _start(self, key: _Key, timeout: float | None) -> str:
        conversation_id, subject_id = key
        kept = self._signed_here(conversation_id, subject_id)
        if kept is None:
            try:
                body = self._body(conversation_id, subject_id)
                kept = self._read(await self._request("POST", _PATH, json=body, **self._limits(timeout)))
            except PermissionDeniedError as err:
                raise self._explain(err) from err
        return self._keep(key, kept)
