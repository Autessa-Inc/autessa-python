# Changelog

All notable changes to this package are listed here. This project uses semantic versioning.

## 0.5.0 (unreleased)

- No code changes. Released together with the other packages in this repo.

## 0.4.2

- New `Archive`: `Archive(project, "audit", table=events, analytics_table=events_archive, hot_days=90, archive_years=7, lock="COMPLIANCE")` writes `resources.archives`, copying an append-only table (`table=`) or a change log (`change_log=`) into an analytics table as rows arrive. The analytics table keeps `hot_days` days queryable and archives each older day for `archive_years` years (1 to 99) under a storage lock: `GOVERNANCE` (the default), `COMPLIANCE` (nobody can delete early, or weaken it) or `NONE`. Masked columns are never copied. The build checks that the source and the analytics table are in the project and allows one archive per analytics table. A grant can't name an archive, because archives have no sharing. The ManifestV2 schema copy matches the platform's.

## 0.4.1

- New `RowShares` and `ROW_SHARED`: `Table(row_shares=RowShares(group=, group_column=))` writes `schema.rowShares`, so rows can be shared with people, teams or the whole company, one by one or by share group (every row whose `group_column` holds one key, in every table naming the group). A role with `predicate=ROW_SHARED` sees only the rows shared with each person. The construct refuses a group name the platform would, a group column that is missing, masked or not SHORT_TEXT/LONG_TEXT/INTEGER, and `ROW_SHARED` on a table without `row_shares`.
- The build warns when a role can write a masked column it reads masked (no `VISIBLE` rule): an app that saves the whole row writes the placeholder over the real value.
- The local test runner shares rows as the platform does (`autessa.autessadb.shares.share`, `list`, `unshare`; a new row shared with its writer) and, as on the platform, shows a masked column masked unless a rule makes it `VISIBLE` (a `<table>_READ` role used to see it). Rebuilt from `@autessa/cdk`.

Firewall policies are gone: each agent has its own firewall config. The old names are refused, with what to write instead.

- Changed: `firewall=` on an `Agent` is its whole firewall config, in the manifest's own names, for example
  `{"userInputs": {"promptInjection": "BLOCK"}}`. It is written next to the agent, and no policy is made for it.
- Changed: an agent's `tools` may be `{"tool": ..., "permission": ...}`, with what this agent may do with the tool: `ALLOWED`,
  `VERIFY_FIRST`, `WAIT_FOR_APPROVAL` or `BLOCKED`.
- Added: `Tool` takes `disclosure` and `tool_call_checks`, and so do the saved payment tools.
- Changed: `AuthGate` has `status` (`ON` unless set), `passphrase` and `verified_for_minutes`, no longer `enabled`,
  `passphrase_id` and `freshness_minutes`. Its methods are `AUTHENTICATOR_CODE`, `APPROVE_ON_PHONE`, `WORD_OF_THE_DAY`,
  `PASSPHRASE` and `APP_RECORD`.
- Added: `ExternalAgent`, an agent that runs in your own app, with its firewall config. Its `firewall_id` is
  `{{ref:<logical id>}}`, for tools, apps and phone numbers.
- Added: `CompanyFirewallSettings`, how people verify who they are, for every agent of the company. An agent's `firewall`
  only has `verification.skipMethods`: the company's ways to verify that it doesn't use.
- Added: `diff` and `deploy` name what was taken out of the project but stays because `--prune` is off.
- Changed: a phone number's `external_agent` takes `firewallId` (an `ExternalAgent`, or a `firewallId` as text), no longer
  `firewall`.
- Changed: `FirewallPolicy` can't be made any more, and `FIREWALL_POLICY_SETTINGS` is removed.
- Added: the build and the local checks refuse, with the deploy API's wording, a firewall setting, value or reference that
  can't be right. The settings come from the API spec.
