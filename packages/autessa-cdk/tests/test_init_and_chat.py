# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""autessa-cdk init agent, and autessa-cdk chat."""

import io
import json
import shutil
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from autessa.cdk import build
from autessa.cdk.cli import run
from autessa.cdk.harness import Harness, chat, no_harness_scope
from autessa.cdk.scaffold import agent_logical_id

needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="the harness needs Node")


def _run(*argv):
    out, err = io.StringIO(), io.StringIO()
    code = run(list(argv), out=out, err=err)
    return code, out.getvalue(), err.getvalue()


@pytest.fixture()
def project(tmp_path):
    code, out, err = _run("init", "agent", "order-desk", "--dir", str(tmp_path))
    assert code == 0, err
    assert "Wrote 6 files" in out
    return tmp_path / "order-desk"


def test_init_writes_the_agent_project(project):
    for rel in ("autessa.config.py", "tools/lookup.as", "autessa.stages.yaml", "tests/agent.test.yaml", "README.md"):
        assert (project / rel).is_file(), rel
    readme = (project / "README.md").read_text(encoding="utf-8")
    assert readme.index("autessa-cdk test") < readme.index("autessa-cdk chat") < readme.index("diff --stage dev") \
        < readme.index("deploy --stage dev")
    manifest = build(project, skip_build=True).manifest
    agent = manifest["resources"]["agents"][0]
    assert agent["logicalId"] == "OrderDeskAgent" == agent_logical_id("order-desk")
    assert agent["agent"]["model"] == "SMALL_INSTRUCTION_FOLLOWING" and agent["toolRefs"] == ["LookupOrder"]
    assert agent["agent"]["agentInstructions"].startswith("You help customers")
    assert agent["firewall"] == {"userInputs": {"promptInjection": "BLOCK"}}
    assert manifest["resources"]["tools"][0]["tool"]["toolCallChecks"] == {"promptInjectionInResults": "BLOCK"}
    assert "firewallPolicies" not in manifest


def test_init_refuses_to_overwrite(project, tmp_path):
    readme = project / "README.md"
    readme.write_text("mine", encoding="utf-8")
    (project / "autessa.config.py").unlink()
    code, _, err = _run("init", "agent", "order-desk", "--dir", str(tmp_path))
    assert code == 2 and "Not overwriting" in err and "README.md" in err
    assert readme.read_text(encoding="utf-8") == "mine"
    assert not (project / "autessa.config.py").exists()  # nothing written when anything is refused


def test_init_checks_template_and_name(tmp_path):
    assert _run("init", "website", "x", "--dir", str(tmp_path))[0] == 2
    code, _, err = _run("init", "agent", "9lives", "--dir", str(tmp_path))
    assert code == 2 and "Bad name" in err


@needs_node
def test_scaffold_tests_and_checks_pass_offline(project, monkeypatch):
    monkeypatch.delenv("AUTESSA_API_KEY", raising=False)
    code, out, err = _run("test", "--dir", str(project))
    assert code == 0, out + err
    assert "0 failed" in out
    code, out, err = _run("test", "--before-deploy", "--dir", str(project))
    assert code == 0, out + err


class _FakeModelTurns:
    """A local POST /clients/agents/model-turn: asks for LookupOrder first, then answers with its result."""

    def __init__(self, status: int = 200) -> None:
        self.requests: list[dict] = []
        self.keys: list[str] = []
        self.extra: list[str | None] = []
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):  # noqa: N802 - http.server's name
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                fake.requests.append({"path": self.path, "body": body})
                fake.keys.append(self.headers.get("Authorization", ""))
                fake.extra.append(self.headers.get("X-Example"))
                if status == 422:
                    out, code = {"error": {"code": "NEEDS_DEPLOYED_AGENT", "message": "Needs the tenant."}}, 422
                elif status != 200:
                    out, code = {"error": {"message": "Not found"}}, status
                else:
                    tool = [m for m in body["messages"] if m["role"] == "tool"]
                    message = ({"content": f"Order A1: {json.loads(tool[-1]['content'])['status']}.", "toolCalls": []}
                               if tool else
                               {"content": None, "toolCalls": [{"id": "t1", "name": "LookupOrder",
                                                                "arguments": {"orderId": "a1"}}]})
                    out, code = {"message": message, "stopReason": "end_turn" if tool else "tool_use",
                                 "usage": {"inputTokens": 1, "outputTokens": 1}}, 200
                data = json.dumps(out).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()


