# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""What a project says about the AI Application Firewall: written to the manifest, and refused here in the deploy API's
words."""

import copy
import importlib.util
import json
import shutil
from pathlib import Path
from typing import Any

import pytest
import yaml

import autessa.cdk
from autessa.cdk import (
    Agent,
    App,
    AuthGate,
    BuildError,
    ConstructError,
    ExternalAgent,
    FirewallPolicy,
    CompanyFirewallSettings,
    Grant,
    McpServer,
    PhoneNumber,
    Project,
    Tool,
    VerifyField,
    build,
    company_role,
    format_outcome,
    list_methods_tool,
    validate_manifest,
)
from autessa.cdk.cli import run
from autessa.cdk.firewall import FIREWALL_SETTINGS, firewall_config_problems, setting_problems
from autessa.cdk.harness import Harness

ROOT = Path(__file__).resolve().parents[3]
#: The same project and the same mistakes in every language's CDK, and in the deploy API's tests.
PARITY = json.loads((Path(__file__).parent / "fixtures" / "firewall-parity.json").read_text(encoding="utf-8"))
_API: dict[str, Any] = {"toolConfig": {"toolType": "API_CALL", "config": {}}}

needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="the harness needs Node")


def manifest(p: Project, root: Path) -> dict[str, Any]:
    out = build(root, skip_build=True, fragment=p.to_fragment()).manifest
    if not out["files"]:
        del out["files"]  # an empty list here, nothing at all in the other languages
    return out


def from_yaml(root: Path, resources: dict[str, Any], **more: Any) -> dict[str, Any]:
    doc = {"project": "y", "resources": resources, **more}
    (root / "autessa.yaml").write_text(yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")
    return build(root, skip_build=True).manifest


def offline_errors(manifest_: dict[str, Any]) -> list[dict[str, str]]:
    """What ``test --before-deploy`` says about a manifest."""
    check = {"manifest": manifest_, "sources": {}, "localSecrets": None, "variables": None}
    with Harness({"manifest": {"schemaVersion": 2, "resources": {}}, "sources": {}, "variables": {}}) as h:
        return h._call("check", check)["errors"]


def settable(schema: Any, at: str = "") -> set[str]:
    """Everything that can be set, as ``tools.list[].permission``."""
    if schema.get("properties"):
        return {s for k, v in schema["properties"].items() for s in settable(v, f"{at}.{k}" if at else k)}
    if (schema.get("items") or {}).get("properties"):
        return settable(schema["items"], f"{at}[]")
    return {at}


def written(value: Any, at: str = "") -> set[str]:
    if isinstance(value, list) and value and isinstance(value[0], dict):
        return {s for v in value for s in written(v, f"{at}[]")}
    if isinstance(value, dict):
        return {s for k, v in value.items() for s in written(v, f"{at}.{k}" if at else k)}
    return {at}


def everything() -> Project:
    """The project of fixtures/firewall-parity.json, which every language's CDK writes the same."""
    p = Project("support-desk")
    docs = McpServer(p, "Docs", url="https://mcp.example.test")
    check = Tool(p, "CheckCaller", config=_API)
    pay = Tool(
        p, "Pay", config=_API,
        auth_gate=AuthGate(
            methods=["PASSPHRASE", "APP_RECORD"], passphrase="Support team", verified_for_minutes=10, verifier_tool=check,
            verify_fields=[VerifyField("pin", "Key in your PIN", min_digits=4, max_digits=6)], subject_arg="account",
        ),
        disclosure={"returnsSensitiveData": "YES", "countBy": "DISTINCT_VALUES", "recordPath": "rows[].id", "label": "customers"},
        tool_call_checks={
            "promptInjectionInResults": "BLOCK",
            "secretsInToolCalls": "REDACT",
            "sensitiveDataInToolCalls": {
                "creditCard": "BLOCK", "ssn": "BLOCK", "bankAccount": "REDACT", "iban": "REDACT",
                "driversLicense": "MONITOR", "email": "MONITOR", "phone": "OFF", "ipAddress": "OFF",
            },
        },
    )
    checks = {
        "permission": "VERIFY_FIRST",
        "returnsSensitiveData": "UNKNOWN",
        "verification": {"methods": ["AUTHENTICATOR_CODE"], "verifiedForMinutes": 5},
        "toolCallChecks": {
            "promptInjectionInResults": "BLOCK",
            "secretsInToolCalls": "BLOCK",
            "sensitiveDataInToolCalls": {
                "creditCard": "BLOCK", "ssn": "BLOCK", "bankAccount": "BLOCK", "iban": "BLOCK", "driversLicense": "BLOCK",
                "email": "OFF", "phone": "OFF", "ipAddress": "OFF",
            },
        },
        "descriptionChecks": {"promptInjection": "BLOCK", "tooMuchAccess": "MONITOR"},
    }
    shared = {
        "status": "ON",
        "ifACheckCantRun": "BLOCK_SENSITIVE_TOOLS",
        "blockedResponseText": "Please call us.",
        "userInputs": {
            "promptInjection": "BLOCK", "pressureTactics": "MONITOR", "syntheticVoice": "VERIFY_FIRST",
            "callerId": "MONITOR", "unusualBehavior": "MONITOR",
        },
        "aiJudge": {"status": "ON", "checks": ["promptInjection", "pressureTactics"]},
        "verification": {"skipMethods": ["WORD_OF_THE_DAY", "PASSPHRASE"]},
    }
    Agent(
        p, "Helper", instructions="Help.", tools=[{"tool": pay, "permission": "WAIT_FOR_APPROVAL"}, check], mcp_server=docs,
        firewall={
            **shared,
            "tools": {
                "defaults": checks,
                "list": [{**checks, "tool": "search_docs", "mcpServerId": docs, "recordPath": "results", "permission": "ALLOWED"}],
            },
            "data": {"sensitiveRecordLimits": [
                {"toolId": pay, "max": 20, "scope": "PERSON", "window": "DAY", "action": "WAIT_FOR_APPROVAL"},
                {"tool": "search_docs", "mcpServerId": "Docs", "max": 5, "scope": "CONVERSATION"},
            ]},
            "destinations": {
                "websites": {"allow": "ONLY_LISTED", "list": ["example.com"], "ifNotAllowed": "WAIT_FOR_APPROVAL"},
                "email": {"allow": "ALL_EXCEPT_LISTED", "list": ["*@example.org"], "ifNotAllowed": "BLOCK"},
                "afterReadingSensitiveData": "VERIFY_FIRST",
            },
        },
    )
    bot = ExternalAgent(
        p, "VoiceBot", name="Voice bot",
        firewall={
            **shared,
            "agentResponseChecks": {
                "secrets": "REDACT",
                "sensitiveData": {
                    "creditCard": "REDACT", "ssn": "REDACT", "bankAccount": "REDACT", "iban": "REDACT",
                    "driversLicense": "REDACT", "email": "OFF", "phone": "OFF", "ipAddress": "OFF",
                },
                "toolLeak": "BLOCK",
                "policy": {"rules": [{"rule": "Never give medical advice.", "action": "BLOCK"}]},
            },
            "tools": {"list": [{"tool": "refund", "mcpServer": "shop", "permission": "VERIFY_FIRST"}]},
            "data": {"sensitiveRecordLimits": [
                {"tool": "refund", "mcpServer": "shop", "max": 3, "scope": "AGENT", "window": "HOUR", "action": "MONITOR"},
            ]},
        },
    )
    ExternalAgent(p, "Plain")
    PhoneNumber(p, "MainLine", number="+12065550100",
                external_agent={"url": "wss://agent.example.test/ws", "mode": "AUDIO", "firewallId": bot})
    CompanyFirewallSettings(p, "Security", {
        "wordOfTheDay": {
            "status": "ON", "visibleTo": ["Developer"], "timeZone": "America/New_York", "dailyReminder": "ON",
            "duressWord": {"status": "ON", "alsoAlert": [p.variable("alertEmail", required=True)]},
        },
        "methods": ["PASSPHRASE", "AUTHENTICATOR_CODE"],
        "passphrase": "Support team",
        "verifiedForMinutes": 20,
        "maxAttempts": 5,
        "lockoutMinutes": 30,
        "lockoutEnds": "ADMIN_UNLOCKS",
    })
    return p


