# Changelog

All notable changes to this package are listed here. This project uses semantic versioning.

## 0.5.0 (unreleased)

- The generated models follow the firewall API with one config per agent: `firewallId` names the agent, the answers use the
  config's words (`MONITOR`, `REDACT`, `VERIFY_FIRST`), and every firewall call is a POST with a JSON body.
- The generated models have the deploy API's firewall settings: an agent's config, external agents, Company Firewall Settings and
  a tool's settings. `ManifestV2FirewallPolicy` and `ManifestFirewallPolicy` are gone, and a `Change` has `outputs`, `warnings`
  and `takes_over_from`.
- `AgentTools.run` and `invoke` take `firewall_id`, `subject_id` and `voice`, and `timeout` and `max_attempts` for one call.
  A call that was stopped raises `AgentToolError`, with `stopped` set.
- Fixed: a None inside an agent tool's input is sent as it is, no longer left out.
- Added: `total_timeout` for one `client.request`: a limit for all of it, with the tries and the waits between them.
- Changed: a 401 or 403 whose message already says what is wrong, such as the permission that is missing, no longer has a
  hint to get another key. A wrong key has a hint to check it.
- Added: `max_attempts` for one `client.request`, and `json_content` and `to_json_value`, which send JSON as it is.
- Keys: a row for `/clients/webinars/` (Webinars), so a refused key's hint says which key works.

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