@pytest.fixture()
def models(monkeypatch):
    servers = []

    def start(status: int = 200) -> _FakeModelTurns:
        fake = _FakeModelTurns(status)
        servers.append(fake)
        monkeypatch.setenv("AUTESSA_API_KEY", "test-model-key")
        monkeypatch.setenv("AUTESSA_BASE_URL", fake.url)
        return fake

    yield start
    for fake in servers:
        fake.close()


@needs_node
def test_extra_headers_go_with_the_local_runners_model_turns(project, models, monkeypatch):
    fake = models()
    monkeypatch.setenv("AUTESSA_EXTRA_HEADERS", '{"X-Example": "on"}')
    h, conversation = chat(project, "OrderDeskAgent")
    with h:
        assert conversation.send("Where is order A1?").ok
    assert set(fake.extra) == {"on"} and set(fake.keys) == {"test-model-key"}


@needs_node
def test_chat_runs_tool_calls_locally_against_autessa_models(project, models):
    fake = models()
    h, conversation = chat(project, "OrderDeskAgent")
    with h:
        turn = conversation.send("Where is order A1?")
        assert turn.ok and turn.reply == "Order A1: shipped." and turn.stop_reason == "end_turn"
        assert turn.turns == 2 and not turn.blocked
        [call] = turn.tool_calls
        assert call["name"] == "LookupOrder" and call["tool"] == "LookupOrder" and call["ok"]
        assert json.loads(call["result"]) == {"found": True, "orderId": "A1", "status": "shipped"}
        again = conversation.send("Thanks")
        assert again.conversation_id == turn.conversation_id
    first, second = fake.requests[0]["body"], fake.requests[1]["body"]
    assert all(r["path"] == "/clients/agents/model-turn" for r in fake.requests)
    assert set(fake.keys) == {"test-model-key"}
    # The agent's settings go as the manifest has them; Autessa builds the turn as it would for the deployed agent.
    manifest_agent = build(project, skip_build=True).manifest["resources"]["agents"][0]["agent"]
    assert first["agent"] == manifest_agent
    assert first["agent"]["model"] == "SMALL_INSTRUCTION_FOLLOWING" and "Look the order up" in first["agent"]["agentInstructions"]
    assert first["variables"] == {} and "appUser" not in first
    assert "model" not in first and "instructions" not in first
    assert first["tools"][0]["name"] == "LookupOrder" and first["tools"][0]["inputSchema"]["required"] == ["orderId"]
    assert [m["role"] for m in second["messages"]] == ["user", "assistant", "tool"]
    # The second message continues the same conversation.
    assert [m["role"] for m in fake.requests[2]["body"]["messages"]][:4] == ["user", "assistant", "tool", "assistant"]


@needs_node
def test_cli_chat_prints_tool_calls_and_the_reply(project, models):
    models()
    code, out, err = _run("chat", "OrderDeskAgent", "--dir", str(project), "-m", "Where is order A1?")
    assert code == 0, err
    assert '[tool] LookupOrder({"orderId": "a1"}) -> {"found":true,"orderId":"A1","status":"shipped"}' in out
    assert "OrderDeskAgent> Order A1: shipped." in out


@needs_node
def test_chat_stops_with_the_failure_on_a_404_without_falling_back(project, models):
    models(404)
    code, out, err = _run("chat", "OrderDeskAgent", "--dir", str(project), "-m", "Where is order A1?")
    assert code == 1
    assert err.strip() == "The model turn failed (404): Not found"
    assert "OrderDeskAgent>" not in out


