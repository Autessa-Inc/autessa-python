# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
import json

import httpx
import pytest
import respx

from autessa.core import AutessaTimeoutError, ValidationError
from autessa.redact import MAX_CHUNK_BYTES, AsyncRedact, Redact, missing_chunks

BASE = "https://api.test"
DONE = {
    "itemId": "itm_1",
    "status": "COMPLETED",
    "redactedAudioUrl": "https://files.test/redacted.wav",
    "transcriptUrl": "https://files.test/transcript.json",
    "redactions": [{"type": "CARD_NUMBER", "startMs": 12000, "endMs": 19500, "channel": 0}],
}


@respx.mock
def test_redact_file_sends_multipart_with_options(opts, tmp_path):
    f = tmp_path / "call.wav"
    f.write_bytes(b"RIFF....WAVEfake")
    route = respx.post(f"{BASE}/clients/call-redaction/redact").mock(return_value=httpx.Response(200, json=DONE))
    item = Redact(**opts).redact_file(f, types=["CARD_NUMBER", "SSN"], external_id="call-42", retain_original_days=0)
    req = route.calls.last.request
    assert req.headers["content-type"].startswith("multipart/form-data")
    body = req.content
    assert b'filename="call.wav"' in body and b"RIFF....WAVEfake" in body
    assert b'"types": ["CARD_NUMBER", "SSN"]' in body and b'"externalId": "call-42"' in body
    assert b'"retainOriginalDays": 0' in body
    assert item.status == "COMPLETED" and item.redactions[0].type == "CARD_NUMBER"


@respx.mock
def test_redact_file_waits_when_server_returns_202(opts):
    respx.post(f"{BASE}/clients/call-redaction/redact").mock(return_value=httpx.Response(202, json={"itemId": "itm_1", "status": "TRANSCRIBING"}))
    get = respx.get(f"{BASE}/clients/call-redaction/items/itm_1").mock(
        side_effect=[httpx.Response(200, json={"itemId": "itm_1", "status": "TRANSCRIBING"}), httpx.Response(200, json=DONE)]
    )
    item = Redact(**opts).redact_file(b"bytes", filename="a.wav")
    assert item.status == "COMPLETED" and get.call_count == 2


@respx.mock
def test_redact_file_no_wait(opts):
    respx.post(f"{BASE}/clients/call-redaction/redact").mock(return_value=httpx.Response(202, json={"itemId": "i", "status": "QUEUED"}))
    assert Redact(**opts).redact_file(b"x", wait=False).status == "QUEUED"


@respx.mock
def test_wait_for_item_times_out(opts):
    respx.get(f"{BASE}/clients/call-redaction/items/i").mock(return_value=httpx.Response(200, json={"itemId": "i", "status": "QUEUED"}))
    with pytest.raises(AutessaTimeoutError):
        Redact(**opts).wait_for_item("i", timeout=1, interval=2)


@respx.mock
def test_redact_url_json_body(opts):
    route = respx.post(f"{BASE}/clients/call-redaction/redact").mock(return_value=httpx.Response(200, json=DONE))
    Redact(**opts).redact_url("https://files.test/in.wav", fetch_auth={"type": "BEARER", "token": "tok"})
    assert json.loads(route.calls.last.request.content) == {
        "audioUrl": "https://files.test/in.wav",
        "fetchAuth": {"type": "BEARER", "token": "tok"},
    }


@respx.mock
def test_items_get_external_delete_transcript(opts):
    respx.get(f"{BASE}/clients/call-redaction/items/itm_1").mock(return_value=httpx.Response(200, json=DONE))
    ext = respx.get(f"{BASE}/clients/call-redaction/items").mock(return_value=httpx.Response(200, json=DONE))
    dele = respx.delete(f"{BASE}/clients/call-redaction/items/itm_1").mock(return_value=httpx.Response(200, json={"itemId": "itm_1", "status": "PURGED"}))
    tr = respx.get("https://files.test/transcript.json").mock(return_value=httpx.Response(200, json={"words": [{"w": "[CARD_NUMBER]"}]}))
    r = Redact(**opts)
    item = r.get_item("itm_1")
    assert r.get_item_by_external_id("call-42").item_id == "itm_1"
    assert ext.calls.last.request.url.params["externalId"] == "call-42"
    assert r.delete_item("itm_1", wait_seconds=5).status == "PURGED"
    assert dele.calls.last.request.url.params["waitSeconds"] == "5"
    assert r.fetch_transcript(item) == {"words": [{"w": "[CARD_NUMBER]"}]}
    assert "Authorization" not in tr.calls.last.request.headers