# -- the settings --------------------------------------------------------------


def test_the_settings_are_the_ones_in_the_api_spec() -> None:
    spec = importlib.util.spec_from_file_location("generate", ROOT / "scripts" / "generate.py")
    assert spec and spec.loader
    generate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(generate)
    file = Path(autessa.cdk.__file__).parent / "schema" / "firewall-settings.json"
    api = json.loads((ROOT / "openapi" / "autessa-openapi.json").read_text(encoding="utf-8"))
    assert file.read_text(encoding="utf-8") == generate.firewall_settings(api)
    assert {"status", "userInputs", "tools", "verification"} <= set(FIREWALL_SETTINGS["agentFirewall"]["properties"])


def test_every_setting_can_be_written_and_arrives_as_every_language_writes_it(tmp_path: Path) -> None:
    m = manifest(everything(), tmp_path)
    assert m == PARITY["manifest"]
    r = m["resources"]
    agents = written(r["agents"][0]["firewall"]) | written(r["externalAgents"][0]["firewall"])
    assert settable(FIREWALL_SETTINGS["agentFirewall"]) - agents == set()
    settings = written(r["companyFirewallSettings"][0]["settings"])
    assert settable(FIREWALL_SETTINGS["companyFirewallSettings"]) - settings == set()
    pay = next(t for t in r["tools"] if t["logicalId"] == "Pay")["tool"]
    for block in ("authGate", "disclosure", "toolCallChecks"):
        assert settable(FIREWALL_SETTINGS[block]) - written(pay[block]) == set()


