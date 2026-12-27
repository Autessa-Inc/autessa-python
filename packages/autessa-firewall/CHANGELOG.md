# Changelog

All notable changes to this package are listed here. This project uses semantic versioning.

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

- Added: `result.decide()` (and `decide(verdict)`) says what to do with a step, from the server's
  `instructions`: what to show, what to give the model, whether to wait, whether to end the turn.
- Added: signed sessions. Every check takes your own conversation id and turns it into a signed session id,
  started by Autessa (the key needs `AAF_SESSION_START`) or signed on your server with
  `AUTESSA_SESSION_SECRET` (`autessa.firewall.signing`).
- Changed: a placeholder such as `demo`, and a conversation id under 8 bytes, is refused.
- Added: `tool_server` on tool checks: the MCP server the tool comes from, so the policy's setting for that
  server's tool applies.
- Added: `fail_mode_applies(error)`: True only when Autessa can't be reached or fails.
- Changed: an action or instruction this version doesn't know stops the step. An answer that isn't a verdict
  raises an `AutessaError` with code `BAD_RESPONSE`.
- Changed: `needs_challenge` and `needs_approval` are True only where waiting can help. Elsewhere, `blocked` is.
- Changed: a stopped voice check no longer stops the call. Autessa applies it at the next protected tool.
- Removed: `NOT_AVAILABLE`, `InspectResult.duress`, `ChallengeResult.duress` and `ChallengeResult.proceed`.
  Autessa acts on the duress word itself. After a passed challenge, run the check again and follow its result.
- Added: `autessa.firewall.testing`, a test helper that plays the server (`autessa-firewall[testing]`).

## 0.1.1

- No code changes. Released together with the other packages in this repo.

## 0.1.0

Initial release.

- `Firewall` and `AsyncFirewall`: check user input, tool calls, tool results, replies, tool definitions and voice.
- Results with `stops`, `safe_reply`, `redacted_text`, findings and timings; `withheld_tool_names()`.
- Challenges, authenticator apps, events, disclosures, the dashboard and pinned tool definitions.
- Duress stops a tool: an enforced DURESS at a tool call or tool result makes `stops` True. Don't run
  the tool, or withhold its result, and give the model `NOT_AVAILABLE`. `stops()` takes an optional
  `phase` for a raw verdict dict.
- Changed: `allowed` is now `not stops`, so an enforced DURESS at USER_INPUT, FINAL_RESPONSE, VOICE
  and TOOL_DEFINITIONS is now allowed (it was False). It stays False at a tool call and tool result,
  and for a DURESS result whose phase isn't known (built or re-validated outside a check call).
- `InspectResult.warnings` (optional): advice when a policy setting can't work with what was sent.
  Each distinct warning is logged once per process on the `autessa.firewall` logger.
- `event_id` is the approval ID on REQUIRE_APPROVAL, the same on retries. Documented reasons
  `TOOL_WITHHELD` and `APPROVAL_REJECTED`.
- `handle_challenge(challenge, answer)`: answer a CHALLENGE result (from any check, including a tool
  call) and get a `ChallengeResult` (`passed`, `proceed`, `status`, `locked`, `pending`,
  `attempts_left`, `duress`). Rerun the original check only when `proceed` (`passed and not duress`).
  The answer goes only to the verify call.
