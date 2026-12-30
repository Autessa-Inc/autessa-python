# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
import io
import json
import shutil
import zipfile
from pathlib import Path

import httpx
import pytest
import respx

from autessa.cdk import (
    Agent,
    App,
    Column,
    ConstructError,
    DeployClient,
    Grant,
    ListingError,
    Project,
    Role,
    StageError,
    BuildError,
    Table,
    Tool,
    count_widening,
    format_diff,
    company_role,
    group,
    load_listing,
    load_stages,
    member,
    publish,
    resolve_variables,
    build,
    validate_manifest,
    widens,
    write_build_output,
)
from autessa.cdk.cli import run
from autessa.cdk.deploy import AdoptNotAllowedError, DestructiveNotAllowedError
from autessa.cdk.build import references_in
from autessa.cdk.diff import summary
from autessa.cdk.deploy import apply_key
from autessa.cdk.stages import is_placeholder_tenant

BASE = "https://api.test"
EXAMPLE = Path(__file__).resolve().parents[3] / "examples" / "as-code" / "order-desk"

PREVIEW = {
    "changes": [
        {"logicalId": "Orders", "kind": "Table", "action": "CREATE"},
        {"logicalId": "OrderAgent", "kind": "Agent", "action": "UPDATE", "fields": ["instructions", "toolRefs"]},
        {"logicalId": "OldTool", "kind": "Tool", "action": "DELETE"},
        {"logicalId": "Same", "kind": "Tool", "action": "NOOP"},
        {
            "logicalId": "SupportUsesAgent",
            "kind": "Grant",
            "action": "UPDATE",
            "fields": ["level"],
            "permission": {"subject": "ROLE Support", "before": "USE", "after": "ADMIN", "widens": True},
        },
        {
            "logicalId": "OpsEditsOrders",
            "kind": "Grant",
            "action": "UPDATE",
            "permission": {"subject": "TEAM Operations", "before": "EDIT", "after": "VIEW", "widens": False},
        },
    ],
    "warnings": ["Agent OrderAgent uses a model that is not enabled in this tenant."],
    "driftedPermissions": [
        {"logicalId": "Orders", "subject": "TEAM Operations", "level": "ADMIN", "resolution": "REPORTED"}
    ],
}


@pytest.fixture
def project_dir(tmp_path):
    dest = tmp_path / "order-desk"
    shutil.copytree(EXAMPLE, dest, ignore=shutil.ignore_patterns(".autessa"))
    # The example's tenants are placeholders, which diff and deploy refuse: put tenant ids in their place.
    stages = dest / "autessa.stages.yaml"
    text = stages.read_text(encoding="utf-8")
    for placeholder, tenant in (("DEV_TENANT_ID", "tnDev01"), ("PROD_TENANT_ID", "tnProd01"), ("TENANT_A", "custA"), ("TENANT_B", "custB")):
        text = text.replace(placeholder, tenant)
    stages.write_text(text, encoding="utf-8")
    return dest


# -- constructs ------------------------------------------------------------


def test_logical_ids_are_checked():
    p = Project("x")
    Table(p, "Orders", columns=[Column("id", "INTEGER")])
    with pytest.raises(ConstructError, match="unique"):
        Table(p, "Orders", columns=[])
    with pytest.raises(ConstructError, match="Bad logical id"):
        Table(p, "1bad", columns=[])
    with pytest.raises(ConstructError, match="vectorize"):
        Table(p, "T2", columns=[Column("a", "LONG_TEXT")], vectorize=["missing"])
    with pytest.raises(ConstructError, match="level"):
        Grant(p, "G", principal=group("x"), resource="Orders", level="OWNER")  # type: ignore[arg-type]
    with pytest.raises(ConstructError, match="principal"):
        Grant(p, "G2", principal="someone", resource="Orders", level="VIEW")


def test_foreign_keys_word_search_and_built_in_index_columns():
    p = Project("fk")
    requests = Table(p, "Requests", columns=[Column("title", "SHORT_TEXT")])
    Table(
        p,
        "Documents",
        columns=[
            Column("request_ref", "INTEGER", references=requests),
            Column("stage", "SHORT_TEXT"),
            Column("words", "LONG_TEXT", masked=True, word_search=True),
        ],
        indexes=[{"columns": ["request_ref", "stage", "updated_at", "id"]}],
    )
    docs = p.to_fragment()["resources"]["tables"][1]
    assert docs["columns"][0] == {"name": "request_ref", "type": "INTEGER", "references": "Requests"}
    assert docs["columns"][2] == {"name": "words", "type": "LONG_TEXT", "masked": True, "wordSearch": True}
    assert docs["indexes"] == [{"columns": ["request_ref", "stage", "updated_at", "id"]}]
    q = Project("bad")
    with pytest.raises(ConstructError, match="masked"):
        Table(q, "A", columns=[Column("r", "INTEGER", masked=True, references="B")])
    with pytest.raises(ConstructError, match="itself"):
        Table(q, "B", columns=[Column("r", "INTEGER", references="B")])
    with pytest.raises(ConstructError, match="masked"):
        Table(q, "C", columns=[Column("w", "LONG_TEXT", word_search=True)])
    with pytest.raises(ConstructError, match="only built-in"):
        Table(q, "D", columns=[Column("a", "SHORT_TEXT")], indexes=[{"columns": ["updated_at", "id"]}])


def test_foreign_keys_and_word_search_reach_the_manifest(tmp_path):
    p = Project("fk")
    requests = Table(p, "Requests", columns=[Column("title", "SHORT_TEXT")])
    Table(p, "Documents", columns=[
        Column("request_ref", "INTEGER", references=requests),
        Column("words", "LONG_TEXT", masked=True, word_search=True),
    ])
    tables = build(tmp_path, skip_build=True, fragment=p.to_fragment()).manifest["resources"]["tables"]
    columns = tables[1]["schema"]["columnDefinitions"]
    assert columns[0] == {"columnName": "request_ref", "columnType": "INTEGER", "isForeignKey": True, "foreignKeyTableId": "Requests"}
    assert columns[1] == {"columnName": "words", "columnType": "LONG_TEXT", "masked": True, "wordSearch": True}


def test_integer_bits_upgrades_an_older_32_bit_column(tmp_path):
    p = Project("widen")
    Table(p, "Counts", columns=[Column("n", "INTEGER", integer_bits=64), Column("m", "INTEGER")])
    columns = build(tmp_path, skip_build=True, fragment=p.to_fragment()).manifest["resources"]["tables"][0]["schema"]["columnDefinitions"]
    assert columns[0] == {"columnName": "n", "columnType": "INTEGER", "integerBits": 64}
    # Left out, it says nothing: new columns are 64-bit on the platform anyway.
    assert columns[1] == {"columnName": "m", "columnType": "INTEGER"}
    q = Project("bad")
    with pytest.raises(ConstructError, match="for INTEGER columns"):
        Table(q, "A", columns=[Column("s", "SHORT_TEXT", integer_bits=64)])
    with pytest.raises(ConstructError, match="can only be 64"):
        Table(q, "B", columns=[Column("n", "INTEGER", integer_bits=32)])


def test_fragment_shapes():
    p = Project("demo")
    model = p.variable("model", default="small")
    owner = p.variable("ownerEmail", required=True)
    t = Table(p, "Faq", columns=[Column("q", "LONG_TEXT"), Column("a", "LONG_TEXT")], knowledge_base=True, vectorize=["a"])
    a = Agent(p, "Helper", instructions="Answer from the FAQ.", model=model, table=t)
    r = Role(p, "Reader", permissions=["TABLE_READ"])
    with pytest.raises(ConstructError, match="company_role"):
        Grant(p, "ReaderViewsFaq", principal=r, resource=t, level="VIEW")
    Grant(p, "DevsViewFaq", principal=company_role("Developer"), resource=t, level="VIEW")
    Grant(p, "OwnerAdmin", principal=member(owner), resource=a, level="ADMIN")
    frag = p.to_fragment()
    assert frag["resources"]["tables"][0] == {
        "logicalId": "Faq",
        "name": "Faq",
        "columns": [{"name": "q", "type": "LONG_TEXT"}, {"name": "a", "type": "LONG_TEXT"}],
        "knowledgeBase": True,
        "vectorize": ["a"],
    }
    assert frag["resources"]["agents"][0]["agent"] == {"name": "Helper", "agentInstructions": "Answer from the FAQ.", "model": "{{model}}"}
    assert frag["resources"]["agents"][0]["autessaDbTableRef"] == "Faq"
    assert frag["permissions"]["grants"][1]["principal"] == {"kind": "MEMBER", "ref": "{{ownerEmail}}"}
    assert frag["variables"] == [{"name": "model", "default": "small"}, {"name": "ownerEmail", "required": True}]


# -- build -----------------------------------------------------------------


