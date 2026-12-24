# autessa-core

Part of the official [Autessa Python SDK](https://github.com/Autessa-Inc/autessa-python) for the Autessa enterprise AI agent platform. Needs an Autessa API key: [get a free developer key](https://builder.autessa.com/get-api-key), or see [which key each package needs](https://github.com/Autessa-Inc/autessa-python#keys).

The shared client behind every Autessa Python package: the key, retries, errors, pages, webhooks
and typed models. Feature packages install it for you.

## Quickstart

1. **Install:**

   ```bash
   pip install autessa-core
   ```

2. **Set your key.** Which key depends on the feature you call: see [Keys](https://github.com/Autessa-Inc/autessa-python/blob/main/README.md#keys).

   ```bash
   export AUTESSA_API_KEY="<keyId>:<secret>"
   ```

   On Windows (PowerShell):

   ```powershell
   $env:AUTESSA_API_KEY = "<keyId>:<secret>"
   ```

3. **Check a webhook** (no network needed):

   ```python
   from autessa.core import sign_webhook, verify_webhook

   body = b'{"jobId":"job_1","status":"COMPLETED"}'
   signature = sign_webhook(body, 1800000000, "whsec_example")
   print(verify_webhook(body, signature, "1800000000", "whsec_example", now=1800000000))
   print(verify_webhook(body + b" ", signature, "1800000000", "whsec_example", now=1800000000))
   ```

   Output:

   ```
   True
   False
   ```

## The client

```python
from autessa.core import AutessaClient

client = AutessaClient()   # AUTESSA_API_KEY, AUTESSA_BASE_URL
data = client.request("GET", "/clients/aaf/events", params={"limit": 5})
```

| Option | Default |
|---|---|
| `api_key` | `AUTESSA_API_KEY` |
| `base_url` | `AUTESSA_BASE_URL`, else `https://api.autessa.com` |
| `headers` | Extra headers on every request, over the ones in `AUTESSA_EXTRA_HEADERS` (a JSON object, like `{"X-Example": "value"}`) |
| `timeout` | 30 seconds |
| `max_attempts` | 5 (retries on 429, 502, 503, 504 and network errors; honors `Retry-After`) |

- The key goes in `Authorization` as-is (no `Bearer`).
- Every POST gets an `Idempotency-Key`. Requests without one are never retried.
- Table, Drive and agent calls name the table or agent they act on, taken from the body's `tableId` or `agentId`.
- `AsyncAutessaClient` is the asyncio twin.

## Errors

Every failed call raises an `AutessaError`, whatever the endpoint's error body looked like:

| Field | Meaning |
|---|---|
| `status` | HTTP status. |
| `code` | A short code, such as `RATE_LIMITED`. |
| `message` | What went wrong, in plain words. |
| `request_id` | Send this to support. |
| `details` | Everything else (for example `errors` or `missingSeqs`). |
| `hint` | A suggestion, when there is one. On a 401 or 403 it says which key works for the call and where to set it. |

Subtypes: `AuthError` (401), `BudgetError` (402), `PermissionDeniedError` (403), `NotFoundError` (404),
`ConflictError` (409), `RateLimitError` (429, with `retry_after`), `ValidationError` (400, 422),
`ServerError` (5xx), `AutessaConnectionError` (also a built-in `ConnectionError`), `AutessaTimeoutError`
(also a built-in `TimeoutError`) and `AgentToolError`.

### Out of credit

A 402 means the account is out of credit. It raises `BudgetError` and is never retried:

```python
from autessa.core import BudgetError

try:
    redact.finalize(item_id, total_chunks=n)
except BudgetError as err:
    print(err.code)   # BUDGET_EXCEEDED (or the server's own code)
    print(err.hint)   # This account is out of credit. Add credit to the account, then try again.
```

## Pages

`client.paginate(method, path, style=..., items_key=...)` yields items across pages, whatever page
shape the API uses (`CURSOR`, `AFTER`, `PAGE`, `TABLE`, `DRIVE` in `autessa.core.pagination`).

## Models

`autessa.core.models` has a typed model for every request and response, generated from the
OpenAPI spec. Fields are snake_case in Python and camelCase on the wire. Unknown fields from newer
servers are kept in `model_extra`.

## Agent tools

`AgentTools().list()` and `AgentTools().run(name, input)` run Autessa's built-in tools and your own.

## License

Apache License 2.0.
