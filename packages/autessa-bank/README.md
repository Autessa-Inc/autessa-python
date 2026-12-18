# autessa-bank

Part of the official [Autessa Python SDK](https://github.com/Autessa-Inc/autessa-python) for the Autessa enterprise AI agent platform. Needs a poweruser key or an Autessa app's credential: see [which key each package needs](https://github.com/Autessa-Inc/autessa-python#keys).

Read the bank accounts, balances and transactions of the bank connections you may use, and the transfers on them.

## Quickstart

1. **Install:**

   ```bash
   pip install autessa-bank
   ```

2. **Connect a bank.** A signed-in company member connects one on the Autessa Connectors tab, and shares it if others need it.

3. **Set your key.** Make a poweruser key under **Developer → Poweruser keys**. It acts as you. An Autessa app's credential works too; developer keys and API keys from Settings don't.

   ```bash
   export AUTESSA_API_KEY="pwrusr:<keyId>:<secret>"
   ```

   On Windows (PowerShell):

   ```powershell
   $env:AUTESSA_API_KEY = "pwrusr:<keyId>:<secret>"
   ```

4. **Read balances:**

   ```python
   from autessa.bank import Bank

   bank = Bank()
   connection = bank.list()[0]
   for b in bank.balances(connection.connector_id):
       print(f"{connection.institution_name} ••••{b.mask}: ${b.available_cents / 100:,.2f}")
   ```

   Output:

   ```
   First Example Bank ••••0000: $1,200.00
   ```

## How access works

A bank connection is a normal Autessa connector.

- **Connecting a bank.** People do it on the Connectors tab. This package has no way to link a bank, exchange a token or read one.
- **Using a connection.** The same rule as every connector: its owner, the people, teams and apps it is shared with, and everyone when it is shared with the whole company. A connection you may not use answers `CONNECTOR_NOT_FOUND`, the same as one that doesn't exist.
- **Scripts only.** Full account and routing numbers (`bank.authNumbers`) and moving money (`payments.*`) are calls in a tool's script, never on this API.
- **Account numbers.** Every answer carries only the last 4 digits.

## Transactions

Amounts are in cents, and positive is money out. Keep the last cursor yourself: next time you get only what changed.

```python
page = bank.transactions_sync(connection.connector_id, cursor=saved_cursor)
while True:
    save(page.added, page.modified, page.removed)
    saved_cursor = page.next_cursor
    if not page.has_more:
        break
    page = bank.transactions_sync(connection.connector_id, cursor=saved_cursor)
```

## Reference

`Bank`:

- `list()`: the connections you may use, with their accounts.
- `accounts(connector_id, *, refresh=False)`: the connection's accounts. `refresh` asks the bank again.
- `balances(connector_id, *, account_ids=None, live=False)`: balances as of the bank's last refresh. `live=True` asks the bank now: it is slower and billed per call, so use it only when the latest number matters.
- `transactions_sync(connector_id, *, cursor=None, count=None)`: one page of changes (`count` 1 to 500, default 100).
- `identity_match(connector_id, account_id, *, legal_name=None, email=None, phone=None, address=None)`: how well these match the account's owner, 0 to 100 each. Scores only.

`Payments`:

- `transfers.list(*, limit=None)`: transfers, newest first (1 to 200, default 50).
- `transfers.get(transfer_id)`: one transfer, refreshed while it is still moving.
- `transfers.events(*, after_id=None, limit=None)`: status changes after `after_id`. Pass `next_after_id` back to read on.

`AsyncBank` and `AsyncPayments` have the same methods as coroutines.

## Errors

A refusal raises an `AutessaError` whose `code` is one of `BankErrorCode`: `NOT_ENABLED`, `NOT_ALLOWED`, `CONNECTOR_NOT_FOUND`, `NEEDS_RECONNECT`, `PENDING_EXPIRATION`, `NOT_READY`, `CURSOR_RESET`, `RATE_LIMITED`, `UNAVAILABLE`, `TRANSFER_NOT_ENABLED`, `DECLINED`, `BAD_INPUT`, `BANK_ERROR` or `NOT_FOUND`.

```python
from autessa.bank import AutessaError

try:
    bank.balances(connector_id)
except AutessaError as e:
    if e.code == "CONNECTOR_NOT_FOUND":
        print("Ask the owner to share the connection with you.")
    elif e.code == "NEEDS_RECONNECT":
        print("The owner reconnects it on the Connectors tab.")
    else:
        raise
```

## License

Apache License 2.0.