def test_build_example_is_valid_and_hashes_files(project_dir):
    result = build(project_dir)
    m = result.manifest
    assert m["schemaVersion"] == 2
    assert m["project"] == "order-desk"
    tool = m["resources"]["tools"][0]
    src = (project_dir / "tools/lookup_order.as").read_bytes()
    import hashlib

    digest = "sha256:" + hashlib.sha256(src).hexdigest()
    assert tool["source"] == {"path": "tools/lookup_order.as", "hash": digest}
    assert tool["tool"]["name"] == "LookupOrder"
    table = m["resources"]["tables"][0]
    assert table["schema"]["tableName"] == "Orders"
    assert {"columnName": "cardLast4", "columnType": "SHORT_TEXT"} in table["schema"]["columnDefinitions"]
    assert "customApps" not in m["resources"]
    type_src = (project_dir / "types/order_status.as").read_bytes()
    assert m["resources"]["types"] == [{
        "logicalId": "OrderStatus", "name": "OrderStatus", "description": "Order status helpers.",
        "source": {"path": "types/order_status.as", "hash": "sha256:" + hashlib.sha256(type_src).hexdigest()},
    }]
    assert m["resources"]["secretRefs"] == [{"logicalId": "BridgeToken", "name": "order-bridge-token"}]
    line, after_hours = m["resources"]["phoneNumbers"]
    assert line == {
        "logicalId": "OrderLine",
        "requirement": {"country": "US", "areaCode": "415", "capabilities": ["VOICE"]},
        "routing": {"agentRef": "OrderAgent"},
        "greeting": "{{greeting}}",
    }
    assert after_hours == {
        "logicalId": "AfterHoursLine",
        "number": "+12065550100",
        "routing": {"externalAgent": {
            "url": "wss://agent.example.com/calls", "mode": "AUDIO", "authSecretRef": "BridgeToken",
            "firewallId": "{{ref:AfterHoursAgent}}", "redactAfterCall": True,
        }},
    }
    app = m["apps"][0]
    assert app["logicalId"] == "Portal" and app["publish"] is True
    assert [f["path"] for f in app["files"]] == ["index.html"]
    paths = {f["path"]: f for f in m["files"]}
    assert set(paths) == {"tools/lookup_order.as", "types/order_status.as", "apps/portal/index.html"}
    assert m["permissions"]["rowLevelSecurity"] == [
        {"table": "Orders", "role": "Support", "rowPredicate": {"column": "ownerId", "equals": "{{user.id}}"}}
    ]
    assert m["permissions"]["grants"][1]["principal"] == {"type": "TEAM", "name": "Operations"}
    assert m["resources"]["agents"][0]["firewall"] == {
        "userInputs": {"promptInjection": "BLOCK"},
        "data": {"sensitiveRecordLimits": [{"max": 20, "scope": "PERSON", "window": "DAY"}]},
    }
    assert m["resources"]["externalAgents"] == [{
        "logicalId": "AfterHoursAgent", "name": "After-hours agent",
        "firewall": {"userInputs": {"promptInjection": "BLOCK"}, "agentResponseChecks": {"secrets": "REDACT"}},
    }]
    assert m["resourceDependencies"]["AfterHoursLine"] == ["BridgeToken", "AfterHoursAgent"]
    assert "firewallPolicies" not in m
    assert m["variables"]["model"] == {"defaultValue": "small"}
    assert not any("not deployed by the deploy API" in w for w in result.warnings)
    assert app["auth"] == {"mode": "COMPANY_MEMBERS"} and "entry" not in app
    assert m["permissions"]["roles"][0]["permissions"] == ["ORDERS_READ"]
    assert not any("not applied" in w or "permissions lists" in w for w in result.warnings)
    # The same files always give the same manifest.
    assert build(project_dir).manifest == m
    validate_manifest(m)


def test_write_build_output(project_dir):
    path = write_build_output(build(project_dir), project_dir)
    assert json.loads(path.read_text())["schemaVersion"] == 2
    assert (project_dir / ".autessa/files/tools/lookup_order.as").exists()
    assert (project_dir / ".autessa/files/apps/portal/index.html").exists()
    assert (project_dir / ".autessa/.gitignore").read_text() == "*\n"


def test_type_secret_ref_and_phone_number_constructs():
    from autessa.cdk import PhoneNumber, SecretRef, Type

    p = Project("x")
    agent = Agent(p, "A", instructions="hi")
    secret = SecretRef(p, "Token", name="bridge-token", description="Websocket auth")
    assert secret.to_manifest() == {"logicalId": "Token", "name": "bridge-token", "description": "Websocket auth"}
    assert Type(p, "Inline", script="const X = 1;").to_manifest() == {"logicalId": "Inline", "name": "Inline", "script": "const X = 1;"}
    with pytest.raises(ConstructError, match="source= or script="):
        Type(p, "Neither")
    num = p.variable("lineNumber")
    by_var = PhoneNumber(p, "Var", number=num, agent=agent).to_manifest()
    assert by_var == {"logicalId": "Var", "number": "{{lineNumber}}", "routing": {"agentRef": "A"}}
    ext = PhoneNumber(
        p, "Ext", country="US", capabilities=["VOICE", "SMS"],
        external_agent={"url": "wss://agent.example.com", "mode": "TEXT", "auth_secret_name": "bridge-token", "voice": "alloy"},
        greeting="Hello",
    ).to_manifest()
    assert ext["requirement"] == {"country": "US", "capabilities": ["VOICE", "SMS"]}
    assert ext["routing"] == {"externalAgent": {"url": "wss://agent.example.com", "mode": "TEXT", "authSecretName": "bridge-token", "voice": "alloy"}}
    with pytest.raises(ConstructError, match="E.164"):
        PhoneNumber(p, "Bad", number="206-555-0100", agent=agent)
    with pytest.raises(ConstructError, match="not both"):
        PhoneNumber(p, "Both", number="+12065550100", area_code="206", agent=agent)
    with pytest.raises(ConstructError, match="AUDIO or TEXT"):
        PhoneNumber(p, "Mode", external_agent={"url": "wss://a", "mode": "VIDEO"})
    with pytest.raises(ConstructError, match="capabilities"):
        PhoneNumber(p, "Caps", capabilities=["FAX"], agent=agent)  # type: ignore[list-item]


def test_yaml_types_secret_refs_and_phone_numbers_build(tmp_path):
    (tmp_path / "types").mkdir()
    (tmp_path / "types/money.as").write_text("const CENTS = 100;", encoding="utf-8")
    (tmp_path / "autessa.yaml").write_text(
        "project: y\nresources:\n"
        "  types:\n    - logicalId: Money\n      source: types/money.as\n"
        "  secretRefs:\n    - logicalId: Key\n      name: bridge-key\n"
        "  phoneNumbers:\n    - logicalId: Line\n      number: '+12065550100'\n"
        "      routing:\n        externalAgent:\n          url: wss://agent.example.com\n          mode: AUDIO\n"
        "          authSecretRef: Key\n      voice: alloy\n",
        encoding="utf-8",
    )
    result = build(tmp_path)
    res = result.manifest["resources"]
    assert res["types"][0]["source"]["path"] == "types/money.as" and res["types"][0]["source"]["hash"].startswith("sha256:")
    assert res["secretRefs"] == [{"logicalId": "Key", "name": "bridge-key"}]
    assert res["phoneNumbers"][0]["routing"]["externalAgent"]["authSecretRef"] == "Key"
    assert [f["path"] for f in result.manifest["files"]] == ["types/money.as"]
    assert result.warnings == []
    (tmp_path / "autessa.yaml").write_text(
        "project: y\nresources:\n  phoneNumbers:\n    - logicalId: Line\n      routing:\n"
        "        externalAgent:\n          url: wss://a\n          authSecretRef: Missing\n",
        encoding="utf-8",
    )
    with pytest.raises(BuildError, match="Missing"):
        build(tmp_path)


def test_build_errors(tmp_path):
    with pytest.raises(BuildError, match="No project"):
        build(tmp_path)
    (tmp_path / "autessa.yaml").write_text(
        "project: broken\nresources:\n  agents:\n    - logicalId: A\n      toolRefs: [Missing]\n", encoding="utf-8"
    )
    with pytest.raises(BuildError, match="Missing"):
        build(tmp_path)
    (tmp_path / "autessa.yaml").write_text("project: t\nresources:\n  tools:\n    - logicalId: T\n      source: tools/none.as\n", encoding="utf-8")
    with pytest.raises(BuildError, match="does not exist"):
        build(tmp_path)


def test_yaml_project_and_schema_errors(tmp_path):
    (tmp_path / "autessa.yaml").write_text(
        "project: y\nresources:\n  tables:\n    - logicalId: T\n      columns:\n        - name: a\n          type: SHORT_TEXT\n",
        encoding="utf-8",
    )
    assert build(tmp_path).manifest["metadata"] == {"name": "y"}
    with pytest.raises(BuildError, match="schema"):
        validate_manifest({"schemaVersion": 2, "resources": {"customApps": [{"logicalId": "T"}]}})


def test_app_build_command_runs(tmp_path):
    (tmp_path / "apps/web").mkdir(parents=True)
    (tmp_path / "autessa.config.py").write_text(
        "from autessa.cdk import App, Project\n"
        "project = Project('b')\n"
        "App(project, 'Web', dir='apps/web', build_command='python -c \"import os; os.makedirs(\\'dist\\', exist_ok=True); open(\\'dist/index.html\\', \\'w\\').write(\\'ok\\'); open(\\'gen.js\\', \\'w\\').write(\\'1\\')\"', out_dir='dist')\n",
        encoding="utf-8",
    )
    m = build(tmp_path).manifest
    # The build ran (gen.js exists) and the sources, not the build output, are sent.
    assert [f["path"] for f in m["files"]] == ["apps/web/gen.js"]
    (tmp_path / "apps/web/gen.js").unlink()
    with pytest.raises(BuildError, match="no files"):
        build(tmp_path, skip_build=True)


def test_resolve_variables():
    manifest = {
        "variables": {"model": {"defaultValue": "small"}, "limit": {"required": True}, "greeting": {}},
        "resources": {"agents": [{"logicalId": "A", "agent": {"model": "{{model}}", "max": "{{ limit }}", "hi": "Say {{greeting}}!", "other": "{{user.id}}"}}]},
    }
    out = resolve_variables(manifest, {"limit": 5, "greeting": "hello"})
    assert out["resources"]["agents"][0]["agent"] == {"model": "small", "max": 5, "hi": "Say hello!", "other": "{{user.id}}"}
    assert out["variables"] == manifest["variables"]
    with pytest.raises(BuildError, match="limit"):
        resolve_variables(manifest, {})


