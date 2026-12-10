"""App keys, verify-before-use gates, saved payment method tools and the stage's tool limit."""

from __future__ import annotations

from pathlib import Path

import pytest
from autessa.cdk import (
    AppKey,
    AuthGate,
    Column,
    ConstructError,
    Project,
    Table,
    Tool,
    VerifyField,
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


def test_app_key_scope_must_be_in_the_project(tmp_path: Path) -> None:
    p, _, tool = _keys()
    AppKey(p, "K", secret_name="s", allowed_hosts=["h"], bound_tools=[tool], scopes=[{"ref": "Ghost", "operations": ["READ"]}])
    with pytest.raises(Exception, match="Ghost"):
        _manifest(p, tmp_path)


def test_app_record_gate_names_the_verifier(tmp_path: Path) -> None:
    p = Project("gate")
    verifier = Tool(p, "CheckCaller", config=_API)
    gate = AuthGate(methods=["APP_RECORD"], verifier_tool=verifier, verify_fields=_FIELDS, subject_arg="accountRef", freshness_minutes=15)
    Tool(p, "GetBalance", config=_API, auth_gate=gate)
    tools = {t["logicalId"]: t for t in _manifest(p, tmp_path)["resources"]["tools"]}
    assert tools["GetBalance"]["tool"]["authGate"] == {
        "enabled": True, "methods": ["APP_RECORD"], "freshnessMinutes": 15, "verifierToolId": "CheckCaller", "subjectArg": "accountRef",
        "verifyFields": [{"name": "pin", "prompt": "Key in your PIN", "minDigits": 6, "maxDigits": 6}],
    }


@pytest.mark.parametrize(
    ("gate", "why"),
    [
        (AuthGate(methods=["APP_RECORD"], verify_fields=_FIELDS), "verifier_tool"),
        (AuthGate(methods=["APP_RECORD"], verifier_tool="v"), "verify_fields"),
        (AuthGate(methods=["APP_RECORD"], verifier_tool="v", verify_fields=_FIELDS * 5), "at most 4"),
        (AuthGate(methods=["APP_RECORD"], verifier_tool="v", verify_fields=[VerifyField("1x", "p")]), "name"),
        (AuthGate(methods=["APP_RECORD"], verifier_tool="v", verify_fields=[VerifyField("x", "p", 9, 3)]), "digits"),
        (AuthGate(methods=["TOTP"], subject_arg="x"), "subject_arg"),
        (AuthGate(methods=["SMS"]), "not one of"),
        (AuthGate(methods=["PASSPHRASE"]), "passphrase_id"),
        (AuthGate(freshness_minutes=2000), "freshness_minutes"),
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