@needs_node
def test_the_turn_carries_custom_model_every_setting_variables_and_the_app_user(tmp_path, models):
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools" / "lookup.as").write_text("response.setResponse('{\"status\":\"shipped\"}');\n", encoding="utf-8")
    (tmp_path / "autessa.config.py").write_text(
        "from autessa.cdk import Agent, Project, Tool\n"
        "project = Project('own')\n"
        "greeting = project.variable('greeting', default='Hi')\n"
        "project.variable('tone', default='warm')\n"
        "lookup = Tool(project, 'LookupOrder', source='tools/lookup.as', description='Looks an order up.')\n"
        "Agent(project, 'Own', instructions='Say ' + greeting + '.', tools=[lookup], agent={\n"
        "    'customModel': {'connectionId': 'conn_1', 'modelId': 'acme/orders-7b'},\n"
        "    'trailingInstructionsTemplate': 'Be {{tone}}.', 'temperature': 0.2})\n",
        encoding="utf-8",
    )
    (tmp_path / "autessa.stages.yaml").write_text(
        "stages:\n  - { name: dev, tenant: t1, variables: { tone: brisk } }\n", encoding="utf-8")
    fake = models()
    h, conversation = chat(tmp_path, "Own", stage="dev", app_user={"email": "ana@example.test"})
    with h:
        assert conversation.send("hi").ok
    body = fake.requests[0]["body"]
    assert body["agent"] == build(tmp_path, skip_build=True).manifest["resources"]["agents"][0]["agent"]
    assert body["agent"]["customModel"] == {"connectionId": "conn_1", "modelId": "acme/orders-7b"}
    assert body["agent"]["trailingInstructionsTemplate"] == "Be {{tone}}." and body["agent"]["temperature"] == 0.2
    assert "model" not in body["agent"]
    assert body["variables"] == {"greeting": "Hi", "tone": "brisk"}
    assert body["appUser"] == {"email": "ana@example.test"}


@needs_node
def test_an_agent_that_needs_the_tenant_stops_with_the_stage_message(project, models):
    fake = models(422)
    code, out, err = _run("chat", "OrderDeskAgent", "--dir", str(project), "--as-user", "ana@example.test", "-m", "hi")
    assert code == 1
    assert err.strip() == ("This agent uses features that run only in Autessa. "
                           "Run it with --stage dev to chat with it in that stage's tenant.")
    assert fake.requests[0]["body"]["appUser"] == {"email": "ana@example.test"}
    assert "OrderDeskAgent>" not in out


class _FakeHarnessAgent:
    """A local /clients/deploy/harness-agent: records each request; ``routes`` maps a path to
    ``(body, headers) -> (status, json)``."""

    def __init__(self, routes) -> None:
        self.requests: list[dict] = []
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def _handle(self):
                length = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(length)) if length else None
                fake.requests.append({"method": self.command, "path": self.path, "body": body,
                                      "auth": self.headers.get("Authorization", "")})
                route = routes.get(self.path)
                code, out = route(body, self.headers) if route else (404, {"errors": ["Not found"]})
                data = json.dumps(out).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            do_PUT = do_POST = _handle  # noqa: N815 - http.server's names

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()


@pytest.fixture()
def harness_agent(monkeypatch):
    servers = []

    def start(routes) -> _FakeHarnessAgent:
        fake = _FakeHarnessAgent(routes)
        servers.append(fake)
        monkeypatch.setenv("AUTESSA_BASE_URL", fake.url)
        return fake

    yield start
    for fake in servers:
        fake.close()


def _fill_tenant(project):
    """Put a tenant id in place of the template's placeholder, as a developer does before using a stage."""
    stages = project / "autessa.stages.yaml"
    stages.write_text(stages.read_text(encoding="utf-8").replace("your-company-id", "tnDev01"), encoding="utf-8")


