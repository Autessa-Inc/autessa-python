# Changelog

All notable changes to this package are listed here. This project uses semantic versioning.

## 0.1.1 (unreleased)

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
