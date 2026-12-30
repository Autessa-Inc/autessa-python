# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""The Agent short form: instructions, model, tools, firewall and memory."""

import json
from pathlib import Path

import pytest

from autessa.cdk import Agent, ConstructError, Project, Tool, build, validate_manifest
from autessa.cdk.firewall import FIREWALL_SETTINGS


def _agent(frag, logical_id):
    return next(a for a in frag["resources"]["agents"] if a["logicalId"] == logical_id)


def test_short_form_fields():
    p = Project("short")
    lookup = Tool(p, "Lookup", source="tools/lookup.as")
    Agent(p, "Support", instructions="Help people.", model="small", tools=[lookup], memory=True,
          firewall={"userInputs": {"promptInjection": "BLOCK"}})
    frag = p.to_fragment()
    a = _agent(frag, "Support")
    # The platform's own field names: agentInstructions and its model names.
    # agent.tools is what the deploy wires the agent's tools from; toolRefs only orders the deploy.
    assert a["agent"] == {"name": "Support", "agentInstructions": "Help people.", "model": "SMALL_INSTRUCTION_FOLLOWING", "memory": True,
                          "agentType": "SIMPLE", "tools": [{"toolId": "Lookup"}]}
    assert a["toolRefs"] == ["Lookup"]
    assert a["firewall"] == {"userInputs": {"promptInjection": "BLOCK"}}
    assert "firewallPolicies" not in frag


def test_passthrough_key_wins():
    p = Project("wins")
    Agent(p, "A", instructions="short", model="small", memory={"turns": 10},
          agent={"model": "large", "maxIterations": 4, "memory": False})
    assert _agent(p.to_fragment(), "A")["agent"] == {
        "name": "A", "agentInstructions": "short", "agentType": "SIMPLE", "model": "large", "memory": False, "maxIterations": 4}
    Agent(p, "B", model="small", agent={"model": "catalog/some-model"})
    assert _agent(p.to_fragment(), "B")["agent"] == {"name": "B", "agentType": "SIMPLE", "model": "catalog/some-model"}
    # The older passthrough names still win over the short form.
    Agent(p, "C", instructions="short", model="small", agent={"instructions": "long", "customModel": {"modelId": "acme/x"}})
    assert _agent(p.to_fragment(), "C")["agent"] == {"name": "C", "agentType": "SIMPLE", "instructions": "long", "customModel": {"modelId": "acme/x"}}


def test_model_forms():
    p = Project("models")
    assert Agent(p, "S", model="large").settings() == {"model": "BIG_INSTRUCTION_FOLLOWING", "agentType": "SIMPLE"}
    assert Agent(p, "N", model="BIG_INSTRUCTION_FOLLOWING_REASONING").settings()["model"] == "BIG_INSTRUCTION_FOLLOWING_REASONING"
    assert Agent(p, "V", model=p.variable("model", default="small")).settings()["model"] == "{{model}}"
    assert Agent(p, "C", model="acme/orders-7b").settings() == {"customModel": {"modelId": "acme/orders-7b"}, "agentType": "SIMPLE"}
    assert Agent(p, "E").settings() == {}


def test_short_form_is_never_flagged_by_the_offline_check(tmp_path):
    from autessa.cdk.harness import before_deploy

    (tmp_path / "tools").mkdir()
    (tmp_path / "tools" / "lookup.as").write_text("response.setResponse('{}');\n", encoding="utf-8")
    (tmp_path / "autessa.config.py").write_text(
        "from autessa.cdk import Agent, Project, Tool\n"
        "project = Project('checked')\n"
        "lookup = Tool(project, 'Lookup', source='tools/lookup.as', description='Looks an order up.')\n"
        "Agent(project, 'Support', instructions='Help.', model='small', tools=[lookup])\n"
        "Agent(project, 'Older', agent={'instructions': 'Help.'})\n",
        encoding="utf-8",
    )
    r = before_deploy(tmp_path)
    flagged = [f for f in [*r.errors, *r.warnings] if "Agent" in f.get("message", "")]
    assert flagged == []


def test_every_firewall_setting_in_the_api_spec_is_known():
    spec = json.loads((Path(__file__).parents[3] / "openapi" / "autessa-openapi.json").read_text(encoding="utf-8"))
    for name, settings in FIREWALL_SETTINGS.items():
        assert set(settings["properties"]) == set(spec["components"]["schemas"][f"ManifestV2_{name}"]["properties"]), name


def test_short_form_is_checked():
    p = Project("bad")
    with pytest.raises(TypeError):
        Agent(p, "A", firewall_policy="Y")  # type: ignore[call-arg]
    with pytest.raises(TypeError):
        Agent(p, "B", config={})  # type: ignore[call-arg]
    with pytest.raises(ConstructError, match="model"):
        Agent(p, "C", model="  ")
    with pytest.raises(ConstructError, match="memory"):
        Agent(p, "D", memory="yes")  # type: ignore[arg-type]
    with pytest.raises(ConstructError, match="tools"):
        Agent(p, "E", tools="Lookup")  # type: ignore[arg-type]
    with pytest.raises(ConstructError, match="firewall"):
        Agent(p, "F", firewall=3)


def test_short_form_builds_a_valid_manifest(tmp_path):
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools" / "lookup.as").write_text("response.setResponse('{}');\n", encoding="utf-8")
    p = Project("valid")
    lookup = Tool(p, "Lookup", source="tools/lookup.as")
    Agent(p, "Support", instructions="Help.", model="small", tools=[lookup],
          firewall={"userInputs": {"promptInjection": "BLOCK"}})
    result = build(tmp_path, skip_build=True, fragment=p.to_fragment())
    validate_manifest(result.manifest)
    agent = result.manifest["resources"]["agents"][0]
    assert agent["agent"]["agentInstructions"] == "Help." and agent["agent"]["model"] == "SMALL_INSTRUCTION_FOLLOWING"
    assert agent["toolRefs"] == ["Lookup"]
    assert agent["firewall"] == {"userInputs": {"promptInjection": "BLOCK"}}


def test_a_tool_s_inputs_are_sent_as_autessa_arguments_too():
    # Autessa reads a tool's inputs from arguments: with inputSchema alone an agent can't call the deployed tool.
    p = Project("args")
    Tool(p, "Lookup", source="tools/lookup.as", inputs={
        "type": "object",
        "properties": {"orderId": {"type": "string", "description": "The order id."}, "limit": {"type": "integer"}},
        "required": ["orderId"],
    })
    tool = next(t for t in p.to_fragment()["resources"]["tools"] if t["logicalId"] == "Lookup")
    assert tool["tool"]["arguments"] == {
        "orderId": {"description": "The order id.", "isRequired": True, "argumentSchema": {"type": "string"}},
        "limit": {"description": "limit", "isRequired": False, "argumentSchema": {"type": "integer"}},
    }
    # A tool that sets its own arguments keeps them.
    Tool(p, "Own", source="tools/own.as", inputs={"type": "object", "properties": {"a": {"type": "string"}}},
         config={"arguments": {"a": {"description": "mine", "isRequired": True}}})
    own = next(t for t in p.to_fragment()["resources"]["tools"] if t["logicalId"] == "Own")
    assert own["tool"]["arguments"] == {"a": {"description": "mine", "isRequired": True}}
