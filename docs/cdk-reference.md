# Autessa CDK reference (Python)

The full reference for `autessa-cdk`. The [package README](../packages/autessa-cdk/README.md) has the quickstart.

## Project layout

```
autessa.config.py      # your resources (or autessa.yaml)
autessa.stages.yaml    # the tenants you deploy to
tools/*.as             # AutessaScript tool sources
types/*.as             # AutessaScript types
apps/<name>/           # React apps
.autessa/              # build output (add it to .gitignore)
```

A full example is in [`examples/as-code/order-desk`](../examples/as-code/order-desk).

## Resources

Each resource takes the project, a **logical id** and its settings. The logical id is how deploys
match things up, so keep it stable. Renaming it means delete and re-create.

| Construct | What it is |
|---|---|
| `Table(columns=[Column(...)])` | An AutessaDB table. Columns can be `indexed`, `masked`, `sensitive`. |
| `Tool(source=, inputs=, outputs=, auth_gate=, disclosure=, tool_call_checks=)` | An AutessaScript tool from a `.as` file, or a built-in tool type with `config={"toolConfig": ...}`. `auth_gate`, `disclosure` and `tool_call_checks` are in [The firewall](#the-firewall) and [below](#saved-payments-caller-checks-and-app-keys). |
| `save_method_link_tool`, `list_methods_tool`, `revoke_method_tool`, `charge_saved_method_tool` | The saved payment method tools. See [below](#saved-payments-caller-checks-and-app-keys). |
| `Type(source=)` or `Type(script=)` | A shared AutessaScript type from `types/*.as`, saved in the tenant's script library. `build` hashes the file, like a tool source. |
| `Agent(instructions=, model=, tools=, firewall=, memory=, agent=)` | An agent. `model` is `small`, `large` or a model catalog slug. `tools` are each a `Tool` or `{"tool": ..., "permission": ...}`. `firewall` is its firewall config, for example `{"userInputs": {"promptInjection": "BLOCK"}}` (see [The firewall](#the-firewall)). `agent={...}` passes any other agent settings through, and a key there wins over the short form. |
| `Manager(agents=)` | Routes work between agents. |
| `Trigger(table=, trigger_type=, invoke_tool=)`, `ScheduledEvent`, `Webhook` | Things that start work. |
| `McpServer(url=)` | An MCP server agents can use. |
| `App(dir=, build_command=, out_dir=, grants=, capabilities=)` | A React app. `grants` is what its visitors may reach (below); `capabilities` declares what its code does for its users (see [App capabilities](#app-capabilities)). `build` sends its source files (like `autessa app push`); Autessa builds and publishes it. `build_command` runs first when set, and `out_dir` is left out. |
| `PhoneNumber(number= or area_code=/country=/capabilities=, agent= or external_agent=, voice=, greeting=)` | A company phone number and where its calls go. Deploy binds `number` (E.164), or else an unrouted number that meets the requirement. It buys one only with the stage's `allowPhonePurchase: true` **and** `deploy --allow-purchase`, and never releases a number. |
| `ExternalAgent(name=, firewall=)` | An agent that runs in your own app; `{{ref:<logical id>}}` (in Python, `.firewall_id`) gives its `firewallId`. See [External agents](#external-agents). |
| `CompanyFirewallSettings(project, logical_id, {...})` | `wordOfTheDay`, `methods`, `passphrase`, `verifiedForMinutes`, `maxAttempts`, `lockoutMinutes` and `lockoutEnds` for every agent of the company. One per project. See [Company Firewall Settings](#company-firewall-settings). |
| `AppKey(secret_name=, allowed_hosts=, bound_tools=, scopes=, rotation=)` | A scoped key a deploy makes and seals. See [below](#saved-payments-caller-checks-and-app-keys). |
| `WorkQueue(max_concurrency=, stages=)` | A queue for background work. The tenant's own concurrency stays. `pause_for_upgrades=True` holds it during a deploy and its upgrade steps. `stale_after_upgrade=True` skips items queued before a deploy that changed what they use. New work is refused while a required update is pending unless `refuse_while_update_required=False`. |
| `UpgradeStep(tool=, background=, new_tenants=, required=)` | A change to existing data that runs once per tenant after the deploy, a page at a time. `required=True`: queues take no new work until it is done. |
| `LiveCount(table=, columns=)` | Counts of a table's rows, kept current. |
| `ChangeLog(table=, columns=)` | Every change to these columns: old and new value, who and when. |
| `Archive(table= or change_log=, analytics_table=, hot_days=, archive_years=, lock=)` | Copies the rows into an analytics table as they are added, keeps `hot_days` days queryable and archives older days for `archive_years` years under the lock. |
| `BucketFeed(queue=, tool=, connection_tools=)` | What to do with files that arrive in a bucket the company connects. |
| `Check(queue=, tool=, every_seconds=)` | A tool that runs again and again to find and fix stuck work. |
| `UploadTable(table=, queue=, tool=, upload_keys_only=, own_events=, upload_keys=)` | A table files are uploaded into. `upload_keys=UploadKeys(managed_by=, acts_as=)` lets the company make its own keys for it (see [Upload keys](#upload-keys)). |
| `NotifyTarget(sender_tools=, admin_tools=, description=)` | An outbound webhook the project's scripts send notices to. The company sets the address. See [Notices, metrics and alarms](#notices-metrics-and-alarms). |
| `Metric(name=, unit=, kind=, dimensions=)`, `Alarm(metric=, comparison=, threshold=, periods=, period_seconds=)` | The project's own numbers, and when one needs a person. |
| `Role(members=)` with `Table(role_only=True)` | A role for the people in a project table. |
| `Table(row_shares=RowShares(group=, group_column=))` with `RowLevelSecurity(predicate=ROW_SHARED)` | Rows shared with people, teams or the company (`autessa.autessadb.shares`), one by one or by share group; the role sees only the rows shared with each person. A new row is shared with whoever wrote it. |
| `Content(table=, key=, source=, columns=, when_added_later=)` | Rows you ship into one of your tables. The tenant accepts, declines or merges each new version unless a column's policy says otherwise. `when_added_later` sets values (such as switched off) for rows a later deploy adds to a tenant that already has this content. |
| `SecretRef(name=)` | An existing Autessa Secret, by name. Only the name goes in the project; the value never does. Deploy checks it exists and binds it. Pass it as `McpServer(auth_secret=)` or `external_agent={"auth_secret": ...}`. |
| `Grant(principal=company_role("Developer"), resource=, level=)` | Give an existing company role, `team(t)` (a project `Team`), `group("name")` (a company team) or `member("{{email}}")` access to a resource. `level` is `VIEW`, `USE`, `EDIT` or `ADMIN`, or `REVEAL` on a `SecretRef` (`GRANT_LEVELS`; see [Grants on every kind](#grants-on-every-kind)). |
| `Team(name=, description=, managed_by=, leads=, directory=)` | An Autessa team the project owns. `team(t)` in a role's `assignments` gives the role to everyone on it; as a grant's principal it shares a resource with them. `name` is unique in the project; `managed_by` is the project team (a `Team` or its logical id, or the team itself) whose members also run it; `leads` are the emails of its first leads, used only when the deploy creates it; `directory` (`{"members": ..., "leads": ...}`, each `{"departments": [...], "titles": [...]}`) puts people on it or makes them its leads by directory department or job title. A deploy creates it, renames it, sets who manages it and keeps its directory rule; it never adds or removes members or leads by hand. See [Teams](#teams). |
| `Role`, `RowLevelSecurity` | Which table rows people can see. A role's `permissions` are `<table>_READ` or `<table>_WRITE` strings (see below). A `Role` is not a company role, so it can't be a `Grant` principal. |
| `ApiKeyScope` | Which resources an existing API key can reach. |

`project.variable("model", default="small")` returns `{{model}}`. Use it anywhere. `diff` and
`deploy` send the stage's values, and Autessa fills them in (values travel as strings). `{{name}}`
is the one placeholder form; `build` rewrites older `{{var.name}}` and `${var.name}` to it.

`build` writes Manifest v2 as the deploy API takes it: resources in the bundle shape (`tables` with
an AutessaDB `schema`, `tools` with `tool` and `source: {path, hash}`), apps in a top-level `apps`
list, grants with a typed principal (`ROLE`, `TEAM`, `USER` or `COMPANY`), row-level security per
table and role, an agent's firewall config next to it, `types` and `phoneNumbers` with their settings, and
`secretRefs` by name.

An app's `entry`, `custom_domain` and `auth` show up in `diff` as ordinary changes, are undone by
`rollback` and come back from `pull`. Anything that widens access is flagged:

```python
App(project, "Portal", dir="apps/portal", entry="home.html", custom_domain="orders.example.com",
    auth={"mode": "CUSTOM_AUTH", "public_slug": "orders", "auth_table_name": "Customers",
          "enabled_providers": ["PASSWORD", "GOOGLE"], "session_duration_hours": 12})
```

- `auth["mode"]` is `COMPANY_MEMBERS`, `PUBLIC`, `CUSTOM_AUTH` or `TOKEN`. Every mode but `COMPANY_MEMBERS`
  needs `public_slug`. A `custom_domain` needs a mode other than `COMPANY_MEMBERS`.
- `entry` is one of the app's files. It ships as `index.html`, because apps are served from there.
- Leave `auth` or `custom_domain` out and the app's settings stay as they are. If an earlier deploy set
  them, Autessa undoes only what the project set; a domain added by hand is never removed.
- `AUTH_CODE` is refused: the access code would be in the project. Turn it on in the app's settings and
  leave `auth` out of the app.

An app's **grants** (the tools, agents, managers and tables its visitors may reach) live in the project
too, so a deploy that adds a tool to the app's code can grant it in the same change:

```python
App(project, "Portal", dir="apps/portal", auth={"mode": "PUBLIC", "public_slug": "orders"},
    grants={"tools": [lookup], "agents": [agent], "tables": [{"table": orders, "operations": ["READ"]}]})
```

- Every deploy applies them, and `diff` shows them as an access change (**WIDENS** when anything is added).
- Leave `grants` out and the app's grants stay as they are. `grants={}` grants nothing.
- The `tools=`, `agents=` and `tables=` arguments only say what the app's code uses; they grant nothing.
- `build` refuses a grant to a name that isn't in the project, and grants on a `COMPANY_MEMBERS` app (it acts
  as each viewer, so grants don't apply).

A role's `permissions` are shorthand for table policies: `<table>_READ` (every row, read-only) or
`<table>_WRITE` (every row, writable). `<table>` is a table in the project (case, dashes and underscores
don't matter), or `TABLE` for all of them. `build` refuses anything else. A policy written out for the same
table wins, and `pull` returns these as `tablePolicies`. Use `RowLevelSecurity` for finer access.

A phone number answered by your own agent:

```python
token = SecretRef(project, "BridgeToken", name="order-bridge-token")
after_hours = ExternalAgent(project, "AfterHoursAgent", firewall={"userInputs": {"promptInjection": "BLOCK"}})
PhoneNumber(
    project, "AfterHoursLine", number="+12065550100",
    external_agent={"url": "wss://agent.example.com/calls", "mode": "AUDIO", "auth_secret": token,
                    "firewallId": after_hours, "redact_after_call": True},
)
```

`firewallId` is the external agent whose firewall config checks the calls: an `ExternalAgent` of the project, or the `firewallId` of another one in the company as text. Left out, none does.

## The firewall

The AI Application Firewall checks what an agent hears, does and says. Each agent has its own firewall config, and in the CDK it is on the agent:

```python
lookup = Tool(project, "LookupOrder", source="tools/lookup_order.as",
              disclosure={"returnsSensitiveData": "YES"},
              tool_call_checks={"promptInjectionInResults": "BLOCK", "secretsInToolCalls": "REDACT"})
refund = Tool(project, "Refund", source="tools/refund.as",
              auth_gate=AuthGate(methods=["AUTHENTICATOR_CODE"], verified_for_minutes=10))

Agent(project, "SupportAgent", instructions="Help with orders.",
      tools=[lookup, {"tool": refund, "permission": "WAIT_FOR_APPROVAL"}],
      firewall={
          "userInputs": {"promptInjection": "BLOCK"},
          "data": {"sensitiveRecordLimits": [
              {"toolId": lookup, "max": 20, "scope": "PERSON", "window": "DAY", "action": "VERIFY_FIRST"},
          ]},
          "verification": {"skipMethods": ["WORD_OF_THE_DAY"]},
      })
```

| Where | What it has |
|---|---|
| `firewall` on an `Agent` | Its whole config: `status`, `ifACheckCantRun`, `blockedResponseText`, `userInputs`, `tools` (MCP tools it gets straight from a server), `data`, `destinations`, `aiJudge`, `verification`. `{}` is a firewall with every default: it only records |
| `permission` in an agent's `tools` | What this agent may do with the tool: `ALLOWED` (the default), `VERIFY_FIRST`, `WAIT_FOR_APPROVAL` or `BLOCKED`. It counts even when the firewall is off |
| `auth_gate`, `disclosure`, `tool_call_checks` on a `Tool` | Verify before use, whether it returns sensitive data, and the checks on its calls and results, for every agent that uses the tool. A gate you write is `ON` unless you set `status` |
| `ExternalAgent` | An agent that runs in your own app, with its config |
| `CompanyFirewallSettings` | How people verify, for every agent of the company |

- **Names.** The settings are written with the manifest's own names (`userInputs`, `promptInjection`) in every language, so a config looks the same in Python, TypeScript, Java and `autessa.yaml`. The models `ManifestV2AgentFirewall`, `ManifestV2Disclosure`, `ManifestV2ToolCallChecks` and `ManifestV2CompanyFirewallSettings` in `autessa.core.models` describe each one, with its choices and its default.
- **References.** `toolId` and `mcpServerId` take a `Tool` or `McpServer` of the project, or its logical id. They are for Autessa agents: an external agent names a tool by `tool`, as the app calls it, also in `sensitiveRecordLimits`, and a server by `mcpServer`. A passphrase is the name of one in the company: the phrase itself never goes in a project.
- **Where data may go.** `destinations.websites` and `destinations.email` each have `allow` (`ANY`, `ONLY_LISTED` or `ALL_EXCEPT_LISTED`), a `list`, and `ifNotAllowed`: what happens with a call that sends data anywhere else. In the list, a website is a name such as `example.com`, which covers its subdomains. For email it is one address, such as `ana@example.com`, or `*@example.com` for everyone at that domain and its subdomains.
- **Verifying.** How people verify is set for the whole company, in [Company Firewall Settings](#company-firewall-settings). An agent only says which of the company's ways don't fit it, such as the word of the day for one that talks to customers: `"verification": {"skipMethods": ["WORD_OF_THE_DAY"]}`.
- **Variables.** A stage variable's `{{name}}` can stand in for any value. In `autessa.stages.yaml`, put quotes around `"ON"`, `"OFF"`, `"YES"` and `"NO"`: without them, YAML reads them as true and false.
- **The code says everything.** A setting you take out of `firewall` goes back to its default. Leave `firewall` out and the project doesn't manage it: what is set in the tenant stays. Take it out of a project that had it, and the config is deleted, so nothing is checked for that agent; `diff` warns about it. The same goes for a permission and for each of a tool's three settings.
- **It counts at once.** Unlike the rest of an agent or tool, these settings apply as soon as the deploy has saved them, and going back to an earlier version of the agent doesn't undo them. `autessa-cdk rollback` deploys the earlier project again, so it does bring back that project's settings.
- **Changed by hand.** `diff` shows a config that was changed in the tenant since the last deploy as `edited in the tenant`, and the deploy puts the project's version back. `pull` brings the tenant's version into the project.
- **Checked first.** A setting or value that Autessa doesn't have is refused where you write it, with the ones there are. The deploy preview checks the rest, before anything changes, and warns about settings that may not do what you meant. After a deploy the CLI prints the warnings that need the deployed agent, such as nobody being able to verify.
- **A passphrase that isn't there.** The deploy goes on with a warning, and nobody can verify with it until the company adds one with that name.
- **Listings.** `publish` carries an agent's config and its tools' settings. External agents and Company Firewall Settings aren't part of a listing. After an install, the config belongs to the installer: an update doesn't change it.

### External agents

```python
voice_bot = ExternalAgent(project, "VoiceBot", name="Voice bot", firewall={
    "userInputs": {"promptInjection": "BLOCK"},
    "agentResponseChecks": {"secrets": "REDACT"},
})
PhoneNumber(project, "MainLine", number="+12065550100",
            external_agent={"url": "wss://agent.example.com/ws", "mode": "AUDIO", "firewallId": voice_bot})
```

Autessa makes the `firewallId` the first time you deploy, and the CLI prints it. It stays the same after that, also when you change `name`. A new logical id is a new external agent. Write `{{ref:VoiceBot}}` in a tool or an app's files to get it there. Your own app needs it as `AUTESSA_FIREWALL_ID`.

Take the external agent out of the project and it stays, until you deploy with `--prune`. Then it is deleted: its `firewallId` stops working, so checks that your app sends are refused, and calls to phone numbers connected to it come through unchecked. If the company already has an external agent with this name, the deploy needs `--adopt` and keeps its `firewallId`; an adopted one is only let go when you take it out.

An external agent can't use `WAIT_FOR_APPROVAL`: approving needs a company admin who signs in to Autessa.

### Company Firewall Settings

```python
CompanyFirewallSettings(project, "Security", {
    "wordOfTheDay": {
        "status": "ON", "timeZone": "America/New_York", "visibleTo": ["Developer"],
        "duressWord": {"status": "ON", "alsoAlert": ["{{securityEmail}}"]},
    },
    "methods": ["AUTHENTICATOR_CODE", "PASSPHRASE", "WORD_OF_THE_DAY"],
    "passphrase": "Support team",
    "verifiedForMinutes": 30,
})
```

They are for the whole company, so only a company admin can deploy them, and a project has them once. The people in `alsoAlert` are emails of company members. If the company already set some, the deploy needs `--adopt`. Taken out of the project, a deploy with `--prune` puts them back to their defaults, unless the company had them first. `methods` are the ways to verify, in order: each person is asked for the first one that works for them. With `PASSPHRASE` in it, `passphrase` is the name of the passphrase to ask for. Add the phrase itself in Autessa or with an API key, never here. An empty `methods` means nobody can verify, so whatever asks for it doesn't run. `lockoutEnds` says when a person who gave too many wrong answers can try again: `AFTER_TIME` (the default) after `lockoutMinutes`, or `ADMIN_UNLOCKS` once an admin unlocks them. With `ADMIN_UNLOCKS`, someone who gives wrong answers in another person's name locks that person out until then.

## Saved payments, caller checks and app keys

**Saved payment methods.** Four small tools, one per job. Required settings become arguments. `inputs` adds optional ones, and `fixed` gives a setting one value that callers can't change:

```python
save_method_link_tool(project, "SaveCard", inputs=["customerEmail", "terms"], fixed={"connectorId": connector})
list_methods_tool(project, "ListCards", fixed={"connectorId": connector})
revoke_method_tool(project, "RemoveCard", fixed={"connectorId": connector})
charge_saved_method_tool(project, "ChargeBill", fixed={"connectorId": connector}, inputs=["description"])
```

The customer sets their own maximum on the hosted page. `idempotencyKey` is one per bill, so calling again can't charge twice.

**Check a caller against your own records.** A tool with an `APP_RECORD` gate runs only after the caller keys in what you ask for. Your verifier tool gets it as private arguments and answers `{verified, subject}`. `subject` always fills `subject_arg`, so the agent can't open anyone else's record, and the digits stay out of transcripts and tool history:

```python
verify_caller = Tool(project, "VerifyCaller", source="tools/verify_caller.as")
Tool(project, "GetBalance", source="tools/get_balance.as", auth_gate=AuthGate(
    methods=["APP_RECORD"],
    verifier_tool=verify_caller,
    verify_fields=[VerifyField("pin", "Key in your six digit PIN.", min_digits=6, max_digits=6)],
    subject_arg="accountRef",
    verified_for_minutes=15,
))
```

**App keys.** A deploy makes a scoped key, as the admin deploying, and seals it in a Secret. Nobody sees the value, and it shows as `WIDENS` in the diff. Tools read it with `secrets.ref('portal-site-key')`, or `{{secret:<logical id>}}` in settings. Change `rotation` to make a new key. The deploy key's owner must be a company admin:

```python
AppKey(project, "SiteKey", secret_name="portal-site-key", allowed_hosts=["api.autessa.com"], bound_tools=[get_logo],
       scopes=[{"ref": assets, "operations": ["READ"]}], rate_limit_per_minute=600)
```

## Teams

A `Team` is an Autessa team the project owns. Give it roles and grants, and let its managers decide who is on it:

```python
from autessa.cdk import Grant, Role, Team, team

leads = Team(project, "tm_leads", name="Support: Leads", managed_by="tm_leads")
agents = Team(project, "tm_agents", name="Support: Agents", managed_by=leads)
Role(project, "r_agent", name="Support agent", assignments=[team(agents)], permissions=["Tickets_WRITE"])
Grant(project, "g_desk", principal=team(agents), resource=desk, level="VIEW")
```

- Everyone on `Support: Agents` holds `r_agent` and can view the `desk` app. The leads add and remove agents, and each other (the team manages itself).
- A deploy creates a team, renames it, sets who manages it and keeps its directory rule; it never adds or removes members or leads by hand. Members and leads changed in the app or on the Teams page survive every deploy.
- `leads` lists company members' emails (use variables, so emails stay out of code) who become the first leads when the deploy creates the team. Later deploys never change leads: the team's leads run that in the app. `managed_by` names a project team whose members also run this one.
- `directory` puts people on the team (`members`) or makes them its leads (`leads`) by the department or job title their own organization's directory reported at their latest sign-in. A side matches when the department is in its `departments` OR the title is in its `titles` (exact, ignoring case and surrounding spaces). People leave when they stop matching; nobody removes them by hand. Each side is optional, but the rule must name at least one value.

```python
Team(project, "tm_ops", name="Operations", leads=["{{opsLeadEmail}}"],
     directory={"members": {"departments": ["Operations"], "titles": ["Dispatcher"]},
                "leads": {"titles": ["Operations Manager"]}})
```

- The build refuses two teams with the same name, a `managed_by` that isn't a team in the project, a lead that isn't an email address, a directory rule or side that names no department or title, and a team nobody would run: give it `leads`, `managed_by`, or a directory rule with a `leads` side.
- In local tests, `as_={"teams": ["Support: Agents"]}` (or `as: { teams: [...] }` in a test file) runs as someone on that team, holding the roles assigned to it. `as_={"user": {"department": "Operations"}}` (or `title`) runs as someone whose directory profile says so: they are on every project team whose rule matches them, holding its roles, and a team whose `leads` side matches lists them in the identity's `leadOf`.

## App capabilities

An app's `capabilities` declare what its code does for the people using it (`APP_CAPABILITIES` lists them):

```python
App(project, "Desk", dir="apps/desk", capabilities=["TEAM_MEMBERS", "SHARING"])
```

- The capabilities are `PERSONAL_CONNECTIONS` (connect the person's own accounts; needs no approval), `CONNECTORS` (manage connectors), `CONTENT` (build and publish tools and agents), `AUTOMATIONS` (set up automations), `SHARING` (share or transfer ownership), `MEMBERS` (invite or remove company members), `TEAM_MEMBERS` (add or remove team members), `CREDENTIALS` (manage API keys and Secrets), `APPS` (build and publish apps) and `PHONE` (manage phone numbers).
- A deploy declares them, as the app's settings do. A company Admin still approves each one there; a deploy never does. Dropping one withdraws the declaration the project made. Leave `capabilities` out to keep the app's declarations as they are.
- The build refuses an unknown capability and one listed twice.

## Grants on every kind

A grant may name a table, tool, agent, manager, MCP server, webhook or app, and also a `Type`, `SecretRef`, `AppKey`, `PhoneNumber` or `WorkQueue`. Each grant is applied after its resource, and the project team it names, exist.

```python
Grant(project, "g_intake", principal=team(agents), resource=intake, level="USE")
Grant(project, "g_vendor", principal=team(leads), resource=vendor_key, level="REVEAL")
```

- A grant on a `SecretRef` is for use: `VIEW` or `USE` give Use. `REVEAL` also lets people see the value, and only on a secret marked revealable: the deploy preview refuses `REVEAL` on a sealed secret, whose value nobody can ever see. The build refuses `EDIT` and `ADMIN`: manage a secret in Autessa.
- An `AppKey` is use-only: give `USE`. Nobody can view, rotate or widen a key through a grant, so the build refuses `EDIT`, `ADMIN` and `REVEAL`.
- `REVEAL` is only for a `SecretRef`; the build refuses it on every other kind.
- A work queue a deploy creates is private: only the person deploying, company admins and whoever the project's grants share it with can reach it. Each item runs as the person who added it, so grant `USE` on the queue to whoever runs the tools that add its work (and `USE` on those tools).
- Content, upgrade steps, live counts, change logs, bucket feeds, checks, upload tables, notify targets, metrics, alarms, external agents and Company Firewall Settings have no sharing, so the build refuses a grant on one.
- Up to 0.4.0 the build refused every grant on a work queue. `autessa.cdk.build.work_queue_grant_refusal` (it warns with `DeprecationWarning`) is kept for code that names it, but it is deprecated and no longer used.

## Upload keys

An upload table can let the company make its own keys for sending files into it, from the project's apps, with
no one signed in. Name two project roles: the people who make, rotate and revoke the keys, and the role the keys act
under. The second must be the narrowest kind: held by nobody, and able to write this table and nothing else.
`build` refuses anything wider, the way the deploy would:

```python
inbox = Table(project, "Inbox", columns=[Column("title", "SHORT_TEXT")])
admins = Role(project, "UploadAdmins", permissions=["INBOX_READ"])
keys = Role(project, "UploadKey", permissions=["INBOX_WRITE"])
UploadTable(project, "InboxFiles", table=inbox, upload_keys_only=True,
            upload_keys=UploadKeys(managed_by=admins, acts_as=keys))
```

Rows a key sends have `uploaded_by` set to `upload-key:<key id>`.

## Notices, metrics and alarms

**Notices.** A `NotifyTarget` is a named place the project's scripts send notices to: an outbound webhook, signed
and retried. The company sets its https address in the tenant, through a script of one of `admin_tools`; a deploy
never sets or reads it. `sender_tools` may only send:

```python
NotifyTarget(project, "StatusHook", description="Where status changes go.",
             sender_tools=[send_update], admin_tools=[set_address])
```

Each delivery carries `X-Autessa-Timestamp`, `X-Autessa-Signature` and `X-Autessa-Delivery` (the same on every
try, to drop repeats). Check it with `autessa.core.verify_webhook`, like any Autessa webhook.

**Metrics and alarms.** Declare the numbers your scripts send with `metrics.count(name, dims?, n?)` and
`metrics.gauge(name, value)`; a name the project doesn't declare is not kept. An `Alarm` watches one of them, and
company admins see its state on the Deployments page:

```python
finished = Metric(project, "finished", name="RecordsFinished", dimensions=["Lane"])
Alarm(project, "stalled", metric=finished, dimensions={"Lane": "long"}, comparison="LT", threshold=1,
      periods=3, period_seconds=600)
```

At most 50 metrics and 50 alarms, 3 dimensions a metric. Stage, Project, Company and Pool are added by the platform,
so a metric can't declare them. A period is whole minutes, and an alarm looks at most one day back.

## Stages

```yaml
stages:
  - name: dev
    tenant: <tenant id>
    deployKeyEnv: AUTESSA_DEPLOY_KEY_DEV
    variables: { model: "small" }
  - name: prod
    tenant: <tenant id>
    deployKeyEnv: AUTESSA_DEPLOY_KEY_PROD
    variables: { model: "large" }
    permissions: { drift: report }      # or reset
    allowPhonePurchase: false           # true lets deploy buy a phone number (still needs --allow-purchase)
fanout:                                 # the same project, many tenants
  - name: customers
    tenants: [<tenant id>, <tenant id>]
    deployKeyEnv: AUTESSA_DEPLOY_KEY_FANOUT_{TENANT}
```

`--stage` takes a stage name or a fanout name. Keys always come from the environment: each stage's
`deployKeyEnv` (a fanout tenant's defaults to `AUTESSA_DEPLOY_KEY_<TENANT>`). A stage without `deployKeyEnv`
reads `AUTESSA_DEPLOY_KEY`; a stage with one never falls back to it.

Autessa doesn't tell the CDK which tenant a key belongs to: the key alone decides which tenant a command
reads or changes. So before it sends anything for a stage, the CDK refuses a stage with no `tenant`, a
`tenant` that is still a placeholder (`<tenant id>`, or an id with a word such as `your`, `tenant`,
`company` or `example` in it, like `YOUR_DEV_COMPANY_ID`), and a key that is also the key in another
tenant's variable in `autessa.stages.yaml` (the same key id). It can't tell whether two different keys were
swapped, so keep each tenant's key in its own variable.
`allowPhonePurchase` (default false) is sent with every preview and apply; without it Autessa never
plans to buy a number.

## Deploy keys

A company admin creates a key per tenant in Autessa under Settings → Deploy keys, or from the terminal with the [Autessa CLI](https://docs.autessa.com/docs/cli):

```bash
autessa deploy-keys create --name "CI main" --scopes DEPLOY_DIFF,DEPLOY_APPLY --stageName production
autessa deploy-keys list
autessa deploy-keys rotate --keyId <keyId>
autessa deploy-keys revoke --keyId <keyId>
```

In `--scopes`, `DEPLOY_DIFF` is "Preview changes" and `DEPLOY_APPLY` is "Deploy"; `autessa deploy-keys create --help` lists the others. `create` and `rotate` print the secret once, so save it straight into your CI's secret store. Scripts, agents and apps can't run these commands.

## Test locally

Run a project's tools, click through its apps, and catch deploy failures on your own machine, with no account, keys or network.

**Quickstart**

1. Add a test file, `tests/refunds.test.yaml`:

   ```yaml
   name: Refunds
   clock: 2026-03-01T12:00:00Z
   seed:
     Orders:
       - { orderId: A1, customerEmail: ana@example.test, total: 20 }
   cases:
     - name: a recent order can be refunded
       run: CheckRefundEligibility
       inputs: { total: 20, daysSinceDelivery: 3 }
       expect:
         response: { eligible: true, needsApproval: false }
   ```

2. Run it:

   ```bash
   autessa-cdk test
   ```

   ```
   Refunds
     ok   a recent order can be refunded

   1 passed, 0 failed
   ```

3. Before you deploy, check for what a deploy would refuse:

   ```bash
   autessa-cdk test --before-deploy
   ```

4. Click through your apps, with sample data from `autessa.dev.yaml`:

   ```bash
   autessa-cdk dev
   ```

**What the fake gives your tools**

| Your code uses | Locally |
|---|---|
| Tables | In-memory, built from your `Table` definitions: column types, required columns, select options, append-only, masked columns, row security |
| `tools.invokeById`, `tools.invokeAll` | Calls between project tools, through `{{ref:<logicalId>}}`. Nested tools inherit the caller's variables |
| Table triggers | A tool trigger runs after the tool that wrote the row |
| `variables`, `response`, `console` | As on the platform: inputs arrive as strings, and logs are captured |
| `secrets.*` | Values come from `.env.test`, by the name in your `SecretRef` (`carrier-api-token=...`). Keep this file out of git |
| `llm`, `agents`, `api.*`, SMS, email, `autessa.*` | Stubs you define. Every call is recorded, and a call nothing answers fails as a failed call would |
| `Date`, `Math.random`, `waitUtils.sleep` | A fake clock: set it, move it, and sleep costs no real time. It moves 1 ms per tool run, so ids built from the time stay unique. `Math.random` repeats |

Production rules that apply locally: scripts are synchronous with no filesystem, network, `fetch`, timers or `require`; a script time limit (60 seconds by default); requests to private addresses are blocked; a tool, table or secret that the project doesn't declare fails the way it would in a tenant; and script failures get the same categories (`JS_REFERENCE_ERROR` and so on).

**Test files**

Test files are the same in every language: `tests/**/*.test.yaml` (or `.yml`, `.json`). Each case starts from empty tables, then applies the file's `seed`, `stubs` and `clock`, then its own.

```yaml
cases:
  - name: a customer sees only their own orders
    as: { role: Customer, user: { email: ana@example.test } }   # a role name also works
    seed:
      Orders:
        - { orderId: B2, customerEmail: ben@example.test }
    stubs:
      llm: [{ when: { userContains: refund }, reply: "yes" }]
      agents: { ReturnsAgent: "Hello" }
      http: [{ when: { method: POST, url: "https://carrier.example/*" }, reply: { status: 200, body: { ok: true } } }]
      tools: { SendReceipt: { sent: true } }        # replaces a tool
      sdk: { payments.createInvoice: { id: inv_1 } }
    run: GetOrder
    inputs: { orderId: B2 }
    expect:
      response: { found: false }        # matches the keys you list
      rows: { Orders: { count: 1, contains: [{ orderId: B2 }] } }
      calls: { llm: { count: 0 } }
      changes: { Orders: { inserted: 0 } }
      logs: looked up B2
```

- `as`: a project role, `{role, user}`, `{teams}`, `{anonymous: true}` or `{system: true}`. `teams` lists team names (or a project team's logical id); the person holds every project role assigned to one of them, as on the platform. `user: { department, title }` puts the person on every project team whose directory rule matches them. With no `as`, the tool runs as the table owner, who sees everything.
- `steps:` runs several tools in turn on the same data; each step takes `run`, `inputs`, `as`, `advance` (`1d`), `seed` and `expect`.
- `expect.error`: text, or `{category, contains}`. Without it, a failed run fails the case.
- Matchers: `{ $contains: text }`, `{ $matches: regex }`, `{ $any: true }`, `{ $absent: true }`, `{ $gte: 1 }`, `{ $lte: 1 }`.
- An unknown key is an error, so a typo can't pass silently.

**Tests in code**

```python
from autessa.cdk import Harness

with Harness.load(".") as h:              # builds the project in this folder
    h.table("Orders").seed({"orderId": "A1", "total": 20})
    h.llm("yes", {"userContains": "refund"})   # also agent, http, tool, sdk, stub
    h.clock.set("2026-03-01T12:00:00Z")

    r = h.run("GetOrder", {"orderId": "A1"}, as_="SupportStaff")
    assert r.json["found"] is True        # also ok, response, error, error_category, logs, calls, changes

    h.table("Orders").rows(orderId="A1")
    h.calls("llm")
    h.changes()                           # since the last h.snapshot()
```

A stub's reply can be a Python function of the request.

**Before you deploy**

`autessa-cdk test --before-deploy` builds the project, then checks offline for: bad `{{ref:...}}` and `{{secret:...}}`, tables, tools and secrets the project doesn't declare, a `SecretRef` missing from `.env.test` (a note when there is no `.env.test`), scripts that don't parse or use what the sandbox lacks, `tools.invoke` (the helper is `tools.invokeById`), `seedData` (a deploy refuses it), indexes that name a missing column, resources (500) and tools (200 unless the stage sets `limits: { maxTools: N }`), missing required variables, and permissions, apps, app keys or verify-before-use gates that name something that isn't there. It exits with code 7 on a problem.

`deploy` runs the same checks first and stops before anything is sent. If Autessa has raised your company's tool limit, say so on the stage with `limits: { maxTools: N }`, and the checks use it. The server still enforces the real limit on every preview. `--skip-checks` turns the checks off, for the rare day they are wrong.

**Apps**

`autessa-cdk dev` builds each app and serves it from port 5400 upward against the fake, so an app's tool, table and agent calls run locally. Each app gets a small bar for picking who you are signed in as, and for resetting the data. The bar only exists in `autessa-cdk dev`.

Agents' model turns: `dev` and `chat` use Autessa's models (`--stub` or `--models stub` for stubbed replies).
`test` stays stubbed, so tests run offline and repeat, unless a case or file sets `models: autessa` or you pass
`--models autessa`. A case runs an agent with `run: <AgentLogicalId>` and `inputs: { message: ... }`; its
`stubs.agents` can answer each model turn (`when: { agent, turn }`) with text, `{ toolCalls: [...] }` or
`{ blocked: true, safeReply }`, and the tool calls run the project's tools.

**Chat locally** behaves as the deployed agent would. Each turn goes to Autessa with the agent's settings exactly
as the project defines them, the conversation, the tools' schemas and the variables' values (each default; in
`dev` and `test`, the stage's). Autessa answers it the same way it answers a turn for the deployed agent: same
instructions and variables, same model (yours too, through `customModel`). The agent's firewall config isn't
used here; `chat --stage` uses it. Only the tool calls run here, and they go back to Autessa until it answers. The key is `AUTESSA_API_KEY` (else
`AUTESSA_DEPLOY_KEY`), at `AUTESSA_BASE_URL`. `--as-user <email>` sets the signed-in app user the agent sees.

- Some agents only run in a tenant: ones that search a knowledge table, use an MCP server, or call built-in
  tools such as email or the phone keypad. For those, chat stops with: "This agent uses features that run
  only in Autessa. Run it with --stage <name> to chat with it in that stage's tenant."

**Chat in a stage's tenant:** `autessa-cdk chat <AgentLogicalId> --stage <name>` chats with the agent in that
stage's tenant, where its tools, knowledge table and MCP server are the ones you deployed there and run in
Autessa. It uses the stage's deploy key, which needs the "Chat with agents from your machine" permission.
The first time, it creates an agent named `local-harness-agent` in the tenant; after that it
gives that agent the settings of whichever agent you chat with. Nothing is deployed: deploy history and rollback
don't change. Deploy the project to the stage first, so the agent's tools are there. The output is the same as
local chat: the reply, and any tool calls the response reports.

Sample data comes from `autessa.dev.yaml`:

```yaml
seed:
  Orders:
    - { orderId: A1, customerEmail: ana@example.test }
run:                    # tools to run after seeding
  - { tool: LoadStarterData }
actors:                 # who the picker offers. Default: the owner, each role and a member of each project team
  - { id: ana, label: Ana, group: Customers, as: { role: Customer, user: { email: ana@example.test } } }
```

If an app's source has no `src/autessa` library, `autessa-cdk dev` writes the platform's app kit there, the same files Autessa writes when it publishes (`services/tool.ts`, `components/` and the rest), so an app that imports them builds and runs locally with nothing hand-made. It is never uploaded, and a later run refreshes it. A library you put there yourself is left alone. Sign-in is the one local difference: you are whoever the bar says, and the app kit's signed-in user calls answer `{}`.

**What local testing can't prove**

Passing locally doesn't prove a tool works in a tenant. Run it there before you rely on it.

- **Engine.** The local runner runs scripts through a bundled Node runner (Node 18 or later must be on your PATH), in an isolated `vm` context. The language is modern JavaScript, but it is not the engine a tenant uses, so error wording can differ, and so can what `console.log` prints for an object.
- **Performance.** Nothing here measures speed, cold starts, real timeouts or platform rate limits. The time limit is a local default, not your tenant's.
- **Models and agents.** Stubs return what you wrote. No model runs, so prompts, tool choice, the firewall and voice are untested.
- **Outside services.** HTTP, SMS, email, connectors and payments are stubbed, so a stub proves your code handles that reply, not that the service sends it. Secret allowed-hosts aren't modeled: locally a secret goes to any https host.
- **Database.** Filters, sorting and paging follow AutessaDB's rules on an in-memory list. There's no real SQL, so joins, aggregates, vector and semantic search, computed columns and file storage aren't run (stub those tools). Tables and writes aren't concurrent, and paging cursors are simple offsets.
- **Permissions.** Row security and column rules are checked from your project's roles, including the roles a run's `teams` (or a `user` department or title that matches a team's directory rule) hold through team assignments. Grants, API key scopes, app sign-in, and anything set in the tenant outside the project aren't enforced, and a tenant's existing data and limits aren't known.
- **Schedules and webhooks.** Scheduled events don't fire on their own; run their tools from a test. Agent and manager triggers don't run. Tool triggers run right after the tool that wrote the row, not on a queue.
- **`autessa.*` methods.** Apart from table calls and `user.role`, these need a stub, and a misspelled method isn't caught.
- **Helpers.** `queues`, `vault`, `computePlan` and `telehealth` throw unless stubbed.
- **`--before-deploy`** never contacts a tenant, so it can't see drift, existing resources, or anything `diff` shows. Run `diff` too.

## Commands

| Command | What it does |
|---|---|
| `autessa-cdk build` | Writes `.autessa/manifest.json` and `.autessa/files/`. Checks it against the Manifest v2 schema. `--skip-build` doesn't run the apps' build commands. |
| `autessa-cdk diff --stage X` | Shows creates, updates, deletes and access changes. Marks anything that **WIDENS** access, anything that costs money (**WILL PURCHASE**, today only buying a phone number), any existing resource the deploy takes over (**ADOPT**) and any dropped column (**DELETES DATA**). `--fail-on-widen` exits 3. |
| `autessa-cdk deploy --stage X` | Uploads only the files Autessa doesn't have, shows the diff, asks, applies, and waits. It refuses changes that widen access unless you pass `--allow-widen`, changes that cost money unless you pass `--allow-purchase`, changes that take over an existing resource unless you pass `--adopt`, and changes that delete columns unless you pass `--allow-destructive`. `--yes` skips the question; `--prune` deletes resources you removed. |
| `autessa-cdk rollback --stage X [--to <id>]` | Goes back to the last good deployment, or a given one. |
| `autessa-cdk remove --stage X` | Removes the whole project from a stage. See [Remove a project](#remove-a-project). |
| `autessa-cdk deployments --stage X` | Lists past deployments. |
| `autessa-cdk pull --stage X [--resources a,b]` | Writes the tenant's resources to `autessa.yaml` and downloads tool sources. `--resources` takes logical ids or kinds (`tables`, `tools`, ...), and what they depend on comes too. An agent's firewall config comes back as `firewall` on the agent, and the company's external agents and Company Firewall Settings under `externalAgents` and `companyFirewallSettings`, so the file deploys back unchanged. |
| `autessa-cdk publish --stage X` | Publishes what the stage has deployed to the Marketplace, as the listing in `autessa.listing.yaml`. See [Publish to the Marketplace](#publish-to-the-marketplace). |
| `autessa-cdk init agent <name>` | Writes a new project in `<name>/`: one `Agent` with its firewall config, one `Tool` (`tools/lookup.as`), a `dev` stage, offline tests and a README. It never overwrites a file. |
| `autessa-cdk test [--before-deploy]` | Runs `tests/**/*.test.yaml` on your machine, with no account. `--before-deploy` runs the offline checks instead. See [Test locally](#test-locally). |
| `autessa-cdk dev` | Serves the project's apps locally with sample data. |
| `autessa-cdk chat <AgentLogicalId>` | Talks to a project agent on your machine. Autessa answers each turn as it would for the deployed agent, with `AUTESSA_API_KEY` (a developer key made by a company admin, such as the free key if you signed up yourself, or an API key with the "Run agents locally" permission); its tools run in the local runner and each tool call is printed. `--as-user <email>` sets the app user the agent sees; `--stub` uses stubbed replies; `-m "text"` sends a message without prompting. `--stage <name>` chats with it in that stage's tenant instead, with the stage's deploy key. |

Exit codes (the same in every language):

| Code | Meaning |
|---|---|
| 0 | Done. |
| 1 | Error: a request failed, a test failed, or the deployment FAILED. |
| 2 | Usage: the command line is wrong. |
| 3 | Refused: a change widens access (`deploy` without `--allow-widen`, or `diff --fail-on-widen`). |
| 4 | Refused: a change costs money (`deploy` without `--allow-purchase`). |
| 5 | Refused: a change takes over an existing resource (`deploy` without `--adopt`). |
| 6 | Refused: a change deletes data (`deploy` without `--allow-destructive`). |
| 7 | Refused: the offline checks found a problem (`test --before-deploy`, or `deploy` without `--skip-checks`). |

When several refusals apply, the lowest code wins.

A purchase shows up in the diff like this:

```
  + create  PhoneNumber      OrderLine
  $ WILL PURCHASE  PhoneNumber      OrderLine  WILL PURCHASE a +1 (415) number
...
1 to create, 0 to update, 0 to delete, 0 access change(s), 1 change WILL PURCHASE.
WILL PURCHASE: these changes cost money. deploy needs --allow-purchase:
  - PhoneNumber OrderLine: WILL PURCHASE a +1 (415) number
```

Deploys are safe to re-run: the same project and stage always send the same idempotency key.

Each deploy and rollback tells Autessa where it came from, for the tenant's Deployments page: `CLI`, or
`GITHUB_ACTION` inside a GitHub Actions run, with the repo, ref, commit, actor and a link to the run. Only
names and links are sent, never a secret. From your own code, `DeployClient(source="API")`.

`deploy` runs the offline checks first and exits 7 on a problem.

## Publish to the Marketplace

`autessa-cdk publish --stage prod` publishes what `prod` has deployed as a version of your company's Marketplace
listing. The listing is created the first time, then gets a new version each time. It needs the stage's deploy key
with "Publish to Marketplace" (`MARKETPLACE_PUBLISH`), and takes one stage, not a fanout group.

The listing is `autessa.listing.yaml` (or `.yml`) in the project folder:

```yaml
slug: order-desk          # required: 3 to 100 lowercase letters, digits and dashes
name: Order desk
description: Answers order questions by chat and phone.
longDescription: |
  ...
tags: [orders, support]
thumbnail: https://img.example.com/cover.png   # or a key from `autessa marketplace upload-listing-image`
screenshots: [https://img.example.com/1.png]
audience: PUBLIC          # PUBLIC (default), ORGANIZATION or PARTNER_CLIENTS
```

| Flag | What it does |
|---|---|
| `--listing-version 1.2.0` | The version (default 1.0.0, then the next patch). A version the listing already has changes nothing. |
| `--changelog <text>` | What changed in this version. |
| `--release draft\|company\|review` | `draft` (default) is private to your company's listing editors, `company` shows it to your company, and `review` submits it: public listings wait for Autessa's review. |
| `--notes <text>` | With `--release review`: notes for the reviewers. |
| `--json` | Print the result as JSON. |

A missing or wrong listing file, a fanout group, or a version that doesn't look like `1.2.0` is refused before
anything is sent (exit 1). From code: `publish(".", stage="prod", version="1.2.0", release="review")` returns the
stage and a `PublishResponse` (`slug`, `version`, `created`, `unchanged`, `release`, `review_status`, `warnings`, ...).

## Existing resources and dropped columns

The first deploy to a tenant may find a table, tool, agent or app already there under a project name. `diff` marks it **ADOPT**, and `deploy` stops until you pass `--adopt`: the project's version then replaces it, and the stage owns it from then on.

`diff` compares each table with what is in the tenant now:

- A column you added is added, an index you turn on or off is applied, and a select option you add is added.
- A column you dropped is marked **DELETES DATA**, and `deploy` stops until you pass `--allow-destructive`. A column the project never declared (added by hand, or on an adopted table) is left alone, and `diff` names it.
- A change Autessa can't make in place, such as a new column type, unmasking a column or turning on word search for an existing column, stops the preview with what to do instead.
- Masking an existing column is a normal change: the deploy seals its values in the background.

```
  ~ update  tables           Notes  (-column old (deletes its data), +column fresh)
  # DELETES DATA  tables           Notes  -column old (deletes its data)
```

A resource changed in the tenant since the last deploy shows `edited in the tenant` in `diff`, and the deploy replaces those edits with the project's version.

## Remove a project

`autessa-cdk remove --stage X` takes the whole project out of a stage. It shows every step first, in the order it
runs, each table with its row count and anything that deletes data marked **DELETES DATA**, then asks you to type
the project's name. What the project adopted is released, not deleted. The removal runs exactly as previewed, and
you can follow it like a deploy.

| Flag | What it does |
|---|---|
| `--preview` | Only show what would be removed. |
| `--confirm <project>` | The project's name, for pipelines that can't answer the prompt. |
| `--revoke-deploy-keys` | Also revoke the deploy keys that deploy only this project. |
| `--project <name>` | Remove another project than the one in `--dir`. |
| `--no-wait`, `--timeout` | As for `deploy`. |

From code: `client.remove_preview(project, stage)` returns a `RemovePreview` (`steps`, `fingerprint`,
`deletes_data`, `warnings`, ...), and `client.remove(project, stage, confirm=project, fingerprint=preview.fingerprint)`
starts the removal. The deploy key needs "Deploy".

## References in scripts and apps

A tool's source and an app's files can't hold an id you don't know yet. Write `{{ref:<logical id>}}` there, and the deploy fills in the tenant id once everything exists, so tools can call each other in a circle. In code, `tool.id_ref` gives you the token.

```js
// tools/escalate.as
const LOOKUP_TOOL_ID = "{{ref:LookupOrder}}";
```

A reference can name a table, tool, agent, external agent (its `firewallId`), manager, schedule, webhook, MCP server, work queue or app in the project. `build` refuses any other name and says which file has it. `diff` still compares the tokens, so a new id somewhere else is not a change to your source.

## From Python

```python
from autessa.cdk import DeployClient, format_diff, build

result = build(".")
client = DeployClient()                      # reads AUTESSA_DEPLOY_KEY
client.sync_files(result.files)              # tool sources are read by hash
preview = client.preview(result.manifest, "dev", variables={"model": "small"})
print(format_diff(preview, stage="dev"))
client.deploy(result.manifest, "dev", variables={"model": "small"})   # allow_widen=True to widen access
# A deploy that buys a phone number needs both the stage setting and the explicit allow:
client.deploy(result.manifest, "dev", allow_phone_purchase=True, allow_purchase=True)
```

`deploy` raises `WidensAccessError` or `PurchaseNotAllowedError` (each with `.preview` and `.count`)
before anything is applied.
