"""App keys, verify-before-use gates, saved payment method tools and the stage's tool limit."""

from __future__ import annotations

from pathlib import Path

import pytest
from autessa.cdk import (
    Alarm,
    AppKey,
    AuthGate,
    BuildError,
    BucketFeed,
    ChangeLog,
    Check,
    Column,
    ConstructError,
    Content,
    LiveCount,
    Metric,
    NotifyTarget,
    Project,
    Role,
    Table,
    Tool,
    UpgradeStep,
    UploadKeys,
    UploadTable,
    VerifyField,
    WorkQueue,
    before_deploy,
    charge_saved_method_tool,
    list_methods_tool,
    revoke_method_tool,
    save_method_link_tool,
    build,
)
from autessa.cdk.stages import StageError, load_stages

_API = {"toolConfig": {"toolType": "API_CALL", "config": {}}}
_FIELDS = [VerifyField("pin", "Key in your PIN", min_digits=6, max_digits=6)]


def _manifest(project: Project, root: Path) -> dict:
    return build(root, skip_build=True, fragment=project.to_fragment()).manifest


def _keys() -> tuple[Project, Table, Tool]:
    p = Project("keys")
    table = Table(p, "Assets", columns=[Column("title", "SHORT_TEXT")])
    return p, table, Tool(p, "GetLogo", config=_API)


def test_app_key_goes_in_resources_with_no_value(tmp_path: Path) -> None:
    p, table, tool = _keys()
    AppKey(p, "SiteKey", name="Site", secret_name="site-key", allowed_hosts=["api.autessa.com"], bound_tools=[tool],
           scopes=[{"ref": table, "operations": ["READ"]}], rate_limit_per_minute=60, rotation="r1")
    assert _manifest(p, tmp_path)["resources"]["appKeys"] == [{
        "logicalId": "SiteKey", "name": "Site", "secretName": "site-key", "allowedHosts": ["api.autessa.com"],
        "boundTools": ["GetLogo"], "scopes": [{"ref": "Assets", "operations": ["READ"]}], "rateLimitPerMinute": 60, "rotation": "r1",
    }]


def test_app_key_needs_all_its_bindings() -> None:
    p, table, tool = _keys()
    props = {"secret_name": "s", "allowed_hosts": ["h"], "bound_tools": [tool], "scopes": [{"ref": table, "operations": ["READ"]}]}
    for i, (field, empty) in enumerate([("secret_name", ""), ("allowed_hosts", []), ("bound_tools", []), ("scopes", [])]):
        with pytest.raises(ConstructError, match=field):
            AppKey(p, f"K{i}", **{**props, field: empty})


def _library() -> tuple[Project, Table]:
    p = Project("library")
    return p, Table(p, "Prompts", columns=[Column("prompt_key", "SHORT_TEXT"), Column("body", "LONG_TEXT")])


def test_work_queue_is_a_resource_a_tool_can_name(tmp_path: Path) -> None:
    p, _ = _library()
    queue = WorkQueue(p, "Reads", max_concurrency=5, stages=["read", "check"])
    Tool(p, "Send", config={"toolConfig": {"toolType": "API_CALL", "config": {"queueId": queue.id_ref}}})
    assert _manifest(p, tmp_path)["resources"]["workQueues"] == [
        {"logicalId": "Reads", "name": "Reads", "maxConcurrency": 5, "stages": ["read", "check"]}]
    with pytest.raises(ConstructError, match="1 or more"):
        WorkQueue(p, "Zero", max_concurrency=0)


def test_upgrade_steps_keep_their_order(tmp_path: Path) -> None:
    p, table = _library()
    tool = Tool(p, "Fill", config={"toolConfig": {"toolType": "API_CALL", "config": {}}})
    WorkQueue(p, "Reads", pause_for_upgrades=True)
    UpgradeStep(p, "ZFillFirst", tool=tool)
    UpgradeStep(p, "AIndexNext", tool=tool, background=True, new_tenants=True)
    resources = _manifest(p, tmp_path)["resources"]
    assert resources["workQueues"][0]["pauseForUpgrades"] is True
    assert resources["upgradeSteps"] == [
        {"logicalId": "ZFillFirst", "tool": "Fill"},
        {"logicalId": "AIndexNext", "tool": "Fill", "background": True, "newTenants": True}]
    UpgradeStep(p, "Wrong", tool=table)
    with pytest.raises(BuildError, match="not a project tool"):
        _manifest(p, tmp_path)