def test_they_come_back_from_a_pulled_yaml_unchanged(tmp_path: Path) -> None:
    given = copy.deepcopy(PARITY["manifest"])
    assert from_yaml(tmp_path, given["resources"], variables=given["variables"])["resources"] == PARITY["manifest"]["resources"]


@needs_node
def test_the_offline_checks_find_nothing_wrong_with_them() -> None:
    assert offline_errors(PARITY["manifest"]) == []


def test_yaml_words_stay_words(tmp_path: Path) -> None:
    """Without quotes, YAML's older rules read ON and YES as true, 12:30 as a number and 010 as eight."""
    (tmp_path / "autessa.yaml").write_text(
        "project: words\n"
        "resources:\n"
        "  tables:\n"
        "    - logicalId: Orders\n"
        "      columns: [{ name: total, type: INTEGER, indexed: yes }]\n"
        "  tools:\n"
        "    - logicalId: Pay\n"
        "      tool:\n"
        "        toolConfig: { toolType: API_CALL, config: { retry: on } }\n"
        "        authGate: { status: OFF }\n"
        "        disclosure: { returnsSensitiveData: YES }\n"
        "  agents:\n"
        "    - logicalId: Helper\n"
        "      agent: { name: Helper, voiceConfig: { voiceWatermark: ON }, tools: [{ toolId: Pay }] }\n"
        "      firewall:\n"
        "        status: ON\n"
        "        blockedResponseText: 12:30\n"
        "        destinations: { websites: { list: [2026-01-02, NO] } }\n"
        "        data: { sensitiveRecordLimits: [{ max: 010, scope: AGENT, window: DAY }] }\n"
        "  companyFirewallSettings:\n"
        "    - { logicalId: Security, settings: { wordOfTheDay: { status: ON, dailyReminder: OFF } } }\n",
        encoding="utf-8",
    )
    r = build(tmp_path, skip_build=True).manifest["resources"]
    tool = r["tools"][0]["tool"]
    assert (tool["authGate"], tool["disclosure"]) == ({"status": "OFF"}, {"returnsSensitiveData": "YES"})
    assert r["agents"][0]["agent"]["voiceConfig"] == {"voiceWatermark": "ON"}
    config = r["agents"][0]["firewall"]
    assert config["status"] == "ON"
    assert config["blockedResponseText"] == "12:30"
    assert config["destinations"]["websites"]["list"] == ["2026-01-02", "NO"]
    assert config["data"]["sensitiveRecordLimits"][0]["max"] == 10
    assert r["companyFirewallSettings"][0]["settings"]["wordOfTheDay"] == {"status": "ON", "dailyReminder": "OFF"}
    # Everything else is read as it always was.
    assert r["tables"][0]["schema"]["columnDefinitions"][0]["indexed"] is True
    assert tool["toolConfig"]["config"] == {"retry": True}


# -- mistakes -------------------------------------------------------------------


@pytest.mark.parametrize("case", PARITY["mistakes"], ids=lambda c: c["name"])
def test_mistakes_in_yaml(case: dict[str, Any], tmp_path: Path) -> None:
    more = {k: v for k, v in case.items() if k not in ("name", "resources", "message")}
    with pytest.raises(BuildError) as said:
        from_yaml(tmp_path, copy.deepcopy(case["resources"]), **more)
    assert str(said.value) == case["message"]


