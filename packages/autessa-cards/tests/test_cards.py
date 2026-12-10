# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Agent Cards client tests. All test data is synthetic; the card numbers are well-known test numbers."""

import copy
import json
import logging
import pickle
import time

import httpx
import pytest
import respx

from autessa.cards import (
    AgentCardIntent,
    AsyncAutessaCards,
    AutessaCards,
    AutessaError,
    CardDetails,
    format_money,
    is_pending,
    model_summary,
    scrub_card_numbers,
)
from autessa.core import ConflictError, PermissionDeniedError, ValidationError

BASE = "https://api.test"
CARD = "0b6f3c1e-8a2d-4c57-9e10-2f4a6b8c0d11"
REQ = "7d3e5a10-2b4c-4e8f-9a61-0c5d2f7b8e94"
VENDOR = "5a9c1d2e-3f40-4b51-8c62-7d83e94f0a15"
NUMBER = "4242424242424242"
CVC = "123"


def _intent(status="PENDING_APPROVAL", **extra):
    body = {"id": REQ, "cardId": CARD, "type": "PURCHASE", "status": status, "merchantName": "Staples",
            "amountCents": 4250, "currency": "usd", "cardHandedOut": False, "createdAt": "2026-12-01T10:00:00Z"}
    body.update(extra)
    return httpx.Response(200, json={"request": body})


def _sent(route):
    return json.loads(route.calls.last.request.content)


@pytest.fixture
def clock(monkeypatch):
    """A clock that moves on 1 second each time it is read, so waits end without real time passing."""
    now = [1000.0]

    def monotonic():
        now[0] += 1.0
        return now[0]

    monkeypatch.setattr(time, "monotonic", monotonic)
    return now


@respx.mock
def test_list_cards_balance_and_vendors(opts):
    cards_route = respx.post(f"{BASE}/clients/cards/cards").mock(return_value=httpx.Response(200, json={
        "cards": [{"id": CARD, "name": "Office supplies", "mode": "SINGLE_USE", "status": "ACTIVE", "billPayEnabled": True}]}))
    bal = respx.post(f"{BASE}/clients/cards/balance").mock(return_value=httpx.Response(200, json={
        "cardId": CARD, "spendableCents": 20000, "balanceCents": 500000, "leftTodayCents": 20000}))
    ven = respx.post(f"{BASE}/clients/cards/vendors").mock(return_value=httpx.Response(200, json={
        "vendors": [{"id": VENDOR, "name": "Acme Cleaning", "status": "ACTIVE", "accountLast4": "6789"}]}))
    prop = respx.post(f"{BASE}/clients/cards/vendors/propose").mock(return_value=httpx.Response(200, json={
        "vendor": {"id": VENDOR, "name": "Acme Cleaning", "status": "PENDING_DETAILS", "proposedByAgent": True}}))
    cards = AutessaCards(**opts)

    listed = cards.list_cards()
    assert [c.name for c in listed] == ["Office supplies"] and str(listed[0].id) == CARD
    assert _sent(cards_route) == {}
    assert cards.balance(listed[0].id).spendable_cents == 20000
    assert _sent(bal) == {"cardId": CARD}
    assert cards.vendors()[0].account_last4 == "6789" and _sent(ven) == {}
    assert cards.propose_vendor("Acme Cleaning").status == "PENDING_DETAILS"
    assert _sent(prop) == {"name": "Acme Cleaning"}
    assert "(cards)" in cards_route.calls.last.request.headers["User-Agent"]
    assert cards_route.calls.last.request.headers["Authorization"] == opts["api_key"]