- Fixed: in `autessa.yaml`, `ON`, `OFF`, `YES` and `NO` in firewall settings are read as words, as in the other languages.
- Fixed: a mistake in `autessa.config.py` that a construct refuses is a plain error in the CLI (exit 1), no longer a traceback.
- Fixed: an `authGate` in a tool's `config=` is no longer left out.
- Added: after a deploy the CLI prints what Autessa made, such as a `firewallId`, and warnings the preview couldn't give yet.
  In code, `format_outcome(deployment, preview)`.
- `chat --stage` sends the agent's firewall config with the agent.
- `init agent` writes a firewall config and `tool_call_checks`. The local test runner is rebuilt from `@autessa/cdk` with
  these checks.

- `Content` takes `when_added_later` (written as `whenAddedLater`): values written instead of the shipped ones when a deploy adds a row to a tenant that already has this content, so a new rule can arrive switched off (`{"enabled": False, "review_state": "NEW"}`) for the tenant to turn on. A first deploy writes the shipped values. A column the rows also have takes policy `ADD`; one only named here needs no policy. The construct and the local checks refuse, with the deploy API's wording, a value that isn't an object, the key column, a shipped column whose policy isn't `ADD`, a column the table doesn't have and a masked column. The ManifestV2 schema copy matches the platform's.
- A grant may name a `Type`, `SecretRef`, `AppKey`, `PhoneNumber` or `WorkQueue`, as the deploy API now shares every kind. Each is written with its resource in deploy order.
- `Grant` takes `level="REVEAL"` on a `SecretRef` (only on a secret marked revealable; the deploy preview refuses it on a sealed one). New `GRANT_LEVELS`. The build and the local checks refuse, with the deploy API's wording, `EDIT` or `ADMIN` on a `SecretRef`, anything but `USE` on an `AppKey` (app keys are use-only), `REVEAL` on any other kind, and a grant on a kind with no sharing (content, upgrade steps, live counts, change logs, bucket feeds, checks, upload tables, notify targets, metrics, alarms).
- Grants on work queues are no longer refused. A queue a deploy creates is private, so grant `USE` on it to whoever runs the tools that add its work. `work_queue_grant_refusal` is deprecated (it warns) and no longer used.
- Diffs count a change from `USE` to `REVEAL` as widening access.
- The ManifestV2 schema copy matches the platform's (`level` gains `REVEAL`). The local test runner is rebuilt from `@autessa/cdk` with these checks, and the conformance project grants a work queue.

## 0.4.0

- `Team` takes `leads` (emails of the first leads, used only when the deploy creates the team) and `directory` (`{"members": ..., "leads": ...}`, each `{"departments": [...], "titles": [...]}`): people whose directory department or job title matches are on the team or run it. A deploy creates a team, renames it, sets who manages it and keeps its directory rule; it never adds or removes members or leads by hand. The build refuses a team nobody would run (no `leads`, `managed_by` or directory `leads` side), a lead that isn't an email address, and a directory rule or side that names nothing.
- `App` takes `capabilities` (`APP_CAPABILITIES`: the ten the platform knows); the build refuses an unknown one or one listed twice.
- A grant on a work queue is refused at build, with the deploy API's explanation: work queues have no sharing, so grant `USE` on the tools its items run instead.
- The local test runner puts a person on every project team whose directory rule matches their `user` department or title (`as_={"user": {"department": "Operations"}}`). Rebuilt from `@autessa/cdk` with directory rules; the app kit gains `services/teams.ts`.
- New `Team` and `team(...)`: a team the project owns, with `name`, `description` and `managed_by` (a project team, or the team itself). `team(t)` gives a role to everyone on the team or shares a resource with them; it is written as a `TEAM` principal by the team's name. Two teams with one name, or a `managed_by` that isn't a project team, are refused at build. A deploy never adds or removes a team's members.
- The local test runner gives a person on a team (`as_={"teams": [...]}`) the roles assigned to the team, and `autessa-cdk dev` offers a member of each project team. Rebuilt from `@autessa/cdk` with project teams.

