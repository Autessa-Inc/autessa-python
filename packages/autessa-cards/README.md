# autessa-cards

Part of the official [Autessa Python SDK](https://github.com/Autessa-Inc/autessa-python) for the Autessa enterprise AI agent platform. Needs an Autessa API key: [get a free developer key](https://builder.autessa.com/get-api-key), or see [which key each package needs](https://github.com/Autessa-Inc/autessa-python#keys).

Let your AI agent pay with Autessa Agent Cards: one-time purchases, subscriptions and bill pay from your
company's prepaid balance, with a person's approval when your rules ask for one.

The agent never holds a card up front. It asks to pay; Autessa checks the request against the card's
limits, your company's rules and (if you turn it on) an AI review, and answers:

- `APPROVED`: a purchase gets a single-use card locked to the merchant and amount, a subscription gets a
  reusable card locked to the merchant, and a bill payment is sent to the vendor by bank transfer.
- `PENDING_APPROVAL`: a person got a push notification and will approve or reject it.
- `DECLINED` (with `decline_reason`) or `FAILED`.

## Quickstart

1. **Install:**

   ```bash
   pip install autessa-cards
   pip install "autessa-cards[playwright]"   # to fill checkout pages with Playwright
   ```

2. **Set your key.** Use an API key with "Pay with Agent Cards". A company admin creates it in Settings →
   API keys, then picks that key on a card in Payments → Agent Cards ([which key for which package](https://github.com/Autessa-Inc/autessa-python/blob/main/README.md#keys)).

   ```bash
   export AUTESSA_API_KEY="<keyId>:<secret>"
   ```

   On Windows (PowerShell):

   ```powershell
   $env:AUTESSA_API_KEY = "<keyId>:<secret>"
   ```

3. **Ask to pay, then wait for the decision:**

   ```python
   from autessa.cards import AutessaCards

   cards = AutessaCards()
   card = cards.list_cards()[0]
   request = cards.request_purchase(card.id, "Staples", 4250, reason="Printer paper for the office")
   print(request.status)
   request = cards.wait_for_decision(request.id)
   print(cards.model_summary(request))
   ```

   Output (once a person approves it on their phone):

   ```
   PENDING_APPROVAL
   Approved: purchase of $42.50 at Staples. card ready ••••4242, $42.50 limit, Staples. Request 7d3e5a10-2b4c-4e8f-9a61-0c5d2f7b8e94.
   ```

## Use the card from code, never from the model

`model_summary` is the only text about a payment your model should see: the status in plain words, the
amount, the merchant or vendor, a masked card summary and why it was declined. It never has a card number.

The card itself is for code, such as a checkout filler. Autessa hands the details out once per request:

```python
from autessa.cards.playwright import fill_checkout

details = cards.card_details(request.id)       # print(details): "Card •••• 4242 exp 12/30, limit $42.50, Staples"
filled = fill_checkout(page, details)          # page: a Playwright page on the checkout
if "number" in filled:
    page.click("button[type=submit]")
```

`fill_checkout` fills the card number, expiry, CVC, name on card and postal code, on the page and in its
frames (where hosted payment fields usually live). It never logs what it types, and its errors name only
the field. Pass `selectors={"number": "#card"}` when a checkout uses its own field names. With Playwright's
async API, use `async_fill_checkout`.

## Tools for any agent framework

`card_tools(cards)` gives the nine Agent Cards tools (`request_purchase`, `request_subscription`, `pay_bill`,
`check_payment_request`, `cancel_payment_request`, `list_payment_cards`, `card_balance`, `list_vendors`,
`propose_vendor`) as plain definitions: a name, a description, a JSON Schema input and `run(args)` (or
`await arun(args)` with `AsyncAutessaCards`). The LangChain, Pipecat and LiveKit packages wrap these, so a
model sees the same tools and the same answers in every framework and language.

```python
from autessa.cards import AutessaCards, card_tools

tools = card_tools(AutessaCards(), check_wait_seconds=60, on_request=lambda r: print(r.status))
purchase = tools[0]
print(purchase.run({"merchant": "Staples", "amountCents": 4250, "reason": "Printer paper"}))
```

Every answer is short text built from masked summaries. A refused request (a bad argument, an unknown id, a
request that can't change now, card details already handed out) comes back as `Couldn't <do it>: <why>` so the
model can explain or adjust; key, permission and server problems raise. `on_request` gets each payment request
a tool sees, so your code can act on an approved one (for example, fill the checkout) without the model.
Options: `card_id` (default: the key's only card), `check_wait_seconds` (default 60), `only`, `exclude`.

## Subscriptions and bills

```python
sub = cards.request_subscription(card.id, "Figma", 1500, "MONTHLY", reason="Design seat for the new hire")

vendor = next(v for v in cards.vendors() if v.name == "Acme Cleaning")
bill = cards.pay_bill(card.id, vendor.id, 48000, invoice_ref="INV-2041", reason="November office cleaning")
```

A vendor that isn't set up yet can be suggested with `cards.propose_vendor("Acme Cleaning")`; a person adds
its bank details before it can be paid.

## Reference

- `list_cards()`: the cards this key may use.
- `balance(card_id)`: `spendable_cents` (the most one payment can be now), the company's `balance_cents`, and
  what is left today and this month.
- `request_purchase(card_id, merchant, amount_cents, *, items=None, reason=None, merchant_url=None, category=None, currency="usd")`:
  `items` are `{"name", "quantity", "unit_price_cents"}`.
- `request_subscription(card_id, merchant, amount_per_cycle_cents, cadence, *, reason=None, merchant_url=None, category=None)`:
  `cadence` is `WEEKLY`, `MONTHLY`, `QUARTERLY` or `YEARLY`. Renewals at or under the approved price go through.
- `pay_bill(card_id, vendor_id, amount_cents, *, invoice_ref=None, reason=None, invoice_text=None)`:
  `invoice_ref` catches a bill paid twice; `invoice_text` is read by the AI review.
- `get_request(request_id)`: the request as it is now.
- `wait_for_decision(request_id, timeout_seconds=1800)`: waits while the request is `PENDING_REVIEW` or
  `PENDING_APPROVAL`, asking the server to hold each call up to 60 seconds so a decision comes back at once.
  Returns the request when decided or when the timeout passes; a request still pending stays open.
- `card_details(request_id)`: the approved card as `CardDetails` (`number`, `cvc`, `exp_month`, `exp_year`,
  `cardholder_name`, `billing_postal_code`, `limit_cents`, `merchant`). Its `repr`, `str` and logging show only
  `•••• 4242`, and it can't be pickled. A second call for the same request raises an error (410).
- `cancel(request_id)`: cancel a request that is pending, or approved and not used.
- `model_summary(request)` (also `autessa.cards.model_summary`): short text that is safe to give a model, the
  same in every Autessa library: `Waiting for a person to approve: purchase of $42.50 at Staples. A person was
  asked to approve it. Request ...`.
- `is_pending(request)`: true while it waits on Autessa's check or a person.
- `scrub_card_numbers(text)`: replaces anything that looks like a card number with `[card number removed]`.
- `format_money(cents, currency="usd")`: `$42.50`.
- `card_tools(cards, *, card_id=None, check_wait_seconds=60, only=None, exclude=None, on_request=None)`: the
  tools above.
- `vendors()`, `propose_vendor(name)`: bill-pay vendors. Bank details show only their last 4 digits.
- `AsyncAutessaCards`: the same, as coroutines.

A refused call raises `AutessaError` (or a subtype) with Autessa's plain-language message, for example when a
card is frozen or the key isn't allowed to use it.

## License

Apache License 2.0.
