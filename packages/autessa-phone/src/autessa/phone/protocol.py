# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""The websocket protocol between an Autessa phone number and your own agent.

Autessa connects to your ``wss://`` URL for each call and sends JSON text
messages. In ``AUDIO`` mode, audio is base64 mu-law at 8 kHz, both ways.

Autessa sends you: ``start``, ``media``, ``dtmf``, ``mark``, ``stop``, ``error`` and (TEXT mode) ``prompt``.
You send back: ``media``, ``clear``, ``mark``, ``transfer``, ``hangup`` and (TEXT mode) ``text``.

A ``mark`` you send comes back, with the same ``name``, when playback reaches it.

An ``error`` message reports something Autessa refused, and the call goes on. For
example, a ``transfer`` to a number that is not on the transfer allow-list gets
``{"event": "error", "code": "TRANSFER_NOT_ALLOWED", "message": ...}``; read it with
:func:`error_event` and tell your agent, so it can say so to the caller.

Example (AUDIO mode, echo the caller back)::

    msg = parse_message(raw)
    if msg["event"] == "media":
        await ws.send_text(media(msg["payloadB64"]))
"""

from __future__ import annotations

import base64
import hmac
import inspect
import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any, Union

__all__ = [
    "SAMPLE_RATE_HZ",
    "ENCODING",
    "SERVER_EVENTS",
    "CLIENT_EVENTS",
    "ProtocolError",
    "ErrorEvent",
    "TRANSFER_NOT_ALLOWED",
    "parse_message",
    "message_handler",
    "error_event",
    "is_transfer_refused",
    "check_auth",
    "media",
    "media_bytes",
    "clear",
    "mark",
    "transfer",
    "hangup",
    "text",
    "decode_media",
]

SAMPLE_RATE_HZ = 8000
ENCODING = "mulaw"
#: Events Autessa sends to your websocket.
SERVER_EVENTS = frozenset({"start", "media", "dtmf", "stop", "prompt", "mark", "error"})
#: Events your websocket may send back.
CLIENT_EVENTS = frozenset({"media", "text", "clear", "mark", "transfer", "hangup"})

_REQUIRED = {
    "start": ("callId",),
    "media": ("payloadB64",),
    "dtmf": ("digit",),
    "stop": (),
    "prompt": ("text",),
    "mark": ("name",),
    "error": ("code",),
}

#: The ``error`` code Autessa sends when a ``transfer`` target is not on the allow-list.
TRANSFER_NOT_ALLOWED = "TRANSFER_NOT_ALLOWED"


class ProtocolError(ValueError):
    """A message did not follow the protocol."""


def parse_message(raw: str | bytes | dict[str, Any]) -> dict[str, Any]:
    """Parse and check one message from Autessa. Returns the JSON object.

    Raises:
        ProtocolError: for bad JSON, an unknown event, or a missing field.
    """
    if isinstance(raw, dict):
        msg = raw
    else:
        try:
            msg = json.loads(raw)
        except (ValueError, UnicodeDecodeError) as exc:
            raise ProtocolError(f"Not JSON: {exc}") from None
    if not isinstance(msg, dict):
        raise ProtocolError("A message must be a JSON object.")
    event = msg.get("event")
    if event not in SERVER_EVENTS:
        raise ProtocolError(f"Unknown event: {event!r}")
    for field in _REQUIRED[event]:
        if msg.get(field) in (None, ""):
            raise ProtocolError(f"The {event} message needs {field}.")
    return msg


@dataclass(frozen=True)
class ErrorEvent:
    """An ``error`` message from Autessa: something it refused. The call continues.

    Attributes:
        code: A stable code, such as ``TRANSFER_NOT_ALLOWED``.
        message: A plain-language message you can pass to your agent.
        raw: The whole message.
    """

    code: str
    message: str
    raw: dict[str, Any] = field(default_factory=dict, compare=False, repr=False)

    @property
    def transfer_not_allowed(self) -> bool:
        """True when a ``transfer`` was refused because the number is not on the allow-list."""
        return self.code == TRANSFER_NOT_ALLOWED

    @property
    def to(self) -> str | None:
        """The refused transfer target, when Autessa names it."""
        value = self.raw.get("to")
        return value if isinstance(value, str) else None


def error_event(message: dict[str, Any]) -> ErrorEvent | None:
    """The typed :class:`ErrorEvent` for an ``error`` message, or None for any other event."""
    if not isinstance(message, dict) or message.get("event") != "error":
        return None
    code = str(message.get("code") or "ERROR")
    text_ = message.get("message")
    if not isinstance(text_, str) or not text_:
        text_ = "The transfer was not allowed." if code == TRANSFER_NOT_ALLOWED else f"Autessa refused the request ({code})."
    return ErrorEvent(code=code, message=text_, raw=dict(message))


def is_transfer_refused(message: dict[str, Any]) -> bool:
    """True for ``{"event": "error", "code": "TRANSFER_NOT_ALLOWED"}``."""
    event = error_event(message)
    return bool(event and event.transfer_not_allowed)


Handler = Callable[[dict[str, Any]], Union[Awaitable[None], None]]


def message_handler(
    *,
    on_start: Handler | None = None,
    on_media: Handler | None = None,
    on_dtmf: Handler | None = None,
    on_stop: Handler | None = None,
    on_prompt: Handler | None = None,
    on_mark: Handler | None = None,
    on_transfer_not_allowed: Handler | None = None,
    on_error: Handler | None = None,
) -> Callable[[str | bytes | dict[str, Any]], Awaitable[dict[str, Any]]]:
    """Route each websocket message to its callback, and return the parsed message.

    Callbacks take the message and may be plain or async. A refused transfer goes
    to ``on_transfer_not_allowed``, or to ``on_error`` when that is not set. An
    ``error`` message is never raised, and the call goes on::

        handle = message_handler(
            on_prompt=answer,
            on_transfer_not_allowed=lambda m: ws.send(text("I can't transfer you to that number.")),
        )
        async for raw in ws:
            await handle(raw)
    """
    handlers: dict[str, Handler | None] = {
        "start": on_start,
        "media": on_media,
        "dtmf": on_dtmf,
        "stop": on_stop,
        "prompt": on_prompt,
        "mark": on_mark,
        "error": on_error,
    }

    async def handle(raw: str | bytes | dict[str, Any]) -> dict[str, Any]:
        message = parse_message(raw)
        handler = handlers[message["event"]]
        if on_transfer_not_allowed is not None and is_transfer_refused(message):
            handler = on_transfer_not_allowed
        if handler is not None:
            result = handler(message)
            if inspect.isawaitable(result):
                await result
        return message

    return handle


def check_auth(start_message: dict[str, Any], expected_secret: str | None) -> bool:
    """True if the ``start`` message's ``auth`` matches your secret (or no secret is set)."""
    if not expected_secret:
        return True
    got = start_message.get("auth")
    if not isinstance(got, str):
        return False
    return hmac.compare_digest(got.encode(), expected_secret.encode())


