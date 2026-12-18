# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, List, Union  # noqa: UP035  (List: each class has a method named list)

from autessa.core import AsyncFeature, SyncFeature

from ._common import data_of, given
from ._models import BankAccount, BankBalance, BankConnection, BankTransactionsPage, IdentityMatchResult

#: The connector id ``list()`` gives, or the older numeric id.
ConnectorId = Union[str, int]


def _body(connector_id: ConnectorId, **fields: Any) -> dict[str, Any]:
    if connector_id is None or not str(connector_id).strip():
        raise ValueError("connector_id is required.")
    return {"connectorId": connector_id.strip() if isinstance(connector_id, str) else connector_id, **given(**fields)}


class Bank(SyncFeature):
    """Read the bank connections the caller may use: accounts, balances and transactions.

    Example::

        from autessa.bank import Bank

        bank = Bank()
        connection = bank.list()[0]
        for b in bank.balances(connection.connector_id):
            print(b.mask, b.available_cents)

    A refusal raises an ``AutessaError`` whose ``code`` is a ``BankErrorCode``.
    """

    feature = "bank"

    def _call(self, route: str, body: dict[str, Any]) -> Any:
        return data_of(self._request("POST", f"/autessa_poweruser/connectors/bank/{route}", json=body))

    def list(self) -> List[BankConnection]:
        """The connections this caller may use, with their accounts."""
        return [BankConnection.model_validate(c) for c in self._call("list", {}) or []]

    def accounts(self, connector_id: ConnectorId, *, refresh: bool = False) -> List[BankAccount]:
        """The connection's accounts. ``refresh`` asks the bank again instead of using the saved list."""
        out = self._call("accounts", _body(connector_id, refresh=refresh or None))
        return [BankAccount.model_validate(a) for a in out or []]

    def balances(
        self, connector_id: ConnectorId, *, account_ids: Sequence[str] | None = None, live: bool = False
    ) -> List[BankBalance]:
        """Balances as of the bank's last refresh, for every account or only ``account_ids``.

        ``live=True`` asks the bank now. It is slower and billed per call, so use
        it only when the latest number matters.
        """
        ids = None if account_ids is None else [*account_ids]
        out = self._call("balances", _body(connector_id, accountIds=ids, live=live or None))
        return [BankBalance.model_validate(b) for b in out or []]

    def transactions_sync(
        self, connector_id: ConnectorId, *, cursor: str | None = None, count: int | None = None
    ) -> BankTransactionsPage:
        """One page of transactions.

        Start without a cursor, keep ``next_cursor``, and call again while
        ``has_more``. A ``CURSOR_RESET`` error means start again without one.
        ``count`` is 1 to 500 (default 100).
        """
        out = self._call("transactions/sync", _body(connector_id, cursor=cursor, count=count))
        return BankTransactionsPage.model_validate(out)

    def identity_match(
        self,
        connector_id: ConnectorId,
        account_id: str,
        *,
        legal_name: str | None = None,
        email: str | None = None,
        phone: str | None = None,
        address: Mapping[str, str] | None = None,
    ) -> IdentityMatchResult:
        """How well a name, email, phone or address matches the account's owner. Scores only."""
        body = _body(
            connector_id,
            accountId=account_id,
            legalName=legal_name,
            email=email,
            phone=phone,
            address=None if address is None else dict(address),
        )
        return IdentityMatchResult.model_validate(self._call("identity/match", body))


class AsyncBank(AsyncFeature):
    """Async version of :class:`Bank`."""

    feature = "bank"

    async def _call(self, route: str, body: dict[str, Any]) -> Any:
        return data_of(await self._request("POST", f"/autessa_poweruser/connectors/bank/{route}", json=body))

    async def list(self) -> List[BankConnection]:
        """The connections this caller may use, with their accounts."""
        return [BankConnection.model_validate(c) for c in await self._call("list", {}) or []]

    async def accounts(self, connector_id: ConnectorId, *, refresh: bool = False) -> List[BankAccount]:
        """The connection's accounts. ``refresh`` asks the bank again instead of using the saved list."""
        out = await self._call("accounts", _body(connector_id, refresh=refresh or None))
        return [BankAccount.model_validate(a) for a in out or []]

    async def balances(
        self, connector_id: ConnectorId, *, account_ids: Sequence[str] | None = None, live: bool = False
    ) -> List[BankBalance]:
        """Balances as of the bank's last refresh, for every account or only ``account_ids``.

        ``live=True`` asks the bank now. It is slower and billed per call, so use
        it only when the latest number matters.
        """
        ids = None if account_ids is None else [*account_ids]
        out = await self._call("balances", _body(connector_id, accountIds=ids, live=live or None))
        return [BankBalance.model_validate(b) for b in out or []]

    async def transactions_sync(
        self, connector_id: ConnectorId, *, cursor: str | None = None, count: int | None = None
    ) -> BankTransactionsPage:
        """One page of transactions.

        Start without a cursor, keep ``next_cursor``, and call again while
        ``has_more``. A ``CURSOR_RESET`` error means start again without one.
        ``count`` is 1 to 500 (default 100).
        """
        out = await self._call("transactions/sync", _body(connector_id, cursor=cursor, count=count))
        return BankTransactionsPage.model_validate(out)

    async def identity_match(
        self,
        connector_id: ConnectorId,
        account_id: str,
        *,
        legal_name: str | None = None,
        email: str | None = None,
        phone: str | None = None,
        address: Mapping[str, str] | None = None,
    ) -> IdentityMatchResult:
        """How well a name, email, phone or address matches the account's owner. Scores only."""
        body = _body(
            connector_id,
            accountId=account_id,
            legalName=legal_name,
            email=email,
            phone=phone,
            address=None if address is None else dict(address),
        )
        return IdentityMatchResult.model_validate(await self._call("identity/match", body))
