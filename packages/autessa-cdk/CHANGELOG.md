# Changelog

All notable changes to this package are listed here. This project uses semantic versioning.

## Unreleased

- `autessa-cdk dev` serves apps defined with `App` in `autessa.config.py`. Before, it stopped with "This project has no apps to serve."

## 0.2.0 (unreleased)

- `FirewallPolicy` accepts the settings `scanEveryToolCall`, `sensitiveDataOut`, `session` and `toolResults`.
- `autessa-cdk publish --stage X` publishes what a stage has deployed to the Marketplace, as the listing in `autessa.listing.yaml`: the listing is created the first time, then gets a new version each time. `--listing-version`, `--changelog`, `--release draft|company|review`, `--notes` and `--json`. It needs the stage's deploy key with "Publish to Marketplace" (`MARKETPLACE_PUBLISH`), and takes one stage, not a fanout group.
- `publish()`, `load_listing()`, `ListingFile`, `ListingError`, `PublishResponse` and `DeployClient.publish()` for the same from code.

## 0.1.1

- No code changes. Released together with the other packages in this repo.

## 0.1.0

Initial release.

- Constructs for tables, tools, types, agents, managers, triggers, apps, phone numbers, secrets, firewall policies and permissions.
- `autessa-cdk` commands: `init`, `test`, `chat`, `dev`, `build`, `diff`, `deploy`, `rollback`, `deployments` and `pull`.
- A local test runner that runs a project's tools and apps with no account.
- Deploy safeguards: changes that widen access, cost money, adopt existing resources or delete data need an explicit flag, each with its own exit code.
- A stage that names its own `deployKeyEnv` no longer falls back to `AUTESSA_DEPLOY_KEY`. `diff`, `deploy`, `rollback`, `deployments`, `pull` and `chat --stage` refuse, before sending anything, a stage with no tenant or a placeholder tenant, and a deploy key that is also another tenant's key in `autessa.stages.yaml`.