@respx.mock
def test_request_purchase_subscription_and_bill_bodies(opts):
    route = respx.post(f"{BASE}/clients/cards/intents").mock(return_value=_intent())
    cards = AutessaCards(**opts)

    req = cards.request_purchase(
        CARD, "Staples", 4250,
        items=[{"name": "Printer paper", "quantity": 5, "unit_price_cents": 850}],
        reason="Printer paper for the office", merchant_url="https://www.staples.example", category="office",
    )
    assert req.status == "PENDING_APPROVAL" and str(req.id) == REQ
    assert _sent(route) == {
        "cardId": CARD, "type": "PURCHASE", "merchantName": "Staples", "merchantUrl": "https://www.staples.example",
        "amountCents": 4250, "currency": "usd",
        "items": [{"name": "Printer paper", "quantity": 5, "unitPriceCents": 850}],
        "reason": "Printer paper for the office", "category": "office",
    }

    cards.request_subscription(CARD, "Figma", 1500, "monthly", reason="Design seat")
    assert _sent(route) == {"cardId": CARD, "type": "SUBSCRIPTION", "merchantName": "Figma", "amountCents": 1500,
                            "cadence": "MONTHLY", "reason": "Design seat"}

    cards.pay_bill(CARD, VENDOR, 48000, invoice_ref="INV-2041", reason="Cleaning", invoice_text="November cleaning")
    assert _sent(route) == {"cardId": CARD, "type": "BILL_PAY", "vendorId": VENDOR, "amountCents": 48000,
                            "invoiceRef": "INV-2041", "reason": "Cleaning", "invoiceText": "November cleaning"}
    assert route.calls.last.request.headers.get("Idempotency-Key")


def test_bad_fields_fail_before_sending(opts):
    cards = AutessaCards(**opts)
    with pytest.raises(ValidationError):
        cards.request_purchase("not-a-card-id", "Staples", 100)
    with pytest.raises(ValidationError):
        cards.request_subscription(CARD, "Figma", 1500, "FORTNIGHTLY")  # type: ignore[arg-type]


@respx.mock
def test_get_cancel_and_server_errors(opts):
    get = respx.post(f"{BASE}/clients/cards/intents/get").mock(return_value=_intent("APPROVED"))
    cancel = respx.post(f"{BASE}/clients/cards/intents/cancel").mock(return_value=_intent("CANCELED"))
    cards = AutessaCards(**opts)
    assert cards.get_request(REQ).status == "APPROVED" and _sent(get) == {"id": REQ}
    assert cards.cancel(REQ).status == "CANCELED" and _sent(cancel) == {"id": REQ}

    respx.post(f"{BASE}/clients/cards/intents").mock(
        return_value=httpx.Response(403, json={"errors": ["This card isn't bound to this key."]}))
    with pytest.raises(PermissionDeniedError) as exc:
        cards.request_purchase(CARD, "Staples", 100)
    assert "isn't bound to this key" in str(exc.value)
    assert "Pay with Agent Cards" in (exc.value.hint or "")

    cancel.mock(return_value=httpx.Response(409, json={"errors": ["This request was already used."]}))
    with pytest.raises(ConflictError):
        cards.cancel(REQ)


@respx.mock
def test_wait_for_decision_long_polls_until_decided(opts, clock):
    get = respx.post(f"{BASE}/clients/cards/intents/get").mock(
        side_effect=[_intent("PENDING_REVIEW"), _intent("PENDING_APPROVAL"),
                     _intent("APPROVED", cardSummary="card ready •••4242, $42.50 limit, Staples")])
    req = AutessaCards(**opts).wait_for_decision(REQ)
    assert req.status == "APPROVED" and get.call_count == 3
    assert [json.loads(c.request.content) for c in get.calls] == [{"id": REQ, "waitSeconds": 60}] * 3


@respx.mock
def test_wait_for_decision_returns_the_pending_request_at_the_timeout(opts, clock, sleeps):
    get = respx.post(f"{BASE}/clients/cards/intents/get").mock(return_value=_intent("PENDING_APPROVAL"))
    req = AutessaCards(**opts).wait_for_decision(REQ, timeout_seconds=10)
    assert req.status == "PENDING_APPROVAL"
    waits = [json.loads(c.request.content)["waitSeconds"] for c in get.calls]
    assert 0 < waits[0] <= 10 and waits == sorted(waits, reverse=True) and len(waits) > 1
    assert all(s <= 1.0 for s in sleeps)


