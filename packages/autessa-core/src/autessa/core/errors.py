# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""The one error type every Autessa package raises, and its subtypes.

Every failed call raises :class:`AutessaError` (or a subtype), whatever shape
the server's error body had. Catch the subtype you care about::

    from autessa.core import AutessaError, RateLimitError

    try:
        firewall.inspect(...)
    except RateLimitError as err:
        print("Slow down, retry after", err.retry_after)
    except AutessaError as err:
        print(err.status, err.code, err.message, err.request_id)
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

import httpx

from .keys import key_hint_for, key_requirement_for

if TYPE_CHECKING:
    from ._generated.models import StoppedToolCall

__all__ = [
    "AutessaError",
    "AuthError",
    "PermissionDeniedError",
    "NotFoundError",
    "ConflictError",
    "RateLimitError",
    "ValidationError",
    "ServerError",
    "BudgetError",
    "AutessaConnectionError",
    "AutessaTimeoutError",
    "AgentToolError",
    "ConfigError",
    "error_from_response",
]

#: Hint added to a 401 on a path the key table doesn't cover.
KEY_401_HINT = "Check that AUTESSA_API_KEY (or api_key=) is a valid key."
#: Hint on every 402 (:class:`BudgetError`).
BUDGET_HINT = "This account is out of credit. Add credit to the account, then try again."


class AutessaError(Exception):
    """An Autessa API call failed.

    Attributes:
        status: The HTTP status (0 when the server was never reached).
        code: A short, stable error code, such as ``RATE_LIMITED``.
        message: A plain-language message.
        request_id: The ``X-Request-Id`` of the call, when the server sent one.
            Include it when you contact support.
        details: Anything else the server said (for example the list of
            errors, or the missing chunk numbers).
        hint: A suggestion for fixing the problem, when there is one.
    """

    def __init__(
        self,
        message: str,
        *,
        status: int = 0,
        code: str = "ERROR",
        request_id: str | None = None,
        details: dict[str, Any] | None = None,
        hint: str | None = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.request_id = request_id
        self.details = details or {}
        self.hint = hint

    def __str__(self) -> str:
        parts = [f"{self.code}: {self.message}" if self.code else self.message]
        if self.status:
            parts.append(f"(HTTP {self.status})")
        if self.hint:
            parts.append(f"Hint: {self.hint}" + ("" if self.hint.endswith((".", "!", "?")) else "."))
        if self.request_id:
            parts.append(f"Request id: {self.request_id}.")
        return " ".join(parts)

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(status={self.status!r}, code={self.code!r}, "
            f"message={self.message!r}, request_id={self.request_id!r})"
        )

    def to_dict(self) -> dict[str, Any]:
        """The error as JSON: ``status``, ``code``, ``message``, and ``requestId``, ``details`` and ``hint`` when set."""
        out: dict[str, Any] = {"status": self.status, "code": self.code, "message": self.message}
        if self.request_id:
            out["requestId"] = self.request_id
        if self.details:
            out["details"] = self.details
        if self.hint:
            out["hint"] = self.hint
        return out


class AuthError(AutessaError):
    """401: the key is missing or wrong, or is not allowed this resource."""


class PermissionDeniedError(AutessaError):
    """403: the key is valid but not allowed to do this.

    Other Autessa libraries call this ``PermissionError``. Python already has a
    built-in with that name, so here it is ``PermissionDeniedError``.
    """


class NotFoundError(AutessaError):
    """404: the thing you asked for does not exist (or is not visible to this key)."""


class ConflictError(AutessaError):
    """409: the resource is in a state that does not allow this call."""


class RateLimitError(AutessaError):
    """429: too many requests. ``retry_after`` is the wait the server asked for, in seconds."""

    def __init__(self, message: str, *, retry_after: float | None = None, **kwargs: Any) -> None:
        super().__init__(message, **kwargs)
        self.retry_after = retry_after


class ValidationError(AutessaError):
    """400 or 422: the request is invalid. ``details`` says what was wrong."""


class ServerError(AutessaError):
    """5xx: something failed on Autessa's side. Safe to retry idempotent calls."""


class BudgetError(AutessaError):
    """402: the account is out of credit. Never retried.

    ``code`` is the server's code (usually ``BUDGET_EXCEEDED``) and ``hint`` says
    to add credit.
    """


class AutessaConnectionError(AutessaError, ConnectionError):
    """The server could not be reached (network error or timeout).

    It is also a subclass of Python's built-in :class:`ConnectionError`, so
    ``except ConnectionError`` catches it too.
    """


class AutessaTimeoutError(AutessaError, TimeoutError):
    """A wait (for a job, item, deployment or approval) ran past its time limit.

    It is also a subclass of Python's built-in :class:`TimeoutError`.
    """


class AgentToolError(AutessaError):
    """An agent tool reported an error, or the call was stopped (``isError`` was true).

    ``stopped`` is set when the call was stopped: why, and the verification to run when the person has to verify first.
    """

    def __init__(self, message: str, *, stopped: StoppedToolCall | None = None, **kwargs: Any) -> None:
        super().__init__(message, **kwargs)
        self.stopped = stopped


class ConfigError(AutessaError, ValueError):
    """The library is not set up correctly, for example no API key was found."""


_DEFAULT_CODES = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    402: "BUDGET_EXCEEDED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    409: "CONFLICT",
    422: "UNPROCESSABLE",
    429: "RATE_LIMITED",
}