@needs_node
def test_the_offline_checks_find_the_same_mistakes() -> None:
    for case in PARITY["mistakes"]:
        more = {k: v for k, v in case.items() if k not in ("name", "resources", "message")}
        errors = offline_errors({"schemaVersion": 2, "resources": case["resources"], **more})
        assert {"code": "BAD_FIREWALL", "message": case["message"]} in [
            {"code": e["code"], "message": e["message"]} for e in errors
        ], case["name"]


def _refused(make: Any) -> str:
    with pytest.raises(ConstructError) as said:
        make()
    return str(said.value)


def test_mistakes_are_refused_where_they_are_written() -> None:
    p = Project("x")
    assert _refused(lambda: Agent(p, "A", firewall={"userInputs": {"promptInjection": "STOP"}})) == (
        'Agent A, firewall: userInputs.promptInjection must be OFF, MONITOR, VERIFY_FIRST, WAIT_FOR_APPROVAL or BLOCK, not "STOP".'
    )
    assert _refused(lambda: Agent(p, "A", firewall=3)).startswith("Agent A, firewall: ")  # type: ignore[arg-type]
    assert _refused(lambda: ExternalAgent(p, "B", firewall={"userInputs": {"callerId": "WAIT_FOR_APPROVAL"}})).startswith(
        "ExternalAgent B, firewall: userInputs.callerId can't be WAIT_FOR_APPROVAL on an external agent"
    )
    assert _refused(lambda: ExternalAgent(p, "B", name=" ")) == "ExternalAgent B: name must be 1 to 120 characters."
    with pytest.raises(TypeError, match="firewall_id"):
        ExternalAgent(p, "C", firewall_id="fw_mine")  # type: ignore[call-arg]
    assert _refused(lambda: Tool(p, "D", config=_API, tool_call_checks={"secretsInToolCalls": "YES"})).startswith(
        "Tool D: toolCallChecks.secretsInToolCalls must be "
    )
    assert _refused(lambda: list_methods_tool(p, "E", disclosure={"countBy": "ROWS"})) == (
        'Tool E: disclosure.countBy must be CALL, RESULT_ITEMS or DISTINCT_VALUES, not "ROWS".'
    )
    CompanyFirewallSettings(p, "S", {})
    assert "the project has them already, as S" in _refused(lambda: CompanyFirewallSettings(p, "T", {}))


def test_an_agents_tools_and_what_it_may_do_with_them(tmp_path: Path) -> None:
    p = Project("x")
    pay = Tool(p, "Pay", config=_API)
    Tool(p, "Look", config=_API)
    Tool(p, "Look2", config=_API)
    Agent(p, "A", tools=[{"tool": pay, "permission": "WAIT_FOR_APPROVAL"}, "Look", {"tool": "Look2"}])
    Agent(p, "B", tools=[{"tool": pay, "permission": p.variable("mayPay")}])
    m = manifest(p, tmp_path)
    a, b = m["resources"]["agents"]
    assert a["agent"]["tools"] == [{"toolId": "Pay", "permission": "WAIT_FOR_APPROVAL"}, {"toolId": "Look"}, {"toolId": "Look2"}]
    assert a["toolRefs"] == m["resourceDependencies"]["A"] == ["Pay", "Look", "Look2"]
    assert b["agent"]["tools"] == [{"toolId": "Pay", "permission": "{{mayPay}}"}]
    assert _refused(lambda: Agent(p, "C", tools=["Look", {"tool": pay, "permission": "NEVER"}])) == (
        'Agent C: tools[1].permission must be ALLOWED, VERIFY_FIRST, WAIT_FOR_APPROVAL or BLOCKED, not "NEVER".'
    )
    # A typo here would leave the tool allowed, so it is never ignored.
    assert "tools[0] has no 'permision'" in _refused(lambda: Agent(p, "D", tools=[{"tool": pay, "permision": "BLOCKED"}]))
    assert "tools[0] needs the tool" in _refused(lambda: Agent(p, "E", tools=[{"permission": "BLOCKED"}]))