# -- stages ----------------------------------------------------------------


def test_stages_file(project_dir, monkeypatch):
    stages = load_stages(project_dir)
    dev = stages.targets("dev")[0]
    assert dev.tenant == "tnDev01" and dev.variables["model"] == "small" and dev.deploy_key_env == "AUTESSA_DEPLOY_KEY_DEV"
    assert stages.targets("prod")[0].drift == "report"
    assert dev.allow_phone_purchase is True and stages.targets("prod")[0].allow_phone_purchase is False
    assert all(s.allow_phone_purchase is False for s in stages.targets("customers"))
    fan = stages.targets("customers")
    assert [s.deploy_key_env for s in fan] == ["AUTESSA_DEPLOY_KEY_FANOUT_CUSTA", "AUTESSA_DEPLOY_KEY_FANOUT_CUSTB"]
    with pytest.raises(StageError, match="No stage"):
        stages.targets("qa")
    with pytest.raises(StageError, match="AUTESSA_DEPLOY_KEY_DEV"):
        dev.deploy_key({})
    monkeypatch.setenv("AUTESSA_DEPLOY_KEY_DEV", "dk_dev:secret")
    assert dev.deploy_key() == "dk_dev:secret"


def test_stages_validation(tmp_path):
    (tmp_path / "autessa.stages.yaml").write_text("stages:\n  - name: a\n  - name: a\n", encoding="utf-8")
    with pytest.raises(StageError, match="Two stages"):
        load_stages(tmp_path)
    (tmp_path / "autessa.stages.yaml").write_text("stages:\n  - name: a\n    permissions: {drift: wipe}\n", encoding="utf-8")
    with pytest.raises(StageError, match="drift"):
        load_stages(tmp_path)
    (tmp_path / "autessa.stages.yaml").write_text("stages:\n  - name: a\n    allowPhonePurchase: 'yes'\n", encoding="utf-8")
    with pytest.raises(StageError, match="allowPhonePurchase"):
        load_stages(tmp_path)
    assert load_stages(tmp_path / "none", required=False).targets("default")[0].deploy_key_env == "AUTESSA_DEPLOY_KEY"


def test_a_stage_with_its_own_variable_does_not_fall_back_to_the_shared_key(project_dir):
    dev = load_stages(project_dir).targets("dev")[0]
    # The shared key may belong to any tenant, and the key alone decides which tenant is changed.
    with pytest.raises(StageError) as e:
        dev.deploy_key({"AUTESSA_DEPLOY_KEY": "dk_any"})
    assert str(e.value) == (
        "No deploy key for stage dev: set the AUTESSA_DEPLOY_KEY_DEV environment variable. AUTESSA_DEPLOY_KEY is set, "
        "but it is not used here: the deploy key alone decides which tenant is changed, so a shared key could change "
        "another tenant."
    )
    assert dev.deploy_key({"AUTESSA_DEPLOY_KEY_DEV": "dk_dev", "AUTESSA_DEPLOY_KEY": "dk_any"}) == "dk_dev"
    # A stage without deployKeyEnv, and a project without a stages file, read AUTESSA_DEPLOY_KEY as before.
    (project_dir / "autessa.stages.yaml").write_text("stages:\n  - { name: dev, tenant: tnDev01 }\n", encoding="utf-8")
    assert load_stages(project_dir).targets("dev")[0].deploy_key({"AUTESSA_DEPLOY_KEY": "dk_any"}) == "dk_any"
    assert load_stages(project_dir / "none", required=False).targets("default")[0].deploy_key({"AUTESSA_DEPLOY_KEY": "dk"}) == "dk"


def test_a_placeholder_or_missing_tenant_is_refused(tmp_path):
    for t in ("YOUR_DEV_COMPANY_ID", "your-company-id", "tn_your_dev_tenant", "<tenant id>", "DEV_TENANT_ID", "COMPANY_A", "tn_dev_example", " "):
        assert is_placeholder_tenant(t), t
    for t in ("tnDev01", "tn_dev", "tenantDev1", "cust-a", "aB3dE9", 12345):
        assert not is_placeholder_tenant(t), t
    (tmp_path / "autessa.stages.yaml").write_text(
        "stages:\n  - { name: dev, tenant: YOUR_DEV_COMPANY_ID, deployKeyEnv: K_DEV }\n  - { name: qa, deployKeyEnv: K_QA }\n"
        "fanout:\n  - { name: customers, tenants: [custA, COMPANY_B] }\n",
        encoding="utf-8",
    )
    stages = load_stages(tmp_path)
    with pytest.raises(StageError) as e:
        stages.targets("dev")[0].deploy_key({"K_DEV": "dk"})
    assert str(e.value) == (
        'Stage dev: tenant "YOUR_DEV_COMPANY_ID" in autessa.stages.yaml is a placeholder. '
        "Put the id of the tenant it deploys to in its place (Settings in Autessa shows it)."
    )
    with pytest.raises(StageError, match="^Stage qa has no tenant in autessa.stages.yaml. Add the id of the tenant"):
        stages.targets("qa")[0].deploy_key({"K_QA": "dk"})
    a, b = stages.targets("customers")
    assert a.deploy_key({"AUTESSA_DEPLOY_KEY_CUSTA": "dk_a"}) == "dk_a"
    with pytest.raises(StageError, match='^Fanout group customers: tenant "COMPANY_B" in autessa.stages.yaml is a placeholder'):
        b.deploy_key({"AUTESSA_DEPLOY_KEY_COMPANY_B": "dk_b"})


def test_a_key_that_is_also_another_tenants_key_is_refused(project_dir):
    stages = load_stages(project_dir)
    dev, prod = stages.targets("dev")[0], stages.targets("prod")[0]
    same = {"AUTESSA_DEPLOY_KEY_DEV": "autessa_deploy:dk1:secret", "AUTESSA_DEPLOY_KEY_PROD": "autessa_deploy:dk1:rotated"}
    with pytest.raises(StageError) as e:
        prod.deploy_key(same)
    assert str(e.value) == (
        "The deploy key for stage prod (tenant tnProd01), from AUTESSA_DEPLOY_KEY_PROD, is the same key as "
        "AUTESSA_DEPLOY_KEY_DEV, the key for stage dev (tenant tnDev01). A deploy key belongs to one tenant, so it "
        "can't be right for both. Put each tenant's own key in its variable."
    )
    with pytest.raises(StageError, match=r"the key for fanout group customers \(tenant custB\)"):
        dev.deploy_key({"AUTESSA_DEPLOY_KEY_DEV": "dk_x", "AUTESSA_DEPLOY_KEY_FANOUT_CUSTB": "dk_x"})
    assert prod.deploy_key({**same, "AUTESSA_DEPLOY_KEY_PROD": "autessa_deploy:dk2:secret"}) == "autessa_deploy:dk2:secret"


def test_commands_refuse_before_sending_anything_when_the_key_may_be_another_tenants(project_dir, monkeypatch):
    sent: list[str] = []

    def factory(stage):
        stage.deploy_key()
        sent.append(stage.label)
        return DeployClient("never-used", base_url=BASE)

    for name in ("AUTESSA_DEPLOY_KEY_DEV", "AUTESSA_DEPLOY_KEY_PROD", "AUTESSA_DEPLOY_KEY_FANOUT_CUSTA", "AUTESSA_DEPLOY_KEY_FANOUT_CUSTB"):
        monkeypatch.delenv(name, raising=False)
    # Only the shared key is set: it may be any tenant's, not dev's.
    monkeypatch.setenv("AUTESSA_DEPLOY_KEY", "dk_any")
    for command in (["diff"], ["deploy", "-y", "--allow-widen"], ["rollback"], ["deployments"], ["pull", "--force"]):
        err = io.StringIO()
        assert run([*command, "--stage", "dev", "--dir", str(project_dir)], out=io.StringIO(), err=err, client_factory=factory) == 1, command
        assert "AUTESSA_DEPLOY_KEY is set, but it is not used here" in err.getvalue(), command
    # prod's key copied into dev's variable.
    monkeypatch.setenv("AUTESSA_DEPLOY_KEY_DEV", "dk_prod")
    monkeypatch.setenv("AUTESSA_DEPLOY_KEY_PROD", "dk_prod")
    err = io.StringIO()
    assert run(["deploy", "--stage", "dev", "--dir", str(project_dir), "-y"], out=io.StringIO(), err=err, client_factory=factory) == 1
    assert "is the same key as AUTESSA_DEPLOY_KEY_PROD" in err.getvalue()
    # A placeholder tenant anywhere in a fanout group stops the whole run before the first tenant.
    stages_file = project_dir / "autessa.stages.yaml"
    stages_file.write_text(stages_file.read_text(encoding="utf-8").replace("custB", "TENANT_B"), encoding="utf-8")
    monkeypatch.setenv("AUTESSA_DEPLOY_KEY_FANOUT_CUSTA", "dk_a")
    err = io.StringIO()
    assert run(["deploy", "--stage", "customers", "--dir", str(project_dir), "-y"], out=io.StringIO(), err=err, client_factory=factory) == 1
    assert 'tenant "TENANT_B" in autessa.stages.yaml is a placeholder' in err.getvalue()
    assert sent == []


# -- diff ------------------------------------------------------------------


