# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Sign firewall session ids on your own server.

You rarely need this directly: with ``AUTESSA_SESSION_SECRET`` set, :class:`~autessa.firewall.Firewall` signs for you.
Use it to hand a browser or another service the signed id::

    from autessa.firewall.signing import sign_conversation

    session_id = sign_conversation(os.environ["AUTESSA_SESSION_SECRET"], "support-chat-42", subject_id="customer-1042")
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import re
import time
from dataclasses import dataclass, field

from autessa.core import ConfigError

from ._conversation import check_conversation_id, utf8

__all__ = [
    "SessionSecret",
    "check_conversation_id",
    "derive_session",
    "parse_session_secret",
    "session_signed_input",
    "sign_conversation",
    "sign_session",
]

_SECRET = re.compile(r"aafsk1\.([A-Za-z0-9]{1,32})\.([A-Za-z0-9]{12})\.([A-Za-z0-9_-]{43})\.([A-Za-z0-9_-]{43})")


@dataclass(frozen=True)
class SessionSecret:
    """The parts of a session signing secret. Its ``repr`` leaves the keys out."""

    company: str
    kid: str
    signing_key: bytes = field(repr=False)
    conversation_key: bytes = field(repr=False)


def _to_b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _from_b64url(text: str) -> bytes | None:
    data = base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))
    return data if _to_b64url(data) == text else None  # one spelling per key: stray trailing bits are refused


def _fields(*values: str) -> bytes:
    """Each value as UTF-8 with its byte length in front (4 bytes, big-endian)."""
    parts = [utf8(v) for v in values]
    return b"".join(len(p).to_bytes(4, "big") + p for p in parts)


def parse_session_secret(secret: str) -> SessionSecret:
    """Read a signing secret. Raises ``ConfigError`` when it isn't one; the error never contains the secret."""
    match = _SECRET.fullmatch(secret) if isinstance(secret, str) else None
    signing_key = _from_b64url(match[3]) if match else None
    conversation_key = _from_b64url(match[4]) if match else None
    if match is None or signing_key is None or conversation_key is None:
        raise ConfigError(
            "The session signing secret is not valid. Copy it again from AI Firewall > Session signing: it starts "
            'with "aafsk1." and has no spaces around it.',
            code="SESSION_SECRET_INVALID",
        )
    return SessionSecret(match[1], match[2], signing_key, conversation_key)


def session_signed_input(secret: SessionSecret, rid: str, issued_at: int, subject_id: str | None = None) -> bytes:
    """The bytes a session id's signature covers."""
    kind = "subject" if subject_id else "anon"
    return _fields("aafs1", secret.company, secret.kid, rid, str(issued_at), kind, subject_id or "")


def derive_session(secret: SessionSecret, conversation_id: str) -> str:
    """The session a conversation id stands for: the same after a restart, on another server or after a rotation."""
    check_conversation_id(conversation_id)
    data = _fields("aafs1-rid", conversation_id)
    return _to_b64url(hmac.new(secret.conversation_key, data, hashlib.sha256).digest()[:16])


def sign_session(secret: SessionSecret, rid: str, issued_at: int, subject_id: str | None = None) -> str:
    """Sign a session (``rid``) for one person, at ``issued_at`` (seconds since 1970)."""
    data = session_signed_input(secret, rid, issued_at, subject_id)
    signature = _to_b64url(hmac.new(secret.signing_key, data, hashlib.sha256).digest())
    return f"aafs1.{secret.kid}.{rid}.{issued_at}.{signature}"


def sign_conversation(secret: str, conversation_id: str, subject_id: str | None = None) -> str:
    """The signed session id for a conversation and the person in it."""
    parsed = parse_session_secret(secret)
    return sign_session(parsed, derive_session(parsed, conversation_id), int(time.time()), subject_id)