def test_only_tool_id_and_mcp_server_id_take_a_construct() -> None:
    p = Project("x")
    pay = Tool(p, "Pay", config=_API)
    assert _refused(lambda: Agent(p, "A", firewall={"data": {"sensitiveRecordLimits": [{"tool": pay, "max": 1}]}})) == (
        "Agent A, firewall: tool can't be Tool('Pay'). Only toolId and mcpServerId take a construct."
    )
    assert "firewallId can't be Tool('Pay')" in _refused(
        lambda: PhoneNumber(p, "Line", number="+12065550100", external_agent={"url": "wss://a.example.test", "firewallId": pay})
    )


def test_a_variable_stands_in_for_any_value_and_is_left_to_the_deploy(tmp_path: Path) -> None:
    p = Project("x")
    docs = McpServer(p, "Docs", url="https://mcp.example.test")
    Agent(p, "A", mcp_server=docs, firewall={
        "status": p.variable("on"),
        "tools": {"list": "{{list}}"},
        "verification": {"skipMethods": ["{{method}}"]},
        "data": {"sensitiveRecordLimits": [{"max": "{{max}}", "scope": "AGENT", "window": "DAY"}, "{{limit}}"]},
    })
    Tool(p, "T", config=_API, auth_gate=AuthGate(
        status="{{gate}}", methods=["APP_RECORD"], verified_for_minutes="{{minutes}}", verifier_tool="T",
        verify_fields=[VerifyField("pin", "PIN", min_digits="{{min}}", max_digits=6)],  # type: ignore[arg-type]
    ))
    CompanyFirewallSettings(p, "S", {"maxAttempts": "{{tries}}", "wordOfTheDay": {"status": "{{word}}"}})
    r = manifest(p, tmp_path)["resources"]
    assert r["agents"][0]["firewall"]["status"] == "{{on}}"
    assert r["agents"][0]["firewall"]["tools"] == {"list": "{{list}}"}
    assert r["tools"][0]["tool"]["authGate"]["verifiedForMinutes"] == "{{minutes}}"


def test_none_puts_a_setting_back_to_its_default_so_it_is_never_wrong(tmp_path: Path) -> None:
    assert setting_problems(FIREWALL_SETTINGS["agentFirewall"], {"status": None, "tools": None}) == []
    p = Project("x")
    Agent(p, "A", firewall={"status": None, "userInputs": {"promptInjection": None}})
    assert manifest(p, tmp_path)["resources"]["agents"][0]["firewall"] == {"status": None, "userInputs": {"promptInjection": None}}


def test_an_agent_has_no_rules_of_its_own() -> None:
    for external in (False, True):
        said = firewall_config_problems({"customRules": []}, external=external)
        assert said == [
            "\"customRules\" isn't a setting. The settings are status, ifACheckCantRun, blockedResponseText, "
            "agentResponseChecks, userInputs, tools, data, destinations, aiJudge, verification."
        ]


def test_whole_numbers_and_lengths() -> None:
    company = FIREWALL_SETTINGS["companyFirewallSettings"]
    assert setting_problems(company, {"maxAttempts": True}) == ["maxAttempts must be a whole number."]
    assert setting_problems(company, {"maxAttempts": 2.5}) == ["maxAttempts must be a whole number."]
    assert setting_problems(company, {"maxAttempts": 2.0}) == []
    label = FIREWALL_SETTINGS["disclosure"]
    assert setting_problems(label, {"label": "x" * 80}) == []
    # Counted as the deploy API does: an emoji is two characters.
    assert setting_problems(label, {"label": "\U0001f600" * 41}) == ["label can be at most 80 characters."]


def test_a_value_of_the_global_settings_or_a_passphrase_is_never_repeated(tmp_path: Path) -> None:
    secret = "open sesame please"
    said = []
    for wrong in (
        {"passphrases": [secret]}, {"passphrase": secret * 10}, {"methods": [secret]},
        {"wordOfTheDay": {"status": secret}}, {"wordOfTheDay": secret}, {"maxAttempts": secret}, {"wordOfTheDay": {"duressWord": {"word": secret}}}, {"wordOfTheDay": {"visibleTo": secret}},
        {"wordOfTheDay": {"timeZone": secret * 10}},
    ):
        said.append(_refused(lambda settings=wrong: CompanyFirewallSettings(Project("x"), "S", settings)))
        resources = {"companyFirewallSettings": [{"logicalId": "S", "settings": wrong}]}
        with pytest.raises(BuildError) as error:
            from_yaml(tmp_path, resources)
        said.append(str(error.value))
        with pytest.raises(BuildError) as error:
            validate_manifest({"schemaVersion": 2, "resources": resources})
        said.append(str(error.value))
    two = [{"logicalId": i, "settings": {"wordOfTheDay": {"visibleTo": [secret]}}} for i in ("A", "B")]
    with pytest.raises(BuildError) as error:
        validate_manifest({"schemaVersion": 2, "resources": {"companyFirewallSettings": two}})
    said.append(str(error.value))
    said.append(_refused(lambda: Agent(Project("x"), "A", firewall={"verification": {"passphrase": secret}})))
    said.append(_refused(lambda: Tool(Project("x"), "T", config=_API, auth_gate=AuthGate(passphrase=secret * 10))))
    assert not [s for s in said if "sesame" in s]