def test_large_tables_and_background_work(tmp_path: Path) -> None:
    p, table = _library()
    tool = Tool(p, "Take", config=_API)
    queue = WorkQueue(p, "Intake", workers="INTAKE")
    LiveCount(p, "Counts", table=table, columns=["prompt_key", {"column": "body", "only": []}])
    ChangeLog(p, "History", table=table, columns=["body"])
    BucketFeed(p, "Buckets", queue=queue, tool=tool, connection_tools=[tool], check_every_minutes=10)
    Check(p, "Stuck", queue=queue, tool=tool, every_seconds=20)
    UploadTable(p, "Files", table=table, queue=queue, tool=tool, upload_keys_only=True)
    r = _manifest(p, tmp_path)["resources"]
    assert r["workQueues"][0]["workers"] == "INTAKE"
    assert r["liveCounts"] == [
        {"logicalId": "Counts", "table": "Prompts", "columns": ["prompt_key", {"column": "body", "only": []}]}]
    assert r["changeLogs"] == [{"logicalId": "History", "table": "Prompts", "columns": ["body"]}]
    assert r["bucketFeeds"] == [
        {"logicalId": "Buckets", "queue": "Intake", "tool": "Take", "connectionTools": ["Take"], "checkEveryMinutes": 10}]
    assert r["checks"] == [{"logicalId": "Stuck", "queue": "Intake", "tool": "Take", "everySeconds": 20}]
    assert r["uploadTables"] == [
        {"logicalId": "Files", "table": "Prompts", "queue": "Intake", "tool": "Take", "uploadKeysOnly": True}]
    with pytest.raises(ConstructError, match="15 to 86400"):
        Check(p, "Fast", queue=queue, tool=tool, every_seconds=5)
    with pytest.raises(ConstructError, match="both queue and tool"):
        UploadTable(p, "Half", table=table, queue=queue)
    with pytest.raises(ConstructError, match="sets nothing"):
        UploadTable(p, "Nothing", table=table)
    UploadTable(p, "Again", table=table, upload_keys_only=True)
    Check(p, "Lost", queue=table, tool=tool, every_seconds=20)
    with pytest.raises(BuildError, match="(?s)not a project work queue.*two upload tables"):
        _manifest(p, tmp_path)


def test_a_role_for_the_people_in_a_table(tmp_path: Path) -> None:
    p = Project("team")
    columns = [Column("email", "SHORT_TEXT"), Column("role", "SHORT_TEXT")]
    members = {"emailColumn": "email", "where": [{"column": "role", "equals": "reviewer"}]}
    Role(p, "Reviewer", members={"table": Table(p, "Team", columns=columns, role_only=True), **members})
    permissions = _manifest(p, tmp_path)["permissions"]
    assert permissions["roleOnlyTables"] == ["Team"]
    assert permissions["roles"][0]["members"] == {"table": "Team", **members}
    Role(p, "Open", members={"table": Table(p, "OpenTeam", columns=columns), **members})
    with pytest.raises(BuildError, match="role_only=True"):
        _manifest(p, tmp_path)


def test_content_ships_its_file_by_hash(tmp_path: Path) -> None:
    (tmp_path / "prompts.json").write_text('[{"prompt_key":"a","body":"Read {{page}}"}]', encoding="utf-8")
    p, table = _library()
    Content(p, "Library", table=table, key="prompt_key", source="prompts.json", columns={"body": "UPDATE_UNLESS_EDITED"})
    m = _manifest(p, tmp_path)
    assert m["resources"]["content"] == [{
        "logicalId": "Library", "table": "Prompts", "key": "prompt_key", "columns": {"body": "UPDATE_UNLESS_EDITED"},
        "source": {"path": "prompts.json", "hash": m["files"][0]["hash"]},
    }]


