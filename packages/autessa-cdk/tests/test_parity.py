# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""The same project gives the same manifest here as in the Java and JavaScript SDKs.

The inputs and the expected JSON follow the Java SDK's ManifestParityTest, AutomationTest and PermissionsTest.
"""

import pytest

from autessa.cdk import Agent, ConstructError, Project, build


def manifest(p: Project, root) -> dict:
    return build(root, skip_build=True, fragment=p.to_fragment()).manifest


# -- managers ----------------------------------------------------------------


def test_manager_payload_names_its_agents(tmp_path):
    p = Project("support-desk")
    agent = Agent(p, "SupportAgent", instructions="Help.")
    from autessa.cdk import Manager

    Manager(p, "Desk", agents=[agent])
    assert manifest(p, tmp_path)["resources"]["managers"] == [{
        "logicalId": "Desk",
        "manager": {"name": "Desk", "managerType": "SIMPLE", "agents": [{"agentId": "SupportAgent"}]},
        "agentRefs": ["SupportAgent"],
    }]


def test_manager_settings(tmp_path):
    from autessa.cdk import Manager

    p = Project("desk")
    a = Agent(p, "A", instructions="Help.")
    Manager(p, "M", name="Front desk", instructions="Route it.", config={"maxIterations": 5}, agents=[a])
    mgr = manifest(p, tmp_path)["resources"]["managers"][0]["manager"]
    assert mgr["name"] == "Front desk"
    assert mgr["instructions"] == "Route it."
    assert mgr["maxIterations"] == 5
    with pytest.raises(ConstructError, match="at least one agent"):
        Manager(Project("bad"), "Empty", agents=[])


# -- triggers ----------------------------------------------------------------


def test_triggers_deploy_in_their_tables_schema(tmp_path):
    from autessa.cdk import Column, Manager, Table, Tool, Trigger

    p = Project("trig")
    faq = Table(p, "Faq", columns=[Column("question", "SHORT_TEXT")])
    lookup = Tool(p, "LookupOrder", config={"toolConfig": {"toolType": "API_CALL", "config": {}}})
    a = Agent(p, "A", instructions="Help.")
    mgr = Manager(p, "M", agents=[a])
    Trigger(p, "OnNewFaq", table=faq, trigger_type="ROW_INSERTED", invoke_tool=lookup)
    Trigger(p, "ToAgent", table=faq, trigger_type="row_updated", invoke_agent=a, action_config={"continueOnError": False},
            priority=2)
    Trigger(p, "ToManager", table=faq, trigger_type="ROW_CHANGED", invoke_manager=mgr,
            action_config={"managerExecutionRequest": {"input": []}}, enabled=False)
    Trigger(p, "Stamp", table=faq, condition={"event": "UPDATE", "columns": ["question"]},
            update_db={"setColumns": {"question": "x"}})
    m = manifest(p, tmp_path)
    t = m["resources"]["tables"][0]
    assert t["triggerRefs"] == ["OnNewFaq", "ToAgent", "ToManager", "Stamp"]
    triggers = t["schema"]["dbTriggers"]
    # The same id the other SDKs give the same logical id, so a project moved between them updates in place.
    assert triggers[0] == {
        "triggerId": "65cc809c-e812-537d-a240-e0614ab5deb9", "triggerName": "OnNewFaq", "triggerType": "INVOKE_TOOL",
        "condition": {"event": "INSERT"}, "enabled": True,
        "invokeToolActionConfig": {"toolExecutionRequest": {"toolId": "LookupOrder"}},
    }
    assert triggers[1]["triggerId"] == "d67edb1a-789b-53e6-a331-e6e814f807cf"
    assert triggers[1]["invokeAgentActionConfig"] == {"continueOnError": False, "agentExecutionRequest": {"agentId": "A"}}
    assert triggers[1]["condition"]["event"] == "UPDATE"
    assert triggers[1]["priority"] == 2
    assert triggers[2]["invokeManagerActionConfig"] == {"managerExecutionRequest": {"input": [], "managerId": "M"}}
    assert triggers[2]["condition"]["event"] == "ANY"
    assert triggers[2]["enabled"] is False
    assert triggers[3]["triggerType"] == "UPDATE_AUTESSADB"
    assert triggers[3]["condition"]["columns"] == ["question"]
    assert triggers[3]["updateDbActionConfig"] == {"setColumns": {"question": "x"}}
    assert "triggers" not in m["resources"], "triggers are not a resource list of their own"


def test_trigger_needs_a_table_an_event_and_one_action():
    from autessa.cdk import Column, Table, Tool, Trigger

    p = Project("bad")
    t = Table(p, "T", columns=[Column("a", "SHORT_TEXT")])
    tool = Tool(p, "x", config={"toolConfig": {"toolType": "API_CALL"}})
    with pytest.raises(ConstructError, match="exactly one action"):
        Trigger(p, "Two", table=t, trigger_type="ROW_INSERTED", invoke_tool=tool, update_db={})
    with pytest.raises(ConstructError, match="needs a table"):
        Trigger(p, "NoTable", table=None, trigger_type="ROW_INSERTED", update_db={})
    with pytest.raises(ConstructError, match="trigger_type"):
        Trigger(p, "NoEvent", table=t, update_db={})


# -- tables ------------------------------------------------------------------


def test_table_schema_as_the_other_sdks_write_it(tmp_path):
    from autessa.cdk import Column, Table

    p = Project("support-desk")
    Table(p, "Faq", columns=[
        Column("question", "SHORT_TEXT", comment="What people ask"),
        Column("answer", "LONG_TEXT", indexed=True),
        Column("ownerEmail", "SHORT_TEXT", masked=True, sensitive=True),
    ], vectorize=["answer"], knowledge_base=True, tags=["hr"], append_only=True)
    schema = manifest(p, tmp_path)["resources"]["tables"][0]["schema"]
    assert schema == {
        "tableName": "Faq", "dbType": "KNOWLEDGE_BASE",
        "columnDefinitions": [
            {"columnName": "question", "columnType": "SHORT_TEXT", "columnComment": "What people ask"},
            {"columnName": "answer", "columnType": "LONG_TEXT", "indexed": True, "vectorizeField": True},
            {"columnName": "ownerEmail", "columnType": "SHORT_TEXT", "masked": True, "sensitive": True},
        ],
        "tags": ["hr"], "appendOnly": True,
    }


def test_sensitive_alone_does_not_mask(tmp_path):
    from autessa.cdk import Column, Table

    p = Project("s")
    Table(p, "T", columns=[Column("note", "SHORT_TEXT", sensitive=True)])
    col = manifest(p, tmp_path)["resources"]["tables"][0]["schema"]["columnDefinitions"][0]
    assert col == {"columnName": "note", "columnType": "SHORT_TEXT", "sensitive": True}


def test_column_defaults_are_the_platforms_typed_values(tmp_path):
    from autessa.cdk import Column, Table

    p = Project("g")
    Table(p, "T", columns=[
        Column("a", "INTEGER", default=3, nullable=False),
        Column("b", "FLOAT", default="1.5"),
        Column("c", "BOOLEAN", default=True),
        Column("d", "MULTI_SELECT", options=["x", "y"], default=["x"]),
        Column("e", "SHORT_TEXT", default="new"),
        Column("f", "SHORT_TEXT", default={"columnType": "SHORT_TEXT", "variableValue": "{{x}}"}),
    ])
    cols = manifest(p, tmp_path)["resources"]["tables"][0]["schema"]["columnDefinitions"]
    assert cols[0] == {"columnName": "a", "columnType": "INTEGER", "required": True,
                       "defaultValue": {"columnType": "INTEGER", "integerValue": 3}}
    assert cols[1]["defaultValue"]["floatValue"] == 1.5
    assert cols[2]["defaultValue"]["booleanValue"] is True
    assert cols[3]["defaultValue"]["multiSelectValue"] == ["x"]
    assert cols[4]["defaultValue"]["textValue"] == "new"
    assert cols[5]["defaultValue"]["variableValue"] == "{{x}}", "a typed value is kept as it is"

    bad = Project("bad")
    with pytest.raises(ConstructError, match="not a number"):
        Table(bad, "T", columns=[Column("n", "INTEGER", default="many")])
    with pytest.raises(ConstructError, match="vectorize"):
        Table(bad, "V", columns=[Column("a", "SHORT_TEXT")], vectorize=["b"])
    with pytest.raises(ConstructError, match="two columns"):
        Table(bad, "D", columns=[Column("a", "SHORT_TEXT"), Column("a", "LONG_TEXT")])


# -- permissions -------------------------------------------------------------


def _staff(p):
    from autessa.cdk import Column, Table

    return Table(p, "Staff", columns=[
        Column("ownerEmail", "SHORT_TEXT"), Column("salary", "INTEGER"),
        Column("ssn", "SHORT_TEXT"), Column("status", "SHORT_TEXT"),
    ])


def test_row_level_security_writes_column_rules_and_write_checks(tmp_path):
    from autessa.cdk import Role, RowLevelSecurity

    p = Project("hr")
    readers = Role(p, "Readers", permissions=["STAFF_READ"])
    editors = Role(p, "Editors")
    managers = Role(p, "Managers")
    own = {"column": "ownerEmail", "equals": "{{principal.email}}"}
    staff = _staff(p)
    RowLevelSecurity(p, "Staff-read", table=staff, operations=["READ"], predicate=own, roles=[readers],
                     hide=["salary"], mask={"ssn": "LAST_FOUR"})
    RowLevelSecurity(p, "Staff-edit", table=staff, operations=["READ", "WRITE"], predicate=own, roles=[editors],
                     read_only=["status", "created_at"])
    RowLevelSecurity(p, "Staff-approve", table=staff, operations=["READ", "WRITE"], predicate={}, roles=[managers],
                     write_predicate={"column": "status", "equals": "PENDING"},
                     column_rules={"salary": {"visibility": "VISIBLE", "writable": True}})
    rls = manifest(p, tmp_path)["permissions"]["rowLevelSecurity"]
    assert rls[0] == {
        "table": "Staff", "role": "Readers", "rowPredicate": {"column": "ownerEmail", "equals": "{{principal.email}}"},
        "columnRules": [{"columnName": "salary", "visibility": "HIDDEN"},
                        {"columnName": "ssn", "visibility": "MASKED", "maskStrategy": "LAST_FOUR"}],
    }
    assert "writeCheck" not in rls[0], "read-only leaves writeCheck out, as the other SDKs do"
    assert rls[1]["columnRules"] == [{"columnName": "status", "writable": False}, {"columnName": "created_at", "writable": False}]
    assert rls[1]["writeCheck"] == "SAME_AS_READ"
    assert rls[2]["writeCheck"] == "CUSTOM"
    assert rls[2]["writePredicate"]["equals"] == "PENDING"
    assert rls[2]["rowPredicate"] == {}
    assert rls[2]["columnRules"] == [{"columnName": "salary", "visibility": "VISIBLE", "writable": True}]


def test_row_level_security_refusals():
    from autessa.cdk import Role, RowLevelSecurity

    p = Project("hr")
    r = Role(p, "R")
    t = _staff(p)
    with pytest.raises(ConstructError, match="at least one role"):
        RowLevelSecurity(p, "none", table=t, operations=["READ"], predicate={})
    with pytest.raises(ConstructError, match="WRITE or DELETE"):
        RowLevelSecurity(p, "readOnlyCustom", table=t, operations=["READ"], predicate={}, roles=[r], write_predicate={})
    RowLevelSecurity(p, "one", table=t, operations=["READ"], predicate={}, roles=[r])
    with pytest.raises(ConstructError, match="two row-level security policies"):
        RowLevelSecurity(p, "two", table=t, operations=["READ"], predicate={}, roles=[r])
    q = Project("hr")
    with pytest.raises(ConstructError, match="not a column"):
        RowLevelSecurity(q, "typo", table=_staff(q), operations=["READ"], predicate={}, roles=[Role(q, "R")], hide=["salry"])
    # A table named by its logical id is checked when the project is written out.
    s = Project("hr")
    RowLevelSecurity(s, "later", table="Staff", operations=["READ"], roles=[Role(s, "R")], hide=["salry"])
    _staff(s)
    with pytest.raises(ConstructError, match="not a column"):
        s.to_fragment()


def test_roles_take_a_description_and_assignments(tmp_path):
    from autessa.cdk import Grant, Role, company, company_role, group, member

    p = Project("hr", tags=["people", "internal"])
    owner = p.variable("ownerEmail")
    t = _staff(p)
    Role(p, "Reviewers", name="Reviewers", description="Reads every record", permissions=["STAFF_READ"],
         assignments=[company_role("Support team"), group("Reviewers"), member(owner), company()])
    Grant(p, "Everyone", principal=company(), resource=t, level="VIEW")
    m = manifest(p, tmp_path)
    assert m["permissions"]["roles"][0] == {
        "logicalId": "Reviewers", "name": "Reviewers", "description": "Reads every record",
        "assignments": [{"type": "ROLE", "name": "Support team"}, {"type": "TEAM", "name": "Reviewers"},
                        {"type": "USER", "email": "{{ownerEmail}}"}, {"type": "COMPANY"}],
        "permissions": ["STAFF_READ"],
    }
    assert m["permissions"]["grants"][0] == {"resource": "Staff", "principal": {"type": "COMPANY"}, "level": "VIEW"}
    assert m["metadata"]["tags"] == ["people", "internal"]
    with pytest.raises(ConstructError, match="assignment"):
        Role(p, "Bad", assignments=["Support team"])  # type: ignore[list-item]


# -- apps --------------------------------------------------------------------


def test_apps_are_published_unless_the_project_says_not(tmp_path):
    import hashlib

    from autessa.cdk import App

    (tmp_path / "apps/portal").mkdir(parents=True)
    page = b"<!doctype html><title>Portal</title>"
    (tmp_path / "apps/portal/index.html").write_bytes(page)
    p = Project("apps")
    App(p, "Portal", dir="apps/portal")
    App(p, "Draft", dir="apps/portal", description="Not live yet", publish=False, delete_missing_files=False)
    apps = manifest(p, tmp_path)["apps"]
    assert apps[0] == {
        "logicalId": "Portal", "name": "Portal", "publish": True,
        "files": [{"path": "index.html", "hash": "sha256:" + hashlib.sha256(page).hexdigest(), "size": 36}],
    }
    assert "deleteMissingFiles" not in apps[0], "left out: the platform deletes missing files by default"
    assert apps[1]["publish"] is False
    assert apps[1]["deleteMissingFiles"] is False
    assert apps[1]["description"] == "Not live yet"

    # autessa.yaml apps are published by default too.
    (tmp_path / "autessa.yaml").write_text(
        "project: apps\napps:\n  - logicalId: Portal\n    name: Portal\n    dir: apps/portal\n"
        "  - logicalId: Kept\n    name: Kept\n    dir: apps/portal\n    publish: false\n",
        encoding="utf-8",
    )
    from_yaml = build(tmp_path, skip_build=True).manifest["apps"]
    assert from_yaml[0]["publish"] is True
    assert from_yaml[1]["publish"] is False


# -- automation and connections ----------------------------------------------


def test_manager_mcp_server_schedule_and_webhook(tmp_path):
    from autessa.cdk import Manager, McpServer, ScheduledEvent, SecretRef, Webhook

    p = Project("support-desk")
    secret = SecretRef(p, "CrmToken", name="crm-api-token")
    mcp = McpServer(p, "Docs", url="https://mcp.example.test", auth_type="BEARER_TOKEN", auth_secret=secret)
    agent = Agent(p, "SupportAgent", instructions="Help.", mcp_server=mcp)
    desk = Manager(p, "Desk", agents=[agent])
    ScheduledEvent(p, "Nightly", target=desk, config={"cron": "0 2 * * *", "timeZone": "UTC"})
    Webhook(p, "Inbound", target=agent)
    r = manifest(p, tmp_path)["resources"]
    assert r["mcpServers"] == [{
        "logicalId": "Docs", "name": "Docs", "mcpServerUrl": "https://mcp.example.test", "authType": "BEARER_TOKEN",
        "authSecretRef": "CrmToken",
    }]
    assert r["agents"][0]["mcpServerRef"] == "Docs"
    # The platform picks the MCP agent type itself for an agent bound to a server.
    assert "agentType" not in r["agents"][0]["agent"]
    assert r["managers"] == [{
        "logicalId": "Desk", "manager": {"name": "Desk", "managerType": "SIMPLE", "agents": [{"agentId": "SupportAgent"}]},
        "agentRefs": ["SupportAgent"],
    }]
    assert r["scheduledEvents"] == [{"logicalId": "Nightly", "config": {"cron": "0 2 * * *", "timeZone": "UTC"}, "targetRef": "Desk"}]
    assert r["webhooks"] == [{"logicalId": "Inbound", "config": {}, "targetRef": "SupportAgent"}]


def test_refuses_what_a_deploy_would():
    from autessa.cdk import McpServer, ScheduledEvent, Tool, Webhook

    p = Project("bad")
    t = Tool(p, "t", config={"toolConfig": {"toolType": "API_CALL"}})
    with pytest.raises(ConstructError, match="needs a target"):
        ScheduledEvent(p, "NoTarget", target=None, config={"cron": "0 2 * * *"})
    with pytest.raises(ConstructError, match="needs a schedule"):
        ScheduledEvent(p, "NoSchedule", target=t, config={})
    with pytest.raises(ConstructError, match="needs a target"):
        Webhook(p, "NoTarget", target=None)
    with pytest.raises(ConstructError, match="https://"):
        McpServer(p, "m", url="ftp://x")
    with pytest.raises(ConstructError, match="needs a url"):
        McpServer(p, "NoUrl", url="")
    with pytest.raises(ConstructError, match="auth_type"):
        McpServer(p, "BadAuth", url="https://x", auth_type="PASSWORD")  # type: ignore[arg-type]


def test_tools_name_the_companys_connections(tmp_path):
    from autessa.cdk import ExternalConnector, Tool

    p = Project("mail")
    inbox = ExternalConnector(p, "Inbox", connector_type="gmail", connector_name="Support inbox")
    ExternalConnector(p, "Crm", connector_type="HUBSPOT")
    # A connector by its logical id works as well as the construct.
    Tool(p, "ReadMail", config={"toolConfig": {"toolType": "API_CALL", "config": {}}}, connectors=[inbox, "Crm"])
    m = manifest(p, tmp_path)
    assert m["resources"]["externalConnectors"] == [
        {"logicalId": "Inbox", "connectorName": "Support inbox", "connectorType": "GMAIL"},
        {"logicalId": "Crm", "connectorType": "HUBSPOT"},
    ]
    assert m["resources"]["tools"][0]["connectorRefs"] == ["Inbox", "Crm"]
    none = Project("none")
    Tool(none, "Plain", config={"toolConfig": {"toolType": "API_CALL", "config": {}}})
    assert "connectorRefs" not in manifest(none, tmp_path)["resources"]["tools"][0]

    with pytest.raises(ConstructError, match="not a connector type"):
        ExternalConnector(Project("x"), "c", connector_type="not a type")
    with pytest.raises(ConstructError, match="needs a connector_type"):
        ExternalConnector(Project("x"), "NoType", connector_type="")


# -- resourceDependencies ------------------------------------------------------


def test_resource_dependencies_order_the_deploy(tmp_path):
    from autessa.cdk import (
        BuildError, Column, FirewallPolicy, Grant, Manager, McpServer, PhoneNumber, Role, RowLevelSecurity,
        ScheduledEvent, SecretRef, Table, Tool, Trigger, Webhook, company_role,
    )

    (tmp_path / "tools").mkdir()
    (tmp_path / "tools/lookup-order.as").write_text("return 1;", encoding="utf-8")
    p = Project("support-desk")
    secret = SecretRef(p, "CrmToken", name="crm-api-token")
    support = Role(p, "SupportTeam", name="Support team", permissions=["TABLE_READ"])
    faq = Table(p, "Faq", columns=[Column("question", "SHORT_TEXT"), Column("ownerEmail", "SHORT_TEXT")])
    RowLevelSecurity(p, "Faq-ownRows", table=faq, operations=["READ", "WRITE"],
                     predicate={"column": "ownerEmail", "equals": "{{principal.email}}"}, roles=[support])
    lookup = Tool(p, "LookupOrder", source="tools/lookup-order.as", secrets=[secret])
    mcp = McpServer(p, "Docs", url="https://mcp.example.test", auth_secret=secret)
    strict = FirewallPolicy(p, "Strict", policy={"mode": "ENFORCE"})
    agent = Agent(p, "SupportAgent", instructions="Help.", tools=[lookup], table=faq, mcp_server=mcp, firewall=strict)
    desk = Manager(p, "Desk", agents=[agent])
    Trigger(p, "OnNewFaq", table=faq, trigger_type="ROW_INSERTED", invoke_tool=lookup)
    ScheduledEvent(p, "Nightly", target=desk, config={"cron": "0 2 * * *"})
    Webhook(p, "Inbound", target=agent)
    PhoneNumber(p, "MainLine", area_code="206", agent=agent)
    Grant(p, "SupportCanEditFaq", principal=company_role("Support team"), resource=faq, level="EDIT")
    deps = manifest(p, tmp_path)["resourceDependencies"]
    # The same edges, in the same order, as the Java and JavaScript SDKs write for this project.
    assert list(deps.items()) == [
        ("Faq", ["SupportTeam"]), ("LookupOrder", ["CrmToken"]), ("Docs", ["CrmToken"]),
        ("SupportAgent", ["LookupOrder", "Docs", "Faq", "Strict"]), ("Desk", ["SupportAgent"]), ("Nightly", ["Desk"]),
        ("Inbound", ["SupportAgent"]), ("MainLine", ["SupportAgent"]),
    ]
    assert "OnNewFaq" not in deps, "the deploy applies triggers with their table"
    assert "SupportCanEditFaq" not in deps, "nor grants"

    lost = Project("lost")
    Tool(lost, "T", config={"toolConfig": {"toolType": "API_CALL"}}, secrets=["Missing"])
    with pytest.raises(BuildError, match="not in the project"):
        manifest(lost, tmp_path)


def test_dependencies_of_apps_phones_and_foreign_keys(tmp_path):
    from autessa.cdk import App, BuildError, Column, PhoneNumber, SecretRef, Table, Tool, Trigger

    p = Project("phones")
    auth = SecretRef(p, "WsAuth", name="ws-auth-token")
    PhoneNumber(p, "Sales", number="+12065550100",
                external_agent={"url": "wss://agent.example.test/ws", "mode": "AUDIO", "auth_secret": auth})
    assert manifest(p, tmp_path)["resourceDependencies"] == {"Sales": ["WsAuth"]}

    (tmp_path / "apps/portal").mkdir(parents=True)
    (tmp_path / "apps/portal/index.html").write_text("<!doctype html>", encoding="utf-8")
    fk = Project("fk")
    requests = Table(fk, "Requests", columns=[Column("title", "SHORT_TEXT")])
    Table(fk, "Documents", columns=[Column("request_ref", "INTEGER", references=requests)])
    helper = Agent(fk, "Helper", instructions="Help.")
    App(fk, "Portal", dir="apps/portal", agents=[helper], tables=[requests],
        auth={"mode": "PUBLIC", "public_slug": "portal"}, grants={"tables": [{"table": requests, "operations": ["READ"]}]})
    m = manifest(fk, tmp_path)
    assert m["resourceDependencies"]["Documents"] == ["Requests"]
    # An app's agents, tools and tables order the deploy.
    assert m["resourceDependencies"]["Portal"] == ["Helper", "Requests"]

    dangling = Project("dangling")
    Table(dangling, "Docs", columns=[Column("x", "INTEGER", references="Missing")])
    with pytest.raises(BuildError, match="not in the project"):
        manifest(dangling, tmp_path)
    elsewhere = Project("elsewhere")
    t = Table(elsewhere, "T", columns=[Column("a", "SHORT_TEXT")])
    Trigger(elsewhere, "Run", table=t, trigger_type="ROW_INSERTED", invoke_tool="Gone")
    with pytest.raises(BuildError, match="runs 'Gone'"):
        manifest(elsewhere, tmp_path)

    none = Project("none")
    Table(none, "T", columns=[Column("a", "SHORT_TEXT")])
    assert "resourceDependencies" not in manifest(none, tmp_path)


# -- agents and key scopes ----------------------------------------------------


def test_agent_greeting_voice_and_max_iterations(tmp_path):
    from autessa.cdk import ApiKeyScope

    p = Project("a")
    Agent(p, "Caller", instructions="Help.", greeting="Hi!", voice="alloy", max_iterations=4)
    Agent(p, "Bare")
    ApiKeyScope(p, "Keys", grants=[{"resource": "Caller"}, {"resource": "Caller", "level": "VIEW"}])
    m = manifest(p, tmp_path)
    caller, bare = m["resources"]["agents"]
    assert caller["agent"] == {"name": "Caller", "agentInstructions": "Help.", "greeting": "Hi!", "voice": "alloy",
                               "maxIterations": 4, "agentType": "SIMPLE"}
    # The name is in the agent's settings even when it has no others, as the other SDKs write it.
    assert bare == {"logicalId": "Bare", "agent": {"name": "Bare"}}
    assert m["permissions"]["apiKeyScopes"] == [{"logicalId": "Keys", "keyName": "Keys", "resources": ["Caller"]}]
    with pytest.raises(ConstructError, match="max_iterations"):
        Agent(p, "Zero", max_iterations=0)


def test_harness_finds_an_agent_by_the_name_in_its_settings():
    from autessa.cdk.harness import _agent_name

    assert _agent_name({"logicalId": "A", "agent": {"name": "Front desk"}}) == "Front desk"
    assert _agent_name({"logicalId": "A", "name": "Older"}) == "Older"
    assert _agent_name({"logicalId": "A"}) == "A"


def test_tools_still_take_bare_connector_ids(tmp_path):
    from autessa.cdk import Tool

    p = Project("mail")
    Tool(p, "ReadMail", config={"toolConfig": {"toolType": "API_CALL", "config": {}}}, connectors=["Inbox"])
    assert manifest(p, tmp_path)["resources"]["tools"][0]["connectorRefs"] == ["Inbox"]


def test_a_hashed_source_replaces_a_pulled_source_hash(tmp_path):
    import hashlib

    (tmp_path / "types").mkdir()
    (tmp_path / "types/order.as").write_text("type Order = { id: string }", encoding="utf-8")
    digest = "sha256:" + hashlib.sha256(b"type Order = { id: string }").hexdigest()
    stale = "sha256:" + "0" * 64
    (tmp_path / "autessa.yaml").write_text(
        f"project: types\nresources:\n  types:\n    - logicalId: Order\n      source: types/order.as\n"
        f"      sourceHash: '{stale}'\n    - logicalId: Stored\n      sourceHash: '{stale}'\n",
        encoding="utf-8",
    )
    types = build(tmp_path, skip_build=True).manifest["resources"]["types"]
    assert types[0]["source"] == {"path": "types/order.as", "hash": digest}
    assert "sourceHash" not in types[0]
    # With no source file, the hash names a file the platform already has: it is kept.
    assert types[1]["sourceHash"] == stale