def test_the_cli_says_what_is_wrong_and_nothing_from_the_project_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A traceback would show the line of the project file, passphrase included."""
    (tmp_path / "autessa.config.py").write_text(
        "from autessa.cdk import CompanyFirewallSettings, Project\n"
        "project = Project('x')\n"
        "CompanyFirewallSettings(project, 'S', {'passphrases': ['open sesame please']})\n",
        encoding="utf-8",
    )
    assert run(["build", "--dir", str(tmp_path)]) == 1
    said = capsys.readouterr()
    assert said.err.startswith("Error: CompanyFirewallSettings S: passphrases never go in a project.")
    assert "sesame" not in said.out + said.err


# -- what is gone ---------------------------------------------------------------


def test_a_firewall_policy_says_what_to_do_instead(tmp_path: Path) -> None:
    gone = "Firewall policies are gone: each agent has its own firewall config"
    p = Project("x")
    with pytest.raises(ConstructError, match=gone):
        FirewallPolicy(p, "Strict", policy={"mode": "ENFORCE"})
    for old in ("Strict", {"policy": {"mode": "ENFORCE"}}, {"name": "Strict", "policy": {}}, {"mode": "ENFORCE"}):
        with pytest.raises(ConstructError, match=f"^Agent B, firewall: {gone}"):
            Agent(p, "B", firewall=old)  # type: ignore[arg-type]
    with pytest.raises(BuildError, match=gone):
        from_yaml(tmp_path, {}, firewallPolicies=[{"logicalId": "f", "agent": "A", "setting": {}}])
    for field in ("firewallPolicy", "firewallPolicyRef"):
        with pytest.raises(BuildError, match=f'^Agent "A": {gone}'):
            from_yaml(tmp_path, {"agents": [{"logicalId": "A", field: "Strict"}]})
    assert "firewallPolicies" not in from_yaml(tmp_path, {}, firewallPolicies=[])


def test_the_old_names_on_a_tool_and_the_switch_on_a_phone_number() -> None:
    p = Project("x")
    old = AuthGate(enabled=True, methods=["TOTP"], freshness_minutes=5)
    assert _refused(lambda: Tool(p, "Pay", config=_API, auth_gate=old)) == (
        "Tool Pay has settings with their old names: authGate.enabled is now authGate.status, authGate.freshnessMinutes is "
        "now authGate.verifiedForMinutes, the method TOTP is now AUTHENTICATOR_CODE. On and off are ON and OFF, and "
        "returnsSensitiveData is YES, NO or UNKNOWN."
    )
    with pytest.raises(TypeError, match="'minutes'"):
        AuthGate(minutes=5)
    external = {"url": "wss://a.example.test", "mode": "TEXT"}
    assert _refused(lambda: PhoneNumber(p, "Line", number="+12065550100", external_agent={**external, "firewall": True})) == (
        "PhoneNumber Line: firewall is gone. Set firewallId instead: the ExternalAgent whose firewall config checks the calls."
    )
    PhoneNumber(p, "Other", number="+12065550100", external_agent={**external, "firewall": False})


# -- external agents ------------------------------------------------------------


@pytest.mark.parametrize("key", ["firewallId", "firewall_id"])
def test_external_agents_give_their_firewall_id_as_a_reference(tmp_path: Path, key: str) -> None:
    (tmp_path / "web").mkdir()
    (tmp_path / "web" / "index.html").write_text('<script>window.firewallId = "{{ref:VoiceBot}}"</script>', encoding="utf-8")
    p = Project("x")
    bot = ExternalAgent(p, "VoiceBot")
    assert bot.firewall_id == "{{ref:VoiceBot}}"
    script = f'response.setResponse("{bot.firewall_id}")'
    Tool(p, "Who", config={"toolConfig": {"toolType": "AUTESSA_SCRIPT", "config": {"script": script}}})
    App(p, "Portal", dir="web")
    PhoneNumber(p, "Line", number="+12065550100", external_agent={"url": "wss://a.example.test", "mode": "TEXT", key: bot})
    m = manifest(p, tmp_path)
    assert m["resources"]["phoneNumbers"][0]["routing"]["externalAgent"]["firewallId"] == "{{ref:VoiceBot}}"
    assert m["resourceDependencies"] == {"Line": ["VoiceBot"]}
    assert m["resources"]["externalAgents"] == [{"logicalId": "VoiceBot", "name": "VoiceBot", "firewall": {}}]


def test_a_firewall_id_of_the_company_is_text(tmp_path: Path) -> None:
    p = Project("x")
    PhoneNumber(p, "Line", number="+12065550100", external_agent={"url": "wss://a.example.test", "firewallId": "fw_shop"})
    m = manifest(p, tmp_path)
    assert m["resources"]["phoneNumbers"][0]["routing"]["externalAgent"]["firewallId"] == "fw_shop"
    assert "resourceDependencies" not in m


def test_a_reference_to_nothing_says_what_one_can_name(tmp_path: Path) -> None:
    p = Project("x")
    Tool(p, "Who", config={"toolConfig": {"toolType": "AUTESSA_SCRIPT", "config": {"script": "'{{ref:Ghost}}'"}}})
    with pytest.raises(BuildError, match="project table, tool, agent, external agent, manager, schedule, webhook, MCP server, "
                                         "work queue or app"):
        manifest(p, tmp_path)


def test_external_agents_and_global_settings_have_no_sharing(tmp_path: Path) -> None:
    for make in (lambda p: ExternalAgent(p, "X"), lambda p: CompanyFirewallSettings(p, "X", {})):
        p = Project("x")
        Grant(p, "G", principal=company_role("Developer"), resource=make(p), level="USE")
        with pytest.raises(BuildError, match="which has no sharing"):
            manifest(p, tmp_path)


def test_a_multi_agent_uses_the_configs_of_its_agents(tmp_path: Path) -> None:
    with pytest.raises(BuildError) as said:
        from_yaml(tmp_path, {
            "agents": [{"logicalId": "A"}], "managers": [{"logicalId": "Desk", "agentRefs": ["A"], "firewall": {}}],
        })
    assert str(said.value) == 'Multi-Agent "Desk" can\'t have a firewall. A Multi-Agent uses the firewall configs of its agents.'


def test_a_finished_deploy_says_what_it_made_and_what_the_preview_could_not_warn_about() -> None:
    changes = [
        {"logicalId": "VoiceBot", "kind": "externalAgents", "action": "CREATE", "outputs": {"firewallId": "fw_1"},
         "warnings": ["Only recording.", "Nothing received yet."]},
        {"logicalId": "Pay", "kind": "tools", "action": "NOOP"},
    ]
    preview = {"warnings": ['External agent "VoiceBot": Only recording.']}
    assert format_outcome({"changes": changes}, preview) == [
        "VoiceBot: firewallId fw_1", "warning: VoiceBot: Nothing received yet.",
    ]
    assert format_outcome({"changes": changes[1:]}) == format_outcome({}) == []


# -- a project that says nothing about the firewall -------------------------------


def test_empty_settings_are_written_and_missing_ones_are_not(tmp_path: Path) -> None:
    p = Project("x")
    t = Tool(p, "T", config=_API)
    Tool(p, "Empty", config=_API, disclosure={}, tool_call_checks={})
    Agent(p, "A", instructions="Help.", tools=[t])
    Agent(p, "B", firewall={})
    assert manifest(p, tmp_path)["resources"] == {
        "tools": [
            {"logicalId": "T", "tool": {"name": "T", **_API}},
            {"logicalId": "Empty", "tool": {"name": "Empty", **_API, "disclosure": {}, "toolCallChecks": {}}},
        ],
        "agents": [
            {"logicalId": "A", "toolRefs": ["T"],
             "agent": {"name": "A", "agentInstructions": "Help.", "agentType": "SIMPLE", "tools": [{"toolId": "T"}]}},
            {"logicalId": "B", "agent": {"name": "B"}, "firewall": {}},
        ],
    }
