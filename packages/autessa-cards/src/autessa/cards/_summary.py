# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Short, model-safe text about a payment request. The same text as every Autessa library writes."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from autessa.core.models import AgentCardIntent

__all__ = ["model_summary", "is_pending", "PENDING_STATUSES", "format_money", "scrub_card_numbers"]

#: The statuses that mean "not decided yet".
PENDING_STATUSES = ("PENDING_REVIEW", "PENDING_APPROVAL")

_STATUS_WORDS = {
    "PENDING_REVIEW": "Being checked",
    "PENDING_APPROVAL": "Waiting for a person to approve",
    "APPROVED": "Approved",
    "DECLINED": "Declined",
    "USED": "Paid",
    "EXPIRED": "Expired",
    "CANCELED": "Canceled",
    "FAILED": "Failed",
}

_CADENCE_WORDS = {"WEEKLY": "week", "MONTHLY": "month", "QUARTERLY": "quarter", "YEARLY": "year"}

# How en-US writes each currency (the symbol, and the digits after the point). Others are "SEK 100.00".
_CURRENCY_SYMBOLS = {
    "USD": ("$", 2), "EUR": ("€", 2), "GBP": ("£", 2), "CAD": ("CA$", 2), "AUD": ("A$", 2), "NZD": ("NZ$", 2),
    "MXN": ("MX$", 2), "HKD": ("HK$", 2), "INR": ("₹", 2), "CNY": ("CN¥", 2), "JPY": ("¥", 0), "KRW": ("₩", 0),
}

# 13 to 19 digits, single spaces or dashes allowed, not inside a longer token such as an id.
_CARD_NUMBER = re.compile(r"(?<![\w-])\d(?:[ -]?\d){12,18}(?![\w-])", re.ASCII)


def scrub_card_numbers(text: str) -> str:
    """Replace anything that looks like a card number (13 to 19 digits) with ``[card number removed]``.

    Digits inside a longer token, such as an id like ``12345678-1234-1234-abcd-...``, are left alone.
    """
    return _CARD_NUMBER.sub("[card number removed]", text)


def format_money(cents: int, currency: str | None = "usd") -> str:
    """``$195.00``; ``€12.50``; ``SEK 100.00`` for a currency without a common symbol."""
    code = (currency or "usd").upper()
    if code in _CURRENCY_SYMBOLS:
        symbol, digits = _CURRENCY_SYMBOLS[code]
        return f"{'-' if cents < 0 else ''}{symbol}{abs(cents) / 100:,.{digits}f}"
    if len(code) == 3 and code.isalpha():
        return f"{'-' if cents < 0 else ''}{code} {abs(cents) / 100:,.2f}"
    return f"{cents / 100:.2f} {code}"


def _intent(request: AgentCardIntent | Mapping[str, Any]) -> AgentCardIntent:
    if isinstance(request, AgentCardIntent):
        return request
    if isinstance(request, Mapping) and isinstance(request.get("request"), Mapping):
        request = request["request"]
    return AgentCardIntent.model_validate(request)


def is_pending(request: AgentCardIntent | Mapping[str, Any] | None) -> bool:
    """True while Autessa or a person is still deciding."""
    if request is None:
        return False
    return _intent(request).status in PENDING_STATUSES


def _trim_dot(s: str) -> str:
    return re.sub(r"[.\s]+$", "", s.strip())


def _text(value: str | None) -> str | None:
    return scrub_card_numbers(_trim_dot(value)) if value else None


def model_summary(request: AgentCardIntent | Mapping[str, Any]) -> str:
    """A short description of a request that is safe to give a model.

    The status in plain words, the amount, the merchant or vendor, the masked card summary and any
    decline reason. It never contains a card number (anything that looks like one is removed)::

        Approved: purchase of $195.00 at Staples. card ready •••4242, $195 limit, Staples. Request a1b2...
    """
    req = _intent(request)
    merchant = _text(req.merchant_name)
    invoice = _text(req.invoice_ref)
    status = _STATUS_WORDS.get(req.status, req.status) if req.status else "Unknown"
    amount = format_money(req.amount_cents, req.currency) if isinstance(req.amount_cents, int) else "an amount"
    if req.type == "BILL_PAY":
        what = f"bill payment of {amount}{f' for invoice {invoice}' if invoice else ''}"
    elif req.type == "SUBSCRIPTION":
        per = f"/{_CADENCE_WORDS.get(req.cadence, str(req.cadence).lower())}" if req.cadence else " per cycle"
        what = f"subscription of {amount}{per}{f' at {merchant}' if merchant else ''}"
    else:
        what = f"purchase of {amount}{f' at {merchant}' if merchant else ''}"
    parts = [f"{status}: {what}."]
    if req.status == "APPROVED" and req.type == "BILL_PAY":
        parts.append("The payment was sent.")
    card = _text(req.card_summary)
    if card:
        parts.append(f"{card}.")
    reason = _text(req.decline_reason)
    if reason:
        parts.append(f"Reason: {reason}.")
    if req.status == "PENDING_APPROVAL":
        parts.append("A person was asked to approve it.")
    if req.id:
        parts.append(f"Request {req.id}.")
    return " ".join(parts)
