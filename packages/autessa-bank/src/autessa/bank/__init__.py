# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Autessa Bank accounts and Payments: read bank connections and the transfers on them.

A bank connection is a normal Autessa connector. People connect their banks on
the Autessa Connectors tab, so nothing here links a bank or reads a token. The
caller may use a connection it owns, one shared with it or with its app, or one
shared with the whole company. Any other connection answers
``CONNECTOR_NOT_FOUND``, the same as one that does not exist.

Full account numbers (``bank.authNumbers``) and moving money (``payments.*``)
are calls in a tool's script, never on this API.
"""

from __future__ import annotations

from autessa.core import AsyncAutessaClient, AutessaClient, AutessaError

from ._bank import AsyncBank, Bank
from ._models import (
    BankAccount,
    BankBalance,
    BankConnection,
    BankErrorCode,
    BankTransaction,
    BankTransactionsPage,
    IdentityMatchResult,
    PaymentTransfer,
    PaymentTransferEvent,
    PaymentTransferEventsPage,
)
from ._payments import AsyncPayments, Payments

__version__ = "0.3.0"

__all__ = [
    "Bank",
    "AsyncBank",
    "Payments",
    "AsyncPayments",
    "BankAccount",
    "BankBalance",
    "BankConnection",
    "BankErrorCode",
    "BankTransaction",
    "BankTransactionsPage",
    "IdentityMatchResult",
    "PaymentTransfer",
    "PaymentTransferEvent",
    "PaymentTransferEventsPage",
    "AutessaClient",
    "AsyncAutessaClient",
    "AutessaError",
]
