# Changelog

All notable changes to this package are listed here. This project uses semantic versioning.

## 0.5.0 (unreleased)

- `connect_external_agent` and `external_agent_routing` take `firewall_id` instead of `firewall`: the external agent whose
  firewall config checks the calls to this number.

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

- `protocol.message_handler`: route each websocket message to its own callback.

## 0.1.0

Initial release.

- `Phone` and `AsyncPhone`: list, search, buy and route phone numbers to an Autessa agent or your own.
- `protocol`: parse and build the websocket messages between a number and your agent.
