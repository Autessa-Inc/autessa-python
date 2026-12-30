# Changelog

All notable changes to this package are listed here. This project uses semantic versioning.

## 0.5.0 (unreleased)

- Added: `subject_id` on `start`, `create` and `conversation`: your own ID for the person who uses the agent.
- Added: `AgentReply.firewall`: the agent's firewall blocked the message, or tool calls wait for a company admin.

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

- `external_id` and `metadata` now reach the agent's tools, as environment variables sent with the first message. Before, they were dropped.
- `environment_variables` and `output_mode` on `start` and `send`.

## 0.1.0

Initial release.

- `Agents` and `AsyncAgents`: start conversations with deployed agents, send messages and attach files.
- `Conversation` helpers that close the conversation when you are done.