@respx.mock
def test_chunked_create_append_finalize(opts):
    create = respx.post(f"{BASE}/clients/call-redaction/items").mock(return_value=httpx.Response(200, json={"itemId": "itm_c", "status": "RECEIVING"}))
    chunks = respx.put(url__regex=rf"{BASE}/clients/call-redaction/items/itm_c/chunks/\d+").mock(
        side_effect=lambda req: httpx.Response(200, json={"itemId": "itm_c", "bytes": len(req.content)})
    )
    fin = respx.post(f"{BASE}/clients/call-redaction/items/itm_c/finalize").mock(return_value=httpx.Response(200, json={"itemId": "itm_c", "status": "QUEUED"}))
    respx.get(f"{BASE}/clients/call-redaction/items/itm_c").mock(return_value=httpx.Response(200, json={**DONE, "itemId": "itm_c"}))
    r = Redact(**opts)
    with r.chunked("pcm16", 16000, channels=2, chunk_bytes=4, language="es", types=["CARD_NUMBER"]) as up:
        up.write(b"AAAAAA", channel=0)  # one full chunk goes now
        assert chunks.call_count == 1
        up.write(b"BBBB", channel=1)
        up.write(b"AA", channel=0)
    assert json.loads(create.calls.last.request.content) == {
        "format": "pcm16", "sampleRateHz": 16000, "channels": 2, "language": "es", "types": ["CARD_NUMBER"],
    }
    sent = [(c.request.url.path.rsplit("/", 1)[-1], c.request.url.params["channel"], c.request.content) for c in chunks.calls]
    assert sent == [("0", "0", b"AAAA"), ("0", "1", b"BBBB"), ("1", "0", b"AAAA")]
    assert all(c.request.headers["content-type"] == "application/octet-stream" for c in chunks.calls)
    assert all("Idempotency-Key" not in c.request.headers for c in chunks.calls)  # PUT is idempotent already
    assert fin.call_count == 1 and up.result.status == "COMPLETED"
    assert up.chunks_sent == {0: 2, 1: 1} and up.bytes_sent == 12
    assert json.loads(fin.calls.last.request.content) == {"totalChunks": {"0": 2, "1": 1}}


@respx.mock
def test_finalize_total_chunks_per_channel(opts):
    fin = respx.post(f"{BASE}/clients/call-redaction/items/i/finalize").mock(return_value=httpx.Response(200, json={"status": "QUEUED"}))
    r = Redact(**opts)
    r.finalize("i", total_chunks=3, wait=False)
    assert json.loads(fin.calls.last.request.content) == {"totalChunks": 3}
    r.finalize("i", total_chunks={0: 3}, wait=False)
    assert json.loads(fin.calls.last.request.content) == {"totalChunks": 3}
    r.finalize("i", total_chunks={0: 3, 1: 2}, wait=False)
    assert json.loads(fin.calls.last.request.content) == {"totalChunks": {"0": 3, "1": 2}}
    with pytest.raises(ValidationError):
        r.finalize("i", total_chunks={2: 1}, wait=False)


@respx.mock
def test_types(opts):
    route = respx.post(f"{BASE}/clients/call-redaction/redact").mock(return_value=httpx.Response(200, json=DONE))
    create = respx.post(f"{BASE}/clients/call-redaction/items").mock(return_value=httpx.Response(200, json={"itemId": "x"}))
    r = Redact(**opts)
    r.redact_url("https://files.test/a.wav", types=["MRN"])
    assert json.loads(route.calls.last.request.content)["types"] == ["MRN"]
    r.create_item("mulaw", 8000, types=["CARD_NUMBER"])
    assert json.loads(create.calls.last.request.content)["types"] == ["CARD_NUMBER"]
    with pytest.raises(TypeError):
        r.create_item("mulaw", 8000, redact=["CARD_NUMBER"])  # type: ignore[call-arg]