def test_content_takes_rows_and_refuses_what_a_deploy_would(tmp_path: Path) -> None:
    p, table = _library()
    Content(p, "Inline", table=table, key="prompt_key", rows=[{"prompt_key": "a", "body": "Hi"}], policy="ADD")
    assert _manifest(p, tmp_path)["resources"]["content"][0]["rows"] == [{"prompt_key": "a", "body": "Hi"}]
    bad: list[tuple[dict, str]] = [({}, "exactly one"), ({"rows": [], "policy": "FORCE"}, "OFFER"),
                                   ({"rows": [], "columns": {"prompt_key": "ADD"}}, "never changes")]
    for i, (props, message) in enumerate(bad):
        with pytest.raises(ConstructError, match=message):
            Content(p, f"C{i}", table=table, key="prompt_key", **props)
    Content(p, "Ghosts", table="Ghost", key="prompt_key", rows=[])
    with pytest.raises(BuildError, match="Ghost"):
        _manifest(p, tmp_path)


def test_content_when_added_later_arrives_switched_off(tmp_path: Path) -> None:
    p = Project("rules")
    table = Table(p, "Rules", columns=[
        Column("code", "SHORT_TEXT"), Column("text", "LONG_TEXT"), Column("enabled", "BOOLEAN"), Column("review_state", "SHORT_TEXT"),
    ])
    rows = [{"code": "6c", "text": "Personal phones", "enabled": True}]
    Content(p, "RuleSet", table=table, key="code", rows=rows, columns={"enabled": "ADD"},
            when_added_later={"enabled": False, "review_state": "NEW"})
    assert _manifest(p, tmp_path)["resources"]["content"][0]["whenAddedLater"] == {"enabled": False, "review_state": "NEW"}
    bad: list[tuple[dict, str]] = [
        ({"when_added_later": [False]}, "whenAddedLater is an object"),
        ({"policy": "ADD", "when_added_later": {"code": "x"}}, 'can\'t set the key column "code"'),
        ({"when_added_later": {"enabled": False}},
         'whenAddedLater sets "enabled", whose policy is OFFER. A column the rows also have takes policy ADD'),
    ]
    for i, (props, message) in enumerate(bad):
        with pytest.raises(ConstructError, match=message):
            Content(p, f"C{i}", table=table, key="code", rows=rows, **props)
    # A column no row has needs no policy.
    Content(p, "D", table=table, key="code", rows=[{"code": "x"}], when_added_later={"review_state": "NEW"})


def test_app_key_scope_must_be_in_the_project(tmp_path: Path) -> None:
    p, _, tool = _keys()
    AppKey(p, "K", secret_name="s", allowed_hosts=["h"], bound_tools=[tool], scopes=[{"ref": "Ghost", "operations": ["READ"]}])
    with pytest.raises(Exception, match="Ghost"):
        _manifest(p, tmp_path)


def test_app_record_gate_names_the_verifier(tmp_path: Path) -> None:
    p = Project("gate")
    verifier = Tool(p, "CheckCaller", config=_API)
    gate = AuthGate(methods=["APP_RECORD"], verifier_tool=verifier, verify_fields=_FIELDS, subject_arg="accountRef",
                    verified_for_minutes=15)
    Tool(p, "GetBalance", config=_API, auth_gate=gate)
    tools = {t["logicalId"]: t for t in _manifest(p, tmp_path)["resources"]["tools"]}
    assert tools["GetBalance"]["tool"]["authGate"] == {
        "status": "ON", "methods": ["APP_RECORD"], "verifiedForMinutes": 15, "verifierToolId": "CheckCaller", "subjectArg": "accountRef",
        "verifyFields": [{"name": "pin", "prompt": "Key in your PIN", "minDigits": 6, "maxDigits": 6}],
    }


