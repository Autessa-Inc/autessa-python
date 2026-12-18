# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Which conversation ids the firewall accepts."""

from __future__ import annotations

import string
from typing import Any, NoReturn

from autessa.core import ValidationError

#: Conversation ids that are a placeholder or a bug, never one conversation. Compared ignoring the case of A to Z.
CONVERSATION_ID_PLACEHOLDERS = frozenset(
    {
        "00000000-0000-0000-0000-000000000000",
        "[object object]",
        "anonymous",
        "chat",
        "conversation",
        "conversation-id",
        "conversation_id",
        "conversationid",
        "default",
        "default-session",
        "demo",
        "demo-session",
        "example",
        "my-conversation",
        "my-session",
        "nan",
        "none",
        "null",
        "placeholder",
        "session",
        "session-id",
        "session_id",
        "sessionid",
        "test",
        "test-session",
        "testing",
        "undefined",
        "unknown",
        "web-chat",
        "webchat",
    }
)
MIN_CONVERSATION_ID_BYTES = 8
MAX_CONVERSATION_ID_BYTES = 1024
_LOWER = str.maketrans(string.ascii_uppercase, string.ascii_lowercase)


def utf8(text: str) -> bytes:
    """UTF-8 bytes. Half of a split emoji becomes the replacement character, as it does in every other SDK."""
    try:
        return text.encode("utf-8")
    except UnicodeEncodeError:
        return text.encode("utf-16-le", "surrogatepass").decode("utf-16-le", "replace").encode("utf-8")


def _refuse(code: str, message: str) -> NoReturn:
    raise ValidationError(message, status=400, code=code)


def check_conversation_id(value: Any) -> str:
    """Return ``value``, or raise a ``ValidationError`` when it can't stand for one conversation."""
    if not isinstance(value, str) or not value:
        _refuse(
            "CONVERSATION_ID_TOO_SHORT",
            "The firewall needs your conversation id, so one conversation never mixes with another.",
        )
    if value.translate(_LOWER) in CONVERSATION_ID_PLACEHOLDERS:
        _refuse(
            "CONVERSATION_ID_PLACEHOLDER",
            f'"{value}" is a placeholder, not a conversation id. Every conversation needs its own.',
        )
    size = len(utf8(value))
    if size < MIN_CONVERSATION_ID_BYTES:
        _refuse(
            "CONVERSATION_ID_TOO_SHORT",
            f"The conversation id is too short (at least {MIN_CONVERSATION_ID_BYTES} bytes). Add a prefix to it, "
            'for example "support-chat-42".',
        )
    if size > MAX_CONVERSATION_ID_BYTES:
        _refuse(
            "CONVERSATION_ID_TOO_LONG", f"The conversation id is too long (at most {MAX_CONVERSATION_ID_BYTES} bytes)."
        )
    return value
