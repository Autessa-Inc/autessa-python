# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
import json

import httpx
import pytest
import respx

from autessa.core import AutessaTimeoutError, ValidationError
from autessa.synth import AsyncSynth, Synth, SynthError, to_eval_cases, to_seed

BASE = "https://api.test"
J = f"{BASE}/clients/synthetic-data/jobs"


def _job(status, **extra):
    return httpx.Response(200, json={"job": {"jobId": "job_1", "status": status, **extra}})


def _body(route):
    return json.loads(route.calls.last.request.content)


@respx.mock
def test_propose_and_generate(opts):
    propose = respx.post(f"{BASE}/clients/synthetic-data/schema/propose").mock(return_value=httpx.Response(200, json={
        "schema": {"tableName": "Tickets", "columnDefinitions": [{"columnName": "subject", "columnType": "SHORT_TEXT"}]},
        "suggestedTableName": "Tickets"}))
    gen = respx.post(f"{BASE}/clients/synthetic-data/generate").mock(return_value=httpx.Response(200, json={
        "rows": [{"subject": "Bill too high"}], "rowCount": 1, "rejectedRowCount": 0}))
    synth = Synth(**opts)
    proposed = synth.propose_schema("Support tickets", examples=[{"subject": "No signal"}])
    assert _body(propose) == {"description": "Support tickets", "sampleRowsJson": '[{"subject": "No signal"}]'}
    assert proposed.suggested_table_name == "Tickets"
    out = synth.generate(description="Support tickets", columns=proposed.schema_.column_definitions, row_count=1)
    assert out.rows == [{"subject": "Bill too high"}]
    assert _body(gen) == {"description": "Support tickets", "rowCount": 1,
                          "columnDefinitions": [{"columnName": "subject", "columnType": "SHORT_TEXT"}]}
    assert gen.calls.last.request.headers["User-Agent"].endswith("(synth)")
    with pytest.raises(ValidationError):
        synth.generate()


PROPOSED = {"schema": {"tableName": "Orders", "columnDefinitions": [{"columnName": "item", "columnType": "SHORT_TEXT"}]}}


@respx.mock
def test_generate_with_only_a_description_proposes_the_columns_first(opts):
    # The quick route needs columns; a description alone gets them from schema/propose.
    propose = respx.post(f"{BASE}/clients/synthetic-data/schema/propose").mock(return_value=httpx.Response(200, json=PROPOSED))
    gen = respx.post(f"{BASE}/clients/synthetic-data/generate").mock(return_value=httpx.Response(200, json={
        "rows": [{"item": "Latte"}], "rowCount": 1}))
    out = Synth(**opts).generate(description="Orders for a coffee shop", row_count=1)
    assert out.rows == [{"item": "Latte"}]
    assert _body(propose) == {"description": "Orders for a coffee shop"}
    assert _body(gen)["columnDefinitions"] == [{"columnName": "item", "columnType": "SHORT_TEXT"}]


@respx.mock
async def test_async_generate_with_only_a_description_proposes_the_columns_first(opts):
    respx.post(f"{BASE}/clients/synthetic-data/schema/propose").mock(return_value=httpx.Response(200, json=PROPOSED))
    gen = respx.post(f"{BASE}/clients/synthetic-data/generate").mock(return_value=httpx.Response(200, json={
        "rows": [{"item": "Latte"}], "rowCount": 1}))
    async with AsyncSynth(**opts) as synth:
        out = await synth.generate(description="Orders for a coffee shop", row_count=1)
    assert out.rows == [{"item": "Latte"}]
    assert _body(gen)["columnDefinitions"] == [{"columnName": "item", "columnType": "SHORT_TEXT"}]


@respx.mock
def test_generate_with_no_proposed_columns_is_a_plain_error(opts):
    respx.post(f"{BASE}/clients/synthetic-data/schema/propose").mock(return_value=httpx.Response(200, json={"schema": {}}))
    with pytest.raises(ValidationError, match="pass columns"):
        Synth(**opts).generate(description="Orders for a coffee shop")


@respx.mock
def test_job_lifecycle(opts):
    create = respx.post(J).mock(return_value=httpx.Response(200, json={"jobId": "job_1"}))
    get = respx.get(f"{J}/job_1").mock(side_effect=[_job("GENERATING", progressPct=40), _job("AWAITING_REVIEW")])
    preview = respx.get(f"{J}/job_1/preview").mock(return_value=httpx.Response(200, json={
        "batchId": "b0", "batchIndex": 0, "rows": [{"subject": {"textValue": "Hi"}}], "nextBatchIndex": 1}))
    exclude = respx.post(f"{J}/job_1/exclude-rows").mock(return_value=_job("AWAITING_REVIEW"))
    regen = respx.post(f"{J}/job_1/regenerate-batch").mock(return_value=_job("GENERATING"))
    append = respx.post(f"{J}/job_1/append").mock(return_value=_job("GENERATING"))
    approve = respx.post(f"{J}/job_1/approve").mock(return_value=_job("WRITING"))
    discard = respx.post(f"{J}/job_1/discard").mock(return_value=_job("DISCARDED"))
    cancel = respx.post(f"{J}/job_1/cancel").mock(return_value=_job("CANCELLED"))
    lst = respx.get(J).mock(return_value=httpx.Response(200, json={"jobs": [{"jobId": "job_1", "status": "COMPLETED"}]}))
    export = respx.get(f"{J}/job_1/export").mock(return_value=httpx.Response(200, json={"downloadUrl": "https://files.example.test/d.csv"}))
    respx.get("https://files.example.test/d.csv").mock(return_value=httpx.Response(200, content=b"subject\nHi\n"))

    synth = Synth(**opts)
    job_id = synth.create_job(description="Tickets", row_count=200, write_mode="REVIEW", target_type="DATASET_FILE",
                              file_format="CSV").job_id
    assert _body(create) == {"description": "Tickets", "rowCount": 200, "writeMode": "REVIEW", "targetType": "DATASET_FILE",
                             "fileFormat": "CSV"}
    assert synth.wait_for_job(job_id).status == "AWAITING_REVIEW" and get.call_count == 2
    page = synth.preview(job_id, batch_index=0)
    assert preview.calls.last.request.url.params["batchIndex"] == "0" and page.next_batch_index == 1
    synth.exclude_rows(job_id, "b0", [2, 5])
    assert _body(exclude) == {"jobId": "job_1", "batchId": "b0", "rowIndexes": [2, 5]}
    synth.regenerate_batch(job_id, "b0")
    assert _body(regen) == {"jobId": "job_1", "batchId": "b0"}
    synth.append(job_id, 50)
    assert _body(append) == {"jobId": "job_1", "additionalRowCount": 50}
    assert synth.approve(job_id).status == "WRITING" and approve.called
    assert synth.discard(job_id).status == "DISCARDED" and discard.called
    assert synth.cancel(job_id).status == "CANCELLED" and cancel.called
    assert [j.job_id for j in synth.list_jobs()] == ["job_1"] and lst.called
    link = synth.export(job_id, format="csv")
    assert export.calls.last.request.url.params["format"] == "csv"
    assert synth.download(link.download_url) == b"subject\nHi\n"


