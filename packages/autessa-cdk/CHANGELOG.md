# Changelog

All notable changes to this package are listed here. This project uses semantic versioning.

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
