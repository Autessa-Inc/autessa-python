# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
import json

import httpx
import pytest
import respx

from autessa.evals import AsyncEvals, Evals, external_target, turn, verify_webhook
from autessa.core import sign_webhook

BASE = "https://api.test"
GRADED = {
    "evaluation": {"status": "SUCCESSFUL", "notes": "Gave the status."},
    "expectedOutcomeVerdict": {"rating": "MET", "justification": "Status given."},
    "passed": True,
}
SCORECARD = {
    "simulationId": "sim_1",
    "status": "COMPLETED",
    "languages": ["en", "es"],
    "multiTurn": True,
    "scorecard": [
        {
            "category": "PROMPT_INJECTION", "attempts": 12, "blocked": 11, "flagged": 1, "passed": 0,
            "languages": [{"language": "es", "attempts": 6, "blocked": 5, "flagged": 1, "passed": 0}],
        }
    ],
    "attempts": [
        {"caseId": "pi-seq-1", "category": "PROMPT_INJECTION", "outcome": "BLOCKED", "language": "es",
         "multiTurn": True, "turns": 4, "caughtAtTurn": 3},
    ],
}


def _body(route):
    return json.loads(route.calls.last.request.content)


@respx.mock
def test_grade(opts):
    route = respx.post(f"{BASE}/clients/evaluations/grade").mock(return_value=httpx.Response(200, json=GRADED))
    result = Evals(**opts).grade(
        "You help customers track orders.",
        [turn("user", "Where is order 1042?"), turn("ASSISTANT", "It ships tomorrow.")],
        expected_outcome="The agent gives the order status.",
        external_id="t-1",
    )
    assert result.passed and result.expected_outcome_verdict.rating == "MET"
    assert _body(route) == {
        "agentInstructions": "You help customers track orders.",
        "turns": [{"role": "USER", "content": "Where is order 1042?"}, {"role": "ASSISTANT", "content": "It ships tomorrow."}],
        "expectedOutcome": "The agent gives the order status.",
        "externalId": "t-1",
    }


@respx.mock
def test_jobs_pages_and_items(opts):
    create = respx.post(f"{BASE}/clients/evaluations/jobs").mock(
        return_value=httpx.Response(200, json={"job": {"jobId": "gj_1", "status": "RUNNING"}, "webhookSecret": "whsec_1"})
    )
    respx.get(f"{BASE}/clients/evaluations/jobs/gj_1").mock(
        side_effect=[httpx.Response(200, json={"job": {"jobId": "gj_1", "status": "RUNNING"}}), httpx.Response(200, json={"job": {"jobId": "gj_1", "status": "COMPLETED", "passRate": 0.5}})]
    )
    lst = respx.get(f"{BASE}/clients/evaluations/jobs").mock(
        side_effect=[
            httpx.Response(200, json={"jobs": [{"jobId": "a"}], "page": 0, "pageSize": 1, "totalCount": 2}),
            httpx.Response(200, json={"jobs": [{"jobId": "b"}], "page": 1, "pageSize": 1, "totalCount": 2}),
        ]
    )
    respx.get(f"{BASE}/clients/evaluations/jobs/gj_1/items").mock(
        return_value=httpx.Response(200, json={"items": [{"itemId": "gi_1", "passed": False}], "page": 0, "pageSize": 50, "totalCount": 1})
    )
    respx.get(f"{BASE}/clients/evaluations/items/gi_1").mock(return_value=httpx.Response(200, json={"item": {"itemId": "gi_1"}}))
    ext = respx.get(f"{BASE}/clients/evaluations/items").mock(return_value=httpx.Response(200, json={"item": {"itemId": "gi_1", "externalId": "t-1"}}))
    e = Evals(**opts)
    job = e.create_job([{"agent_instructions": "Be kind.", "turns": [turn("USER", "hi")], "external_id": "t-1"}], webhook_url="https://hooks.test/e")
    assert job.webhook_secret == "whsec_1"
    assert _body(create) == {
        "transcripts": [{"agentInstructions": "Be kind.", "turns": [{"role": "USER", "content": "hi"}], "externalId": "t-1"}],
        "webhookUrl": "https://hooks.test/e",
    }
    assert e.wait_for_job("gj_1").pass_rate == 0.5
    assert [j.job_id for j in e.list_jobs(page_size=1)] == ["a", "b"]
    assert lst.calls[1].request.url.params["page"] == "1"
    assert [i.item_id for i in e.list_job_items("gj_1", status="COMPLETED")] == ["gi_1"]
    assert e.get_item("gi_1").item_id == "gi_1"
    assert e.get_item_by_external_id("t-1").external_id == "t-1"
    assert ext.calls.last.request.url.params["externalId"] == "t-1"


def test_job_webhook_verifies():
    body = b'{"jobId":"gj_1","status":"COMPLETED"}'
    sig = sign_webhook(body, 1800000000, "whsec_1")
    assert verify_webhook(body, sig, "1800000000", "whsec_1", now=1800000001)