@pytest.mark.parametrize(
    ("gate", "why"),
    [
        (AuthGate(methods=["APP_RECORD"], verify_fields=_FIELDS), "verifier_tool"),
        (AuthGate(methods=["APP_RECORD"], verifier_tool="v"), "verify_fields"),
        (AuthGate(methods=["APP_RECORD"], verifier_tool="v", verify_fields=_FIELDS * 5), "at most 4 entries"),
        (AuthGate(methods=["APP_RECORD"], verifier_tool="v", verify_fields=[VerifyField("1x", "p")]), "name"),
        (AuthGate(methods=["APP_RECORD"], verifier_tool="v", verify_fields=[VerifyField("x", "p", 9, 3)]), "digits"),
        (AuthGate(methods=["AUTHENTICATOR_CODE"], subject_arg="x"), "subject_arg"),
        (AuthGate(methods=[]), "methods is empty"),
        (AuthGate(methods="PASSPHRASE"), "authGate.methods must be a list"),
        (AuthGate(methods=["SMS"]), "authGate.methods\\[0\\] must be AUTHENTICATOR_CODE, .*not \"SMS\""),
        (AuthGate(methods=["PASSPHRASE"]), "needs passphrase with PASSPHRASE"),
        (AuthGate(verified_for_minutes=2000), "authGate.verifiedForMinutes must be 1 to 1440"),
    ],
)
def test_gate_refuses_what_the_server_would(gate: AuthGate, why: str) -> None:
    with pytest.raises(ConstructError, match=why):
        Tool(Project("gate"), "T", config=_API, auth_gate=gate)


def test_a_tool_needs_a_source_or_a_type() -> None:
    with pytest.raises(ConstructError, match="source"):
        Tool(Project("x"), "T")


def test_saved_method_tools(tmp_path: Path) -> None:
    p = Project("pay")
    list_methods_tool(p, "List")
    revoke_method_tool(p, "Revoke")
    charge_saved_method_tool(p, "Charge", fixed={"connectorId": "V1StGXR8Z5"}, inputs=["description"], description="Charges one bill")
    save_method_link_tool(p, "Link", inputs=["customerEmail", "terms", "expiresInHours"])
    by = {t["logicalId"]: t["tool"] for t in _manifest(p, tmp_path)["resources"]["tools"]}
    assert by["List"]["toolConfig"] == {
        "toolType": "AUTESSA_PAYMENTS_LIST_METHODS", "config": {"connectorId": "@@{connectorId}", "customerId": "@@{customerId}"},
    }
    assert by["Revoke"]["toolConfig"]["toolType"] == "AUTESSA_PAYMENTS_REVOKE_METHOD"
    assert list(by["Revoke"]["arguments"]) == ["connectorId", "customerId", "methodId"]
    charge = by["Charge"]
    assert charge["toolConfig"]["toolType"] == "AUTESSA_PAYMENTS_CHARGE_SAVED_METHOD"
    assert charge["toolConfig"]["config"]["connectorId"] == "V1StGXR8Z5"
    assert "connectorId" not in charge["arguments"]
    assert charge["arguments"]["amountCents"] == {"description": "amountCents", "isRequired": True, "argumentSchema": {"type": "integer"}}
    assert charge["arguments"]["description"]["isRequired"] is False
    assert charge["description"] == "Charges one bill"
    assert by["Link"]["toolConfig"]["toolType"] == "AUTESSA_PAYMENTS_SAVE_METHOD_LINK"
    assert list(by["Link"]["arguments"]) == ["connectorId", "customerEmail", "terms", "expiresInHours"]


def test_saved_method_tools_refuse_what_they_do_not_have() -> None:
    p = Project("pay")
    with pytest.raises(ConstructError, match="not a AUTESSA_PAYMENTS_LIST_METHODS setting"):
        list_methods_tool(p, "A", inputs=["amountCents"])
    with pytest.raises(ConstructError, match="customerId or customerEmail"):
        save_method_link_tool(p, "B")


