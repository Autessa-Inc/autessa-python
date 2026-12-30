# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Check that a registration-sync webhook really came from Autessa.

Each call carries ``X-Autessa-Timestamp`` (epoch seconds) and ``X-Autessa-Signature``: ``sha256=<hex>``, the
HMAC-SHA256 of ``"<timestamp>.<raw body>"`` under the secret :meth:`Webinars.add_webhook` returned once. This is the
same signature as other Autessa webhooks, so it uses :func:`autessa.core.verify_webhook`.
"""

from __future__ import annotations

from autessa.core import verify_webhook

__all__ = ["verify_webhook_signature"]


def verify_webhook_signature(
    secret: str,
    timestamp: str | None,
    body: bytes | str,
    signature_header: str | None,
    tolerance_sec: int = 300,
    *,
    now: float | None = None,
) -> bool:
    """Return True only if the webhook is signed with ``secret`` and its timestamp is recent.

    The signature is compared in constant time.

    Args:
        secret: The destination's signing secret.
        timestamp: The ``X-Autessa-Timestamp`` header.
        body: The request body exactly as received, before you parse it.
        signature_header: The ``X-Autessa-Signature`` header.
        tolerance_sec: Refuse a timestamp more than this many seconds old (or ahead). Default 300.
        now: The current time, in epoch seconds (for tests).

    Example::

        ok = verify_webhook_signature(secret, request.headers.get("X-Autessa-Timestamp"), request.get_data(),
                                      request.headers.get("X-Autessa-Signature"))
    """
    return verify_webhook(body, signature_header, timestamp, secret, tolerance_sec, now=now)