def test_widens_rules():
    assert widens({"permission": {"widens": True}})
    assert widens({"permission": {"before": None, "after": {"level": "VIEW"}, "widens": False}})  # a new grant
    assert widens({"permission": {"before": {"level": "VIEW"}, "after": {"level": "EDIT"}, "widens": False}})  # checked locally too
    assert not widens({"permission": {"before": {"level": "ADMIN"}, "after": {"level": "VIEW"}, "widens": False}})
    assert not widens({"action": "CREATE"})
    assert widens({"permission": {"before": "VIEW", "after": "EDIT", "widens": False}})  # the export's string levels
    assert count_widening(PREVIEW) == 1  # drift is reported, not counted as a change


def test_format_diff_marks_widens():
    text = format_diff(PREVIEW, stage="prod")
    lines = text.splitlines()
    assert lines[0] == "Changes for stage prod"
    assert any(l.strip().startswith("- delete") and "OldTool" in l for l in lines)
    assert any(l.strip().startswith("+ create") and "Orders" in l for l in lines)
    assert any("(instructions, toolRefs)" in l for l in lines)
    widen_lines = [l for l in lines if "WIDENS" in l]
    assert len(widen_lines) == 2 and "ROLE Support  USE -> ADMIN" in widen_lines[0]
    assert "EDIT -> VIEW" in text and "EDIT -> VIEW  WIDENS" not in text
    assert "! drift   Orders TEAM Operations ADMIN (reported)" in text and "not enabled in this tenant" in text
    assert "1 to create, 3 to update, 1 to delete, 2 access change(s), 1 change WIDENS access, 1 drifted." in text
    assert "Same" not in text  # unchanged resources are hidden
    assert "\033[" not in text
    assert "\033[1;31mWIDENS\033[0m" in format_diff(PREVIEW, color=True)
    assert "No changes." in format_diff({"changes": []})


def test_format_diff_names_what_stays_without_prune():
    text = format_diff({"changes": [
        {"logicalId": "ShopBot", "kind": "externalAgents", "action": "NOOP",
         "note": "Removed from the project; kept because prune is off."},
        {"logicalId": "Faq", "kind": "tables", "action": "NOOP"},
    ]})
    assert "No changes." in text and "deploy deletes them only with --prune" in text
    assert "ShopBot" in text and "Faq" not in text
    assert "--prune" not in format_diff({"changes": []})


PURCHASE_PREVIEW = {
    "costBearing": True,
    "changes": [
        {"logicalId": "OrderLine", "kind": "PhoneNumber", "action": "CREATE", "costBearing": True,
         "note": "WILL PURCHASE a +1 (415) number (about $1.15 a month)"},
        {"logicalId": "Orders", "kind": "Table", "action": "NOOP"},
    ],
}


def test_format_diff_marks_purchases():
    from autessa.cdk import cost_bearing, count_cost_bearing

    assert cost_bearing(PURCHASE_PREVIEW["changes"][0]) and not cost_bearing({"action": "CREATE"})
    assert cost_bearing({"note": "WILL PURCHASE a number"})
    assert count_cost_bearing(PURCHASE_PREVIEW) == 1 and count_cost_bearing(PREVIEW) == 0
    assert count_cost_bearing({"costBearing": True, "changes": []}) == 1
    text = format_diff(PURCHASE_PREVIEW, stage="dev")
    assert "$ WILL PURCHASE  PhoneNumber      OrderLine  WILL PURCHASE a +1 (415) number" in text
    assert "1 change WILL PURCHASE" in text
    assert "- PhoneNumber OrderLine: WILL PURCHASE a +1 (415) number" in text
    assert "WILL PURCHASE" not in format_diff(PREVIEW)
    assert "\033[1;7;33m$ WILL PURCHASE" in format_diff(PURCHASE_PREVIEW, color=True)


# -- deploy client and CLI -------------------------------------------------


def _mock_deploy(preview=PREVIEW, final_status="SUCCEEDED"):
    routes = {
        "preview": respx.post(f"{BASE}/clients/deploy/preview").mock(return_value=httpx.Response(200, json=preview)),
        "missing": respx.get(f"{BASE}/clients/deploy/files/missing").mock(
            side_effect=lambda req: httpx.Response(200, json={"missing": req.url.params["hashes"].split(",")[:1], "hashes": req.url.params["hashes"].split(",")[:1]})
        ),
        "files": respx.post(f"{BASE}/clients/deploy/files").mock(return_value=httpx.Response(200, json={"hashes": ["h"]})),
        "apply": respx.post(f"{BASE}/clients/deploy/apply").mock(return_value=httpx.Response(200, json={"deploymentId": "dep_1", "status": "RUNNING"})),
        "get": respx.get(f"{BASE}/clients/deploy/deployments/dep_1").mock(
            side_effect=[
                httpx.Response(200, json={"deploymentId": "dep_1", "status": "RUNNING"}),
                httpx.Response(200, json={"deploymentId": "dep_1", "status": final_status, "error": "Tool failed to compile" if final_status == "FAILED" else None}),
            ]
        ),
    }
    return routes


def _factory(stage):
    return DeployClient(stage.deploy_key(), base_url=BASE)


@respx.mock
def test_cli_diff(project_dir, monkeypatch):
    monkeypatch.setenv("AUTESSA_DEPLOY_KEY_DEV", "dk_dev:secret")
    routes = _mock_deploy()
    out = io.StringIO()
    code = run(["diff", "--stage", "dev", "--dir", str(project_dir), "--fail-on-widen"], out=out, err=io.StringIO(), client_factory=_factory)
    assert code == 3  # widens access
    req = routes["preview"].calls.last.request
    assert req.headers["Authorization"] == "dk_dev:secret"
    body = json.loads(req.content)
    assert body["stage"] == "dev" and body["prune"] is False
    assert body["permissionDrift"] == "REPORT" and body["variables"]["model"] == "small"
    assert body["allowPhonePurchase"] is True
    assert body["variables"]["greeting"] == "Hi from dev!"
    assert "manifestHash" not in body  # small manifests go inline
    agent = body["manifest"]["resources"]["agents"][0]["agent"]
    assert agent["model"] == "{{model}}"  # the server fills the stage variables
    # Files (and the manifest) are uploaded before the preview: tool sources are read by hash.
    assert routes["missing"].called
    assert "WIDENS" in out.getvalue()
    assert run(["diff", "--stage", "dev", "--dir", str(project_dir), "--json"], out=io.StringIO(), err=io.StringIO(), client_factory=_factory) == 0


@respx.mock
def test_cli_deploy_uploads_missing_files_and_waits(project_dir, monkeypatch):
    monkeypatch.setenv("AUTESSA_DEPLOY_KEY_PROD", "dk_prod:secret")
    routes = _mock_deploy(preview={"changes": [{"logicalId": "Orders", "kind": "Table", "action": "CREATE"}]})
    out = io.StringIO()
    code = run(["deploy", "--stage", "prod", "--dir", str(project_dir), "--yes", "--prune"], out=out, err=io.StringIO(), client_factory=_factory)
    assert code == 0, out.getvalue()
    hashes = routes["missing"].calls.last.request.url.params["hashes"].split(",")
    assert len(hashes) == 3 and all(h.startswith("sha256:") for h in hashes)  # tool, type, app file
    upload = routes["files"].calls.last.request
    assert upload.headers["content-type"].startswith("multipart/form-data")
    assert f'name="{hashes[0]}"'.encode() in upload.content and f'name="{hashes[1]}"'.encode() not in upload.content
    apply = routes["apply"].calls.last.request
    body = json.loads(apply.content)
    assert body["prune"] is True and body["stage"] == "prod"
    assert body["variables"]["model"] == "large"
    assert body["allowPhonePurchase"] is False  # the prod stage's setting
    assert "manifestHash" not in body and body["manifest"]["schemaVersion"] == 2
    assert apply.headers["Idempotency-Key"] == body["idempotencyKey"] == apply_key(body["manifest"], "prod", True)
    assert "Deployment dep_1 SUCCEEDED." in out.getvalue()


@respx.mock
def test_cli_deploy_prints_what_autessa_made_and_the_late_warnings(project_dir, monkeypatch):
    monkeypatch.setenv("AUTESSA_DEPLOY_KEY_DEV", "dk")
    _mock_deploy(preview={"changes": [], "warnings": ['External agent "AfterHoursAgent": Only recording.']})
    respx.get(f"{BASE}/clients/deploy/deployments/dep_1").mock(return_value=httpx.Response(200, json={
        "deploymentId": "dep_1", "status": "SUCCEEDED",
        "changes": [
            {"logicalId": "AfterHoursAgent", "kind": "externalAgents", "action": "CREATE", "outputs": {"firewallId": "fw_1"},
             "warnings": ["Only recording.", "Nothing received yet."]},
            {"logicalId": "LookupOrder", "kind": "tools", "action": "NOOP"},
        ],
    }))
    out = io.StringIO()
    assert run(["deploy", "--stage", "dev", "--dir", str(project_dir), "-y"], out=out, err=io.StringIO(), client_factory=_factory) == 0
    assert out.getvalue().split("Deployment dep_1 SUCCEEDED.\n")[1] == (
        "  AfterHoursAgent: firewallId fw_1\n  warning: AfterHoursAgent: Nothing received yet.\n"
    )