@respx.mock
def test_chunk_put_is_retried(opts):
    route = respx.put(f"{BASE}/clients/call-redaction/items/i/chunks/0").mock(side_effect=[httpx.Response(503), httpx.Response(200, json={"seq": 0})])
    Redact(**opts).append_chunk("i", 0, 0, b"x")
    assert route.call_count == 2


def test_chunk_limits(opts):
    r = Redact(**opts)
    with pytest.raises(ValidationError):
        r.append_chunk("i", 0, 0, b"x" * (MAX_CHUNK_BYTES + 1))
    with pytest.raises(ValidationError):
        r.append_chunk("i", 0, 2, b"x")


@respx.mock
def test_finalize_gap_is_422_with_missing_seqs(opts):
    respx.post(f"{BASE}/clients/call-redaction/items/i/finalize").mock(
        return_value=httpx.Response(422, json={"error": {"code": "MISSING_CHUNKS", "message": "Chunks are missing.", "details": {"missingSeqs": [2]}}})
    )
    with pytest.raises(ValidationError) as exc:
        Redact(**opts).finalize("i", total_chunks=4)
    assert exc.value.details["missingSeqs"] == [2]
    assert exc.value.code == "MISSING_CHUNKS" and "channel 0 seq 2" in exc.value.message


MISSING = {
    "errorCode": "MISSING_CHUNKS",
    "errorMessage": "Chunks are missing.",
    "missing": [{"channel": 0, "seq": 1}, {"channel": 1, "seq": 0}],
    "missingByChannel": {"0": [1], "1": [0]},
    "missingSeqs": [0, 1],
}


@respx.mock
def test_finalize_resends_missing_chunks_once(opts):
    fin = respx.post(f"{BASE}/clients/call-redaction/items/i/finalize").mock(
        side_effect=[httpx.Response(422, json=MISSING), httpx.Response(202, json={"status": "QUEUED"})]
    )
    puts = respx.put(url__regex=rf"{BASE}/clients/call-redaction/items/i/chunks/\d+").mock(return_value=httpx.Response(200, json={}))
    asked = []

    def source(channel, seq):
        asked.append((channel, seq))
        return f"c{channel}s{seq}".encode()

    item = Redact(**opts).finalize("i", total_chunks={0: 2, 1: 1}, resend=source, wait=False)
    assert item.status == "QUEUED" and fin.call_count == 2
    assert asked == [(0, 1), (1, 0)]
    sent = [(c.request.url.path.rsplit("/", 1)[-1], c.request.url.params["channel"], c.request.content) for c in puts.calls]
    assert sent == [("1", "0", b"c0s1"), ("0", "1", b"c1s0")]
    assert all(json.loads(c.request.content) == {"totalChunks": {"0": 2, "1": 1}} for c in fin.calls)


@respx.mock
def test_finalize_still_missing_after_resend_names_each_chunk(opts):
    respx.post(f"{BASE}/clients/call-redaction/items/i/finalize").mock(
        side_effect=[httpx.Response(422, json=MISSING), httpx.Response(422, json={**MISSING, "missing": [{"channel": 1, "seq": 0}]})]
    )
    respx.put(url__regex=rf"{BASE}/clients/call-redaction/items/i/chunks/\d+").mock(return_value=httpx.Response(200, json={}))
    with pytest.raises(ValidationError) as exc:
        Redact(**opts).finalize("i", total_chunks={0: 2, 1: 1}, resend=lambda c, q: None if c == 1 else b"x")
    err = exc.value
    assert err.code == "MISSING_CHUNKS" and err.status == 422
    assert "channel 1 seq 0" in err.message and "after one resend" in err.message
    assert err.details["missing"] == [{"channel": 1, "seq": 0}]


@respx.mock
def test_finalize_other_422_is_not_resent(opts):
    respx.post(f"{BASE}/clients/call-redaction/items/i/finalize").mock(
        return_value=httpx.Response(422, json={"errorCode": "INVALID_REQUEST", "errorMessage": "Bad."})
    )
    called = []
    with pytest.raises(ValidationError) as exc:
        Redact(**opts).finalize("i", resend=lambda c, q: called.append(1))
    assert exc.value.code == "INVALID_REQUEST" and called == []


