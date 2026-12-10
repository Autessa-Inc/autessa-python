# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""The Agent Cards clients."""

from __future__ import annotations

import asyncio
import math
import time
from collections.abc import Mapping, Sequence
from typing import Any, Literal
from uuid import UUID

from autessa.core import AsyncFeature, AutessaError, SyncFeature, build_body
from autessa.core.models import (
    AgentCard,
    AgentCardBalance,
    AgentCardCardIdRequest,
    AgentCardCreateIntentRequest,
    AgentCardGetIntentRequest,
    AgentCardIdRequest,
    AgentCardIntent,
    AgentCardIntentResponse,
    AgentCardItem,
    AgentCardProposeVendorRequest,
    AgentCardsResponse,
    AgentCardVendor,
    AgentCardVendorResponse,
    AgentCardVendorsResponse,
)

from ._details import CardDetails
from ._summary import PENDING_STATUSES, model_summary

__all__ = ["AutessaCards", "AsyncAutessaCards", "Cadence"]

Cadence = Literal["WEEKLY", "MONTHLY", "QUARTERLY", "YEARLY"]
Id = str | UUID
Item = AgentCardItem | Mapping[str, Any]

#: The longest one /intents/get call waits on the server.
MAX_WAIT_SECONDS = 60
#: When the server answers a wait early but the request is still pending, wait this long before asking again.
_MIN_GAP_SECONDS = 1.0
#: Extra seconds the HTTP call allows beyond the server's wait.
_HTTP_SLACK_SECONDS = 30.0


def _purchase_body(
    card_id: Id,
    merchant: str,
    amount_cents: int,
    items: Sequence[Item] | None,
    reason: str | None,
    merchant_url: str | None,
    category: str | None,
    currency: str,
) -> dict[str, Any]:
    return build_body(
        AgentCardCreateIntentRequest,
        card_id=card_id,
        type="PURCHASE",
        merchant_name=merchant,
        merchant_url=merchant_url,
        amount_cents=amount_cents,
        currency=currency,
        items=list(items) if items is not None else None,
        reason=reason,
        category=category,
    )


def _subscription_body(
    card_id: Id,
    merchant: str,
    amount_per_cycle_cents: int,
    cadence: str,
    reason: str | None,
    merchant_url: str | None,
    category: str | None,
) -> dict[str, Any]:
    return build_body(
        AgentCardCreateIntentRequest,
        card_id=card_id,
        type="SUBSCRIPTION",
        merchant_name=merchant,
        merchant_url=merchant_url,
        amount_cents=amount_per_cycle_cents,
        cadence=cadence.upper() if isinstance(cadence, str) else cadence,
        reason=reason,
        category=category,
    )


def _bill_body(
    card_id: Id, vendor_id: Id, amount_cents: int, invoice_ref: str | None, reason: str | None, invoice_text: str | None
) -> dict[str, Any]:
    return build_body(
        AgentCardCreateIntentRequest,
        card_id=card_id,
        type="BILL_PAY",
        vendor_id=vendor_id,
        amount_cents=amount_cents,
        invoice_ref=invoice_ref,
        reason=reason,
        invoice_text=invoice_text,
    )


def _get_body(request_id: Id, wait_seconds: int | None) -> dict[str, Any]:
    return build_body(AgentCardGetIntentRequest, id=request_id, wait_seconds=wait_seconds or None)


def _intent_of(body: Any) -> AgentCardIntent:
    out = AgentCardIntentResponse.model_validate(body)
    if out.request is None:
        raise AutessaError("Autessa's answer had no payment request in it.", code="NO_REQUEST")
    return out.request


def _next_wait(deadline: float) -> int:
    return max(0, min(MAX_WAIT_SECONDS, math.ceil(deadline - time.monotonic())))


