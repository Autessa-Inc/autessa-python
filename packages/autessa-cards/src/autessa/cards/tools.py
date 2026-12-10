# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Agent Cards as model tools, in no particular framework.

The framework adapters (LangChain, Pipecat, LiveKit, and the other languages' libraries) wrap these, so
every framework gives the model the same tools and the same answers. Every answer is short plain text
built from masked summaries: no tool ever returns a card number or security code::

    from autessa.cards import AutessaCards
    from autessa.cards.tools import card_tools

    for tool in card_tools(AutessaCards()):
        print(tool.name, tool.input_schema)
    text = tool.run({"merchant": "Staples", "amountCents": 4250, "reason": "Printer paper"})
"""

from __future__ import annotations

import inspect
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Union

from autessa.core import AutessaError, ValidationError
from autessa.core.models import AgentCard, AgentCardBalance, AgentCardIntent, AgentCardVendor

from ._cards import AsyncAutessaCards, AutessaCards
from ._summary import format_money, is_pending, model_summary, scrub_card_numbers

__all__ = ["CARD_TOOL_NAMES", "CardTool", "card_tools"]

#: The tool names, in the order ``card_tools`` returns them.
CARD_TOOL_NAMES = (
    "request_purchase",
    "request_subscription",
    "pay_bill",
    "check_payment_request",
    "cancel_payment_request",
    "list_payment_cards",
    "card_balance",
    "list_vendors",
    "propose_vendor",
)

#: Statuses where Autessa refused the input or the request's state, in plain language the model can act on
#: (a bad argument, an unknown id, a request that can't change now, details already handed out, a refused
#: payment). They come back as text; key, permission, budget, rate-limit and server errors still raise.
_ANSWERABLE_STATUSES = frozenset({0, 400, 404, 409, 410, 422})

_S = {"type": "string"}
_CENTS = {"type": "integer", "minimum": 1}
_CARD_ID_PROP = {**_S, "description": "The card to pay with, from list_payment_cards. Leave out when there is only one card."}
_REQUEST_ID_PROP = {
    **_S,
    "description": "The request id that request_purchase, request_subscription or pay_bill returned.",
}
_NEVER_SHOWN = "You never see the card number: approved card details go straight to the checkout code."
_CADENCES = ("WEEKLY", "MONTHLY", "QUARTERLY", "YEARLY")

OnRequest = Callable[[AgentCardIntent], Union[Awaitable[None], None]]


def _schema(properties: dict[str, Any], required: Sequence[str] = ()) -> dict[str, Any]:
    return {"type": "object", "properties": properties, "required": list(required), "additionalProperties": False}


def _bad_arg(message: str) -> ValidationError:
    return ValidationError(message, code="bad_request")


def _str(args: Mapping[str, Any], name: str) -> str:
    v = args.get(name)
    if not isinstance(v, str) or not v.strip():
        raise _bad_arg(f'"{name}" is required.')
    return v.strip()


def _opt_str(args: Mapping[str, Any], name: str) -> str | None:
    v = args.get(name)
    if v is None or v == "":
        return None
    if not isinstance(v, str):
        raise _bad_arg(f'"{name}" must be text.')
    return v


def _cents(args: Mapping[str, Any], name: str) -> int:
    v = args.get(name)
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    if not isinstance(v, int) or isinstance(v, bool) or v <= 0:
        raise _bad_arg(f'"{name}" must be a whole number of cents above 0 (for example 1950 for $19.50).')
    return v


def _items(args: Mapping[str, Any]) -> list[dict[str, Any]] | None:
    raw = args.get("items")
    if not isinstance(raw, list):
        return None
    out = []
    for item in raw:
        item = dict(item) if isinstance(item, Mapping) else {"name": str(item)}
        if "unitPriceCents" in item:
            item["unit_price_cents"] = item.pop("unitPriceCents")
        out.append(item)
    return out


def _next_step(request: AgentCardIntent) -> str:
    if is_pending(request):
        return " Call check_payment_request with this request id to wait for the decision."
    if request.status == "APPROVED" and request.type != "BILL_PAY":
        return f" The card is ready for checkout. {_NEVER_SHOWN}"
    if request.status == "DECLINED":
        return " Do not ask for the same payment again unless something changes; tell the user why it was declined."
    return ""


def _money(c: int | None) -> str | None:
    return format_money(c) if isinstance(c, int) else None


def _card_line(c: AgentCard) -> str:
    facts = [
        c.status or "ACTIVE",
        "reusable card" if c.mode == "REUSABLE" else "a single-use card per purchase",
        "bill pay on" if c.bill_pay_enabled else "bill pay off",
    ]
    for label, v in (("per payment", c.per_payment_cap_cents), ("a day", c.daily_cap_cents),
                     ("a month", c.monthly_cap_cents), ("in total", c.lifetime_cap_cents)):
        if isinstance(v, int):
            facts.append(f"up to {format_money(v)} {label}")
    if isinstance(c.spent_this_month_cents, int):
        facts.append(f"{format_money(c.spent_this_month_cents)} spent this month")
    if isinstance(c.approval_threshold_cents, int):
        facts.append(f"a person approves payments over {format_money(c.approval_threshold_cents)}")
    if c.allowed_merchants:
        facts.append(f"only at {', '.join(c.allowed_merchants)}")
    return f"- {c.name or 'Card'} (id {c.id}): {', '.join(facts)}."


def _balance_text(b: AgentCardBalance) -> str:
    parts = [f"Can pay up to {format_money(b.spendable_cents or 0)} in one payment right now."]
    left = []
    if _money(b.left_today_cents):
        left.append(f"{_money(b.left_today_cents)} today")
    if _money(b.left_this_month_cents):
        left.append(f"{_money(b.left_this_month_cents)} this month")
    if _money(b.left_loaded_cents):
        left.append(f"{_money(b.left_loaded_cents)} in total")
    if left:
        parts.append(f"Left on the card: {', '.join(left)}.")
    if _money(b.per_payment_cap_cents):
        parts.append(f"Per-payment cap: {_money(b.per_payment_cap_cents)}.")
    if isinstance(b.balance_cents, int):
        parts.append(f"Company balance: {format_money(b.balance_cents)}.")
    return " ".join(parts)


def _vendor_line(v: AgentCardVendor) -> str:
    if v.status == "PENDING_DETAILS":
        status = "waiting for a person to add bank details (it can't be paid yet)"
    elif v.status == "ARCHIVED":
        status = "archived (it can't be paid)"
    else:
        status = "ready to pay"
    account = f", account ••••{v.account_last4}" if v.account_last4 else ""
    first = "" if v.first_paid_at else ", never paid before (the first payment needs a person's approval)"
    return f"- {v.name or 'Vendor'} (id {v.id}): {status}{account}{first}."


class _SyncAsAsync:
    """Gives a sync ``AutessaCards`` coroutine methods that never suspend, so one implementation serves both."""

    def __init__(self, cards: AutessaCards) -> None:
        self._cards = cards

    def __getattr__(self, name: str) -> Any:
        method = getattr(self._cards, name)

        async def call(*args: Any, **kwargs: Any) -> Any:
            return method(*args, **kwargs)

        return call


def _run_now(coro: Awaitable[Any]) -> Any:
    """Run a coroutine that never suspends (every await is on ``_SyncAsAsync``) to its result."""
    try:
        coro.send(None)  # type: ignore[attr-defined]
    except StopIteration as done:
        return done.value
    coro.close()  # type: ignore[attr-defined]
    raise RuntimeError("This tool needs an async client: use arun().")


@dataclass(frozen=True)
class CardTool:
    """One tool: its definition (a JSON Schema input) and how to run it.

    ``run(args)`` (with a sync ``AutessaCards``) and ``arun(args)`` (either client) return the model-safe
    text. Refused requests come back as ``Couldn't <title>: <why>``; key, permission and server problems raise.
    """

    name: str
    title: str
    description: str
    input_schema: dict[str, Any]
    #: True for tools that only read.
    read_only: bool
    _impl: Callable[[Any, Mapping[str, Any]], Awaitable[str]] = field(repr=False)
    _client: Any = field(repr=False)

    def run(self, args: Mapping[str, Any] | None = None) -> str:
        """Run the tool with a sync client."""
        if not isinstance(self._client, _SyncAsAsync):
            raise TypeError("These tools were made with an async client: use arun().")
        return _run_now(self.arun(args))

    async def arun(self, args: Mapping[str, Any] | None = None) -> str:
        """Run the tool (async)."""
        failure: str | None = None
        try:
            return scrub_card_numbers(await self._impl(self._client, dict(args or {})))
        except AutessaError as err:
            if err.status not in _ANSWERABLE_STATUSES:
                raise
            failure = f"Couldn't {self.title.lower()}: {scrub_card_numbers(err.message)}"
        return failure


def card_tools(
    cards: AutessaCards | AsyncAutessaCards,
    *,
    card_id: str | None = None,
    check_wait_seconds: float = 60,
    only: Sequence[str] | None = None,
    exclude: Sequence[str] | None = None,
    on_request: OnRequest | None = None,
) -> list[CardTool]:
    """The Agent Cards tools, ready to wrap in any framework.

    Args:
        cards: The client. With ``AutessaCards`` the tools have ``run`` and ``arun``; with
            ``AsyncAutessaCards``, ``arun``.
        card_id: The card to use when the model doesn't name one. Default: the key's only card, if it has one.
        check_wait_seconds: How long ``check_payment_request`` waits for a person's decision before it tells
            the model to check again. Default 60.
        only / exclude: Pick tools by name (``CARD_TOOL_NAMES``).
        on_request: Called with every payment request a tool gets back (sync or async), so your code can
            act on an approved one, for example to fill the checkout. The model never sees what it gets.
    """
    client: Any = _SyncAsAsync(cards) if isinstance(cards, AutessaCards) else cards
    check_wait = max(0.0, float(check_wait_seconds))

    async def seen(r: AgentCardIntent) -> AgentCardIntent:
        if on_request is not None:
            out = on_request(r)
            if inspect.isawaitable(out):
                await out
        return r

    async def card_id_for(c: Any, args: Mapping[str, Any]) -> str:
        given = _opt_str(args, "cardId") or card_id
        if given:
            return given
        found = [x for x in await c.list_cards() if x.status != "CLOSED"]
        if len(found) == 1 and found[0].id:
            return str(found[0].id)
        if not found:
            raise _bad_arg("This key has no cards. Ask a company admin to bind an Agent Card to it.")
        raise _bad_arg('This key has more than one card: pass "cardId" (see list_payment_cards).')

    async def request_purchase(c: Any, args: Mapping[str, Any]) -> str:
        r = await seen(await c.request_purchase(
            await card_id_for(c, args), _str(args, "merchant"), _cents(args, "amountCents"),
            reason=_str(args, "reason"), items=_items(args), merchant_url=_opt_str(args, "merchantUrl"),
            category=_opt_str(args, "category"),
        ))
        return model_summary(r) + _next_step(r)

    async def request_subscription(c: Any, args: Mapping[str, Any]) -> str:
        cadence = _str(args, "cadence").upper()
        if cadence not in _CADENCES:
            raise _bad_arg('"cadence" must be WEEKLY, MONTHLY, QUARTERLY or YEARLY.')
        r = await seen(await c.request_subscription(
            await card_id_for(c, args), _str(args, "merchant"), _cents(args, "amountPerCycleCents"), cadence,
            reason=_str(args, "reason"), merchant_url=_opt_str(args, "merchantUrl"), category=_opt_str(args, "category"),
        ))
        return model_summary(r) + _next_step(r)

    async def pay_bill(c: Any, args: Mapping[str, Any]) -> str:
        r = await seen(await c.pay_bill(
            await card_id_for(c, args), _str(args, "vendorId"), _cents(args, "amountCents"),
            invoice_ref=_str(args, "invoiceRef"), reason=_opt_str(args, "reason"),
            invoice_text=_opt_str(args, "invoiceText"),
        ))
        return model_summary(r) + _next_step(r)

    async def check_payment_request(c: Any, args: Mapping[str, Any]) -> str:
        r = await seen(await c.wait_for_decision(_str(args, "requestId"), timeout_seconds=check_wait))
        if is_pending(r):
            return f"{model_summary(r)} It is still waiting: call check_payment_request again with the same request id."
        return model_summary(r) + _next_step(r)

    async def cancel_payment_request(c: Any, args: Mapping[str, Any]) -> str:
        return model_summary(await seen(await c.cancel(_str(args, "requestId"))))

    async def list_payment_cards(c: Any, args: Mapping[str, Any]) -> str:
        found = await c.list_cards()
        if not found:
            return "No cards. Ask a company admin to bind an Agent Card to this key."
        return "Cards you may pay with:\n" + "\n".join(_card_line(x) for x in found)

    async def card_balance(c: Any, args: Mapping[str, Any]) -> str:
        return _balance_text(await c.balance(await card_id_for(c, args)))

    async def list_vendors(c: Any, args: Mapping[str, Any]) -> str:
        found = await c.vendors()
        if not found:
            return "No vendors yet. Suggest one with propose_vendor."
        return "Vendors:\n" + "\n".join(_vendor_line(v) for v in found)

    async def propose_vendor(c: Any, args: Mapping[str, Any]) -> str:
        v = await c.propose_vendor(_str(args, "name"))
        return (f"Suggested {v.name or 'the vendor'} (id {v.id}). A person must add its bank details before "
                "pay_bill can pay it; its first payment needs a person's approval.")

    defs = [
        ("request_purchase", "Ask to make a purchase",
         "Ask to buy something once. Autessa checks it against the card's limits and your company's rules, and may "
         "ask a person to approve it. If approved, a single-use card locked to this merchant and amount is ready for "
         f"checkout. {_NEVER_SHOWN} Amounts are in cents.",
         _schema({
             "merchant": {**_S, "description": "The store, as it will appear on the charge."},
             "amountCents": {**_CENTS, "description": "The total in cents, including tax and shipping (1950 is $19.50)."},
             "reason": {**_S, "description": "Why you are buying it. People approving it read this."},
             "items": {
                 "type": "array",
                 "description": "What is being bought.",
                 "items": {
                     "type": "object",
                     "properties": {"name": _S, "quantity": {"type": "integer", "minimum": 1},
                                    "unitPriceCents": {"type": "integer", "minimum": 0}},
                     "required": ["name"],
                 },
             },
             "merchantUrl": {**_S, "description": "The store's website."},
             "category": {**_S, "description": 'A spending category, for example "office supplies".'},
             "cardId": _CARD_ID_PROP,
         }, ["merchant", "amountCents", "reason"]),
         False, request_purchase),
        ("request_subscription", "Ask to start a subscription",
         "Ask to start a recurring payment with a merchant. If approved, a reusable card locked to this merchant is "
         "ready for checkout, and renewals at or under the approved price go through. "
         f"{_NEVER_SHOWN} Amounts are in cents.",
         _schema({
             "merchant": {**_S, "description": "The merchant, as it will appear on the charge."},
             "amountPerCycleCents": {**_CENTS, "description": "The price per cycle in cents (1500 is $15.00)."},
             "cadence": {**_S, "enum": list(_CADENCES), "description": "How often it renews."},
             "reason": {**_S, "description": "Why it is needed. People approving it read this."},
             "merchantUrl": {**_S, "description": "The merchant's website."},
             "category": {**_S, "description": 'A spending category, for example "software".'},
             "cardId": _CARD_ID_PROP,
         }, ["merchant", "amountPerCycleCents", "cadence", "reason"]),
         False, request_subscription),
        ("pay_bill", "Ask to pay a bill",
         "Ask to pay a vendor's invoice by bank transfer from the company balance. The vendor must be one from "
         "list_vendors. Autessa checks it (limits, duplicate invoices, new vendors) and may ask a person to approve "
         "it. Amounts are in cents.",
         _schema({
             "vendorId": {**_S, "description": "The vendor, from list_vendors."},
             "amountCents": {**_CENTS, "description": "The amount in cents (42000 is $420.00)."},
             "invoiceRef": {**_S, "description": "The invoice number. Used to catch paying the same bill twice."},
             "reason": {**_S, "description": "What the bill is for. People approving it read this."},
             "invoiceText": {**_S, "description": "The invoice's text, if you have it, for the review."},
             "cardId": _CARD_ID_PROP,
         }, ["vendorId", "amountCents", "invoiceRef"]),
         False, pay_bill),
        ("check_payment_request", "Check a payment request",
         "Check a payment request, waiting a while for a person to decide if it is still pending. If it is still "
         "waiting when this returns, call it again to keep waiting.",
         _schema({"requestId": _REQUEST_ID_PROP}, ["requestId"]),
         True, check_payment_request),
        ("cancel_payment_request", "Cancel a payment request",
         "Withdraw a payment request you no longer need, or end a subscription.",
         _schema({"requestId": _REQUEST_ID_PROP}, ["requestId"]),
         False, cancel_payment_request),
        ("list_payment_cards", "List payment cards",
         "List the Agent Cards you may pay with, with their limits. Card numbers are never shown.",
         _schema({}), True, list_payment_cards),
        ("card_balance", "Check a card’s balance",
         "How much a card can pay right now: the company balance, limited by the card's caps.",
         _schema({"cardId": _CARD_ID_PROP}), True, card_balance),
        ("list_vendors", "List bill-pay vendors",
         "List the vendors pay_bill can pay. Bank details show only their last 4 digits.",
         _schema({}), True, list_vendors),
        ("propose_vendor", "Suggest a new vendor",
         "Suggest a new bill-pay vendor by name when the one you need is not in list_vendors. A person adds its bank "
         "details before it can be paid, and its first payment always needs a person's approval.",
         _schema({"name": {**_S, "description": "The vendor's business name."}}, ["name"]),
         False, propose_vendor),
    ]
    return [
        CardTool(name=n, title=t, description=d, input_schema=s, read_only=ro, _impl=impl, _client=client)
        for n, t, d, s, ro, impl in defs
        if (only is None or n in only) and (exclude is None or n not in exclude)
    ]