@respx.mock
def test_chunked_upload_resends_from_its_spool(opts):
    respx.post(f"{BASE}/clients/call-redaction/items").mock(return_value=httpx.Response(200, json={"itemId": "itm_s"}))
    puts = respx.put(url__regex=rf"{BASE}/clients/call-redaction/items/itm_s/chunks/\d+").mock(return_value=httpx.Response(200, json={}))
    fin = respx.post(f"{BASE}/clients/call-redaction/items/itm_s/finalize").mock(
        side_effect=[
            httpx.Response(422, json={"errorCode": "MISSING_CHUNKS", "missing": [{"channel": 0, "seq": 1}]}),
            httpx.Response(202, json={"status": "QUEUED"}),
        ]
    )
    up = Redact(**opts).chunked("mulaw", 8000, chunk_bytes=2)
    up.write(b"aabbc")
    item = up.finish(wait=False)
    assert item.status == "QUEUED" and fin.call_count == 2
    assert json.loads(fin.calls.last.request.content) == {"totalChunks": 3}
    assert [c.request.content for c in puts.calls] == [b"aa", b"bb", b"c", b"bb"]
    assert up._spool.closed


def test_chunk_spool_round_trip():
    from autessa.redact import ChunkSpool

    with ChunkSpool() as spool:
        spool.add(0, 0, b"first")
        spool.add(1, 0, b"second")
        assert spool(1, 0) == b"second" and spool.get(0, 0) == b"first" and spool(0, 9) is None
        assert len(spool) == 2
    assert spool.closed and spool(0, 0) is None


@respx.mock
def test_jobs(opts):
    sub = respx.post(f"{BASE}/clients/call-redaction/jobs").mock(return_value=httpx.Response(202, json={"jobId": "job_1", "itemCount": 2}))
    respx.get(f"{BASE}/clients/call-redaction/jobs").mock(
        side_effect=[httpx.Response(200, json={"jobs": [{"jobId": "job_1"}], "next": "job_1"}), httpx.Response(200, json={"jobs": [{"jobId": "job_0"}]})]
    )
    respx.get(f"{BASE}/clients/call-redaction/jobs/job_1").mock(
        side_effect=[httpx.Response(200, json={"jobId": "job_1", "status": "RUNNING"}), httpx.Response(200, json={"jobId": "job_1", "status": "COMPLETED"})]
    )
    items = respx.get(f"{BASE}/clients/call-redaction/jobs/job_1/items").mock(return_value=httpx.Response(200, json={"items": [DONE], "next": None}))
    respx.post(f"{BASE}/clients/call-redaction/jobs/job_1/retry-failed").mock(return_value=httpx.Response(202, json={"jobId": "job_1", "retried": 1}))
    r = Redact(**opts)
    job = r.submit_job([{"audio_url": "https://files.test/1.wav", "external_id": "a"}, {"upload_id": "up_2"}], types=["SSN"], webhook_url="https://hooks.test/r")
    assert json.loads(sub.calls.last.request.content) == {
        "items": [{"audioUrl": "https://files.test/1.wav", "externalId": "a"}, {"uploadId": "up_2"}],
        "webhookUrl": "https://hooks.test/r",
        "types": ["SSN"],
    }
    assert job.job_id == "job_1"
    assert [j.job_id for j in r.list_jobs()] == ["job_1", "job_0"]
    assert r.wait_for_job("job_1").status == "COMPLETED"
    assert [i.item_id for i in r.list_job_items("job_1", status="FAILED", needs_review=True)] == ["itm_1"]
    assert items.calls.last.request.url.params["needsReview"] == "true"
    assert r.retry_failed("job_1")["retried"] == 1


