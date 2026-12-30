# Changelog

All notable changes to this package are listed here. This project uses semantic versioning.

## 0.5.0 (unreleased)

Each external agent has its own firewall config now, and an ID for it. The old names are gone.

- Changed: `Firewall(firewall_id=...)`, or env `AUTESSA_FIREWALL_ID`, says which external agent this is. Without one,
  nothing is sent and a `ValidationError` with code `FIREWALL_ID_MISSING` is raised. `policy_name` and `profile` are
  removed.
- Changed: the actions are `ALLOW`, `MONITOR`, `REDACT`, `VERIFY_FIRST`, `WAIT_FOR_APPROVAL` and `BLOCK`. An action this
  version doesn't know stops the step, also when it says that nothing is enforced.
- Changed: the ways to verify are `AUTHENTICATOR_CODE`, `WORD_OF_THE_DAY` and `PASSPHRASE`.
- Added: a call can go ahead changed: `decide(can_change_args=True)` gives the `args` to run the tool with.
- Added: `run_tool` does one tool call from start to end: it checks the call, asks the person to verify when it has to,
  runs the tool once with the arguments it may have, and checks the result. A result that waits for the person is kept in
  memory, and the same call asks for it without running the tool again.
- Added: `run_autessa_tool` runs one of Autessa's own tools for this agent.
- Added: `configs` adds, changes, reads, lists and deletes agents' firewall configs.
- Added: `events(firewall_id=...)`, and `CODE_ALREADY_USED` in `VerifyQuestion.again` and `ChallengeResult.reason`: the
  authenticator code was right but used before, and the question then says to wait for the next one.
- Added: `tools_to_offer` checks the tool list when it has to, and gives back the tools the model may have.
- Added: `check_with_verification` asks the person, as often as the server allows, and checks the step again.
- Changed: `handle_challenge` returns `expired` and `until`, no longer `pending`. A challenge that is gone is `expired`
  instead of a `NotFoundError`. An answer is never sent twice.
- Added: for adapters: `run_tool(checked=...)`, `tools_to_offer(on_verdict=...)` and the text `RESULT_NOT_KEPT`.
- Added: `call_id` and `voice` on every check, and `args` on `check_tool_result`.
- Changed: `Firewall(timeout=...)` is the longest that a whole check may take, retries included. It was for each try. It
  also counts with a shared `client`.
- Changed: `fail_mode_applies` is True only when Autessa can't be reached, doesn't answer in time or fails (a 5xx). It no
  longer is for a 408 or a 429, too many new conversations included.
- Added: a call or a result that was held stays held in this process: when Autessa can't be reached, the same step fails
  with `STEP_STILL_HELD`, also in a later request.
- Added: the model reads what was wrong when one of Autessa's tools refuses its arguments, and that the person said no when
  they don't want to verify.
- Fixed: a None inside a tool's arguments, its result or its schema is sent as it is, no longer left out.
- Changed: a part of an answer that can't be read is left out instead of failing the check. What decides about the step
  still stops it.
- Changed: `withheld_tool_names` names every tool when the answer doesn't say which ones to withhold.
- Changed: `events`, `disclosures`, `dashboard`, `word_of_day` and `totp` send their ids in the body, never in an
  address. `totp.remove` takes a current `code`. `voice_score` takes `s3_uri` (see `voice_upload_link`), no longer
  `file_url`.
- Removed: `list_tool_pins`, `ToolPin`, `Profile`, `TOOL_DEFINITION_FINDINGS` and `InspectResult.enforced_action`.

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