def _project(root: Path, stages: str, tools: int) -> Path:
    rows = "\n".join(f"    - {{ logicalId: T{i}, tool: {{ name: T{i}, toolConfig: {{ toolType: API_CALL, config: {{}} }} }} }}" for i in range(tools))
    (root / "autessa.yaml").write_text(f"schemaVersion: 2\nresources:\n  tools:\n{rows}\n", encoding="utf-8")
    (root / "autessa.stages.yaml").write_text(stages, encoding="utf-8")
    return root


def _codes(root: Path, stage: str, max_tools: int | None = None) -> list[str]:
    return [e["code"] for e in before_deploy(root, stage=stage, max_tools=max_tools).errors]


def test_the_stage_sets_the_tool_limit(tmp_path: Path) -> None:
    stages = "stages:\n  - { name: big, tenant: t1, limits: { maxTools: 300 } }\n  - { name: small, tenant: t2, limits: { maxTools: 200 } }\n  - { name: plain, tenant: t3 }\n"
    root = _project(tmp_path, stages, 250)
    assert "TOOL_LIMIT" not in _codes(root, "big")
    assert "TOOL_LIMIT" in _codes(root, "small")
    assert "TOOL_LIMIT" in _codes(root, "plain")
    assert "TOOL_LIMIT" not in _codes(root, "plain", 300)


def test_a_fanout_group_has_one_too(tmp_path: Path) -> None:
    root = _project(tmp_path, "fanout:\n  - { name: customers, tenants: [a, b], limits: { maxTools: 300 } }\n", 250)
    assert [t.max_tools for t in load_stages(root).targets("customers")] == [300, 300]
    assert "TOOL_LIMIT" not in _codes(root, "customers")


def test_a_limit_must_be_a_number(tmp_path: Path) -> None:
    root = _project(tmp_path, "stages:\n  - { name: a, tenant: t, limits: { maxTools: lots } }\n", 1)
    with pytest.raises(StageError, match="limits.maxTools"):
        load_stages(root)


def test_the_app_kit_ships_beside_the_runner() -> None:
    import json

    from autessa.cdk.harness import RUNNER

    kit = json.loads((Path(RUNNER).parent / "app-kit.json").read_text(encoding="utf-8"))
    assert "services/_poweruserClient.ts" in kit


def test_app_updates_queues_and_required_steps(tmp_path: Path) -> None:
    p, _ = _library()
    tool = Tool(p, "Fill", config=_API)
    WorkQueue(p, "Plain")
    WorkQueue(p, "Fresh", stale_after_upgrade=True, refuse_while_update_required=False)
    UpgradeStep(p, "Backfill", tool=tool, required=True)
    UpgradeStep(p, "Optional", tool=tool)
    r = _manifest(p, tmp_path)["resources"]
    # Defaults write nothing, so a project that doesn't use these builds exactly as before.
    assert r["workQueues"] == [
        {"logicalId": "Plain", "name": "Plain"},
        {"logicalId": "Fresh", "name": "Fresh", "staleAfterUpgrade": True, "refuseWhileUpdateRequired": False}]
    assert r["upgradeSteps"] == [
        {"logicalId": "Backfill", "tool": "Fill", "required": True}, {"logicalId": "Optional", "tool": "Fill"}]


def _uploads() -> tuple[Project, Table]:
    p = Project("uploads")
    return p, Table(p, "Inbox", columns=[Column("title", "SHORT_TEXT")])


def test_upload_keys_name_two_roles(tmp_path: Path) -> None:
    p, table = _uploads()
    admins = Role(p, "UploadAdmins", permissions=["INBOX_READ"])
    keys = Role(p, "UploadKey", permissions=["INBOX_WRITE"])
    UploadTable(p, "Files", table=table, upload_keys_only=True, upload_keys=UploadKeys(managed_by=admins, acts_as=keys))
    assert _manifest(p, tmp_path)["resources"]["uploadTables"] == [{
        "logicalId": "Files", "table": "Inbox", "uploadKeysOnly": True,
        "uploadKeys": {"managedBy": "UploadAdmins", "actsAs": "UploadKey"}}]
    with pytest.raises(ConstructError, match="upload_keys_only"):
        UploadTable(p, "NoOnly", table=table, own_events=True, upload_keys={"managed_by": admins, "acts_as": keys})
    with pytest.raises(ConstructError, match="two roles"):
        UploadTable(p, "Same", table=table, upload_keys_only=True, upload_keys=UploadKeys(admins, "UploadAdmins"))
    with pytest.raises(ConstructError, match="managed_by"):
        UploadTable(p, "Half", table=table, upload_keys_only=True, upload_keys={"acts_as": keys})