@respx.mock
def test_cli_deploy_failure_and_refusals(project_dir, monkeypatch):
    monkeypatch.setenv("AUTESSA_DEPLOY_KEY_DEV", "dk")
    _mock_deploy(preview={"changes": []}, final_status="FAILED")
    err = io.StringIO()
    assert run(["deploy", "--stage", "dev", "--dir", str(project_dir), "-y"], out=io.StringIO(), err=err, client_factory=_factory) == 1
    assert "Tool failed to compile" in err.getvalue()
    # widening changes with --fail-on-widen are refused before anything is applied
    respx.post(f"{BASE}/clients/deploy/preview").mock(return_value=httpx.Response(200, json=PREVIEW))
    apply = respx.post(f"{BASE}/clients/deploy/apply").mock(
        return_value=httpx.Response(200, json={"deploymentId": "dep_1", "status": "RUNNING"})
    )
    applied_before = apply.call_count
    assert run(["deploy", "--stage", "dev", "--dir", str(project_dir), "-y"], out=io.StringIO(), err=io.StringIO(), client_factory=_factory) == 3
    assert apply.call_count == applied_before
    respx.get(f"{BASE}/clients/deploy/deployments/dep_1").mock(return_value=httpx.Response(200, json={"deploymentId": "dep_1", "status": "SUCCEEDED"}))
    assert run(["deploy", "--stage", "dev", "--dir", str(project_dir), "-y", "--allow-widen"], out=io.StringIO(), err=io.StringIO(), client_factory=_factory) == 0
    assert apply.call_count == applied_before + 1
    # without --yes and without a terminal, nothing is deployed
    assert run(["deploy", "--stage", "dev", "--dir", str(project_dir), "--allow-widen"], out=io.StringIO(), err=io.StringIO(), client_factory=_factory) == 1


@respx.mock
def test_cli_deploy_refuses_purchase_without_allow_purchase(project_dir, monkeypatch):
    monkeypatch.setenv("AUTESSA_DEPLOY_KEY_DEV", "dk")
    routes = _mock_deploy(preview=PURCHASE_PREVIEW)
    out, err = io.StringIO(), io.StringIO()
    assert run(["deploy", "--stage", "dev", "--dir", str(project_dir), "-y"], out=out, err=err, client_factory=_factory) == 4
    assert not routes["apply"].called
    assert "WILL PURCHASE" in out.getvalue() and "--allow-purchase" in err.getvalue()
    # --allow-widen does not allow a purchase
    assert run(["deploy", "--stage", "dev", "--dir", str(project_dir), "-y", "--allow-widen"], out=io.StringIO(), err=io.StringIO(), client_factory=_factory) == 4
    assert not routes["apply"].called
    assert run(["deploy", "--stage", "dev", "--dir", str(project_dir), "-y", "--allow-purchase"], out=io.StringIO(), err=io.StringIO(), client_factory=_factory) == 0
    body = json.loads(routes["apply"].calls.last.request.content)
    assert body["allowPhonePurchase"] is True
    # both refusals: widening (3) wins over purchase (4)
    both = {**PURCHASE_PREVIEW, "changes": PURCHASE_PREVIEW["changes"] + PREVIEW["changes"]}
    respx.post(f"{BASE}/clients/deploy/preview").mock(return_value=httpx.Response(200, json=both))
    assert run(["deploy", "--stage", "dev", "--dir", str(project_dir), "-y"], out=io.StringIO(), err=io.StringIO(), client_factory=_factory) == 3
    assert run(["deploy", "--stage", "dev", "--dir", str(project_dir), "-y", "--allow-widen"], out=io.StringIO(), err=io.StringIO(), client_factory=_factory) == 4
    # usage errors exit 2
    assert run(["deploy", "--dir", str(project_dir)], out=io.StringIO(), err=io.StringIO(), client_factory=_factory) == 2
    respx.post(f"{BASE}/clients/deploy/preview").mock(return_value=httpx.Response(200, json=PURCHASE_PREVIEW))
    # diff only reports
    assert run(["diff", "--stage", "dev", "--dir", str(project_dir)], out=io.StringIO(), err=io.StringIO(), client_factory=_factory) == 0


@respx.mock
def test_deploy_client_allow_purchase():
    from autessa.cdk import PurchaseNotAllowedError, WidensAccessError

    preview = respx.post(f"{BASE}/clients/deploy/preview").mock(return_value=httpx.Response(200, json=PURCHASE_PREVIEW))
    apply = respx.post(f"{BASE}/clients/deploy/apply").mock(return_value=httpx.Response(200, json={"deploymentId": "dep_9", "status": "RUNNING"}))
    client = DeployClient("dk", base_url=BASE)
    manifest = {"schemaVersion": 2, "resources": {}}
    with pytest.raises(PurchaseNotAllowedError) as exc:
        client.deploy(manifest, "dev", allow_phone_purchase=True)
    assert exc.value.count == 1 and "allow_purchase=True" in str(exc.value) and not apply.called
    assert not isinstance(exc.value, WidensAccessError)
    assert json.loads(preview.calls.last.request.content)["allowPhonePurchase"] is True
    started = client.deploy(manifest, "dev", allow_purchase=True, allow_phone_purchase=True, wait=False)
    assert started.deployment_id == "dep_9"
    assert json.loads(apply.calls.last.request.content)["allowPhonePurchase"] is True
    client.preview(manifest, "dev")
    assert "allowPhonePurchase" not in json.loads(preview.calls.last.request.content)


@respx.mock
def test_cli_fanout_deploys_each_tenant(project_dir, monkeypatch):
    monkeypatch.setenv("AUTESSA_DEPLOY_KEY_FANOUT_CUSTA", "dk_a")
    monkeypatch.setenv("AUTESSA_DEPLOY_KEY_FANOUT_CUSTB", "dk_b")
    preview = respx.post(f"{BASE}/clients/deploy/preview").mock(return_value=httpx.Response(200, json={"changes": []}))
    respx.get(f"{BASE}/clients/deploy/files/missing").mock(return_value=httpx.Response(200, json={"hashes": []}))
    assert run(["diff", "--stage", "customers", "--dir", str(project_dir)], out=io.StringIO(), err=io.StringIO(), client_factory=_factory) == 0
    assert [c.request.headers["Authorization"] for c in preview.calls] == ["dk_a", "dk_b"]


@respx.mock
def test_cli_missing_key_is_a_plain_error(project_dir, monkeypatch):
    # A deploy key in the developer's own shell must not make this test pass a key it never set.
    for name in ("AUTESSA_DEPLOY_KEY_DEV", "AUTESSA_DEPLOY_KEY"):
        monkeypatch.delenv(name, raising=False)
    err = io.StringIO()
    assert run(["diff", "--stage", "dev", "--dir", str(project_dir)], out=io.StringIO(), err=err, client_factory=_factory) == 1
    assert "AUTESSA_DEPLOY_KEY_DEV" in err.getvalue()


@respx.mock
def test_cli_rollback_and_deployments(project_dir, monkeypatch):
    monkeypatch.setenv("AUTESSA_DEPLOY_KEY_DEV", "dk")
    rb = respx.post(f"{BASE}/clients/deploy/rollback").mock(return_value=httpx.Response(200, json={"deploymentId": "dep_1", "status": "RUNNING"}))
    respx.get(f"{BASE}/clients/deploy/deployments/dep_1").mock(return_value=httpx.Response(200, json={"deploymentId": "dep_1", "status": "ROLLED_BACK"}))
    lst = respx.get(f"{BASE}/clients/deploy/deployments").mock(
        side_effect=[
            httpx.Response(200, json={"items": [{"deploymentId": "dep_2", "status": "SUCCEEDED", "startedAt": "2026-11-04T10:00:00Z"}], "nextCursor": "c"}),
            httpx.Response(200, json={"items": [{"deploymentId": "dep_1", "status": "FAILED"}]}),
        ]
    )
    out = io.StringIO()
    assert run(["rollback", "--stage", "dev", "--dir", str(project_dir), "--to", "dep_0"], out=out, err=io.StringIO(), client_factory=_factory) == 0
    assert json.loads(rb.calls.last.request.content) == {"stage": "dev", "toDeploymentId": "dep_0"}
    assert "ROLLED_BACK" in out.getvalue()
    out = io.StringIO()
    assert run(["deployments", "--stage", "dev", "--dir", str(project_dir)], out=out, err=io.StringIO(), client_factory=_factory) == 0
    assert "dep_2" in out.getvalue() and "dep_1" in out.getvalue()
    assert lst.calls[0].request.url.params["stage"] == "dev"


@respx.mock
def test_publish_sends_the_stage_and_the_listing_with_the_stage_key(project_dir, monkeypatch):
    monkeypatch.setenv("AUTESSA_DEPLOY_KEY_PROD", "dk_prod")
    monkeypatch.setenv("GITHUB_ACTIONS", "false")
    (project_dir / "autessa.listing.yaml").write_text(
        "slug: support-desk\nname: Support desk\ntags: [support]\nthumbnail: https://img.example.test/c.png\naudience: ORGANIZATION\n",
        encoding="utf-8",
    )
    route = respx.post(f"{BASE}/clients/deploy/marketplace/publish").mock(
        return_value=httpx.Response(
            200, json={"templateId": "tpl1", "slug": "support-desk", "version": "1.2.0", "created": True, "reviewStatus": "PENDING_REVIEW"}
        )
    )
    stage, result = publish(
        project_dir, stage="prod", version="1.2.0", changelog="New tools", release="review", notes="Please look",
        client_factory=_factory,
    )
    assert stage.name == "prod"
    assert result.created is True and result.review_status == "PENDING_REVIEW"
    assert route.call_count == 1
    req = route.calls.last.request
    assert req.headers["Authorization"] == "dk_prod"
    assert req.headers["X-Autessa-Deploy-Source"] == "CLI"
    assert json.loads(req.content) == {
        "stage": "prod", "project": "order-desk", "slug": "support-desk", "name": "Support desk", "tags": ["support"],
        "thumbnailUrl": "https://img.example.test/c.png", "audience": "ORGANIZATION", "version": "1.2.0",
        "changelog": "New tools", "release": "REVIEW", "submissionNotes": "Please look",
    }


