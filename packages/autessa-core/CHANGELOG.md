# Changelog

All notable changes to this package are listed here. This project uses semantic versioning.

## 0.4.2

- The generated models follow the current API: archives (`ManifestV2_archive`, `resources.archives`).

## 0.4.1

- Signed requests (optional): `request_signing_key` (or `AUTESSA_REQUEST_SIGNING_KEY`) signs every request with a `sig-b1` key (RFC 9421, ECDSA P-256 and ML-DSA-44), with the new `signing` extra. Without one, nothing changes.

## 0.4.0

- The generated models follow the current API: project teams with leads and directory rules, and app capabilities.

## 0.3.0

- Extra request headers: add a header of your own to every request, for networks that put a proxy in front of outside services.
- The generated models follow the current API.

## 0.2.1

- No code changes. Released together with the other packages in this repo.

## 0.2.0

- Models and operations follow the current API spec. Firewall answers accept values a newer server adds.
- Added: `FIREWALL_ACTION_TABLE` and `FIREWALL_ACTION_TEXTS` in `autessa.core.models`.

## 0.1.1 (2026-12-17)

- No code changes. Released together with the other packages in this repo.

## 0.1.0

Initial release.

- `AutessaClient` and `AsyncAutessaClient`: the key, retries with backoff, idempotency keys and pagination.
- `AutessaError` and its subtypes, with `hint` saying which key works when a key is refused.
- Webhook signing and verification, polling helpers and agent tools.
- Typed models for every API request and response, generated from the OpenAPI spec.
