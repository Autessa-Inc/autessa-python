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
| `request_signing_key` | `AUTESSA_REQUEST_SIGNING_KEY`, else none: see [Signed requests](#signed-requests-optional) |

- The key goes in `Authorization` as-is (no `Bearer`).
- Every POST gets an `Idempotency-Key`. Requests without one are never retried.
- Table, Drive and agent calls name the table or agent they act on, taken from the body's `tableId` or `agentId`.
- `AsyncAutessaClient` is the asyncio twin.

## Signed requests (optional)

An API key sent on its own works like a password: anyone who sees it can use it. With a request signing key, the client also signs every request (RFC 9421 HTTP Message Signatures, with both an ECDSA P-256 and a post-quantum ML-DSA-44 signature), so a copied key alone is not enough, and a request changed on the way is refused.

```bash
pip install "autessa-core[signing]"   # adds cryptography 50 or later
```

1. Make a key and keep its file private, like a password:

   ```python
   from pathlib import Path
   from autessa.core import generate_request_signing_key

   key = generate_request_signing_key()
   path = Path("autessa-signing-key.json")
   path.write_text(key.to_json())
   path.chmod(0o600)
   print(key.label(), key.public_key_base64())
   ```

2. Register its public key for your API key, as the key's owner: `autessa api-keys signing-key --api-key-id <apiKeyId> --public-key <base64>`. The CLI can also make the key file: `autessa signing-key generate --out <file>` writes it and prints the public key to register.

3. Give the client the key: `AutessaClient(request_signing_key="autessa-signing-key.json")`, or set `AUTESSA_REQUEST_SIGNING_KEY` to the file's path or its JSON. Every package built on the client then signs (`Firewall(request_signing_key=...)` and so on).

Each request then carries `Content-Digest`, `Autessa-Session`, `Signature-Input` and `Signature` headers; every attempt, retries included, is signed afresh. Without a signing key nothing changes, and unsigned API keys keep working. Once a key has a registered signing key, every request with it should be signed: Autessa logs the ones that aren't while this rolls out, and will refuse them after notice. A key that can't be read raises `ConfigError` with code `INVALID_SIGNING_KEY` when the client is made, before anything is sent.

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

`run` and `invoke` also take `session_id`, `firewall_id`, `subject_id` and `voice`, to run a tool for an external agent
under its firewall config. The session id must already be signed, so `firewall.run_autessa_tool` in `autessa-firewall` is
easier: it signs, and asks the person to verify. A call that was stopped raises `AgentToolError` with `stopped` set.

## License

Apache License 2.0.