@respx.mock
def test_a_server_that_answers_at_once_is_asked_again_after_a_short_gap(opts, monkeypatch, sleeps):
    now = [0.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    monkeypatch.setattr(time, "sleep", lambda s: (sleeps.append(s), now.__setitem__(0, now[0] + s)))
    get = respx.post(f"{BASE}/clients/cards/intents/get").mock(
        side_effect=[_intent("PENDING_APPROVAL"), _intent("PENDING_APPROVAL"), _intent("DECLINED")])
    assert AutessaCards(**opts).wait_for_decision(REQ).status == "DECLINED"
    assert get.call_count == 3 and sleeps == [1.0, 1.0]


@respx.mock
def test_card_details_are_masked_everywhere(opts, caplog):
    route = respx.post(f"{BASE}/clients/cards/intents/card").mock(return_value=httpx.Response(200, json={
        "number": NUMBER, "cvc": CVC, "expMonth": 4, "expYear": 2029, "cardholderName": "Example Co",
        "billingPostalCode": "94105", "limitCents": 4250, "merchant": "Staples"}))
    details = AutessaCards(**opts).card_details(REQ)
    assert _sent(route) == {"id": REQ}
    assert details.number == NUMBER and details.cvc == CVC and details.expiry == "04/29" and details.last4 == "4242"

    shown = [repr(details), str(details), f"{details}", f"{details!r}", "%s" % details, repr([details])]
    with caplog.at_level(logging.INFO):
        logging.getLogger("test").info("card: %s %r", details, details)
    shown.append(caplog.text)
    for text in shown:
        assert NUMBER not in text and "424242" not in text and f"'{CVC}'" not in text
        assert "4242" in text
    assert not hasattr(details, "__dict__")
    with pytest.raises(TypeError):
        pickle.dumps(details)
    with pytest.raises(TypeError):
        copy.deepcopy(details)


@respx.mock
def test_card_details_handed_out_once(opts):
    respx.post(f"{BASE}/clients/cards/intents/card").mock(
        return_value=httpx.Response(410, json={"errors": ["The card for this request was already handed out."]}))
    with pytest.raises(AutessaError) as exc:
        AutessaCards(**opts).card_details(REQ)
    assert exc.value.status == 410 and "already handed out" in str(exc.value)


def _req(status, **extra):
    body = {"id": REQ, "type": "PURCHASE", "status": status, "merchantName": "Staples", "amountCents": 4250,
            "currency": "usd"}
    body.update(extra)
    return AgentCardIntent.model_validate(body)


@pytest.mark.parametrize(
    ("req", "expected"),
    [
        (_req("APPROVED", cardSummary="card ready ••••4242, $195 limit, Staples", amountCents=19500),
         f"Approved: purchase of $195.00 at Staples. card ready ••••4242, $195 limit, Staples. Request {REQ}."),
        (_req("PENDING_APPROVAL", amountCents=19500),
         f"Waiting for a person to approve: purchase of $195.00 at Staples. A person was asked to approve it. Request {REQ}."),
        (_req("APPROVED", type="SUBSCRIPTION", cadence="MONTHLY", amountCents=1500, merchantName="Figma"),
         f"Approved: subscription of $15.00/month at Figma. Request {REQ}."),
        (_req("APPROVED", type="BILL_PAY", merchantName=None, invoiceRef="INV-1042", amountCents=42000),
         f"Approved: bill payment of $420.00 for invoice INV-1042. The payment was sent. Request {REQ}."),
        (_req("DECLINED", declineReason="Over the per-payment cap.", amountCents=19500),
         f"Declined: purchase of $195.00 at Staples. Reason: Over the per-payment cap. Request {REQ}."),
        (_req("PENDING_REVIEW"), f"Being checked: purchase of $42.50 at Staples. Request {REQ}."),
        (_req("USED"), f"Paid: purchase of $42.50 at Staples. Request {REQ}."),
        (_req("APPROVED", type="SUBSCRIPTION", cadence=None, amountCents=1500, merchantName="Figma"),
         f"Approved: subscription of $15.00 per cycle at Figma. Request {REQ}."),
        (_req("APPROVED", currency="sek", amountCents=10000), f"Approved: purchase of SEK 100.00 at Staples. Request {REQ}."),
        (_req("APPROVED", currency="eur", amountCents=123456), f"Approved: purchase of €1,234.56 at Staples. Request {REQ}."),
    ],
)
def test_model_summary(req, expected):
    # The same text as the JavaScript and Java libraries write.
    assert model_summary(req) == expected
    assert AutessaCards.model_summary(req.model_dump(by_alias=True, mode="json")) == expected


def test_model_summary_never_shows_a_card_number():
    s = model_summary(_req("DECLINED", declineReason="card 4242-4242-4242-4242 refused"))
    assert "4242-4242" not in s and "[card number removed]" in s
    assert scrub_card_numbers("invoice 1042, amount 19500") == "invoice 1042, amount 19500"
    assert scrub_card_numbers("id 12345678-1234-1234-abcd-123456789012") == "id 12345678-1234-1234-abcd-123456789012"
    assert scrub_card_numbers("card 4242 4242 4242 4242.") == "card [card number removed]."
    assert NUMBER not in model_summary(_req("APPROVED", cardSummary=f"card ready {NUMBER}"))
    assert model_summary({"request": {"id": REQ, "status": "CANCELED", "amountCents": 100}}) == (
        f"Canceled: purchase of $1.00. Request {REQ}.")
    assert is_pending({"status": "PENDING_APPROVAL"}) and not is_pending(_req("APPROVED"))
    assert format_money(19500) == "$195.00" and format_money(500, "jpy") == "¥5"


@respx.mock
async def test_async_cards(opts, clock):
    respx.post(f"{BASE}/clients/cards/cards").mock(return_value=httpx.Response(200, json={"cards": [{"id": CARD, "name": "Ops"}]}))
    create = respx.post(f"{BASE}/clients/cards/intents").mock(return_value=_intent())
    respx.post(f"{BASE}/clients/cards/intents/get").mock(side_effect=[_intent("PENDING_APPROVAL"), _intent("APPROVED")])
    respx.post(f"{BASE}/clients/cards/intents/card").mock(return_value=httpx.Response(200, json={
        "number": NUMBER, "cvc": CVC, "expMonth": 12, "expYear": 2030}))
    respx.post(f"{BASE}/clients/cards/intents/cancel").mock(return_value=_intent("CANCELED"))
    respx.post(f"{BASE}/clients/cards/balance").mock(return_value=httpx.Response(200, json={"spendableCents": 5}))
    respx.post(f"{BASE}/clients/cards/vendors").mock(return_value=httpx.Response(200, json={"vendors": []}))
    respx.post(f"{BASE}/clients/cards/vendors/propose").mock(return_value=httpx.Response(200, json={"vendor": {"name": "Acme"}}))
    async with AsyncAutessaCards(**opts) as cards:
        card = (await cards.list_cards())[0]
        req = await cards.request_purchase(card.id, "Staples", 4250)
        assert _sent(create)["cardId"] == CARD
        await cards.request_subscription(card.id, "Figma", 1500, "YEARLY")
        assert _sent(create)["cadence"] == "YEARLY"
        await cards.pay_bill(card.id, VENDOR, 100)
        assert (await cards.wait_for_decision(req.id)).status == "APPROVED"
        details = await cards.card_details(req.id)
        assert details.expiry == "12/30" and NUMBER not in repr(details)
        assert (await cards.cancel(req.id)).status == "CANCELED"
        assert (await cards.balance(CARD)).spendable_cents == 5
        assert await cards.vendors() == []
        assert (await cards.propose_vendor("Acme")).name == "Acme"


def test_no_key_names_what_agent_cards_needs(monkeypatch):
    from autessa.core import ConfigError

    with pytest.raises(ConfigError) as exc:
        AutessaCards()
    assert exc.value.hint.startswith("Agent Cards needs a key.")


def test_card_details_text():
    d = CardDetails.from_response({"number": NUMBER, "cvc": CVC, "expMonth": 3, "expYear": 2030, "limitCents": 19500,
                                   "merchant": "Staples"})
    assert str(d) == "Card •••• 4242 exp 03/30, limit $195.00, Staples"