@pytest.mark.parametrize(
    ("key_role", "why"),
    [
        ({"permissions": ["INBOX_WRITE", "OTHER_READ"]}, 'also has "OTHER_READ"'),
        ({"permissions": ["TABLE_WRITE"]}, 'also has "TABLE_WRITE"'),
        ({"permissions": []}, "no policy"),
        ({"members": {"table": "Inbox", "emailColumn": "title", "where": [{"column": "title", "equals": "x"}]}},
         "nobody may hold it"),
        ({"tablePolicies": [{"table": "Other"}]}, 'reaches table "Other"'),
        ({"tablePolicies": [{"table": "Inbox"}, {"table": "Inbox"}]}, "more than one policy"),
    ],
)
def test_upload_key_role_must_only_write_its_table(tmp_path: Path, key_role: dict, why: str) -> None:
    frag = {
        "metadata": {"name": "uploads"},
        "resources": {
            "tables": [{"logicalId": "Inbox", "columns": [{"name": "title", "type": "SHORT_TEXT"}]},
                       {"logicalId": "Other", "columns": [{"name": "title", "type": "SHORT_TEXT"}]}],
            "uploadTables": [{"logicalId": "Files", "table": "Inbox", "uploadKeysOnly": True,
                              "uploadKeys": {"managedBy": "Admins", "actsAs": "Keys"}}],
        },
        "permissions": {"roles": [{"logicalId": "Admins", "permissions": ["INBOX_READ"]},
                                  {"logicalId": "Keys", **key_role}],
                        "roleOnlyTables": ["Inbox"]},
    }
    with pytest.raises(BuildError, match=why):
        build(tmp_path, skip_build=True, fragment=frag)


def test_upload_keys_refuse_roles_outside_the_project_and_wide_row_rules(tmp_path: Path) -> None:
    p, table = _uploads()
    other = Table(p, "Other", columns=[Column("title", "SHORT_TEXT")])
    keys = Role(p, "UploadKey")
    from autessa.cdk import RowLevelSecurity

    RowLevelSecurity(p, "KeysSeeOther", table=other, roles=[keys], predicate={"column": "title", "equals": "x"})
    UploadTable(p, "Files", table=table, upload_keys_only=True, upload_keys=UploadKeys(managed_by="Ghost", acts_as=keys))
    with pytest.raises(BuildError, match=r"(?s)managedBy names \"Ghost\".*rowLevelSecurity gives it table \"Other\""):
        _manifest(p, tmp_path)


def test_notify_targets_name_project_tools(tmp_path: Path) -> None:
    p = Project("notify")
    send = Tool(p, "SendUpdate", config=_API)
    admin = Tool(p, "SetAddress", config=_API)
    NotifyTarget(p, "StatusHook", description="Where status changes go.", sender_tools=[send], admin_tools=[admin])
    assert _manifest(p, tmp_path)["resources"]["notifyTargets"] == [{
        "logicalId": "StatusHook", "description": "Where status changes go.",
        "senderTools": ["SendUpdate"], "adminTools": ["SetAddress"]}]
    with pytest.raises(ConstructError, match="needs sender_tools"):
        NotifyTarget(p, "Empty")
    with pytest.raises(ConstructError, match="each once"):
        NotifyTarget(p, "Twice", sender_tools=[send, "SendUpdate"])
    with pytest.raises(ConstructError, match="500"):
        NotifyTarget(p, "Long", sender_tools=[send], description="x" * 501)
    NotifyTarget(p, "Lost", sender_tools=["Ghost"])
    with pytest.raises(BuildError, match="Lost.senderTools points to 'Ghost', which is not a project tool"):
        _manifest(p, tmp_path)


