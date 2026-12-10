# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""The approved card's details, for code that fills a checkout. Printing it never shows the number."""

from __future__ import annotations

from typing import Any

from autessa.core.models import AgentCardDetails

from ._summary import format_money

__all__ = ["CardDetails"]


class CardDetails:
    """An approved card: number, CVC, expiry, name and postal code.

    Give it to code that fills a checkout (for example :func:`autessa.cards.playwright.fill_checkout`),
    never to a model. ``repr()``, ``str()``, f-strings and logging show only ``•••• 4242``; the number
    and CVC are read from the attributes.
    """

    __slots__ = (
        "number",
        "cvc",
        "exp_month",
        "exp_year",
        "cardholder_name",
        "billing_postal_code",
        "limit_cents",
        "merchant",
    )

    number: str
    cvc: str
    exp_month: int
    exp_year: int
    cardholder_name: str | None
    billing_postal_code: str | None
    limit_cents: int | None
    merchant: str | None

    def __init__(
        self,
        *,
        number: str,
        cvc: str,
        exp_month: int,
        exp_year: int,
        cardholder_name: str | None = None,
        billing_postal_code: str | None = None,
        limit_cents: int | None = None,
        merchant: str | None = None,
    ) -> None:
        self.number = number
        self.cvc = cvc
        self.exp_month = exp_month
        self.exp_year = exp_year
        self.cardholder_name = cardholder_name
        self.billing_postal_code = billing_postal_code
        self.limit_cents = limit_cents
        self.merchant = merchant

    @classmethod
    def from_response(cls, body: Any) -> CardDetails:
        """Build it from the ``/clients/cards/intents/card`` response."""
        raw = AgentCardDetails.model_validate(body)
        return cls(
            number=raw.number or "",
            cvc=raw.cvc or "",
            exp_month=raw.exp_month or 0,
            exp_year=raw.exp_year or 0,
            cardholder_name=raw.cardholder_name,
            billing_postal_code=raw.billing_postal_code,
            limit_cents=raw.limit_cents,
            merchant=raw.merchant,
        )

    @property
    def last4(self) -> str:
        """The last 4 digits of the number."""
        digits = "".join(ch for ch in self.number if ch.isdigit())
        return digits[-4:]

    @property
    def masked(self) -> str:
        """``•••• 4242``: safe to show or log."""
        return f"•••• {self.last4}"

    @property
    def expiry(self) -> str:
        """``MM/YY``, as most checkouts ask for it."""
        return f"{self.exp_month:02d}/{self.exp_year % 100:02d}"

    def __repr__(self) -> str:
        parts = [f"number='{self.masked}'", "cvc='•••'", f"expiry='{self.expiry}'"]
        if self.merchant:
            parts.append(f"merchant={self.merchant!r}")
        if self.limit_cents is not None:
            parts.append(f"limit_cents={self.limit_cents}")
        return f"CardDetails({', '.join(parts)})"

    def __str__(self) -> str:
        limit = f", limit {format_money(self.limit_cents)}" if self.limit_cents is not None else ""
        merchant = f", {self.merchant}" if self.merchant else ""
        return f"Card {self.masked} exp {self.expiry}{limit}{merchant}"

    def __format__(self, spec: str) -> str:
        return format(str(self), spec)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, CardDetails):
            return NotImplemented
        return all(getattr(self, name) == getattr(other, name) for name in self.__slots__)

    __hash__ = None  # type: ignore[assignment]

    def __getstate__(self) -> None:
        raise TypeError("CardDetails can't be pickled or copied: keep the card in memory and use it once.")