@respx.mock
def test_review_uploads_bucket_and_evidence(opts):
    respx.get(f"{BASE}/clients/call-redaction/review").mock(return_value=httpx.Response(200, json={"items": [DONE], "next": None, "waiting": 1}))
    respx.get(f"{BASE}/clients/call-redaction/items/itm_1/review-media").mock(return_value=httpx.Response(200, json={"itemId": "itm_1", "transcript": {}}))
    rev = respx.post(f"{BASE}/clients/call-redaction/items/itm_1/review").mock(return_value=httpx.Response(200, json=DONE))
    up = respx.post(f"{BASE}/clients/call-redaction/uploads").mock(return_value=httpx.Response(200, json={"uploads": [{"uploadId": "u1", "uploadUrl": "https://files.test/put"}]}))
    respx.get(f"{BASE}/clients/call-redaction/bucket-access").mock(return_value=httpx.Response(200, json={"externalId": "ext-1"}))
    ev = respx.get(f"{BASE}/clients/call-redaction/items/itm_1/evidence").mock(
        side_effect=lambda req: httpx.Response(200, content=b"%PDF-1.7", headers={"content-type": "application/pdf"})
        if req.url.params["format"] == "pdf"
        else httpx.Response(200, json={"itemId": "itm_1", "signature": "hmac-sha256:abc", "verification": {"passed": True}})
    )
    r = Redact(**opts)
    assert [i.item_id for i in r.list_review_queue()] == ["itm_1"]
    assert r.get_review_media("itm_1").item_id == "itm_1"
    r.submit_review("itm_1", "REDACTED_MORE", ranges=[{"start_ms": 1000, "end_ms": 2000, "channel": 1}], note="missed CVV")
    assert json.loads(rev.calls.last.request.content) == {
        "decision": "REDACTED_MORE", "ranges": [{"startMs": 1000, "endMs": 2000, "channel": 1}], "note": "missed CVV",
    }
    assert r.create_uploads([{"filename": "a.wav", "external_id": "a"}]).uploads[0].upload_id == "u1"
    assert json.loads(up.calls.last.request.content) == {"files": [{"filename": "a.wav", "externalId": "a"}]}
    assert r.bucket_access().external_id == "ext-1"
    evidence = r.get_evidence("itm_1")
    assert evidence["verification"]["passed"] is True
    assert r.get_evidence("itm_1", format="pdf") == b"%PDF-1.7"
    assert ev.calls.last.request.headers["Accept"].startswith("application/pdf")


@respx.mock
def test_evidence_verifying_and_verify(opts):
    ev = respx.get(f"{BASE}/clients/call-redaction/items/itm_1/evidence").mock(
        return_value=httpx.Response(202, json={"itemId": "itm_1", "status": "VERIFYING"})
    )
    check = respx.post(f"{BASE}/clients/call-redaction/evidence/verify").mock(
        return_value=httpx.Response(200, json={"valid": True, "itemId": "itm_1"})
    )
    r = Redact(**opts)
    doc = r.get_evidence("itm_1", format="pdf", wait_seconds=30)
    assert doc["status"] == "VERIFYING"
    assert ev.calls.last.request.url.params["waitSeconds"] == "30"
    assert r.verify_evidence({"itemId": "itm_1", "signature": {"value": "ab"}}) == {"valid": True, "itemId": "itm_1"}
    assert json.loads(check.calls.last.request.content)["signature"] == {"value": "ab"}
    with pytest.raises(ValidationError):
        r.get_evidence("itm_1", wait_seconds=500)


@respx.mock
async def test_async_redact_and_chunked(opts):
    respx.post(f"{BASE}/clients/call-redaction/redact").mock(return_value=httpx.Response(200, json=DONE))
    respx.post(f"{BASE}/clients/call-redaction/items").mock(return_value=httpx.Response(200, json={"itemId": "itm_a", "status": "RECEIVING"}))
    chunks = respx.put(url__regex=rf"{BASE}/clients/call-redaction/items/itm_a/chunks/\d+").mock(return_value=httpx.Response(200, json={}))
    respx.post(f"{BASE}/clients/call-redaction/items/itm_a/finalize").mock(return_value=httpx.Response(200, json={"status": "QUEUED"}))
    respx.get(f"{BASE}/clients/call-redaction/items/itm_a").mock(
        side_effect=[httpx.Response(200, json={"itemId": "itm_a", "status": "TRANSCRIBING"}), httpx.Response(200, json={**DONE, "itemId": "itm_a"})]
    )
    respx.get(f"{BASE}/clients/call-redaction/items/itm_a/evidence").mock(return_value=httpx.Response(200, json={"itemId": "itm_a"}))
    async with AsyncRedact(**opts) as r:
        assert (await r.redact_file(b"x")).status == "COMPLETED"
        up = await r.chunked("mulaw", 8000, chunk_bytes=3)
        await up.write(b"1234567")
        await up.flush()
        item = await up.finish()
        assert item.item_id == "itm_a" and item.status == "COMPLETED"
        assert [c.request.content for c in chunks.calls] == [b"123", b"456", b"7"]
        assert (await r.get_evidence("itm_a"))["itemId"] == "itm_a"
        with pytest.raises(RuntimeError):
            await up.write(b"late")