## 0.3.0

- New `AnalyticsTable`, `AnalyticsColumn`, `AnalyticsType` and `AnalyticsField`: columnar tables for large volumes of events, with `partition_by` and `sort_by`, row-level security and access grants. Bad SQL names, repeated columns and layouts that name a missing or masked column are caught at build.
- New `WorkQueue` (with `workers`, the worker pool that runs it) and `Content`: rows a company may edit, each with a rule for later deploys (add if missing, offer next to the one in use, update unless edited, or always replace).
- New `UpgradeStep`, and work queues that wait while a deploy runs.
- New `LiveCount`, `ChangeLog`, `BucketFeed`, `Check` and `UploadTable`; `Table.role_only` and `Role.members`.
- Managers now deploy with their `name`, `manager_type` and `agents`. Before, they deployed with no agents.
- Agent names are sent inside `agent` and are no longer lost.
- Triggers use the same shape and `triggerId` as the TypeScript and Java CDKs.
- Knowledge bases are written as `dbType KNOWLEDGE_BASE`.
- `sensitive` no longer implies `masked`.
- The local test runner is rebuilt from `@autessa/cdk` 0.3.0.

## 0.2.1

- `autessa-cdk dev` serves apps defined with `App` in `autessa.config.py`. Before, it stopped with "This project has no apps to serve."

## 0.2.0

- `AnalyticsTable`, with `AnalyticsColumn`, `AnalyticsType` and `AnalyticsField`: a columnar table for large volumes of events, queried with SQL.
- `FirewallPolicy` accepts the settings `scanEveryToolCall`, `sensitiveDataOut`, `session` and `toolResults`.
- `autessa-cdk publish --stage X` publishes what a stage has deployed to the Marketplace, as the listing in `autessa.listing.yaml`: the listing is created the first time, then gets a new version each time. `--listing-version`, `--changelog`, `--release draft|company|review`, `--notes` and `--json`. It needs the stage's deploy key with "Publish to Marketplace" (`MARKETPLACE_PUBLISH`), and takes one stage, not a fanout group.
- `publish()`, `load_listing()`, `ListingFile`, `ListingError`, `PublishResponse` and `DeployClient.publish()` for the same from code.
- `NotifyTarget`: an outbound webhook the project's scripts send notices to. `Metric` and `Alarm`: the project's own numbers and when one needs a person.
- `UploadTable(upload_keys=UploadKeys(managed_by=, acts_as=))`: the company makes its own upload keys for a table. `build` refuses a key role that could do more than write that table.
- `UpgradeStep(required=)`, `WorkQueue(stale_after_upgrade=, refuse_while_update_required=)`.
- `autessa-cdk remove --stage X` and `DeployClient.remove_preview()` / `remove()`: remove a whole project from a stage, after a preview and the project's name.
- Foreign key and word search columns now reach the built manifest (`isForeignKey`, `foreignKeyTableId`, `wordSearch`).

## 0.1.1

- No code changes. Released together with the other packages in this repo.

## 0.1.0

Initial release.

- Constructs for tables, tools, types, agents, managers, triggers, apps, phone numbers, secrets, firewall policies and permissions.
- `autessa-cdk` commands: `init`, `test`, `chat`, `dev`, `build`, `diff`, `deploy`, `rollback`, `deployments` and `pull`.
- A local test runner that runs a project's tools and apps with no account.
- Deploy safeguards: changes that widen access, cost money, adopt existing resources or delete data need an explicit flag, each with its own exit code.
- A stage that names its own `deployKeyEnv` no longer falls back to `AUTESSA_DEPLOY_KEY`. `diff`, `deploy`, `rollback`, `deployments`, `pull` and `chat --stage` refuse, before sending anything, a stage with no tenant or a placeholder tenant, and a deploy key that is also another tenant's key in `autessa.stages.yaml`.
