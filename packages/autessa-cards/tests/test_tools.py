# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""The framework-neutral Agent Cards tools: the same names, schemas and text as the other Autessa libraries.

Mocked HTTP only; all data is synthetic.
"""

from __future__ import annotations

import json

import httpx
import pytest
import respx

from autessa.cards import CARD_TOOL_NAMES, AsyncAutessaCards, AutessaCards, card_tools
from autessa.core import PermissionDeniedError

BASE = "https://api.test"
CARD = "1b9d6bcd-bbfd-4b2d-9b5d-ab8dfbbd4bed"
CARD2 = "2c0e7cde-ccfe-4c3e-8c6e-bc9e0cce5cfe"
REQ = "6ec0bd7f-11c0-43da-975e-2a8ad9ebae0b"
VENDOR = "9f1c2b3a-4d5e-4f60-8a7b-1c2d3e4f5a6b"
VENDOR2 = "8e0b1a29-3c4d-4e5f-9a6b-0b1c2d3e4f5a"
PAN = "4242424242424242"


def _intent(**over):
    body = {"id": REQ, "cardId": CARD, "type": "PURCHASE", "status": "APPROVED", "merchantName": "Staples",
            "amountCents": 19500, "currency": "usd", "cardSummary": "card ready ••••4242, $195 limit, Staples"}
    body.update(over)
    return {k: v for k, v in body.items() if v is not None}


def _tools(**options):
    return {t.name: t for t in card_tools(AutessaCards("kid:sec", base_url=BASE), **options)}


def _body(route, i=-1):
    return json.loads(route.calls[i].request.content)


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)


def test_the_nine_tools_with_json_schema_inputs():
    tools = _tools()
    assert list(tools) == list(CARD_TOOL_NAMES)
    assert tools["request_purchase"].input_schema["required"] == ["merchant", "amountCents", "reason"]
    assert tools["request_purchase"].input_schema["additionalProperties"] is False
    assert tools["list_payment_cards"].read_only and not tools["pay_bill"].read_only
    some = _tools(only=["request_purchase", "check_payment_request"], exclude=["check_payment_request"])
    assert list(some) == ["request_purchase"]


@respx.mock
def test_request_purchase_uses_the_only_card_and_never_shows_the_number():
    respx.post(f"{BASE}/clients/cards/cards").mock(
        return_value=httpx.Response(200, json={"cards": [{"id": CARD, "name": "Supplies", "status": "ACTIVE"}]}))
    create = respx.post(f"{BASE}/clients/cards/intents").mock(return_value=httpx.Response(200, json={"request": _intent()}))
    out = _tools()["request_purchase"].run({"merchant": "Staples", "amountCents": 19500, "reason": "Paper"})
    assert out == (
        f"Approved: purchase of $195.00 at Staples. card ready ••••4242, $195 limit, Staples. Request {REQ}. "
        "The card is ready for checkout. You never see the card number: approved card details go straight to the "
        "checkout code."
    )
    assert PAN not in out
    assert _body(create) == {"cardId": CARD, "type": "PURCHASE", "merchantName": "Staples", "amountCents": 19500,
                             "reason": "Paper", "currency": "usd"}


@respx.mock
def test_asks_for_a_card_id_with_several_cards_and_returns_bad_input_as_text():
    respx.post(f"{BASE}/clients/cards/cards").mock(return_value=httpx.Response(200, json={"cards": [
        {"id": CARD, "status": "ACTIVE"}, {"id": CARD2, "status": "ACTIVE"}]}))
    create = respx.post(f"{BASE}/clients/cards/intents").mock(
        return_value=httpx.Response(422, json={"errors": ["The card provider refused it."]}))
    tool = _tools()["request_purchase"]
    assert 'more than one card: pass "cardId"' in tool.run({"merchant": "Staples", "amountCents": 100, "reason": "r"})
    assert "whole number of cents" in tool.run({"merchant": "Staples", "amountCents": 19.5, "reason": "r", "cardId": CARD})
    out = tool.run({"merchant": "Staples", "amountCents": 100, "reason": "r", "cardId": CARD})
    assert out == "Couldn't ask to make a purchase: The card provider refused it."
    assert create.call_count == 1


@respx.mock
def test_a_pending_request_says_check_again_and_the_check_waits_a_bounded_time():
    respx.post(f"{BASE}/clients/cards/intents").mock(return_value=httpx.Response(200, json={"request": _intent(
        type="SUBSCRIPTION", cadence="MONTHLY", amountCents=1500, merchantName="Figma", status="PENDING_APPROVAL",
        cardSummary=None)}))
    decided = _intent(status="DECLINED", declineReason="Not in the budget", cardSummary=None)
    get = respx.post(f"{BASE}/clients/cards/intents/get").mock(side_effect=[
        httpx.Response(200, json={"request": _intent(status="PENDING_APPROVAL", cardSummary=None)}),
        httpx.Response(200, json={"request": decided}),
    ])
    seen = []
    tools = _tools(card_id=CARD, check_wait_seconds=0, on_request=lambda r: seen.append(r.status))
    asked = tools["request_subscription"].run(
        {"merchant": "Figma", "amountPerCycleCents": 1500, "cadence": "monthly", "reason": "Design seat"})
    assert asked.startswith("Waiting for a person to approve: subscription of $15.00/month at Figma.")
    assert "Call check_payment_request with this request id" in asked
    first = tools["check_payment_request"].run({"requestId": REQ})
    assert first.endswith("It is still waiting: call check_payment_request again with the same request id.")
    assert _body(get, 0) == {"id": REQ}
    second = tools["check_payment_request"].run({"requestId": REQ})
    assert second.startswith("Declined: purchase of $195.00 at Staples. Reason: Not in the budget.")
    assert seen == ["PENDING_APPROVAL", "PENDING_APPROVAL", "DECLINED"]

    get.side_effect = None
    get.mock(return_value=httpx.Response(200, json={"request": _intent()}))
    _tools()["check_payment_request"].run({"requestId": REQ})
    assert _body(get) == {"id": REQ, "waitSeconds": 60}


@respx.mock
def test_the_other_tools_answer_in_plain_text():
    respx.post(f"{BASE}/clients/cards/intents").mock(return_value=httpx.Response(200, json={"request": _intent(
        type="BILL_PAY", vendorId=VENDOR, merchantName=None, invoiceRef="INV-7", amountCents=42000, cardSummary=None)}))
    respx.post(f"{BASE}/clients/cards/intents/cancel").mock(
        return_value=httpx.Response(200, json={"request": _intent(status="CANCELED", cardSummary=None)}))
    balance = respx.post(f"{BASE}/clients/cards/balance").mock(return_value=httpx.Response(200, json={
        "cardId": CARD, "spendableCents": 50000, "balanceCents": 120000, "leftTodayCents": 50000,
        "perPaymentCapCents": 75000}))
    respx.post(f"{BASE}/clients/cards/cards").mock(return_value=httpx.Response(200, json={"cards": [{
        "id": CARD, "name": "Supplies", "status": "ACTIVE", "mode": "SINGLE_USE", "billPayEnabled": True,
        "perPaymentCapCents": 75000, "spentThisMonthCents": 1000}]}))
    respx.post(f"{BASE}/clients/cards/vendors").mock(return_value=httpx.Response(200, json={"vendors": [{
        "id": VENDOR, "name": "Acme Cleaning", "status": "ACTIVE", "accountLast4": "6789",
        "firstPaidAt": "2026-10-01T00:00:00Z"}]}))
    respx.post(f"{BASE}/clients/cards/vendors/propose").mock(return_value=httpx.Response(200, json={
        "vendor": {"id": VENDOR2, "name": "Bright Windows", "status": "PENDING_DETAILS"}}))
    t = _tools(card_id=CARD)
    assert t["pay_bill"].run({"vendorId": VENDOR, "amountCents": 42000, "invoiceRef": "INV-7"}) == (
        f"Approved: bill payment of $420.00 for invoice INV-7. The payment was sent. Request {REQ}.")
    assert t["cancel_payment_request"].run({"requestId": REQ}) == f"Canceled: purchase of $195.00 at Staples. Request {REQ}."
    assert t["card_balance"].run({}) == (
        "Can pay up to $500.00 in one payment right now. Left on the card: $500.00 today. Per-payment cap: $750.00. "
        "Company balance: $1,200.00.")
    assert t["list_payment_cards"].run({}) == (
        f"Cards you may pay with:\n- Supplies (id {CARD}): ACTIVE, a single-use card per purchase, bill pay on, "
        "up to $750.00 per payment, $10.00 spent this month.")
    assert t["list_vendors"].run({}) == f"Vendors:\n- Acme Cleaning (id {VENDOR}): ready to pay, account ••••6789."
    assert t["propose_vendor"].run({"name": "Bright Windows"}).startswith(
        f"Suggested Bright Windows (id {VENDOR2}). A person must add its bank details")
    assert _body(balance) == {"cardId": CARD}


@respx.mock
def test_key_and_permission_problems_raise_instead_of_going_to_the_model():
    respx.post(f"{BASE}/clients/cards/cards").mock(
        return_value=httpx.Response(403, json={"errors": ["This key lacks the Agent Cards permission."]}))
    with pytest.raises(PermissionDeniedError):
        _tools()["list_payment_cards"].run({})


@respx.mock
async def test_async_tools():
    respx.post(f"{BASE}/clients/cards/intents").mock(return_value=httpx.Response(200, json={"request": _intent(
        status="PENDING_APPROVAL", cardSummary=None, declineReason=f"card {PAN} hmm")}))
    seen = []

    async def on_request(r):
        seen.append(r.id)

    tools = {t.name: t for t in card_tools(AsyncAutessaCards("kid:sec", base_url=BASE), card_id=CARD,
                                           on_request=on_request)}
    out = await tools["request_purchase"].arun({"merchant": "Staples", "amountCents": 19500, "reason": "Paper"})
    assert out.startswith("Waiting for a person to approve: purchase of $195.00 at Staples. Reason: card [card number removed]")
    assert PAN not in out and len(seen) == 1
    with pytest.raises(TypeError):
        tools["request_purchase"].run({})
