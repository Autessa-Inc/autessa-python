# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Run the quickstart in every README against canned API answers and check the printed output.

This keeps the "Output:" shown in each README true to what the code prints.
"""

from __future__ import annotations

import contextlib
import io
import re
from pathlib import Path

import httpx
import pytest
import respx

ROOT = Path(__file__).resolve().parents[1]
API = "https://api.autessa.com"

READMES = [
    "README.md",
    "packages/autessa-core/README.md",
    "packages/autessa-firewall/README.md",
    "packages/autessa-redact/README.md",
    "packages/autessa-rag/README.md",
    "packages/autessa-messaging/README.md",
    "packages/autessa-approvals/README.md",
    "packages/autessa-bank/README.md",
    "packages/autessa-connectors/README.md",
    "packages/autessa-cards/README.md",
    "packages/autessa-phone/README.md",
    "packages/autessa-webinars/README.md",
    "packages/autessa-evals/README.md",
    "packages/autessa-agents/README.md",
    "packages/autessa-synth/README.md",
    "packages/autessa-sdk/README.md",
]

#: READMEs whose quickstart is an Autessa CDK project: its files are written out, then built.
CDK_READMES = ["packages/autessa-cdk/README.md"]


def _tool(output):
    return httpx.Response(200, json={"output": output, "isError": False})


def _mock_api(respx: respx.MockRouter) -> None:
    respx.post(f"{API}/clients/aaf/session/start").mock(
        return_value=httpx.Response(200, json={"sessionId": "aafs1.k.r.1.s", "expiresAt": "2099-01-01T00:00:00Z"})
    )
    respx.post(f"{API}/clients/aaf/inspect").mock(
        return_value=httpx.Response(
            200,
            json={"action": "BLOCK", "enforced": True, "reasons": ["PROMPT_INJECTION"], "findings": [{"code": "PROMPT_INJECTION", "score": 0.98}], "eventId": "evt_01"},
        )
    )
    respx.post(f"{API}/clients/call-redaction/redact").mock(
        return_value=httpx.Response(
            200,
            json={
                "itemId": "itm_01",
                "status": "COMPLETED",
                "redactedAudioUrl": "https://files.example.com/redacted.wav",
                "transcriptUrl": "https://files.example.com/transcript.json",
                "redactions": [
                    {"type": "CARD_NUMBER", "startMs": 12040, "endMs": 19480, "channel": 0},
                    {"type": "CARD_CVV", "startMs": 23110, "endMs": 24350, "channel": 0},
                ],
            },
        )
    )
    respx.post(f"{API}/clients/autessadb-drive/search").mock(
        return_value=httpx.Response(
            200,
            json={
                "results": [
                    {"nodeId": "n1", "path": "/Help/Security/pin-reset.pdf", "page": 1, "score": 0.8731, "snippet": "To reset your PIN, open Settings, then Security, then Reset PIN."},
                    {"nodeId": "n2", "path": "/Help/Security/locked-out.pdf", "page": 1, "score": 0.7104, "snippet": "If you are locked out after three wrong PINs, call support."},
                ]
            },
        )
    )
    respx.post(f"{API}/clients/agent-tools/send_sms/invoke").mock(return_value=_tool({"messageId": "msg_7Qk2", "status": "QUEUED"}))
    respx.post(f"{API}/clients/agent-tools/request_approval/invoke").mock(return_value=_tool({"approvalId": "apr_01"}))
    respx.post(f"{API}/clients/agent-tools/get_approval/invoke").mock(
        side_effect=[
            _tool({"approvalId": "apr_01", "decision": "PENDING"}),
            _tool({"approvalId": "apr_01", "decision": "APPROVED", "by": "Dana Supervisor", "at": "2026-11-04T17:00:00Z"}),
        ]
    )
    card_req = {"id": "7d3e5a10-2b4c-4e8f-9a61-0c5d2f7b8e94", "cardId": "0b6f3c1e-8a2d-4c57-9e10-2f4a6b8c0d11",
                "type": "PURCHASE", "merchantName": "Staples", "amountCents": 4250, "currency": "usd"}
    respx.post(f"{API}/clients/cards/cards").mock(return_value=httpx.Response(200, json={
        "cards": [{"id": "0b6f3c1e-8a2d-4c57-9e10-2f4a6b8c0d11", "name": "Office supplies", "status": "ACTIVE"}]}))
    respx.post(f"{API}/clients/cards/intents").mock(
        return_value=httpx.Response(200, json={"request": {**card_req, "status": "PENDING_APPROVAL"}}))
    respx.post(f"{API}/clients/cards/intents/get").mock(return_value=httpx.Response(200, json={"request": {
        **card_req, "status": "APPROVED", "cardSummary": "card ready ••••4242, $42.50 limit, Staples"}}))
    respx.post(f"{API}/autessa_poweruser/connectors/bank/list").mock(return_value=httpx.Response(200, json={
        "data": [{"connectorId": "cn_01", "institutionName": "First Example Bank", "status": "HEALTHY", "accounts": []}]}))
    respx.post(f"{API}/autessa_poweruser/connectors/bank/balances").mock(return_value=httpx.Response(200, json={
        "data": [{"accountId": "ba_01", "mask": "0000", "currentCents": 125000, "availableCents": 120000, "currency": "USD"}]}))
    custom = f"{API}/autessa_poweruser/connectors/custom-api"
    respx.post(f"{custom}/setup-create").mock(return_value=httpx.Response(200, json={
        "provider": {"providerId": "p_01", "name": "NinjaOne", "method": "CLIENT_CREDENTIALS"}}))
    respx.post(f"{custom}/connect").mock(return_value=httpx.Response(200, json={
        "connector": {"connectorId": "cn_01", "connectorName": "NinjaOne"}}))
    respx.post(f"{custom}/set-access").mock(return_value=httpx.Response(200, json={"applied": True}))
    respx.post(f"{custom}/request").mock(return_value=httpx.Response(200, json={
        "status": 200, "headers": {"content-type": "application/json"}, "body": '[{"id": 1, "systemName": "FRONT-DESK"}]'}))
    respx.post(f"{API}/clients/webinars/save").mock(return_value=httpx.Response(200, json={
        "id": "w_01", "title": "Launch day", "status": "SCHEDULED", "startsAt": "2027-02-03T17:00:00Z",
        "timeZone": "America/New_York"}))
    respx.post(f"{API}/clients/webinars/speakers/add").mock(return_value=httpx.Response(200, json={
        "joinUrl": "https://webinars.example.com/webinar/join/abc", "emailSent": True}))
    respx.get(f"{API}/clients/phone/numbers").mock(
        return_value=httpx.Response(200, json={"items": [{"numberId": "num_01", "phoneNumber": "+14155550142", "areaCode": "415"}]})
    )
    respx.post(f"{API}/clients/phone/numbers/num_01/routing").mock(
        return_value=httpx.Response(200, json={"numberId": "num_01", "phoneNumber": "+14155550142", "areaCode": "415"})
    )
    respx.post(f"{API}/clients/phone/numbers/search").mock(return_value=httpx.Response(200, json={"available": [{"phoneNumber": "+14155550142", "areaCode": "415"}]}))
    respx.post(f"{API}/clients/phone/numbers/purchase").mock(
        return_value=httpx.Response(200, json={"numberId": "num_01", "phoneNumber": "+14155550142", "areaCode": "415"})
    )
    respx.post(f"{API}/clients/evaluations/grade").mock(
        return_value=httpx.Response(
            200,
            json={"evaluation": {"status": "SUCCESSFUL"}, "expectedOutcomeVerdict": {"rating": "MET", "justification": "The status was given."}, "passed": True},
        )
    )
    respx.post(f"{API}/clients/agents/execute-create").mock(return_value=httpx.Response(200, json={"conversationId": "conv_01"}))
    respx.post(f"{API}/clients/agents/execute").mock(
        side_effect=[
            httpx.Response(200, json={"output": [{"outputType": "TEXT", "content": "Order A1 shipped on Monday."}]}),
            httpx.Response(200, json={"output": [{"outputType": "TEXT", "content": "It should arrive on Thursday."}]}),
        ]
    )
    respx.post(f"{API}/clients/agents/execute-close").mock(return_value=httpx.Response(200, json={}))
    # A description alone: the columns are proposed first, then the rows generated.
    respx.post(f"{API}/clients/synthetic-data/schema/propose").mock(return_value=httpx.Response(200, json={
        "schema": {"columnDefinitions": [{"columnName": "question", "columnType": "SHORT_TEXT"},
                                         {"columnName": "outcome", "columnType": "SHORT_TEXT"}]}}))
    respx.post(f"{API}/clients/synthetic-data/generate").mock(
        return_value=httpx.Response(
            200,
            json={"rows": [
                {"question": "Where is order A1?", "outcome": "Gives the shipping status"},
                {"question": "Can I cancel order B2?", "outcome": "Cancels the order"},
            ], "rowCount": 2},
        )
    )


def _quickstart(text: str) -> tuple[str, str]:
    start = text.index("## Quickstart")
    section = text[start:]
    code = re.search(r"```python\n(.*?)```", section, re.S)
    assert code, "no python block in the quickstart"
    after = section[code.end():]
    out = re.search(r"\n\s*Output[^\n]*\n\s*```\n(.*?)```", after, re.S)
    assert out, "no Output block after the quickstart code"
    dedent = lambda block: "\n".join(line[3:] if line.startswith("   ") else line for line in block.splitlines())
    return dedent(code.group(1)), dedent(out.group(1)).strip()


@pytest.mark.parametrize("readme", READMES)
def test_quickstart_output_matches(readme, tmp_path, monkeypatch):
    code, expected = _quickstart((ROOT / readme).read_text(encoding="utf-8"))
    monkeypatch.setenv("AUTESSA_API_KEY", "kid_example:secret_example")
    monkeypatch.chdir(tmp_path)
    (tmp_path / "call.wav").write_bytes(b"RIFF0000WAVEfmt synthetic")
    buf = io.StringIO()
    with respx.mock(assert_all_called=False) as router:
        _mock_api(router)
        with contextlib.redirect_stdout(buf):
            exec(compile(code, readme, "exec"), {"__name__": "__main__"})
    assert buf.getvalue().strip() == expected


def _dedent(block: str) -> str:
    return "\n".join(line[3:] if line.startswith("   ") else line for line in block.splitlines())


def _cdk_quickstart(text: str) -> tuple[dict[str, str], list[str], str]:
    """The files the quickstart names (a `path`: line, then a code block), the first CLI command it
    runs with an Output block after it, and that output."""
    section = text[text.index("## Quickstart"):]
    files = {
        m.group(1): _dedent(m.group(2))
        for m in re.finditer(r"\n\s*`([\w./-]+)`:\s*\n\s*```\w*\n(.*?)```", section, re.S)
    }
    run = re.search(r"```bash\n\s*autessa-cdk ([^\n]+)\n\s*```\s*\n\s*Output[^\n]*\n\s*```\n(.*?)```", section, re.S)
    assert files and run, "the CDK quickstart needs project files and a command with its Output"
    output = "\n".join(line.strip() for line in run.group(2).strip().splitlines())
    return files, run.group(1).split(), output


@pytest.mark.parametrize("readme", CDK_READMES)
def test_cdk_quickstart_builds(readme, tmp_path):
    from autessa.cdk.cli import run

    files, argv, expected = _cdk_quickstart((ROOT / readme).read_text(encoding="utf-8"))
    assert {"autessa.config.py", "autessa.stages.yaml"} <= set(files)
    for rel, body in files.items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(body, encoding="utf-8")
    out, err = io.StringIO(), io.StringIO()
    code = run([*argv, "--dir", str(tmp_path)], out=out, err=err)
    assert code == 0, err.getvalue()
    assert out.getvalue().strip() == expected
    # The stages file the quickstart shows loads, and its stage is the one the next step uses.
    from autessa.cdk import load_stages

    assert load_stages(tmp_path).targets("dev")[0].name == "dev"