def _error_class(status: int) -> type[AutessaError]:
    if status == 401:
        return AuthError
    if status == 402:
        return BudgetError
    if status == 403:
        return PermissionDeniedError
    if status == 404:
        return NotFoundError
    if status == 409:
        return ConflictError
    if status == 429:
        return RateLimitError
    if status in (400, 422):
        return ValidationError
    if status >= 500:
        return ServerError
    return AutessaError


def parse_retry_after(value: str | None) -> float | None:
    """Read a ``Retry-After`` header (seconds or an HTTP date) as seconds."""
    if not value:
        return None
    value = value.strip()
    try:
        return max(0.0, float(value))
    except ValueError:
        pass
    try:
        from datetime import datetime, timezone
        from email.utils import parsedate_to_datetime

        when = parsedate_to_datetime(value)
        if when.tzinfo is None:
            when = when.replace(tzinfo=timezone.utc)
        return max(0.0, (when - datetime.now(timezone.utc)).total_seconds())
    except (TypeError, ValueError, IndexError):
        return None


def _as_text(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        for key in ("message", "errorMessage", "detail", "error"):
            if isinstance(value.get(key), str):
                return value[key]
    return json.dumps(value, default=str)


def _normalize_body(body: Any) -> tuple[str | None, str | None, str | None, dict[str, Any]]:
    """Return (code, message, hint, details) from any error body Autessa sends."""
    code: str | None = None
    message: str | None = None
    hint: str | None = None
    details: dict[str, Any] = {}
    if not isinstance(body, dict):
        if isinstance(body, str) and body.strip():
            message = body.strip()
        return code, message, hint, details

    # Shape 3: {"error": {"code", "message", "hint", "details"}} (or "error": "text").
    err = body.get("error")
    if isinstance(err, dict):
        code = err.get("code") or None
        message = err.get("message") or None
        hint = err.get("hint") or None
        if isinstance(err.get("details"), dict):
            details.update(err["details"])
        elif err.get("details") is not None:
            details["details"] = err["details"]
    elif isinstance(err, str) and err:
        message = err

    # Shape 2: {"errorCode", "errorMessage"} (call redaction).
    if body.get("errorCode") and not code:
        code = str(body["errorCode"])
    if body.get("errorMessage") and not message:
        message = str(body["errorMessage"])

    # Shape 1: {"errors": [...]}.
    errors = body.get("errors")
    if isinstance(errors, list) and errors:
        texts = [_as_text(e) for e in errors]
        details["errors"] = errors
        if not message:
            message = "; ".join(texts)
    elif isinstance(errors, str) and errors and not message:
        message = errors

    if body.get("hint") and not hint:
        hint = str(body["hint"])
    if not message and isinstance(body.get("message"), str):
        message = body["message"]
    if not code and isinstance(body.get("code"), str):
        code = body["code"]
    for key, value in body.items():
        if key in ("error", "errors", "errorCode", "errorMessage", "hint", "message", "code", "deprecationWarnings"):
            continue
        details.setdefault(key, value)
    return code, message, hint, details


def is_autessa_error_body(body: Any) -> bool:
    """True for an error body in one of the shapes Autessa's API sends (``{"errors": [...]}``,
    ``{"errorCode", "errorMessage"}``, ``{"error": {...}}`` or the framework's ``{"error": "Forbidden", ...}``),
    as opposed to an HTML page, plain text, an empty body or a bare ``{"message"}`` from something in between."""
    if not isinstance(body, dict):
        return False
    errors = body.get("errors")
    if isinstance(errors, list) and errors:
        return True
    if isinstance(body.get("errorCode"), str) or isinstance(body.get("errorMessage"), str):
        return True
    return isinstance(body.get("error"), (dict, str))


def error_from_response(response: httpx.Response, *, path: str | None = None) -> AutessaError:
    """Build the right :class:`AutessaError` subtype from an error response.

    Understands every error body Autessa sends: ``{"errors": [...]}``,
    ``{"errorCode", "errorMessage"}`` and ``{"error": {"code", "message", "hint", "details"}}``.
    On a 401 or 403 the hint says which key works for the call and where to set it
    (a hint the server sent wins); the server's message is kept as it is.
    """
    status = response.status_code
    request_id = response.headers.get("x-request-id")
    try:
        body: Any = response.json()
    except (ValueError, UnicodeDecodeError):
        body = response.text
    code, message, hint, details = _normalize_body(body)
    if not message:
        message = response.reason_phrase or f"HTTP {status}"
    if not code:
        code = _DEFAULT_CODES.get(status, "SERVER_ERROR" if status >= 500 else "ERROR")
    req_path = path if path is not None else response.request.url.path if response.request else ""
    # Only when Autessa itself refused the key: an HTML page or bare body from a proxy, CDN or firewall in
    # between says nothing about the key. Neither does a refused session: that is about the conversation.
    if status in (401, 403) and not hint and is_autessa_error_body(body) and not code.startswith("SESSION_"):
        hint = key_hint_for(req_path, "reach", message, status)
        if hint is None and status == 401 and key_requirement_for(req_path) is None:
            hint = KEY_401_HINT
    if status == 402:
        hint = BUDGET_HINT
    cls = _error_class(status)
    kwargs: dict[str, Any] = {
        "status": status,
        "code": code,
        "request_id": request_id,
        "details": details,
        "hint": hint,
    }
    if cls is RateLimitError:
        return RateLimitError(message, retry_after=parse_retry_after(response.headers.get("retry-after")), **kwargs)
    return cls(message, **kwargs)