def decode_media(message: dict[str, Any]) -> bytes:
    """The raw mu-law bytes in a ``media`` message."""
    return base64.b64decode(message["payloadB64"])


def _dump(obj: dict[str, Any]) -> str:
    return json.dumps(obj, separators=(",", ":"))


def media(payload_b64: str) -> str:
    """Play audio to the caller (AUDIO mode). ``payload_b64`` is base64 mu-law 8 kHz."""
    return _dump({"event": "media", "payloadB64": payload_b64})


def media_bytes(mulaw: bytes) -> str:
    """Like :func:`media`, from raw mu-law bytes."""
    return media(base64.b64encode(mulaw).decode("ascii"))


def clear() -> str:
    """Stop playing queued audio now, for example when the caller interrupts (AUDIO mode)."""
    return _dump({"event": "clear"})


def mark(name: str) -> str:
    """Put a named marker in the outgoing audio (AUDIO mode)."""
    return _dump({"event": "mark", "name": name})


def transfer(to: str) -> str:
    """Transfer the call to another number.

    A number that is not on the company's or the number's transfer allow-list is
    refused: Autessa answers with an ``error`` message (code ``TRANSFER_NOT_ALLOWED``)
    and the call continues.
    """
    return _dump({"event": "transfer", "to": to})


def hangup() -> str:
    """End the call."""
    return _dump({"event": "hangup"})


def text(value: str, *, final: bool = True) -> str:
    """Say something to the caller (TEXT mode). Send ``final=False`` for partial text."""
    return _dump({"event": "text", "text": value, "final": final})