def test_metrics_and_alarms(tmp_path: Path) -> None:
    p = Project("metrics")
    finished = Metric(p, "finished", name="RecordsFinished", dimensions=["Lane"], description="Records done.")
    Metric(p, "busy", kind="gauge", unit="percent")
    Alarm(p, "stalled", metric=finished, dimensions={"Lane": "long"}, comparison="<", threshold=1, periods=3,
          period_seconds=600, description="Nothing finished for 30 minutes.")
    Alarm(p, "full", metric="busy", comparison="GTE", threshold=95.5, statistic="MAX")
    r = _manifest(p, tmp_path)["resources"]
    assert r["metrics"] == [
        {"logicalId": "finished", "name": "RecordsFinished", "dimensions": ["Lane"], "description": "Records done."},
        {"logicalId": "busy", "name": "busy", "unit": "PERCENT", "kind": "GAUGE"}]
    assert r["alarms"] == [
        {"logicalId": "stalled", "metric": "RecordsFinished", "dimensions": {"Lane": "long"}, "threshold": 1,
         "comparison": "LT", "periods": 3, "periodSeconds": 600, "description": "Nothing finished for 30 minutes."},
        {"logicalId": "full", "metric": "busy", "statistic": "MAX", "threshold": 95.5, "comparison": "GTE"}]


@pytest.mark.parametrize(
    ("make", "why"),
    [
        (lambda p: Metric(p, "bad-name"), "must start with a letter"),
        (lambda p: Metric(p, "m", unit="HOURS"), "unit is one of"),
        (lambda p: Metric(p, "m", kind="SUM"), "COUNT .added up. or GAUGE"),
        (lambda p: Metric(p, "m", dimensions=["Stage"]), "adds the dimension"),
        (lambda p: Metric(p, "m", dimensions=["A", "a"]), "twice"),
        (lambda p: Metric(p, "m", dimensions=["A", "B", "C", "D"]), "at most 3"),
        (lambda p: Alarm(p, "a", metric="m", comparison="EQ", threshold=1), "GT, GTE, LT or LTE"),
        (lambda p: Alarm(p, "a", metric="m", comparison="GT", threshold=True), "threshold, a number"),
        (lambda p: Alarm(p, "a", metric="m", comparison="GT", threshold=1, statistic="AVG"), "SUM or MAX"),
        (lambda p: Alarm(p, "a", metric="m", comparison="GT", threshold=1, periods=61), "periods"),
        (lambda p: Alarm(p, "a", metric="m", comparison="GT", threshold=1, period_seconds=90), "whole minutes"),
        (lambda p: Alarm(p, "a", metric="m", comparison="GT", threshold=1, periods=60, period_seconds=3600), "one day"),
        (lambda p: Alarm(p, "a", metric="m", comparison="GT", threshold=1, dimensions={"Lane": "has space"}), "short code"),
        (lambda p: Alarm(p, "a", metric=Metric(p, "m"), comparison="GT", threshold=1, dimensions={"Lane": "x"}),
         "no dimension"),
    ],
)
def test_metric_and_alarm_settings_are_checked(make, why: str) -> None:
    with pytest.raises(ConstructError, match=why):
        make(Project("bad"))


def test_alarms_watch_declared_metrics(tmp_path: Path) -> None:
    p = Project("metrics")
    Metric(p, "done", dimensions=["Lane"])
    Metric(p, "Done2", name="DONE")
    Alarm(p, "ghost", metric="Missing", comparison="GT", threshold=0)
    Alarm(p, "lane", metric="done", comparison="GT", threshold=0, dimensions={"Kind": "x"})
    Alarm(p, "byId", metric="Done2", comparison="GT", threshold=0)
    with pytest.raises(BuildError, match=r"(?s)Two metrics are named \"DONE\".*\"Missing\", which isn't one.*no dimension \"Kind\""):
        _manifest(p, tmp_path)
    q = Project("reserved")
    Metric(q, "ProjectAlarmsInAlarm")
    with pytest.raises(BuildError, match="keeps for its own metrics"):
        _manifest(q, tmp_path)
