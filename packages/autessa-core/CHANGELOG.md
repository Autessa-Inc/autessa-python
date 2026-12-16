# Changelog

All notable changes to this package are listed here. This project uses semantic versioning.

## 0.1.1 (unreleased)

- No code changes. Released together with the other packages in this repo.

## 0.1.0

Initial release.

- `AutessaClient` and `AsyncAutessaClient`: the key, retries with backoff, idempotency keys and pagination.
- `AutessaError` and its subtypes, with `hint` saying which key works when a key is refused.
- Webhook signing and verification, polling helpers and agent tools.
- Typed models for every API request and response, generated from the OpenAPI spec.
