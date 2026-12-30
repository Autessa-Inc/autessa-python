# Changelog

All notable changes to this package are listed here. This project uses semantic versioning.

## 0.5.0 (unreleased)

- `simulate` and `start_simulation` take `firewall_id` instead of `policy_name`: attack an external agent's firewall config, or
  have it judge the replies of your own endpoint. `target` can also be `{"firewall_id": ...}` or `{"agent_id": ...}`.
- Changed: one of `target`, `agent_id` and `firewall_id` is required. There is no company default to attack.

## 0.4.2

- No code changes. Released together with the other packages in this repo.

## 0.4.1

- No code changes. Released together with the other packages in this repo.

## 0.4.0

- No code changes. Released together with the other packages in this repo.

## 0.3.0

No code changes. Released together with the other packages in this repo.

## 0.2.1

- No code changes. Released together with the other packages in this repo.

## 0.2.0

- No code changes. Released together with the other packages in this repo.

## 0.1.1

- `grade_all`: grade many conversations and get every finished item back in order.
- `wait_for_item`.

## 0.1.0

Initial release.

- `Evals` and `AsyncEvals`: grade conversations, one at a time or in background jobs.
- Attack simulations against an Autessa agent or your own endpoint, with typed scorecards.
