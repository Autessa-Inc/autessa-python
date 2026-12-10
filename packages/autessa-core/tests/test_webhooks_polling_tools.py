# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
import json
import subprocess
import sys
from pathlib import Path

import httpx
import pytest
import respx

from autessa.core import (
    AgentToolError,
    AgentTools,
    AsyncAgentTools,
    AutessaTimeoutError,
    async_wait_until,
    sign_webhook,
    verify_webhook,
    wait_until,
)
from autessa.core.models import OPERATIONS, FirewallInspectResponse

BASE = "https://api.test"
SECRET = "whsec_test_secret"
BODY = b'{"jobId":"job_1","status":"COMPLETED"}'
NOW = 1_800_000_000


def test_verify_valid_signature():
    sig = sign_webhook(BODY, NOW, SECRET)
    assert sig.startswith("sha256=") and len(sig) == 7 + 64
    assert verify_webhook(BODY, sig, str(NOW), SECRET, now=NOW + 10)
    assert verify_webhook(BODY.decode(), sig, str(NOW), SECRET, now=NOW)


def test_verify_rejects_tampering_wrong_secret_and_age():
    sig = sign_webhook(BODY, NOW, SECRET)
    assert not verify_webhook(BODY + b" ", sig, str(NOW), SECRET, now=NOW)
    assert not verify_webhook(BODY, sig, str(NOW), "other", now=NOW)
    assert not verify_webhook(BODY, sig, str(NOW), SECRET, now=NOW + 301)
    assert not verify_webhook(BODY, sig, str(NOW + 1), SECRET, now=NOW)  # timestamp is signed too
    assert verify_webhook(BODY, sig, str(NOW), SECRET, tolerance_sec=1000, now=NOW + 900)


def test_verify_handles_missing_and_odd_headers():
    sig = sign_webhook(BODY, NOW, SECRET)
    assert not verify_webhook(BODY, None, str(NOW), SECRET, now=NOW)
    assert not verify_webhook(BODY, sig, None, SECRET, now=NOW)
    assert not verify_webhook(BODY, sig, "not-a-number", SECRET, now=NOW)
    assert not verify_webhook(BODY, sig.replace("sha256=", "md5="), str(NOW), SECRET, now=NOW)
    assert verify_webhook(BODY, f"sha256={'0' * 64}, {sig}", str(NOW), SECRET, now=NOW)
    assert verify_webhook(BODY, sig.upper().replace("SHA256=", "sha256="), str(NOW), SECRET, now=NOW)


def test_verify_accepts_millisecond_timestamps():
    ts = str(NOW * 1000)
    sig = sign_webhook(BODY, ts, SECRET)
    assert verify_webhook(BODY, sig, ts, SECRET, now=NOW)


def test_wait_until_returns_and_times_out(sleeps):
    states = iter(["RUNNING", "RUNNING", "DONE"])
    assert wait_until(lambda: next(states), lambda s: s == "DONE", interval=1, max_interval=10) == "DONE"
    assert sleeps == [1, 1.5]
    with pytest.raises(AutessaTimeoutError):
        wait_until(lambda: "RUNNING", lambda s: False, timeout=0.5, interval=1)


async def test_async_wait_until():
    calls = []

    async def fetch():
        calls.append(1)
        return len(calls)

    assert await async_wait_until(fetch, lambda n: n >= 3, interval=0.01) == 3


@respx.mock
def test_agent_tools_list_invoke_run(opts):
    lst = respx.get(f"{BASE}/clients/agent-tools").mock(
        return_value=httpx.Response(200, json={"tools": [{"name": "drive_search", "description": "Search Drive", "inputSchema": {"type": "object"}, "source": "BUILTIN"}]})
    )
    inv = respx.post(f"{BASE}/clients/agent-tools/drive_search/invoke").mock(
        return_value=httpx.Response(200, json={"output": {"results": []}, "isError": False})
    )
    tools = AgentTools(**opts)
    assert tools.list()[0].name == "drive_search"
    assert lst.calls.last.request.url.params["include"] == "builtin,tenant"
    assert tools.run("drive_search", {"query": "refunds"}, session_id="s1") == {"results": []}
    assert json.loads(inv.calls.last.request.content) == {"input": {"query": "refunds"}, "sessionId": "s1"}
    assert inv.calls.last.request.headers["User-Agent"].endswith("(agent-tools)")


@respx.mock
def test_agent_tool_error_raises(opts):
    respx.post(f"{BASE}/clients/agent-tools/send_sms/invoke").mock(
        return_value=httpx.Response(200, json={"output": {"message": "Number not allowed"}, "isError": True})
    )
    tools = AgentTools(**opts)
    assert tools.invoke("send_sms", {}).is_error is True
    with pytest.raises(AgentToolError) as exc:
        tools.run("send_sms", {})
    assert "Number not allowed" in str(exc.value)


@respx.mock
async def test_async_agent_tools(opts):
    respx.post(f"{BASE}/clients/agent-tools/get_approval/invoke").mock(
        return_value=httpx.Response(200, json={"output": {"approvalId": "a1", "decision": "PENDING"}, "isError": False})
    )
    respx.get(f"{BASE}/clients/agent-tools").mock(return_value=httpx.Response(200, json={"tools": []}))
    async with AsyncAgentTools(**opts) as tools:
        assert (await tools.run("get_approval", {"approvalId": "a1"}))["decision"] == "PENDING"
        assert await tools.list(include=["builtin"]) == []


def test_generated_models_keep_unknown_fields():
    r = FirewallInspectResponse.model_validate({"action": "BLOCK", "eventId": "e1", "newField": 1})
    assert r.event_id == "e1" and r.model_extra == {"newField": 1}


def test_operations_table_matches_the_spec():
    root = Path(__file__).resolve().parents[3]
    spec = json.loads((root / "openapi" / "autessa-openapi.json").read_text(encoding="utf-8"))
    ids = {op["operationId"] for item in spec["paths"].values() for m, op in item.items() if m in ("get", "post", "put", "delete", "patch")}
    assert ids == set(OPERATIONS)
    by_path = {(op.method, op.path): op for op in OPERATIONS.values()}
    assert ("POST", "/clients/aaf/inspect") in by_path
    assert ("PUT", "/clients/call-redaction/items/{itemId}/chunks/{seq}") in by_path
    assert ("GET", "/clients/aaf/tool-pins") in by_path


def test_generated_files_are_up_to_date(tmp_path):
    """scripts/generate.py --skip-models must not change operations.py or the manifest schema."""
    root = Path(__file__).resolve().parents[3]
    ops = root / "packages/autessa-core/src/autessa/core/_generated/operations.py"
    schema = root / "packages/autessa-cdk/src/autessa/cdk/schema/manifest_v2.schema.json"
    before = (ops.read_bytes(), schema.read_bytes())
    subprocess.run([sys.executable, str(root / "scripts/generate.py"), "--skip-models"], check=True, capture_output=True)
    assert (ops.read_bytes(), schema.read_bytes()) == before
