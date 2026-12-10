# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Check that a webhook really came from Autessa.

Autessa signs webhooks with your webhook secret:

* ``X-Autessa-Timestamp``: the send time, in epoch seconds.
* ``X-Autessa-Signature``: ``sha256=<hex>``, the HMAC-SHA256 of
  ``"<timestamp>.<raw body>"`` keyed with the secret.

Always check the raw request body, before you parse it as JSON.
"""

from __future__ import annotations

import hashlib
import hmac
import time

__all__ = ["verify_webhook", "sign_webhook"]


def _to_bytes(value: bytes | bytearray | memoryview | str) -> bytes:
    if isinstance(value, str):
        return value.encode("utf-8")
    return bytes(value)


def sign_webhook(raw_body: bytes | str, timestamp: int | str, secret: str) -> str:
    """Return the ``X-Autessa-Signature`` value for a body (useful in tests)."""
    message = str(timestamp).encode("ascii") + b"." + _to_bytes(raw_body)
    digest = hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def verify_webhook(
    raw_body: bytes | str,
    signature_header: str | None,
    timestamp_header: str | None,
    secret: str,
    tolerance_sec: int = 300,
    *,
    now: float | None = None,
) -> bool:
    """Return True only if the webhook is signed with ``secret`` and is recent.

    Args:
        raw_body: The request body exactly as received (bytes or str).
        signature_header: The ``X-Autessa-Signature`` header.
        timestamp_header: The ``X-Autessa-Timestamp`` header.
        secret: Your webhook secret.
        tolerance_sec: Reject webhooks older (or newer) than this many seconds.
            Stops replays of old webhooks. Default 300.
        now: The current time, in epoch seconds (for tests).

    Example::

        ok = verify_webhook(request.body, request.headers.get("X-Autessa-Signature"),
                            request.headers.get("X-Autessa-Timestamp"), secret)
        if not ok:
            return Response(status=401)
    """
    if not signature_header or not timestamp_header or not secret:
        return False
    ts_text = timestamp_header.strip()
    try:
        ts = float(ts_text)
    except ValueError:
        return False
    if ts > 1e12:  # sent in milliseconds
        ts = ts / 1000.0
    current = time.time() if now is None else now
    if tolerance_sec is not None and abs(current - ts) > tolerance_sec:
        return False
    expected = sign_webhook(raw_body, ts_text, secret)
    # A header may carry several signatures (for example during secret rotation).
    for candidate in signature_header.split(","):
        candidate = candidate.strip()
        if not candidate.startswith("sha256="):
            continue
        if hmac.compare_digest(candidate.lower(), expected):
            return True
    return False
