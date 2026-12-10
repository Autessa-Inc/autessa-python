# autessa-cdk

Stop clicking the same tenant together by hand in every environment. The Autessa CDK is for teams who want their Autessa tables, AutessaScript tools, agents, React apps, phone numbers and permissions in a repo: define them in Python (or YAML), test them on your machine, preview every change, then deploy to one tenant or many.

> Early release (0.x): APIs may change before 1.0.

## Before you start

- Python 3.10 or later.
- Node 18 or later on your PATH, for `test`, `chat` and `dev` (they run your tools locally through a bundled Node runner).
- A deploy key for the tenant. A company admin creates it in Autessa under Settings → Deploy keys: "Preview changes" lets it run `diff`, and "Deploy" lets it run `deploy`. `chat --stage` needs "Chat with agents from your machine". `chat` on Autessa's models takes a developer key made by a company admin (the free key from [Get a free API key](https://builder.autessa.com/get-api-key), if you signed up yourself), an API key with "Run agents locally", or the deploy key with "Run agents locally". See [Keys](../../README.md#keys).

## Quickstart

1. **Install**

   ```bash
   pip install autessa-cdk
   ```

   Not on PyPI yet: until release, [install from GitHub](../../README.md#install-before-release) (`autessa-core`, `autessa-agents`, then `autessa-cdk`).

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
                 tools=[lookup], table=faq, firewall={"mode": "MONITOR"})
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
| `deploy --stage X` | Applies the project and waits for it to finish |
| `rollback --stage X` | Goes back to the previous deployment |
| `deployments --stage X` | Lists past deployments |
| `pull --stage X` | Exports a tenant into project files |

`autessa-cdk --help` lists every command and exit code, and `autessa-cdk <command> --help` every flag. Agents in code, local testing, constructs, stages, fanout, app grants and the rest are in the [CDK reference](../../docs/cdk-reference.md).

## Use it from code

```python
from autessa.cdk import DeployClient, build, format_diff

result = build(".")
client = DeployClient()                      # reads AUTESSA_DEPLOY_KEY
client.sync_files(result.files)
preview = client.preview(result.manifest, "dev", variables={"greeting": "Hi from dev"})
print(format_diff(preview, stage="dev"))
```

## License

Apache License 2.0.