@respx.mock
def test_wait_past_review_and_timeout(opts):
    respx.get(f"{J}/job_1").mock(side_effect=[_job("AWAITING_REVIEW"), _job("COMPLETED")])
    assert Synth(**opts).wait_for_job("job_1", stop_at_review=False).status == "COMPLETED"
    respx.get(f"{J}/job_2").mock(return_value=httpx.Response(200, json={"job": {"jobId": "job_2", "status": "GENERATING"}}))
    with pytest.raises(AutessaTimeoutError):
        Synth(**opts).wait_for_job("job_2", timeout=5, interval=3)


@respx.mock
def test_errors_in_a_200_raise(opts):
    respx.post(f"{BASE}/clients/synthetic-data/generate").mock(return_value=httpx.Response(200, json={"errors": ["Out of credit"]}))
    with pytest.raises(SynthError, match="Out of credit"):
        Synth(**opts).generate(description="x", columns=[{"columnName": "a", "columnType": "SHORT_TEXT"}])


@respx.mock
async def test_async_synth(opts):
    respx.post(f"{BASE}/clients/synthetic-data/generate").mock(return_value=httpx.Response(200, json={"rows": [{"a": 1}]}))
    respx.get(f"{J}/job_1").mock(side_effect=[_job("PENDING"), _job("COMPLETED")])
    async with AsyncSynth(**opts) as synth:
        assert (await synth.generate(description="x", columns=[{"columnName": "a", "columnType": "SHORT_TEXT"}])).rows == [{"a": 1}]
        assert (await synth.wait_for_job("job_1")).status == "COMPLETED"


def test_to_seed_flattens_typed_cells():
    rows = [
        {"orderId": {"textValue": "A1"}, "total": {"floatValue": 12.5}, "paid": {"booleanValue": False}},
        {"columnData": {"orderId": {"textValue": "B2"}, "qty": {"integerValue": 3}, "tags": {"multiSelectValue": ["x"]}}},
        {"orderId": "C3", "total": 9},
    ]
    assert to_seed(rows) == [
        {"orderId": "A1", "total": 12.5, "paid": False},
        {"orderId": "B2", "qty": 3, "tags": ["x"]},
        {"orderId": "C3", "total": 9},
    ]
    assert to_seed(rows[2:], table="Orders") == {"Orders": [{"orderId": "C3", "total": 9}]}
    with pytest.raises(ValidationError):
        to_seed(["not a row"])


def test_to_eval_cases():
    rows = [
        {"question": "Where is order A1?", "answer": "It shipped.", "goal": "Gives the status", "id": 7},
        {"question": {"textValue": "Cancel B2"}, "answer": {"textValue": "Done."}, "goal": "Cancels", "id": 8},
    ]
    cases = to_eval_cases(rows, {"user": "question", "assistant": "answer", "expected_outcome": "goal", "external_id": "id"},
                          agent_instructions="Help with orders.")
    assert cases[0] == {
        "agent_instructions": "Help with orders.",
        "turns": [{"role": "USER", "content": "Where is order A1?"}, {"role": "ASSISTANT", "content": "It shipped."}],
        "expected_outcome": "Gives the status",
        "external_id": "7",
    }
    assert cases[1]["turns"][0]["content"] == "Cancel B2"
    by_turns = to_eval_cases(
        [{"t": json.dumps([{"role": "user", "content": "hi"}]), "rules": "Be brief."}],
        {"turns": "t", "agent_instructions": "rules"},
    )
    assert by_turns == [{"agent_instructions": "Be brief.", "turns": [{"role": "USER", "content": "hi"}]}]
    with pytest.raises(ValidationError, match="no column"):
        to_eval_cases(rows, {"user": "missing"}, agent_instructions="x")
    with pytest.raises(ValidationError, match="agent_instructions"):
        to_eval_cases(rows, {"user": "question"})
    with pytest.raises(ValidationError, match="Unknown"):
        to_eval_cases(rows, {"user": "question", "bogus": "x"}, agent_instructions="x")  # type: ignore[dict-item]