class AutessaCards(SyncFeature):
    """Ask to pay with Autessa Agent Cards, wait for the decision, and use the approved card.

    The agent never holds a card up front. It asks to pay; Autessa checks the card's limits, the
    company's rules and (if turned on) an AI review, and may ask a person to approve by push
    notification. Approved purchases get a single-use card locked to the merchant and amount.

    Give a model only :meth:`model_summary` text. Card details (:meth:`card_details`) are for code.

    Example::

        from autessa.cards import AutessaCards

        cards = AutessaCards()
        card = cards.list_cards()[0]
        req = cards.request_purchase(card.id, "Staples", 4250, reason="Printer paper for the office")
        req = cards.wait_for_decision(req.id)
        print(cards.model_summary(req))
    """

    feature = "cards"

    def list_cards(self) -> list[AgentCard]:
        """The cards this key may use."""
        out = AgentCardsResponse.model_validate(self._request("POST", "/clients/cards/cards", json={}))
        return list(out.cards or [])

    def balance(self, card_id: Id) -> AgentCardBalance:
        """What the card can pay right now (``spendable_cents``), and what is left today and this month."""
        body = build_body(AgentCardCardIdRequest, card_id=card_id)
        return AgentCardBalance.model_validate(self._request("POST", "/clients/cards/balance", json=body))

    def vendors(self) -> list[AgentCardVendor]:
        """The bill-pay vendors this key may pay. Bank details show only their last 4 digits."""
        out = AgentCardVendorsResponse.model_validate(self._request("POST", "/clients/cards/vendors", json={}))
        return list(out.vendors or [])

    def propose_vendor(self, name: str) -> AgentCardVendor:
        """Suggest a new vendor. A person adds its bank details before it can be paid."""
        body = build_body(AgentCardProposeVendorRequest, name=name)
        out = AgentCardVendorResponse.model_validate(self._request("POST", "/clients/cards/vendors/propose", json=body))
        if out.vendor is None:
            raise AutessaError("Autessa's answer had no vendor in it.", code="NO_VENDOR")
        return out.vendor

    def request_purchase(
        self,
        card_id: Id,
        merchant: str,
        amount_cents: int,
        *,
        items: Sequence[Item] | None = None,
        reason: str | None = None,
        merchant_url: str | None = None,
        category: str | None = None,
        currency: str = "usd",
    ) -> AgentCardIntent:
        """Ask to make a one-time purchase. Once approved, a single-use card locked to the merchant and amount is ready.

        ``items`` are ``{"name", "quantity", "unit_price_cents"}``. ``reason`` is shown to approvers and to the AI review.
        """
        body = _purchase_body(card_id, merchant, amount_cents, items, reason, merchant_url, category, currency)
        return _intent_of(self._request("POST", "/clients/cards/intents", json=body))

    def request_subscription(
        self,
        card_id: Id,
        merchant: str,
        amount_per_cycle_cents: int,
        cadence: Cadence,
        *,
        reason: str | None = None,
        merchant_url: str | None = None,
        category: str | None = None,
    ) -> AgentCardIntent:
        """Ask to start a subscription. Once approved, a reusable card locked to the merchant is ready;
        renewals at or under the approved price go through."""
        body = _subscription_body(card_id, merchant, amount_per_cycle_cents, cadence, reason, merchant_url, category)
        return _intent_of(self._request("POST", "/clients/cards/intents", json=body))

    def pay_bill(
        self,
        card_id: Id,
        vendor_id: Id,
        amount_cents: int,
        *,
        invoice_ref: str | None = None,
        reason: str | None = None,
        invoice_text: str | None = None,
    ) -> AgentCardIntent:
        """Ask to pay a vendor's bill by bank transfer. ``invoice_ref`` catches duplicate bills."""
        body = _bill_body(card_id, vendor_id, amount_cents, invoice_ref, reason, invoice_text)
        return _intent_of(self._request("POST", "/clients/cards/intents", json=body))

    def get_request(self, request_id: Id) -> AgentCardIntent:
        """The request as it is now."""
        return _intent_of(self._request("POST", "/clients/cards/intents/get", json=_get_body(request_id, None)))

    def wait_for_decision(self, request_id: Id, timeout_seconds: float = 1800) -> AgentCardIntent:
        """Wait until the request is decided (not ``PENDING_REVIEW`` or ``PENDING_APPROVAL``), or ``timeout_seconds`` pass.

        Each call waits on the server for up to 60 seconds, which answers as soon as a person decides.
        Returns the request either way: check ``status``. A request still pending at the timeout stays open.
        """
        deadline = time.monotonic() + timeout_seconds
        while True:
            wait = _next_wait(deadline)
            started = time.monotonic()
            body = _get_body(request_id, wait)
            req = _intent_of(
                self._request("POST", "/clients/cards/intents/get", json=body, timeout=wait + _HTTP_SLACK_SECONDS)
            )
            if req.status not in PENDING_STATUSES or time.monotonic() >= deadline:
                return req
            gap = _MIN_GAP_SECONDS - (time.monotonic() - started)
            if gap > 0:
                time.sleep(min(gap, max(0.0, deadline - time.monotonic())))
                if time.monotonic() >= deadline:
                    return req

    def card_details(self, request_id: Id) -> CardDetails:
        """The approved card, for code that fills a checkout. Never give it to a model.

        Autessa hands the details out once per request; a second call raises an error (410).
        """
        body = build_body(AgentCardIdRequest, id=request_id)
        return CardDetails.from_response(self._request("POST", "/clients/cards/intents/card", json=body))

    def cancel(self, request_id: Id) -> AgentCardIntent:
        """Cancel a request that is pending or approved but not used."""
        body = build_body(AgentCardIdRequest, id=request_id)
        return _intent_of(self._request("POST", "/clients/cards/intents/cancel", json=body))

    @staticmethod
    def model_summary(request: AgentCardIntent | Mapping[str, Any]) -> str:
        """Short text about the request that is safe to give a model. See :func:`autessa.cards.model_summary`."""
        return model_summary(request)


