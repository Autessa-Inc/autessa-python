# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Any, List  # noqa: UP035  (List: Transfers has a method named list)

from autessa.core import AsyncAutessaClient, AsyncFeature, AutessaClient, SyncFeature

from ._common import data_of, given
from ._models import PaymentTransfer, PaymentTransferEventsPage


class Transfers:
    """``payments.transfers``: read transfers. There is no create: money moves only in a tool's script."""

    def __init__(self, feature: Payments) -> None:
        self._feature = feature

    def _call(self, route: str, body: dict[str, Any]) -> Any:
        return data_of(self._feature._request("POST", f"/autessa_poweruser/payments/transfers/{route}", json=body))

    def list(self, *, limit: int | None = None) -> List[PaymentTransfer]:
        """The transfers on connections the caller may use, newest first (``limit`` 1 to 200, default 50)."""
        out = self._call("list", given(limit=limit))
        return [PaymentTransfer.model_validate(t) for t in out or []]

    def get(self, transfer_id: str) -> PaymentTransfer:
        """One transfer, refreshed from its rail while it is still moving."""
        if not transfer_id or not transfer_id.strip():
            raise ValueError("transfer_id is required.")
        return PaymentTransfer.model_validate(self._call("get", {"transferId": transfer_id}))

    def events(self, *, after_id: int | None = None, limit: int | None = None) -> PaymentTransferEventsPage:
        """Status changes of those transfers after ``after_id`` (``limit`` 1 to 500, default 100)."""
        return PaymentTransferEventsPage.model_validate(self._call("events", given(afterId=after_id, limit=limit)))


class Payments(SyncFeature):
    """Read the transfers on the bank connections the caller may use.

    Example::

        from autessa.bank import Payments

        for t in Payments().transfers.list(limit=20):
            print(t.transfer_id, t.status)
    """

    feature = "payments"

    def __init__(self, api_key: str | None = None, *, client: AutessaClient | None = None, **options: Any) -> None:
        super().__init__(api_key, client=client, **options)
        self._transfers = Transfers(self)

    @property
    def transfers(self) -> Transfers:
        """The transfers on the connections the caller may use."""
        return self._transfers


class AsyncTransfers:
    """Async version of :class:`Transfers`."""

    def __init__(self, feature: AsyncPayments) -> None:
        self._feature = feature

    async def _call(self, route: str, body: dict[str, Any]) -> Any:
        return data_of(await self._feature._request("POST", f"/autessa_poweruser/payments/transfers/{route}", json=body))

    async def list(self, *, limit: int | None = None) -> List[PaymentTransfer]:
        """The transfers on connections the caller may use, newest first (``limit`` 1 to 200, default 50)."""
        out = await self._call("list", given(limit=limit))
        return [PaymentTransfer.model_validate(t) for t in out or []]

    async def get(self, transfer_id: str) -> PaymentTransfer:
        """One transfer, refreshed from its rail while it is still moving."""
        if not transfer_id or not transfer_id.strip():
            raise ValueError("transfer_id is required.")
        return PaymentTransfer.model_validate(await self._call("get", {"transferId": transfer_id}))

    async def events(self, *, after_id: int | None = None, limit: int | None = None) -> PaymentTransferEventsPage:
        """Status changes of those transfers after ``after_id`` (``limit`` 1 to 500, default 100)."""
        return PaymentTransferEventsPage.model_validate(await self._call("events", given(afterId=after_id, limit=limit)))


class AsyncPayments(AsyncFeature):
    """Async version of :class:`Payments`."""

    feature = "payments"

    def __init__(self, api_key: str | None = None, *, client: AsyncAutessaClient | None = None, **options: Any) -> None:
        super().__init__(api_key, client=client, **options)
        self._transfers = AsyncTransfers(self)

    @property
    def transfers(self) -> AsyncTransfers:
        """The transfers on the connections the caller may use."""
        return self._transfers
