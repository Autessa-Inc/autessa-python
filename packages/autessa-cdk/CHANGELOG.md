# Changelog

All notable changes to this package are listed here. This project uses semantic versioning.

## 0.1.1 (unreleased)

- No code changes. Released together with the other packages in this repo.

## 0.1.0

Initial release.

- Constructs for tables, tools, types, agents, managers, triggers, apps, phone numbers, secrets, firewall policies and permissions.
- `autessa-cdk` commands: `init`, `test`, `chat`, `dev`, `build`, `diff`, `deploy`, `rollback`, `deployments` and `pull`.
- A local test runner that runs a project's tools and apps with no account.
- Deploy safeguards: changes that widen access, cost money, adopt existing resources or delete data need an explicit flag, each with its own exit code.
- A stage that names its own `deployKeyEnv` no longer falls back to `AUTESSA_DEPLOY_KEY`. `diff`, `deploy`, `rollback`, `deployments`, `pull` and `chat --stage` refuse, before sending anything, a stage with no tenant or a placeholder tenant, and a deploy key that is also another tenant's key in `autessa.stages.yaml`.