@respx.mock
def test_publish_refuses_what_the_server_would_refuse_before_any_call(project_dir, monkeypatch):
    monkeypatch.setenv("AUTESSA_DEPLOY_KEY_PROD", "dk_prod")
    route = respx.post(f"{BASE}/clients/deploy/marketplace/publish").mock(return_value=httpx.Response(500, json={}))
    listing = project_dir / "autessa.listing.yaml"
    with pytest.raises(ListingError, match="No autessa.listing.yaml"):
        publish(project_dir, stage="prod", client_factory=_factory)
    listing.write_text("slug: Bad Slug\n", encoding="utf-8")
    with pytest.raises(ListingError, match="slug must be"):
        publish(project_dir, stage="prod", client_factory=_factory)
    listing.write_text("slug: ok-slug\nprice: 5\n", encoding="utf-8")
    with pytest.raises(ListingError, match='unknown field "price"'):
        load_listing(project_dir)
    listing.write_text("slug: ok-slug\ntags: support\n", encoding="utf-8")
    with pytest.raises(ListingError, match="tags must be a list of strings"):
        load_listing(project_dir)
    listing.write_text("slug: ok-slug\naudience: EVERYONE\n", encoding="utf-8")
    with pytest.raises(ListingError, match="audience must be"):
        load_listing(project_dir)
    listing.write_text("slug: ok-slug\n", encoding="utf-8")
    with pytest.raises(StageError, match="one --stage"):
        publish(project_dir, stage="customers", client_factory=_factory)
    with pytest.raises(ValueError, match="version must look like"):
        publish(project_dir, stage="prod", version="v2", client_factory=_factory)
    with pytest.raises(ValueError, match="release must be"):
        publish(project_dir, stage="prod", release="public", client_factory=_factory)  # type: ignore[arg-type]
    assert route.call_count == 0


@respx.mock
def test_cli_publish(project_dir, monkeypatch):
    monkeypatch.setenv("AUTESSA_DEPLOY_KEY_DEV", "dk_dev")
    (project_dir / "autessa.listing.yml").write_text("slug: order-desk\nname: Order desk\n", encoding="utf-8")
    route = respx.post(f"{BASE}/clients/deploy/marketplace/publish").mock(
        return_value=httpx.Response(
            200, json={"slug": "order-desk", "version": "1.0.1", "release": "DRAFT", "warnings": ["No thumbnail."]}
        )
    )
    out, err = io.StringIO(), io.StringIO()
    assert run(["publish", "--stage", "dev", "--dir", str(project_dir), "--changelog", "Faster"], out=out, err=err, client_factory=_factory) == 0
    assert out.getvalue().strip() == "dev -> order-desk published version 1.0.1"
    assert "warning: No thumbnail." in err.getvalue()
    body = json.loads(route.calls.last.request.content)
    assert body == {"stage": "dev", "project": "order-desk", "slug": "order-desk", "name": "Order desk", "changelog": "Faster", "release": "DRAFT"}
    out = io.StringIO()
    args = ["publish", "--stage", "dev", "--dir", str(project_dir), "--listing-version", "1.0.1", "--release", "company", "--json"]
    assert run(args, out=out, err=io.StringIO(), client_factory=_factory) == 0
    assert json.loads(out.getvalue())["stage"] == "dev"
    assert json.loads(route.calls.last.request.content)["release"] == "COMPANY"
    # Refusals before any request: a fanout group, a bad version, an unknown release (a usage error).
    sent = route.call_count
    err = io.StringIO()
    assert run(["publish", "--stage", "customers", "--dir", str(project_dir)], out=io.StringIO(), err=err, client_factory=_factory) == 1
    assert "one --stage" in err.getvalue()
    err = io.StringIO()
    assert run(["publish", "--stage", "dev", "--dir", str(project_dir), "--listing-version", "1.2"], out=io.StringIO(), err=err, client_factory=_factory) == 1
    assert "version must look like 1.2.0" in err.getvalue()
    assert run(["publish", "--stage", "dev", "--dir", str(project_dir), "--release", "public"], out=io.StringIO(), err=io.StringIO(), client_factory=_factory) == 2
    assert route.call_count == sent
    # The server answers that the listing already has the version.
    route.mock(return_value=httpx.Response(200, json={"slug": "order-desk", "version": "1.0.1", "unchanged": True}))
    out = io.StringIO()
    assert run(["publish", "--stage", "dev", "--dir", str(project_dir), "--listing-version", "1.0.1"], out=out, err=io.StringIO(), client_factory=_factory) == 0
    assert "order-desk already has version 1.0.1" in out.getvalue()
    # A refused request (no MARKETPLACE_PUBLISH scope) is exit 1.
    route.mock(return_value=httpx.Response(403, json={"errors": ["Missing scope MARKETPLACE_PUBLISH"]}))
    err = io.StringIO()
    assert run(["publish", "--stage", "dev", "--dir", str(project_dir)], out=io.StringIO(), err=err, client_factory=_factory) == 1
    assert "Autessa error" in err.getvalue()


@respx.mock
def test_cli_pull(tmp_path, monkeypatch):
    (tmp_path / "autessa.stages.yaml").write_text("stages:\n  - name: dev\n    tenant: tnDev01\n    deployKeyEnv: DK\n", encoding="utf-8")
    monkeypatch.setenv("DK", "dk")
    export = respx.get(f"{BASE}/clients/deploy/export").mock(
        return_value=httpx.Response(
            200,
            json={
                "manifest": {
                    "schemaVersion": 2,
                    "metadata": {"name": "pulled"},
                    "resources": {"tools": [{"logicalId": "T", "tool": {"name": "T"}, "source": {"path": "tools/t.as", "hash": "sha256:" + "0" * 64}}]},
                },
                "files": [{"path": "tools/t.as", "hash": "sha256:x", "url": "https://files.test/t.as"}],
            },
        )
    )
    respx.get("https://files.test/t.as").mock(return_value=httpx.Response(200, content=b"function main() {}"))
    out = io.StringIO()
    assert run(["pull", "--stage", "dev", "--dir", str(tmp_path), "--resources", "T"], out=out, err=io.StringIO(), client_factory=_factory) == 0
    assert export.calls.last.request.url.params["resources"] == "T"
    assert (tmp_path / "tools/t.as").read_bytes() == b"function main() {}"
    pulled = (tmp_path / "autessa.yaml").read_text()
    assert "pulled" in pulled
    import hashlib

    tool = build(tmp_path).manifest["resources"]["tools"][0]
    assert tool["source"] == {"path": "tools/t.as", "hash": "sha256:" + hashlib.sha256(b"function main() {}").hexdigest()}
    # a second pull will not overwrite without --force
    assert run(["pull", "--stage", "dev", "--dir", str(tmp_path)], out=io.StringIO(), err=io.StringIO(), client_factory=_factory) == 1


def test_cli_build(project_dir):
    out = io.StringIO()
    assert run(["build", "--dir", str(project_dir)], out=out, err=io.StringIO()) == 0
    assert "manifest.json" in out.getvalue()
    assert run(["build", "--skip-build", "--dir", str(project_dir)], out=io.StringIO(), err=io.StringIO()) == 0


def test_cli_synth_is_gone_and_help_lists_exit_codes(project_dir, capsys):
    assert run(["synth", "--dir", str(project_dir)], out=io.StringIO(), err=io.StringIO()) == 2
    assert run(["diff", "--stage", "dev", "--fail-on-widens"], out=io.StringIO(), err=io.StringIO()) == 2
    assert run(["--help"]) == 0
    text = capsys.readouterr().out
    assert text.startswith("usage: autessa-cdk") and "build" in text
    assert "7  Refused: the offline checks found a problem" in text


@respx.mock
def test_deploy_client_schema_and_batches(monkeypatch):
    monkeypatch.setattr("autessa.cdk.deploy.UPLOAD_BATCH_FILES", 2)
    respx.get(f"{BASE}/clients/deploy/schema").mock(return_value=httpx.Response(200, json={"title": "Autessa Manifest v2"}))
    files = respx.post(f"{BASE}/clients/deploy/files").mock(return_value=httpx.Response(200, json={"hashes": []}))
    c = DeployClient("dk", base_url=BASE)
    assert c.schema()["title"] == "Autessa Manifest v2"
    c.upload_files({f"sha256:{i}": (f"f{i}.as", b"x") for i in range(5)})
    assert files.call_count == 3
    assert c.missing_files([]) == []
    with pytest.raises(Exception):
        DeployClient()  # no AUTESSA_DEPLOY_KEY


def test_legacy_placeholders_are_rewritten(tmp_path):
    (tmp_path / "autessa.yaml").write_text(
        "project: p\nvariables: {model: {defaultValue: small}}\nresources:\n  agents:\n"
        "    - logicalId: A\n      agent: {model: '{{var.model}}', hi: 'Hi ${var.model}', who: '{{user.id}}'}\n",
        encoding="utf-8",
    )
    agent = build(tmp_path).manifest["resources"]["agents"][0]["agent"]
    assert agent == {"model": "{{model}}", "hi": "Hi {{model}}", "who": "{{user.id}}"}


