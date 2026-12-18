# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

#: The codes a bank or payments refusal carries, as ``AutessaError.code``.
BankErrorCode = Literal[
    "NOT_ENABLED",
    "NOT_ALLOWED",
    "CONNECTOR_NOT_FOUND",
    "NEEDS_RECONNECT",
    "PENDING_EXPIRATION",
    "NOT_READY",
    "CURSOR_RESET",
    "RATE_LIMITED",
    "UNAVAILABLE",
    "TRANSFER_NOT_ENABLED",
    "DECLINED",
    "BAD_INPUT",
    "BANK_ERROR",
    "NOT_FOUND",
]


class _Model(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True, alias_generator=to_camel)


class BankAccount(_Model):
    """One account of a connection. ``mask`` is the last 4 digits; the full number is never here."""

    account_id: str
    mask: str | None = None
    name: str | None = None
    official_name: str | None = None
    type: str | None = None
    subtype: str | None = None


class BankBalance(_Model):
    """One account's balance, in cents. None when the bank does not report that amount."""

    account_id: str
    mask: str | None = None
    current_cents: int | None = None
    available_cents: int | None = None
    currency: str | None = None


class BankTransaction(_Model):
    """One bank transaction. A positive ``amount_cents`` is money out of the account."""

    transaction_id: str
    account_id: str | None = None
    amount_cents: int
    currency: str | None = None
    date: str | None = None
    authorized_date: str | None = None
    name: str | None = None
    merchant_name: str | None = None
    pending: bool = False
    #: The provider's primary category, e.g. ``FOOD_AND_DRINK``.
    category: str | None = None
    #: The bank's raw description of the transaction.
    original_description: str | None = None
    #: Owner of the account the transaction is on, if the bank reports one.
    account_owner: str | None = None
    #: Name of the first counterparty (merchant, payer or payee).
    counterparty: str | None = None


class BankTransactionsPage(_Model):
    """One page of transaction changes.

    Save ``next_cursor`` and pass it back next time: Autessa does not keep it
    for you. ``removed`` is the ids of transactions the bank removed.
    """

    added: list[BankTransaction] = Field(default_factory=list)
    modified: list[BankTransaction] = Field(default_factory=list)
    removed: list[str] = Field(default_factory=list)
    next_cursor: str | None = None
    has_more: bool = False


class IdentityMatchResult(_Model):
    """``scores`` is 0 to 100 per field sent (``legalName``, ``emailAddress``, ``phoneNumber``, ``address``)."""

    account_id: str
    scores: dict[str, int | None] = Field(default_factory=dict)


class BankConnection(_Model):
    """A bank connection the caller may use.

    ``status`` is HEALTHY, NEEDS_REAUTH, PENDING_EXPIRATION, ERROR or REVOKED.
    ``sharing_level`` is PRIVATE, SPECIFIC_MEMBER or COMPANY.
    """

    connector_id: str
    name: str | None = None
    institution_name: str | None = None
    status: str | None = None
    last_error_code: str | None = None
    linked_at: str | None = None
    last_sync_at: str | None = None
    accounts: list[BankAccount] = Field(default_factory=list)
    owner_id: str | None = None
    sharing_level: str | None = None


class PaymentTransfer(_Model):
    """One transfer.

    ``provider`` is NACHA, MOOV, DWOLLA or PLAID_TRANSFER. ``status`` is
    AUTHORIZED, DECLINED, PENDING_FILE, IN_FILE, PENDING, POSTED, SETTLED,
    FAILED or RETURNED; new values may be added.
    """

    transfer_id: str
    provider: str | None = None
    direction: str | None = None
    network: str | None = None
    amount_cents: int
    currency: str | None = None
    connector_id: str | None = None
    account_id: str | None = None
    description: str | None = None
    status: str
    failure_code: str | None = None
    failure_reason: str | None = None
    expected_on: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class PaymentTransferEvent(_Model):
    """One status change of a transfer."""

    event_id: int
    transfer_id: str
    type: str | None = None
    status: str | None = None
    code: str | None = None
    at: str | None = None


class PaymentTransferEventsPage(_Model):
    """Pass ``next_after_id`` back as ``after_id`` to read on from here."""

    events: list[PaymentTransferEvent] = Field(default_factory=list)
    next_after_id: int = 0
