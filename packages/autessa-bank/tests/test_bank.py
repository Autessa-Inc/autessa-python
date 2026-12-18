# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
import json

import httpx
import pytest
import respx

from autessa.bank import AsyncBank, AsyncPayments, Bank, Payments
from autessa.core import NotFoundError, PermissionDeniedError, ValidationError

BASE = "https://api.test"
BANK = f"{BASE}/autessa_poweruser/connectors/bank"
TRANSFERS = f"{BASE}/autessa_poweruser/payments/transfers"
ACCOUNT = {"accountId": "ba_1", "mask": "0000", "name": "Operating", "officialName": None, "type": "depository", "subtype": "checking"}
CONNECTION = {
    "connectorId": "cn_1", "name": "Main", "institutionName": "First Example Bank", "status": "HEALTHY", "lastErrorCode": None,
    "linkedAt": "2026-12-01T00:00:00Z", "lastSyncAt": None, "accounts": [ACCOUNT], "ownerId": "us_1", "sharingLevel": "COMPANY",
}
TRANSFER = {
    "transferId": "pt_1", "provider": "NACHA", "direction": "CREDIT", "network": "ACH", "amountCents": 12500, "currency": "USD",
    "connectorId": "cn_1", "accountId": "ba_1", "description": "Payroll", "status": "PENDING_FILE", "failureCode": None,
    "failureReason": None, "expectedOn": None, "createdAt": "2026-12-03T00:00:00Z", "updatedAt": "2026-12-03T00:00:00Z",
}


def _data(value):
    return httpx.Response(200, json={"data": value})


def _refusal(status, code):
    return httpx.Response(status, json={"errors": ["No."], "code": code, "errorCode": code, "retryable": False})


def _body(route, i=-1):
    return json.loads(route.calls[i].request.content)


@respx.mock
def test_reads_connections_accounts_balances_and_transactions(opts):
    lst = respx.post(f"{BANK}/list").mock(return_value=_data([CONNECTION]))
    acc = respx.post(f"{BANK}/accounts").mock(return_value=_data([ACCOUNT]))
    bal = respx.post(f"{BANK}/balances").mock(
        return_value=_data([{"accountId": "ba_1", "mask": "0000", "currentCents": 5, "availableCents": None, "currency": "USD"}]))
    txn = {"transactionId": "t1", "accountId": "ba_1", "amountCents": 4250, "currency": "USD", "date": "2026-12-02",
           "authorizedDate": None, "name": "STAPLES", "merchantName": "Staples", "pending": False, "category": "GENERAL",
           "originalDescription": "STAPLES #123", "accountOwner": "Acme LLC", "counterparty": "Staples"}
    bare = {"transactionId": "t2", "accountId": "ba_1", "amountCents": -100, "originalDescription": None,
            "accountOwner": None, "counterparty": None}
    sync = respx.post(f"{BANK}/transactions/sync").mock(
        return_value=_data({"added": [txn], "modified": [bare, {"transactionId": "t3", "amountCents": 1}], "removed": ["t0"], "nextCursor": "c2", "hasMore": True}))
    match = respx.post(f"{BANK}/identity/match").mock(return_value=_data({"accountId": "ba_1", "scores": {"legalName": 97}}))

    bank = Bank(**opts)
    [c] = bank.list()
    assert (c.connector_id, c.institution_name, c.sharing_level, c.accounts[0].mask) == ("cn_1", "First Example Bank", "COMPANY", "0000")
    assert bank.accounts("cn_1", refresh=True)[0].subtype == "checking"
    [b] = bank.balances(101, account_ids=["ba_1"])
    assert b.current_cents == 5 and b.available_cents is None
    page = bank.transactions_sync(" cn_1 ", cursor="c1", count=50)
    assert page.added[0].amount_cents == 4250 and page.removed == ["t0"] and page.next_cursor == "c2" and page.has_more
    t = page.added[0]
    assert (t.original_description, t.account_owner, t.counterparty) == ("STAPLES #123", "Acme LLC", "Staples")
    for m in page.modified:
        assert (m.original_description, m.account_owner, m.counterparty) == (None, None, None)
    assert bank.identity_match("cn_1", "ba_1", legal_name="Acme LLC", address={"city": "Seattle"}).scores == {"legalName": 97}

    assert _body(lst) == {}
    assert _body(acc) == {"connectorId": "cn_1", "refresh": True}
    assert _body(bal) == {"connectorId": 101, "accountIds": ["ba_1"]}
    assert _body(sync) == {"connectorId": "cn_1", "cursor": "c1", "count": 50}
    assert _body(match) == {"connectorId": "cn_1", "accountId": "ba_1", "legalName": "Acme LLC", "address": {"city": "Seattle"}}
    assert lst.calls.last.request.headers["User-Agent"].endswith("(bank)")