@respx.mock
async def test_async_finalize_resend_with_coroutine(opts):
    respx.post(f"{BASE}/clients/call-redaction/items/i/finalize").mock(
        side_effect=[
            httpx.Response(422, json={"errorCode": "MISSING_CHUNKS", "missingByChannel": {"1": [4]}}),
            httpx.Response(202, json={"status": "QUEUED"}),
        ]
    )
    put = respx.put(f"{BASE}/clients/call-redaction/items/i/chunks/4").mock(return_value=httpx.Response(200, json={}))

    async def source(channel, seq):
        return b"again"

    async with AsyncRedact(**opts) as r:
        item = await r.finalize("i", total_chunks={0: 5, 1: 5}, resend=source, wait=False)
    assert item.status == "QUEUED"
    assert put.calls.last.request.url.params["channel"] == "1" and put.calls.last.request.content == b"again"


@respx.mock
def test_finalize_waits_through_queued_and_assembling(opts):
    """Finalize only queues the item; the wait polls until a worker has finished it."""
    respx.post(f"{BASE}/clients/call-redaction/items/i/finalize").mock(
        return_value=httpx.Response(202, json={"itemId": "i", "status": "QUEUED"})
    )
    get = respx.get(f"{BASE}/clients/call-redaction/items/i").mock(
        side_effect=[
            httpx.Response(200, json={"itemId": "i", "status": "QUEUED", "format": "pcm16", "channels": 2}),
            httpx.Response(200, json={"itemId": "i", "status": "ASSEMBLING", "format": "pcm16", "channels": 2}),
            httpx.Response(200, json={"itemId": "i", "status": "COMPLETED"}),
        ]
    )
    r = Redact(**opts)
    assert r.finalize("i", wait=False).status == "QUEUED" and get.call_count == 0
    assert r.finalize("i").status == "COMPLETED" and get.call_count == 3


@pytest.mark.parametrize(
    ("status", "code"), [("FAILED", "ASSEMBLY_FAILED"), ("EXPIRED", "ABANDONED")]
)
@respx.mock
def test_wait_for_item_stops_on_a_chunked_item_that_ended(opts, status, code):
    respx.get(f"{BASE}/clients/call-redaction/items/i").mock(
        return_value=httpx.Response(200, json={"itemId": "i", "status": status, "errorCode": code, "error": "Why, in plain words."})
    )
    item = Redact(**opts).wait_for_item("i", timeout=1, interval=0.01)
    assert (item.status, item.error_code, item.error) == (status, code, "Why, in plain words.")


@respx.mock
def test_chunked_items_take_every_redaction_option(opts):
    create = respx.post(f"{BASE}/clients/call-redaction/items").mock(
        return_value=httpx.Response(200, json={"itemId": "i", "status": "RECEIVING"})
    )
    Redact(**opts).create_item(
        "pcm16", 16000, 2, payment_segment=False, keep=["8005550100"], tuning={"mode": "thorough"}
    )
    body = json.loads(create.calls.last.request.content)
    assert body["paymentSegment"] is False
    assert body["keep"] == ["8005550100"] and body["tuning"] == {"mode": "thorough"}


@respx.mock
def test_wait_for_evidence(opts, sleeps):
    route = respx.get(f"{opts['base_url']}/clients/call-redaction/items/itm_1/evidence").mock(
        side_effect=[httpx.Response(202, json={"status": "VERIFYING"}), httpx.Response(200, json={"status": "READY", "signature": "s"})])
    assert Redact(**opts).wait_for_evidence("itm_1") == {"status": "READY", "signature": "s"}
    assert route.call_count == 2 and len(sleeps) == 1


