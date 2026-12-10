# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""X-Autessa-Deploy-Source and X-Autessa-Deploy-Context on apply and rollback."""

import json

import httpx
import pytest
import respx

from autessa.cdk import DeployClient, deploy_source_headers

BASE = "https://api.test"
GITHUB_VARS = (
    "GITHUB_ACTIONS", "GITHUB_REPOSITORY", "GITHUB_REF", "GITHUB_SHA", "GITHUB_ACTOR", "GITHUB_RUN_ID", "GITHUB_SERVER_URL",
)
MANIFEST = {"schemaVersion": 2, "metadata": {"name": "p"}, "resources": {}}


@pytest.fixture(autouse=True)
def no_github(monkeypatch):
    for name in GITHUB_VARS:
        monkeypatch.delenv(name, raising=False)


def _github(monkeypatch, **extra):
    env = {
        "GITHUB_ACTIONS": "true",
        "GITHUB_REPOSITORY": "example-org/order-desk",
        "GITHUB_REF": "refs/heads/main",
        "GITHUB_SHA": "0123456789abcdef",
        "GITHUB_ACTOR": "dev-person",
        "GITHUB_RUN_ID": "42",
        **extra,
    }
    for k, v in env.items():
        monkeypatch.setenv(k, v)


def _mock():
    apply = respx.post(f"{BASE}/clients/deploy/apply").mock(return_value=httpx.Response(200, json={"deploymentId": "d1", "status": "RUNNING"}))
    rollback = respx.post(f"{BASE}/clients/deploy/rollback").mock(return_value=httpx.Response(200, json={"deploymentId": "d2", "status": "RUNNING"}))
    return apply, rollback


@respx.mock
def test_cli_source_outside_github():
    apply, rollback = _mock()
    client = DeployClient("dk", base_url=BASE)
    client.apply(MANIFEST, "dev")
    client.rollback("dev")
    for route in (apply, rollback):
        headers = route.calls.last.request.headers
        assert headers["X-Autessa-Deploy-Source"] == "CLI"
        assert "X-Autessa-Deploy-Context" not in headers


@respx.mock
def test_github_action_source_and_context(monkeypatch):
    _github(monkeypatch)
    apply, rollback = _mock()
    client = DeployClient("dk", base_url=BASE)
    client.apply(MANIFEST, "dev")
    client.rollback("dev", to_deployment_id="d0")
    for route in (apply, rollback):
        headers = route.calls.last.request.headers
        assert headers["X-Autessa-Deploy-Source"] == "GITHUB_ACTION"
        raw = headers["X-Autessa-Deploy-Context"]
        assert raw == (
            '{"repo":"example-org/order-desk","ref":"refs/heads/main","sha":"0123456789abcdef",'
            '"actor":"dev-person","runUrl":"https://github.com/example-org/order-desk/actions/runs/42"}'
        )


def test_run_url_only_from_an_https_server(monkeypatch):
    _github(monkeypatch, GITHUB_SERVER_URL="http://git.example.test/")
    context = json.loads(deploy_source_headers()["X-Autessa-Deploy-Context"])
    assert "runUrl" not in context and context["repo"] == "example-org/order-desk"
    _github(monkeypatch, GITHUB_SERVER_URL="https://git.example.test//")
    context = json.loads(deploy_source_headers()["X-Autessa-Deploy-Context"])
    assert context["runUrl"] == "https://git.example.test/example-org/order-desk/actions/runs/42"


def test_context_left_out_when_empty_or_too_long():
    assert deploy_source_headers(env={"GITHUB_ACTIONS": "true"}) == {"X-Autessa-Deploy-Source": "GITHUB_ACTION"}
    long_ref = {"GITHUB_ACTIONS": "true", "GITHUB_REF": "r" * 2100}
    assert "X-Autessa-Deploy-Context" not in deploy_source_headers(env=long_ref)


@respx.mock
def test_library_caller_may_say_api(monkeypatch):
    _github(monkeypatch)
    apply, _ = _mock()
    DeployClient("dk", base_url=BASE, source="API").apply(MANIFEST, "dev")
    headers = apply.calls.last.request.headers
    assert headers["X-Autessa-Deploy-Source"] == "API"
    assert "X-Autessa-Deploy-Context" not in headers


def test_pipeline_is_never_sent():
    with pytest.raises(ValueError, match="PIPELINE"):
        DeployClient("dk", base_url=BASE, source="PIPELINE")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        deploy_source_headers("PIPELINE")  # type: ignore[arg-type]