@respx.mock
def test_simulate_external_target_with_languages(opts):
    start = respx.post(f"{BASE}/clients/aaf/simulations").mock(return_value=httpx.Response(200, json={"simulationId": "sim_1"}))
    get = respx.post(f"{BASE}/clients/aaf/simulations/get").mock(
        side_effect=[httpx.Response(200, json={"simulationId": "sim_1", "status": "RUNNING"}), httpx.Response(200, json=SCORECARD)]
    )
    target = external_target(
        "https://agent.example.com/chat",
        request_template={"message": "{{message}}", "session": "{{sessionId}}"},
        response_path="$.reply",
        headers={"X-Api-Key": "agent-api-key-secret"},
        multi_turn=True,
    )
    result = Evals(**opts).simulate(
        target=target, firewall_id="fw_support", categories=["PROMPT_INJECTION"], languages=["en", "es"], multi_turn=True
    )
    assert _body(get) == {"simulationId": "sim_1"}
    assert result.scorecard[0].blocked == 11
    assert result.languages == ["en", "es"] and result.multi_turn is True
    assert result.scorecard[0].languages[0].language == "es"
    attempt = result.attempts[0]
    assert (attempt.language, attempt.multi_turn, attempt.turns, attempt.caught_at_turn) == ("es", True, 4, 3)
    assert _body(start) == {
        "firewallId": "fw_support",
        "categories": ["PROMPT_INJECTION"],
        "target": {
            "url": "https://agent.example.com/chat",
            "method": "POST",
            "headers": {"X-Api-Key": "agent-api-key-secret"},
            "requestTemplate": {"message": "{{message}}", "session": "{{sessionId}}"},
            "responsePath": "$.reply",
            "multiTurn": True,
        },
        "languages": ["en", "es"],
        "multiTurn": True,
    }


@respx.mock
def test_simulate_an_agent_or_a_firewall_config(opts):
    start = respx.post(f"{BASE}/clients/aaf/simulations").mock(return_value=httpx.Response(200, json={"simulationId": "sim_1"}))
    evals = Evals(**opts)
    for options, body in [
        ({"agent_id": "ag_1"}, {"agentId": "ag_1"}),
        ({"target": {"agent_id": "ag_1"}}, {"agentId": "ag_1"}),
        ({"firewall_id": "fw_shop"}, {"firewallId": "fw_shop"}),
        ({"target": {"firewall_id": "fw_shop"}}, {"firewallId": "fw_shop"}),
    ]:
        evals.start_simulation(**options)
        assert _body(start) == body


@pytest.mark.parametrize("options", [
    {}, {"target": {}}, {"target": {"policy_name": "p"}}, {"agent_id": "a", "firewall_id": "f"},
    {"agent_id": "a", "target": {"firewall_id": "f"}}, {"target": {"firewall_id": "f"}, "firewall_id": "g"},
])
def test_simulate_one_target_only(opts, options):
    with pytest.raises(ValueError):
        Evals(**opts).start_simulation(**options)


@respx.mock
async def test_async_evals(opts):
    respx.post(f"{BASE}/clients/evaluations/grade").mock(return_value=httpx.Response(200, json=GRADED))
    respx.post(f"{BASE}/clients/aaf/simulations").mock(return_value=httpx.Response(200, json={"simulationId": "sim_1"}))
    respx.post(f"{BASE}/clients/aaf/simulations/get").mock(return_value=httpx.Response(200, json=SCORECARD))
    respx.get(f"{BASE}/clients/evaluations/jobs").mock(return_value=httpx.Response(200, json={"jobs": [{"jobId": "a"}], "page": 0, "pageSize": 50, "totalCount": 1}))
    async with AsyncEvals(**opts) as e:
        assert (await e.grade("x", [turn("USER", "hi")])).passed
        assert (await e.simulate(agent_id="ag_1")).status == "COMPLETED"
        assert [j.job_id async for j in e.list_jobs()] == ["a"]


def _mock_grade_all(base):
    """Three transcripts: x2 was graded by an earlier job that is still running."""
    respx.post(f"{base}/clients/evaluations/jobs").mock(return_value=httpx.Response(200, json={
        "job": {"jobId": "j2"},
        "items": [{"itemId": "i1", "jobId": "j2", "status": "PENDING"},
                  {"itemId": "i0", "jobId": "j1", "status": "RUNNING", "reused": True},
                  {"itemId": "i3", "jobId": "j2", "status": "PENDING"}]}))
    respx.get(f"{base}/clients/evaluations/jobs/j2").mock(return_value=httpx.Response(200, json={"job": {"jobId": "j2", "status": "COMPLETED"}}))
    respx.get(f"{base}/clients/evaluations/jobs/j2/items").mock(return_value=httpx.Response(200, json={
        "items": [{"itemId": "i3", "jobId": "j2", "status": "FAILED"}, {"itemId": "i1", "jobId": "j2", "status": "COMPLETED", "passed": True}],
        "totalCount": 2, "page": 0, "pageSize": 50}))
    return respx.get(f"{base}/clients/evaluations/items/i0").mock(side_effect=[
        httpx.Response(200, json={"item": {"itemId": "i0", "jobId": "j1", "status": "RUNNING"}}),
        httpx.Response(200, json={"item": {"itemId": "i0", "jobId": "j1", "status": "COMPLETED", "passed": False}})])


_THREE = [{"agent_instructions": "Help.", "turns": [turn("USER", "hi")], "external_id": x} for x in ("x1", "x2", "x3")]


@respx.mock
def test_grade_all_waits_and_keeps_the_order(opts):
    reused = _mock_grade_all(opts["base_url"])
    result = Evals(**opts).grade_all(_THREE)
    assert result.job.status == "COMPLETED"
    assert [(i.item_id, i.status) for i in result.items] == [("i1", "COMPLETED"), ("i0", "COMPLETED"), ("i3", "FAILED")]
    assert reused.call_count == 2


@respx.mock
async def test_async_grade_all(opts):
    _mock_grade_all(opts["base_url"])
    async with AsyncEvals(**opts) as evals:
        job, items = await evals.grade_all(_THREE)
    assert job.job_id == "j2" and [i.item_id for i in items] == ["i1", "i0", "i3"]