@respx.mock
def test_deploy_client_refuses_widening_unless_allowed():
    from autessa.cdk.deploy import WidensAccessError

    _mock_deploy()
    respx.get(f"{BASE}/clients/deploy/deployments/dep_1").mock(return_value=httpx.Response(200, json={"deploymentId": "dep_1", "status": "SUCCEEDED"}))
    client = DeployClient("autessa_deploy:k1:s3cr3t", base_url=BASE)
    with pytest.raises(WidensAccessError) as exc:
        client.deploy({"schemaVersion": 2}, "dev")
    assert exc.value.count == 1
    assert not [c for c in respx.calls if c.request.url.path.endswith("/apply")]  # nothing applied
    done = client.deploy({"schemaVersion": 2}, "dev", allow_widen=True)
    assert done.status == "SUCCEEDED"
    sent = [c.request for c in respx.calls if c.request.url.path.endswith("/apply")]
    assert len(sent) == 1 and sent[0].headers["Authorization"] == "autessa_deploy:k1:s3cr3t"


@respx.mock
def test_big_manifest_goes_by_hash(project_dir, monkeypatch):
    import autessa.cdk.cli as cli

    monkeypatch.setattr(cli, "MANIFEST_INLINE_LIMIT", 10)
    monkeypatch.setenv("AUTESSA_DEPLOY_KEY_DEV", "dk")
    routes = _mock_deploy(preview={"changes": []})
    assert run(["diff", "--stage", "dev", "--dir", str(project_dir)], out=io.StringIO(), err=io.StringIO(), client_factory=_factory) == 0
    body = json.loads(routes["preview"].calls.last.request.content)
    assert "manifest" not in body and body["manifestHash"].startswith("sha256:")
    assert body["manifestHash"] in routes["missing"].calls.last.request.url.params["hashes"].split(",")


# -- app settings and role permissions ----------------------------------------------


def _app_project(tmp_path, **app):
    (tmp_path / "apps/portal").mkdir(parents=True)
    (tmp_path / "apps/portal/home.html").write_text("<h1>hi</h1>", encoding="utf-8")
    p = Project("demo")
    App(p, "Portal", dir="apps/portal", **app)
    return p


def test_app_settings_reach_the_manifest(tmp_path):
    p = _app_project(
        tmp_path,
        entry="home.html",
        custom_domain="orders.example.com",
        auth={
            "mode": "custom_auth",
            "public_slug": "orders",
            "auth_table_name": "Customers",
            "require_email_verification": True,
            "enabled_providers": ["password", "GOOGLE"],
            "session_duration_hours": 12,
        },
    )
    result = build(tmp_path, fragment=p.to_fragment())
    app = result.manifest["apps"][0]
    assert app["entry"] == "home.html" and app["customDomain"] == "orders.example.com"
    assert app["auth"] == {
        "mode": "CUSTOM_AUTH",
        "publicSlug": "orders",
        "authTableName": "Customers",
        "requireEmailVerification": True,
        "enabledProviders": ["PASSWORD", "GOOGLE"],
        "sessionDurationHours": 12,
    }
    assert result.warnings == []
    validate_manifest(result.manifest)


def test_app_entry_must_be_one_of_its_files(tmp_path):
    with pytest.raises(BuildError, match="entry 'nope.html' is not one of its files"):
        build(tmp_path, fragment=_app_project(tmp_path, entry="nope.html").to_fragment())


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"auth": {"mode": "AUTH_CODE", "public_slug": "x"}}, "can't turn on AUTH_CODE"),
        ({"auth": {"mode": "auth_code"}}, "can't turn on AUTH_CODE"),
        ({"auth": {"mode": "company"}}, "auth mode must be one of"),
        ({"auth": {"mode": "PUBLIC"}}, "public_slug is required for PUBLIC"),
        ({"auth": {"mode": "TOKEN", "public_slug": "x", "code": "1234"}}, "unknown settings"),
        ({"auth": {"mode": "CUSTOM_AUTH", "public_slug": "x", "enabled_providers": ["OKTA"]}}, "enabled_providers can name"),
        ({"auth": {"mode": "COMPANY_MEMBERS"}, "custom_domain": "a.example.com"}, "custom domain needs"),
    ],
)
def test_app_settings_a_deploy_would_refuse(kwargs, message):
    with pytest.raises(ConstructError, match=message):
        App(Project("demo"), "Portal", dir="apps/portal", **kwargs)


def test_pulled_app_on_an_access_code_passes_through(tmp_path):
    """Export returns AUTH_CODE for an app already on it; only a construct can't turn it on."""
    frag = {"apps": [{"logicalId": "Portal", "name": "Portal", "files": [], "auth": {"mode": "AUTH_CODE", "publicSlug": "x"}}]}
    assert build(tmp_path, fragment=frag).manifest["apps"][0]["auth"]["mode"] == "AUTH_CODE"


@pytest.mark.parametrize("names", [["FAQ_READ"], ["faq_write"], ["TABLE_READ", "Support-Tickets_WRITE"], ["SUPPORTTICKETS_READ"]])
def test_role_permissions_reach_the_manifest(tmp_path, names):
    p = Project("demo")
    Table(p, "Faq", columns=[Column("q", "LONG_TEXT")])
    Table(p, "support_tickets", columns=[Column("subject", "SHORT_TEXT")])
    Role(p, "Reader", permissions=names)
    result = build(tmp_path, fragment=p.to_fragment())
    assert result.manifest["permissions"]["roles"][0]["permissions"] == names
    assert result.warnings == []


@pytest.mark.parametrize("name", ["AGENT_USE", "ORDERS_READ", "FAQ", "FAQ_DELETE"])
def test_role_permissions_the_server_would_refuse(tmp_path, name):
    p = Project("demo")
    Table(p, "Faq", columns=[Column("q", "LONG_TEXT")])
    Role(p, "Reader", permissions=[name])
    with pytest.raises(BuildError, match=f'permission "{name}" must be <table>_READ or <table>_WRITE'):
        build(tmp_path, fragment=p.to_fragment())


def test_read_only_permission_needs_columns(tmp_path):
    p = Project("demo")
    Table(p, "Faq", columns=[])
    Role(p, "Reader", permissions=["FAQ_READ"])
    with pytest.raises(BuildError, match="lists no columns"):
        build(tmp_path, fragment=p.to_fragment())


@respx.mock
def test_missing_files_reads_either_name(opts):
    route = respx.get(f"{BASE}/clients/deploy/files/missing")
    client = DeployClient(**opts)
    route.mock(return_value=httpx.Response(200, json={"missing": ["a"], "hashes": ["a"]}))
    assert client.missing_files(["a", "b"]) == ["a"]
    route.mock(return_value=httpx.Response(200, json={"hashes": ["b"]}))
    assert client.missing_files(["a", "b"]) == ["b"]


# -- adopt, destructive and references ---------------------------------------

ADOPT_PREVIEW = {
    "adopts": True,
    "destructive": True,
    "changes": [
        {"logicalId": "Orders", "kind": "tables", "action": "CREATE", "adopted": True,
         "fields": ["ADOPT existing resource"], "note": "Already in this tenant under this name."},
        {"logicalId": "Notes", "kind": "tables", "action": "UPDATE", "destructive": True,
         "fields": ["-column old (deletes its data)", "+column fresh"]},
    ],
}


def test_diff_marks_adopt_and_deletes_data():
    text = format_diff(ADOPT_PREVIEW, stage="dev")
    assert "^ ADOPT  tables" in text and "Already in this tenant under this name." in text
    assert "# DELETES DATA  tables" in text and "-column old (deletes its data)" in text
    assert "1 ADOPT, 1 DELETES DATA" in text
    assert "deploy needs --adopt" in text and "deploy needs --allow-destructive" in text
    assert "ADOPT existing resource" not in text
    from autessa.cdk import count_adopted, count_destructive
    assert count_adopted({"adopts": True, "changes": []}) == 1
    assert count_destructive({"destructive": True, "changes": []}) == 1
    assert count_adopted({"changes": [{"fields": ["ADOPT existing resource"]}]}) == 1
    assert count_destructive({"changes": []}) == 0


@respx.mock
def test_cli_deploy_refuses_adopt_and_destructive(project_dir, monkeypatch):
    monkeypatch.setenv("AUTESSA_DEPLOY_KEY_DEV", "dk")
    routes = _mock_deploy(preview=ADOPT_PREVIEW)

    def deploy(*flags):
        out, err = io.StringIO(), io.StringIO()
        code = run(["deploy", "--stage", "dev", "--dir", str(project_dir), "-y", *flags], out=out, err=err, client_factory=_factory)
        return code, err.getvalue()

    code, err = deploy()
    assert code == 5 and "--adopt" in err and not routes["apply"].called
    code, err = deploy("--adopt")
    assert code == 6 and "--allow-destructive" in err and not routes["apply"].called
    code, _ = deploy("--adopt", "--allow-destructive")
    assert code == 0
    body = json.loads(routes["apply"].calls.last.request.content)
    assert body["adopt"] is True and body["allowDestructive"] is True


def test_deploy_client_adopt_and_destructive():
    client = DeployClient("dk", base_url=BASE)
    manifest = {"schemaVersion": 2}
    with respx.mock:
        preview = respx.post(f"{BASE}/clients/deploy/preview").mock(return_value=httpx.Response(200, json=ADOPT_PREVIEW))
        apply = respx.post(f"{BASE}/clients/deploy/apply").mock(
            return_value=httpx.Response(200, json={"deploymentId": "dep_1", "status": "RUNNING"})
        )
        with pytest.raises(AdoptNotAllowedError, match="adopt=True") as exc:
            client.deploy(manifest, "dev")
        assert exc.value.count == 1 and "adopt" not in json.loads(preview.calls.last.request.content)
        with pytest.raises(DestructiveNotAllowedError, match="allow_destructive=True"):
            client.deploy(manifest, "dev", adopt=True)
        assert not apply.called
        client.deploy(manifest, "dev", adopt=True, allow_destructive=True, wait=False)
        for route in (preview, apply):
            body = json.loads(route.calls.last.request.content)
            assert body["adopt"] is True and body["allowDestructive"] is True


