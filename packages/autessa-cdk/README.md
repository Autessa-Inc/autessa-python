# autessa-cdk

The Autessa CDK for Python: infrastructure as code for Autessa. Part of the official [Autessa Python SDK](https://github.com/Autessa-Inc/autessa-python). `init`, `test` and `dev` run with no account; `diff` and `deploy` need a deploy key. The same CDK is available for TypeScript and Java (see below).

Stop clicking the same tenant together by hand in every environment. The Autessa CDK is for teams who want their Autessa tables, AutessaScript tools, agents, React apps, phone numbers and permissions in a repo: define them in Python (or YAML), test them on your machine, preview every change, then deploy to one tenant or many.

## Before you start

- Python 3.10 or later.
- Node 18 or later on your PATH, for `test`, `chat` and `dev` (they run your tools locally through a bundled Node runner).
- A deploy key for the tenant. A company admin creates it in Autessa under Settings → Deploy keys: "Preview changes" lets it run `diff`, and "Deploy" lets it run `deploy`. `chat --stage` needs "Chat with agents from your machine". `chat` on Autessa's models takes a developer key made by a company admin (the free key from [Get a free API key](https://builder.autessa.com/get-api-key), if you signed up yourself), an API key with "Run agents locally", or the deploy key with "Run agents locally". See [Keys](https://github.com/Autessa-Inc/autessa-python/blob/main/README.md#keys).

## Quickstart

1. **Install**

   ```bash
   pip install autessa-cdk
   ```

2. **Set your deploy key**

   ```bash
   export AUTESSA_DEPLOY_KEY_DEV="<deploy key>"
   ```

   On Windows (PowerShell):

   ```powershell
   $env:AUTESSA_DEPLOY_KEY_DEV = "<deploy key>"
   ```

3. **Describe the project**

   `autessa.config.py`:

   ```python
   from autessa.cdk import Agent, Column, Grant, Project, Table, Tool, company_role

   project = Project("support-desk")
   greeting = project.variable("greeting")

   faq = Table(project, "Faq", columns=[Column("question", "SHORT_TEXT"), Column("answer", "LONG_TEXT")],
               vectorize=["answer"])
   lookup = Tool(project, "LookupOrder", source="tools/lookup_order.as",
                 inputs={"type": "object", "properties": {"orderId": {"type": "string"}}})
   agent = Agent(project, "SupportAgent", instructions=f"Start with: {greeting}", model="small",
                 tools=[lookup], table=faq, firewall={"userInputs": {"promptInjection": "BLOCK"}})
   Grant(project, "DevelopersEditFaq", principal=company_role("Developer"), resource=faq, level="EDIT")
   ```

   `tools/lookup_order.as`:

   ```js
   response.setResponse({ orderId: variables.get('orderId'), status: 'shipped' });
   ```

   `autessa.stages.yaml`:

   ```yaml
   stages:
     - name: dev
       tenant: tn_dev          # your dev tenant's id
       deployKeyEnv: AUTESSA_DEPLOY_KEY_DEV
       variables: { greeting: "Hi from dev" }
   ```

4. **Build it** (offline: this checks the project and writes what a deploy sends):

   ```bash
   autessa-cdk build
   ```

   Output:

   ```
   Wrote .autessa/manifest.json: 4 resources, 1 files.
   ```

5. **Preview, then deploy**

   ```bash
   autessa-cdk diff --stage dev
   autessa-cdk deploy --stage dev --allow-widen
   ```

   `diff` lists what the deploy would create, change and delete, and marks the grant **WIDENS** because it gives developers more access. A deploy that widens access stops after the preview until you pass `--allow-widen`, so review the diff first.

Or start from a template: `autessa-cdk init agent order-desk`, then `cd order-desk` and `autessa-cdk test`.

## Commands

| Command | What it does |
|---|---|
| `init agent <name>` | Writes a working agent project into `./<name>` |
| `test` | Runs `tests/*.test.yaml` on your machine against a local Autessa: no account, no network. `--before-deploy` runs the checks a deploy would fail on |
| `chat <Agent>` | Talks to an agent here; the project's tools run locally. `--stub` needs no key |
| `dev` | Serves the project's apps locally with sample data |
| `build` | Writes `.autessa/manifest.json` and `.autessa/files/` (add `.autessa/` to `.gitignore`) |
| `diff --stage X` | Shows what a deploy would change. Marks **WIDENS**, **WILL PURCHASE**, **ADOPT** and **DELETES DATA** |
| `deploy --stage X` | Applies the project and waits for it to finish. What you took out of the project stays, unless you add `--prune` |
| `rollback --stage X` | Goes back to the previous deployment |
| `remove --stage X` | Removes the whole project from a stage, after showing what goes and asking for the project's name |
| `deployments --stage X` | Lists past deployments |
| `pull --stage X` | Exports a tenant into project files |
| `publish --stage X` | Publishes what the stage has deployed to the Marketplace, as the listing in `autessa.listing.yaml` |

`autessa-cdk --help` lists every command and exit code, and `autessa-cdk <command> --help` every flag. Agents in code, local testing, constructs, stages, fanout, app grants and the rest are in the [CDK reference](https://github.com/Autessa-Inc/autessa-python/blob/main/docs/cdk-reference.md).

## Use it from code

```python
from autessa.cdk import DeployClient, build, format_diff

result = build(".")
client = DeployClient()                      # reads AUTESSA_DEPLOY_KEY
client.sync_files(result.files)
preview = client.preview(result.manifest, "dev", variables={"greeting": "Hi from dev"})
print(format_diff(preview, stage="dev"))
```

## Run it in CI

Preview on every pull request and deploy on merge, with a key that can only preview for pull requests:

```yaml
name: autessa
on:
  pull_request:
  push:
    branches: [main]
jobs:
  cdk:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install autessa-cdk
      - name: Preview
        if: github.event_name == 'pull_request'
        run: autessa-cdk diff --stage dev --fail-on-widen
        env:
          AUTESSA_DEPLOY_KEY_DEV: ${{ secrets.AUTESSA_PREVIEW_KEY_DEV }}   # "Preview changes" only
      - name: Deploy
        if: github.event_name == 'push'
        run: autessa-cdk deploy --stage dev --yes
        env:
          AUTESSA_DEPLOY_KEY_DEV: ${{ secrets.AUTESSA_DEPLOY_KEY_DEV }}    # "Preview changes" and "Deploy"
```

The deploy step passes `--yes` because `deploy` asks for confirmation and, with no terminal in CI, refuses to run without it.

`--fail-on-widen` fails the pull-request check when a change gives anyone more access, and `deploy` refuses such a change unless you add `--allow-widen`.

## The Autessa CDK in every language

| Language | Install | Preview, then deploy |
|---|---|---|
| Python | `pip install autessa-cdk` | `autessa-cdk diff --stage dev`, then `autessa-cdk deploy --stage dev` |
| TypeScript | `npm install @autessa/cdk` | `npx autessa-cdk diff --stage dev`, then `npx autessa-cdk deploy --stage dev` |
| Java (Maven) | `com.autessa:autessa-cdk` and the plugin `com.autessa:autessa-cdk-maven-plugin` | `mvn autessa-cdk:diff -Dautessa.stage=dev`, then `mvn autessa-cdk:deploy -Dautessa.stage=dev` |
| Java (Gradle) | `id("com.autessa.cdk") version "0.2.1"` and `com.autessa:autessa-cdk` | `gradle autessaDiff -Pautessa.stage=dev`, then `gradle autessaDeploy -Pautessa.stage=dev` |

Docs per language: [Python](https://github.com/Autessa-Inc/autessa-python/tree/main/packages/autessa-cdk), [TypeScript](https://github.com/Autessa-Inc/autessa-js/tree/main/packages/cdk), [Java](https://github.com/Autessa-Inc/autessa-java/tree/main/autessa-cdk). A complete project to start from: [autessa-cdk-sample](https://github.com/Autessa-Inc/autessa-cdk-sample). In CI: [autessa-deploy-action](https://github.com/Autessa-Inc/autessa-deploy-action) for TypeScript and Java projects; for Python, run the two commands above in your workflow.

## License

Apache License 2.0.