def test_chat_stage_sets_up_the_local_harness_agent_with_the_stage_deploy_key(project, harness_agent, monkeypatch):
    _fill_tenant(project)
    for name in ("AUTESSA_API_KEY", "AUTESSA_DEPLOY_KEY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("AUTESSA_DEPLOY_KEY_DEV", "autessa_deploy:k1:secret")
    turn = iter(range(1, 100))

    def messages(body, _headers):
        n = next(turn)
        text = "Order A1: shipped." if n == 1 else f"You said: {body['message']}"
        out = {"conversationId": "conv_1", "output": [{"outputType": "TEXT", "content": text}]}
        if n == 1:
            out["toolCalls"] = [{"id": "t1", "name": "LookupOrder", "arguments": {"orderId": "A1"},
                                 "result": {"status": "shipped"}}]
        return 200, out

    fake = harness_agent({
        "/clients/deploy/harness-agent": lambda b, h: (200, {"agentId": "ag_h", "name": "local-harness-agent",
                                                             "created": True, "from": "OrderDeskAgent"}),
        "/clients/deploy/harness-agent/messages": messages,
        "/clients/deploy/harness-agent/close": lambda b, h: (200, {"closed": True}),
    })
    code, out, err = _run("chat", "OrderDeskAgent", "--dir", str(project), "--stage", "dev",
                          "-m", "Where is order A1?", "-m", "Thanks")
    assert code == 0, err
    assert '[tool] LookupOrder({"orderId": "A1"}) -> {"status":"shipped"}' in out
    assert "OrderDeskAgent> Order A1: shipped." in out and "OrderDeskAgent> You said: Thanks" in out
    seen = fake.requests
    assert [(r["method"], r["path"]) for r in seen] == [
        ("PUT", "/clients/deploy/harness-agent"), ("POST", "/clients/deploy/harness-agent/messages"),
        ("POST", "/clients/deploy/harness-agent/messages"), ("POST", "/clients/deploy/harness-agent/close")]
    # The agent's entry exactly as the deploy sends it, for the stage, with the stage's variable values.
    manifest = build(project, skip_build=True).manifest
    setup = seen[0]["body"]
    assert setup["stage"] == "dev" and setup["variables"] == {}
    assert setup["agent"] == manifest["resources"]["agents"][0]
    assert setup["agent"]["logicalId"] == "OrderDeskAgent" and setup["agent"]["toolRefs"] == ["LookupOrder"]
    # The agent's firewall config goes with it, as the project gives it.
    assert setup["agent"]["firewall"] == {"userInputs": {"promptInjection": "BLOCK"}}
    assert "firewall" not in setup
    assert seen[1]["body"] == {"message": "Where is order A1?"}
    assert seen[2]["body"] == {"message": "Thanks", "conversationId": "conv_1"}
    assert seen[3]["body"] == {"conversationId": "conv_1"}
    assert all(r["auth"] == "autessa_deploy:k1:secret" for r in seen)
    assert err.splitlines()[0] == ("Chatting with OrderDeskAgent in dev as local-harness-agent "
                                   "(key from AUTESSA_DEPLOY_KEY_DEV). Its tools run in Autessa.")
    assert "autessa_deploy:k1:secret" not in out + err


def test_chat_stage_says_plainly_what_is_missing(project, harness_agent, monkeypatch):
    for name in ("AUTESSA_API_KEY", "AUTESSA_DEPLOY_KEY", "AUTESSA_DEPLOY_KEY_DEV"):
        monkeypatch.delenv(name, raising=False)
    not_deployed = ("OrderDeskAgent uses LookupOrder, which isn't deployed to the dev stage yet. "
                    "Deploy the project to dev, then try again.")
    # The template's tenant is a placeholder: the deploy key may be any tenant's, so nothing is sent.
    monkeypatch.setenv("AUTESSA_DEPLOY_KEY_DEV", "autessa_deploy:k1:s")
    code, _, err = _run("chat", "OrderDeskAgent", "--dir", str(project), "--stage", "dev", "-m", "hi")
    assert code == 1 and 'Stage dev: tenant "your-company-id" in autessa.stages.yaml is a placeholder.' in err
    monkeypatch.delenv("AUTESSA_DEPLOY_KEY_DEV")
    _fill_tenant(project)
    code, _, err = _run("chat", "OrderDeskAgent", "--dir", str(project), "--stage", "dev", "-m", "hi")
    assert code == 1 and "AUTESSA_DEPLOY_KEY_DEV" in err
    monkeypatch.setenv("AUTESSA_DEPLOY_KEY_DEV", "autessa_deploy:k1:s")
    assert _run("chat", "OrderDeskAgent", "--dir", str(project), "--stage", "nope", "-m", "hi")[0] != 0

    def setup(_body, headers):
        if headers.get("Authorization") == "autessa_deploy:noscope:s":
            return 403, {"errors": ["This deploy key doesn't have the scope this call needs ([HARNESS_CHAT])."]}
        return 422, {"code": "NOT_DEPLOYED", "message": not_deployed, "errors": [not_deployed]}

    fake = harness_agent({"/clients/deploy/harness-agent": setup})
    monkeypatch.setenv("AUTESSA_DEPLOY_KEY_DEV", "autessa_deploy:noscope:s")
    code, out, err = _run("chat", "OrderDeskAgent", "--dir", str(project), "--stage", "dev", "-m", "hi")
    assert code == 1 and err.strip() == no_harness_scope("dev")
    assert err.strip() == ("The dev deploy key can't chat with agents. A company admin can give it the \"Chat with "
                           "agents from your machine\" permission in Autessa, then try again.")
    monkeypatch.setenv("AUTESSA_DEPLOY_KEY_DEV", "autessa_deploy:k1:s")
    code, out, err = _run("chat", "OrderDeskAgent", "--dir", str(project), "--stage", "dev", "-m", "hi")
    assert code == 1 and "Deploy the project to dev" in err.strip().splitlines()[-1]
    # Setup failed, so no message was sent and there was nothing to close.
    assert {r["path"] for r in fake.requests} == {"/clients/deploy/harness-agent"}
    assert "OrderDeskAgent>" not in out


@needs_node
def test_chat_without_a_key_says_how_to_get_one(project, monkeypatch):
    for name in ("AUTESSA_API_KEY", "AUTESSA_DEPLOY_KEY", "AUTESSA_DEPLOY_KEY_DEV"):
        monkeypatch.delenv(name, raising=False)
    code, _, err = _run("chat", "OrderDeskAgent", "--dir", str(project), "-m", "hi")
    assert code == 1 and "AUTESSA_API_KEY" in err and "--stub" in err


@needs_node
def test_chat_stub_and_unknown_agent(project):
    (project / "autessa.dev.yaml").write_text("clock: '2026-03-01T09:00:00Z'\n", encoding="utf-8")
    code, out, err = _run("chat", "OrderDeskAgent", "--stub", "--dir", str(project), "-m", "hi")
    # With no agents stub, --stub answers with a placeholder that says no model ran.
    assert code == 0, err
    assert "OrderDeskAgent> (local reply from OrderDeskAgent: no model runs here)" in out
    code, _, err = _run("chat", "Nobody", "--stub", "--dir", str(project), "-m", "hi")
    assert code == 1 and "No agent 'Nobody'" in err and "OrderDeskAgent" in err
    assert _run("chat", "OrderDeskAgent", "--stub", "--models", "autessa", "--dir", str(project))[0] == 2


@needs_node
def test_a_test_case_can_run_the_agent_on_autessa_models(project, models):
    models()
    (project / "tests" / "live.test.yaml").write_text(
        "models: autessa\n"
        "cases:\n"
        "  - name: live\n"
        "    run: OrderDeskAgent\n"
        "    inputs: { message: 'Where is order A1?' }\n"
        "    expect: { responseText: 'Order A1: shipped.' }\n",
        encoding="utf-8")
    code, out, err = _run("test", "--dir", str(project))
    assert code == 0, out + err


@needs_node
def test_models_option_reaches_the_harness(project, monkeypatch):
    sent = {}
    real_init = Harness.__init__

    def spy(self, input_, env=None):
        sent.update(input_)
        real_init(self, input_, env)

    monkeypatch.setattr(Harness, "__init__", spy)
    assert _run("test", "--models", "stub", "--dir", str(project))[0] == 0
    assert sent["models"] == "stub"
    sent.clear()
    assert _run("test", "--dir", str(project))[0] == 0
    assert "models" not in sent