def test_export_asks_for_the_stage():
    client = DeployClient("dk", base_url=BASE)
    with respx.mock:
        route = respx.get(f"{BASE}/clients/deploy/export").mock(return_value=httpx.Response(200, json={"manifest": {}, "files": []}))
        client.export(stage="dev")
        assert route.calls.last.request.url.params["stage"] == "dev"
        client.export()
        assert "stage" not in route.calls.last.request.url.params


def test_references_in():
    assert references_in("a {{ref:One}} b {{ ref:Two.x }} {{One}} {{ref:One}}") == ["One", "Two.x"]


def _tool_fragment(*tools, apps=None):
    return {"metadata": {"name": "x"}, "resources": {"tools": list(tools)}, "apps": apps or []}


def test_id_ref_and_tokens_stay_in_the_manifest(tmp_path):
    p = Project("x")
    a = Tool(p, "A", source="a.as")
    assert a.id_ref == "{{ref:A}}"
    (tmp_path / "a.as").write_text("call('{{ref:B}}')", encoding="utf-8")
    (tmp_path / "b.as").write_text("call('{{ref:A}}')", encoding="utf-8")
    result = build(tmp_path, skip_build=True, fragment=_tool_fragment(
        {"logicalId": "A", "source": "a.as"}, {"logicalId": "B", "source": "b.as", "tool": {"next": "{{ref:A}}"}},
    ))
    assert result.manifest["resources"]["tools"][1]["tool"]["next"] == "{{ref:A}}"
    assert resolve_variables(result.manifest, {})["resources"]["tools"][1]["tool"]["next"] == "{{ref:A}}"


def test_build_refuses_an_unknown_reference(tmp_path):
    (tmp_path / "a.as").write_text("call('{{ref:Gone}}')", encoding="utf-8")
    with pytest.raises(BuildError, match=r'Tool "A" names \{\{ref:Gone\}\}, which is not a project table'):
        build(tmp_path, skip_build=True, fragment=_tool_fragment({"logicalId": "A", "source": "a.as"}))
    (tmp_path / "b.as").write_text("", encoding="utf-8")
    with pytest.raises(BuildError, match=r"names \{\{ref:Nope\}\}"):
        build(tmp_path, skip_build=True, fragment=_tool_fragment({"logicalId": "B", "source": "b.as", "tool": {"next": "{{ref:Nope}}"}}))
    web = tmp_path / "web"
    web.mkdir()
    (web / "index.html").write_text('<a data-a="{{ref:B}}" data-b="{{ref:Portal}}" data-c="{{ref:Lost}}"></a>', encoding="utf-8")
    with pytest.raises(BuildError, match=r'App "Portal", file index.html, names \{\{ref:Lost\}\}'):
        build(tmp_path, skip_build=True, fragment=_tool_fragment(
            {"logicalId": "B", "source": "b.as"}, apps=[{"logicalId": "Portal", "dir": "web"}],
        ))


def test_a_permission_left_as_it_is_is_not_an_access_change():
    # A role kept because prune is off comes back NOOP with the same before and after: no "! access" line, no count.
    preview = {"changes": [
        {"action": "CREATE", "kind": "tools", "logicalId": "Lookup"},
        {"action": "NOOP", "kind": "role", "logicalId": "Staff", "note": "Removed from the project; kept because prune is off.",
         "permission": {"subject": "role Staff", "before": "14 table policies, 1 assignee",
                        "after": "14 table policies, 1 assignee", "widens": False}},
    ], "driftedPermissions": [], "warnings": []}
    text = format_diff(preview, stage="dev")
    assert "! access" not in text and [line for line in text.splitlines() if "Staff" in line] == ["  - role Staff"]
    assert summary(preview)["access"] == 0


@respx.mock
def test_every_deploy_request_names_the_stage_tenant(project_dir, monkeypatch):
    monkeypatch.setenv("AUTESSA_DEPLOY_KEY_PROD", "dk_prod:secret")
    monkeypatch.setenv("AUTESSA_BASE_URL", BASE)
    _mock_deploy(preview={"changes": [{"logicalId": "Orders", "kind": "Table", "action": "CREATE"}]})
    out = io.StringIO()
    assert run(["deploy", "--stage", "prod", "--dir", str(project_dir), "--yes"], out=out, err=io.StringIO()) == 0, out.getvalue()
    sent = [c.request for c in respx.calls]
    assert len(sent) > 2
    assert all(r.headers.get("X-Autessa-Tenant") == "tnProd01" for r in sent)


@respx.mock
def test_a_key_for_another_tenant_is_refused_and_the_reason_shown(project_dir, monkeypatch):
    monkeypatch.setenv("AUTESSA_DEPLOY_KEY_DEV", "dk_other:secret")
    monkeypatch.setenv("AUTESSA_BASE_URL", BASE)
    refusal = "This deploy key belongs to a different company, not tnDev01 (the tenant this stage names). Nothing was changed."
    respx.route(host="api.test").mock(return_value=httpx.Response(403, json={"errors": [refusal]}))
    err = io.StringIO()
    assert run(["deploy", "--stage", "dev", "--dir", str(project_dir), "--yes"], out=io.StringIO(), err=err) == 1
    assert refusal in err.getvalue()
    assert not any(c.request.url.path == "/clients/deploy/apply" for c in respx.calls)


REMOVE_PREVIEW = {
    "project": "order-desk",
    "stage": "dev",
    "fingerprint": "fp_1",
    "steps": [
        {"kind": "Table", "logicalId": "Orders", "action": "REMOVE", "rows": 1200, "destructive": True},
        {"kind": "Tool", "logicalId": "LookupOrder", "action": "REMOVE", "destructive": False},
        {"kind": "Agent", "logicalId": "Shared", "action": "RELEASE", "note": "Adopted: stays in the tenant.", "destructive": False},
    ],
    "nothingToRemove": False,
    "deletesData": True,
    "needsOperatorApproval": False,
    "warnings": [],
}


def _project_name(project_dir):
    from autessa.cdk.build import load_project

    return load_project(project_dir)[0]["metadata"]["name"]


@respx.mock
def test_cli_remove_previews_then_needs_the_project_name(project_dir, monkeypatch):
    monkeypatch.setenv("AUTESSA_DEPLOY_KEY_DEV", "dk")
    name = _project_name(project_dir)
    preview = respx.post(f"{BASE}/clients/deploy/remove/preview").mock(
        return_value=httpx.Response(200, json={**REMOVE_PREVIEW, "project": name}))
    remove = respx.post(f"{BASE}/clients/deploy/remove").mock(
        return_value=httpx.Response(200, json={"deploymentId": "dep_9", "status": "RUNNING"}))
    respx.get(f"{BASE}/clients/deploy/deployments/dep_9").mock(
        return_value=httpx.Response(200, json={"deploymentId": "dep_9", "status": "SUCCEEDED"}))
    base = ["remove", "--stage", "dev", "--dir", str(project_dir)]

    out, err = io.StringIO(), io.StringIO()
    assert run([*base, "--preview"], out=out, err=err, client_factory=_factory) == 0
    text = out.getvalue()
    assert "Orders  (1,200 rows)  DELETES DATA" in text and "RELEASE" in text and "This DELETES DATA" in text
    assert json.loads(preview.calls.last.request.content) == {"project": name, "stage": "dev"}
    assert not remove.called

    # Not a terminal and no --confirm: nothing removed.
    assert run(base, out=io.StringIO(), err=err, client_factory=_factory) == 1
    assert "--confirm" in err.getvalue() and not remove.called
    err = io.StringIO()
    assert run([*base, "--confirm", "other"], out=io.StringIO(), err=err, client_factory=_factory) == 1
    assert "Nothing removed" in err.getvalue() and not remove.called

    out = io.StringIO()
    assert run([*base, "--confirm", name, "--revoke-deploy-keys"], out=out, err=io.StringIO(), client_factory=_factory) == 0
    assert json.loads(preview.calls.last.request.content) == {"project": name, "stage": "dev", "revokeDeployKeys": True}
    assert json.loads(remove.calls.last.request.content) == {
        "project": name, "stage": "dev", "confirm": name, "fingerprint": "fp_1", "revokeDeployKeys": True}
    assert "Removal dep_9 SUCCEEDED" in out.getvalue()


@respx.mock
def test_cli_remove_with_nothing_left_sends_no_removal(project_dir, monkeypatch):
    monkeypatch.setenv("AUTESSA_DEPLOY_KEY_DEV", "dk")
    respx.post(f"{BASE}/clients/deploy/remove/preview").mock(return_value=httpx.Response(200, json={
        "project": "gone", "stage": "dev", "fingerprint": "fp_0", "steps": [], "nothingToRemove": True}))
    remove = respx.post(f"{BASE}/clients/deploy/remove")
    out = io.StringIO()
    code = run(["remove", "--stage", "dev", "--dir", str(project_dir), "--project", "gone", "--confirm", "gone"],
               out=out, err=io.StringIO(), client_factory=_factory)
    assert code == 0 and "nothing left" in out.getvalue() and not remove.called


def test_remove_needs_the_preview_and_the_name():
    client = DeployClient("dk", base_url=BASE)
    with pytest.raises(ValueError, match="fingerprint"):
        client.remove("p", "dev", confirm="p", fingerprint="")
    with pytest.raises(ValueError, match="exactly"):
        client.remove("p", "dev", confirm="P", fingerprint="fp")