@respx.mock
def test_live_is_sent_only_when_asked(opts):
    bal = respx.post(f"{BANK}/balances").mock(return_value=_data([]))
    bank = Bank(**opts)
    bank.balances("cn_1")
    bank.balances("cn_1", live=True)
    assert [_body(bal, 0), _body(bal, 1)] == [{"connectorId": "cn_1"}, {"connectorId": "cn_1", "live": True}]


@respx.mock
def test_a_refusal_carries_the_platforms_code(opts):
    respx.post(f"{BANK}/balances").mock(side_effect=[_refusal(404, "CONNECTOR_NOT_FOUND"), _refusal(400, "BAD_INPUT"), _refusal(403, "NOT_ENABLED")])
    bank = Bank(**opts)
    for error, code in ((NotFoundError, "CONNECTOR_NOT_FOUND"), (ValidationError, "BAD_INPUT"), (PermissionDeniedError, "NOT_ENABLED")):
        with pytest.raises(error) as e:
            bank.balances("cn_1")
        assert e.value.code == code


def test_needs_ids(opts):
    with pytest.raises(ValueError, match="connector_id is required"):
        Bank(**opts).accounts("  ")
    with pytest.raises(ValueError, match="transfer_id is required"):
        Payments(**opts).transfers.get("")


@respx.mock
def test_reads_transfers_and_events(opts):
    lst = respx.post(f"{TRANSFERS}/list").mock(return_value=_data([TRANSFER]))
    get = respx.post(f"{TRANSFERS}/get").mock(return_value=_data(TRANSFER))
    event = {"eventId": 3, "transferId": "pt_1", "type": "CREATED", "status": "PENDING_FILE", "code": None, "at": "2026-12-03T00:00:00Z"}
    events = respx.post(f"{TRANSFERS}/events").mock(return_value=_data({"events": [event], "nextAfterId": 3}))
    transfers = Payments(**opts).transfers
    assert transfers.list(limit=20)[0].amount_cents == 12500
    assert transfers.get("pt_1").status == "PENDING_FILE"
    page = transfers.events(after_id=0)
    assert page.next_after_id == 3 and page.events[0].event_id == 3
    assert (_body(lst), _body(get), _body(events)) == ({"limit": 20}, {"transferId": "pt_1"}, {"afterId": 0})
    assert lst.calls.last.request.headers["User-Agent"].endswith("(payments)")


def test_no_way_to_link_a_bank_read_numbers_or_move_money(opts):
    public = lambda o: {n for n in dir(o) if not n.startswith("_")}
    assert public(Bank) == {"accounts", "balances", "client", "close", "feature", "identity_match", "list", "transactions_sync"}
    assert public(Payments(**opts).transfers) == {"events", "get", "list"}


@respx.mock
async def test_async(opts):
    respx.post(f"{BANK}/list").mock(return_value=_data([CONNECTION]))
    bal = respx.post(f"{BANK}/balances").mock(return_value=_data([]))
    sync = respx.post(f"{BANK}/transactions/sync").mock(return_value=_data({"nextCursor": "c", "hasMore": False}))
    respx.post(f"{BANK}/accounts").mock(return_value=_data([ACCOUNT]))
    respx.post(f"{BANK}/identity/match").mock(return_value=_data({"accountId": "ba_1", "scores": {}}))
    respx.post(f"{TRANSFERS}/list").mock(return_value=_data([TRANSFER]))
    respx.post(f"{TRANSFERS}/get").mock(return_value=_data(TRANSFER))
    respx.post(f"{TRANSFERS}/events").mock(return_value=_data({"events": [], "nextAfterId": 7}))
    async with AsyncBank(**opts) as bank:
        assert (await bank.list())[0].connector_id == "cn_1"
        assert await bank.balances("cn_1", live=True) == []
        assert (await bank.transactions_sync("cn_1")).next_cursor == "c"
        assert (await bank.accounts("cn_1"))[0].account_id == "ba_1"
        assert (await bank.identity_match("cn_1", "ba_1", email="a@example.com")).account_id == "ba_1"
    async with AsyncPayments(**opts) as payments:
        assert (await payments.transfers.list())[0].transfer_id == "pt_1"
        assert (await payments.transfers.get("pt_1")).provider == "NACHA"
        assert (await payments.transfers.events()).next_after_id == 7
    assert _body(bal) == {"connectorId": "cn_1", "live": True} and _body(sync) == {"connectorId": "cn_1"}