@respx.mock
async def test_async_wait_for_evidence(opts):
    respx.get(f"{opts['base_url']}/clients/call-redaction/items/itm_1/evidence").mock(
        return_value=httpx.Response(200, json={"status": "UNAVAILABLE", "reason": "No audio."}))
    async with AsyncRedact(**opts) as redact:
        assert (await redact.wait_for_evidence("itm_1"))["status"] == "UNAVAILABLE"


def test_missing_chunks_reads_the_error():
    err = ValidationError("Missing.", status=422, code="MISSING_CHUNKS", details={"missing": [{"channel": 1, "seq": 4}]})
    assert missing_chunks(err) == [(1, 4)]
    assert missing_chunks(ValidationError("Bad.", code="BAD_REQUEST")) is None


def _failing_last_chunk(item_id):
    """The first chunk is taken, the next one is refused."""
    respx.post(f"{BASE}/clients/call-redaction/items").mock(return_value=httpx.Response(200, json={"itemId": item_id}))
    respx.put(url__regex=rf"{BASE}/clients/call-redaction/items/{item_id}/chunks/\d+").mock(
        side_effect=[httpx.Response(200, json={}), httpx.Response(400, json={"errors": ["Bad chunk"]})]
    )
    return respx.post(f"{BASE}/clients/call-redaction/items/{item_id}/finalize").mock(return_value=httpx.Response(200, json={}))


@respx.mock
def test_a_failed_last_chunk_deletes_the_spool(opts):
    fin = _failing_last_chunk("itm_f")
    up = Redact(**opts).chunked("mulaw", 8000, chunk_bytes=2)
    up.write(b"aab")
    with pytest.raises(ValidationError, match="Bad chunk"):
        up.finish()
    assert up._spool.closed and fin.call_count == 0


@respx.mock
async def test_async_failed_last_chunk_deletes_the_spool(opts):
    fin = _failing_last_chunk("itm_f")
    async with AsyncRedact(**opts) as r:
        up = await r.chunked("mulaw", 8000, chunk_bytes=2)
        await up.write(b"aab")
        with pytest.raises(ValidationError, match="Bad chunk"):
            await up.finish()
    assert up._spool.closed and fin.call_count == 0


@respx.mock
async def test_an_error_in_the_with_block_deletes_the_spool(opts):
    respx.post(f"{BASE}/clients/call-redaction/items").mock(return_value=httpx.Response(200, json={"itemId": "itm_w"}))
    with pytest.raises(KeyError):
        with Redact(**opts).chunked("mulaw", 8000) as up:
            raise KeyError("caller")
    assert up._spool.closed
    async with AsyncRedact(**opts) as r:
        with pytest.raises(KeyError):
            async with await r.chunked("mulaw", 8000) as aup:
                raise KeyError("caller")
    assert aup._spool.closed


@respx.mock
async def test_close_gives_up_and_deletes_the_spool(opts):
    respx.post(f"{BASE}/clients/call-redaction/items").mock(return_value=httpx.Response(200, json={"itemId": "itm_c"}))
    respx.put(url__regex=rf"{BASE}/clients/call-redaction/items/itm_c/chunks/\d+").mock(return_value=httpx.Response(200, json={}))
    fin = respx.post(f"{BASE}/clients/call-redaction/items/itm_c/finalize").mock(return_value=httpx.Response(200, json={}))
    up = Redact(**opts).chunked("mulaw", 8000, chunk_bytes=2)
    up.write(b"aab")
    up.close()
    up.close()
    assert up._spool.closed
    with pytest.raises(RuntimeError):
        up.write(b"late")
    with pytest.raises(RuntimeError, match="closed"):
        up.finish()
    async with AsyncRedact(**opts) as r:
        aup = await r.chunked("mulaw", 8000, chunk_bytes=2)
        await aup.write(b"aab")
        aup.close()
        assert aup._spool.closed
        with pytest.raises(RuntimeError, match="closed"):
            await aup.finish()
    assert fin.call_count == 0