class AsyncAutessaCards(AsyncFeature):
    """Async version of :class:`AutessaCards`."""

    feature = "cards"

    async def list_cards(self) -> list[AgentCard]:
        """The cards this key may use (async)."""
        out = AgentCardsResponse.model_validate(await self._request("POST", "/clients/cards/cards", json={}))
        return list(out.cards or [])

    async def balance(self, card_id: Id) -> AgentCardBalance:
        """What the card can pay right now (async)."""
        body = build_body(AgentCardCardIdRequest, card_id=card_id)
        return AgentCardBalance.model_validate(await self._request("POST", "/clients/cards/balance", json=body))

    async def vendors(self) -> list[AgentCardVendor]:
        """The bill-pay vendors this key may pay (async)."""
        out = AgentCardVendorsResponse.model_validate(await self._request("POST", "/clients/cards/vendors", json={}))
        return list(out.vendors or [])

    async def propose_vendor(self, name: str) -> AgentCardVendor:
        """Suggest a new vendor (async)."""
        body = build_body(AgentCardProposeVendorRequest, name=name)
        raw = await self._request("POST", "/clients/cards/vendors/propose", json=body)
        out = AgentCardVendorResponse.model_validate(raw)
        if out.vendor is None:
            raise AutessaError("Autessa's answer had no vendor in it.", code="NO_VENDOR")
        return out.vendor

    async def request_purchase(
        self,
        card_id: Id,
        merchant: str,
        amount_cents: int,
        *,
        items: Sequence[Item] | None = None,
        reason: str | None = None,
        merchant_url: str | None = None,
        category: str | None = None,
        currency: str = "usd",
    ) -> AgentCardIntent:
        """Ask to make a one-time purchase (async)."""
        body = _purchase_body(card_id, merchant, amount_cents, items, reason, merchant_url, category, currency)
        return _intent_of(await self._request("POST", "/clients/cards/intents", json=body))

    async def request_subscription(
        self,
        card_id: Id,
        merchant: str,
        amount_per_cycle_cents: int,
        cadence: Cadence,
        *,
        reason: str | None = None,
        merchant_url: str | None = None,
        category: str | None = None,
    ) -> AgentCardIntent:
        """Ask to start a subscription (async)."""
        body = _subscription_body(card_id, merchant, amount_per_cycle_cents, cadence, reason, merchant_url, category)
        return _intent_of(await self._request("POST", "/clients/cards/intents", json=body))

    async def pay_bill(
        self,
        card_id: Id,
        vendor_id: Id,
        amount_cents: int,
        *,
        invoice_ref: str | None = None,
        reason: str | None = None,
        invoice_text: str | None = None,
    ) -> AgentCardIntent:
        """Ask to pay a vendor's bill by bank transfer (async)."""
        body = _bill_body(card_id, vendor_id, amount_cents, invoice_ref, reason, invoice_text)
        return _intent_of(await self._request("POST", "/clients/cards/intents", json=body))

    async def get_request(self, request_id: Id) -> AgentCardIntent:
        """The request as it is now (async)."""
        return _intent_of(await self._request("POST", "/clients/cards/intents/get", json=_get_body(request_id, None)))

    async def wait_for_decision(self, request_id: Id, timeout_seconds: float = 1800) -> AgentCardIntent:
        """Wait until the request is decided or ``timeout_seconds`` pass (async). Returns the request either way."""
        deadline = time.monotonic() + timeout_seconds
        while True:
            wait = _next_wait(deadline)
            started = time.monotonic()
            body = _get_body(request_id, wait)
            req = _intent_of(
                await self._request("POST", "/clients/cards/intents/get", json=body, timeout=wait + _HTTP_SLACK_SECONDS)
            )
            if req.status not in PENDING_STATUSES or time.monotonic() >= deadline:
                return req
            gap = _MIN_GAP_SECONDS - (time.monotonic() - started)
            if gap > 0:
                await asyncio.sleep(min(gap, max(0.0, deadline - time.monotonic())))
                if time.monotonic() >= deadline:
                    return req

    async def card_details(self, request_id: Id) -> CardDetails:
        """The approved card, for code (async). Handed out once per request."""
        body = build_body(AgentCardIdRequest, id=request_id)
        return CardDetails.from_response(await self._request("POST", "/clients/cards/intents/card", json=body))

    async def cancel(self, request_id: Id) -> AgentCardIntent:
        """Cancel a request (async)."""
        body = build_body(AgentCardIdRequest, id=request_id)
        return _intent_of(await self._request("POST", "/clients/cards/intents/cancel", json=body))

    @staticmethod
    def model_summary(request: AgentCardIntent | Mapping[str, Any]) -> str:
        """Short text about the request that is safe to give a model."""
        return model_summary(request)
