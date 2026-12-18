# autessa-redact

Part of the official [Autessa Python SDK](https://github.com/Autessa-Inc/autessa-python) for the Autessa enterprise AI agent platform. Needs an Autessa API key: [get a free developer key](https://builder.autessa.com/get-api-key), or see [which key each package needs](https://github.com/Autessa-Inc/autessa-python#keys).

Remove card numbers, SSNs, bank details and health data from call recordings, with Autessa SecurePass.
SecurePass always redacts the **whole** recording, in the audio and the transcript.

## Quickstart

1. **Install:**

   ```bash
   pip install autessa-redact
   ```

2. **Set your key.** A developer key from [Get a free API key](https://builder.autessa.com/get-api-key) works ([which key for which package](https://github.com/Autessa-Inc/autessa-python/blob/main/README.md#keys)).

   ```bash
   export AUTESSA_API_KEY="<keyId>:<secret>"
   ```

   On Windows (PowerShell):

   ```powershell
   $env:AUTESSA_API_KEY = "<keyId>:<secret>"
   ```

3. **Redact a recording:**

   ```python
   from autessa.redact import Redact

   redact = Redact()
   item = redact.redact_file("call.wav", types=["CARD_NUMBER", "CARD_CVV"])
   print(item.status)
   for span in item.redactions:
       print(span.type, span.start_ms, span.end_ms)
   ```

   Output:

   ```
   COMPLETED
   CARD_NUMBER 12040 19480
   CARD_CVV 23110 24350
   ```

   `item.redacted_audio_url` and `item.transcript_url` are short-lived download links.

## Four ways to send audio

| Way | Call | Good for |
|---|---|---|
| One file | `redact_file(path_or_bytes)` | A recording you have now. |
| A link | `redact_url("https://...")` | Audio Autessa can download. |
| A batch | `submit_job(items=[...])`, then `wait_for_job(job_id)` | Many recordings. |
| Chunks | `chunked(...)`, `write(...)`, `finish()` | A call that is still going. |

### Chunks

Send audio while the call runs, so you never hold a long call in memory. Redaction still runs on
the full recording, after you finish.

```python
with redact.chunked("pcm16", 16000, channels=2) as upload:
    upload.write(caller_audio, channel=0)
    upload.write(agent_audio, channel=1)
print(upload.result.status)
```

Lower level: `create_item(...)`, `append_chunk(item_id, seq, channel, data)` (at most 5 MB, safe to
resend) and `finalize(item_id, total_chunks=...)`. `total_chunks` is a bare int for a mono item and
per channel for stereo (`{0: n, 1: m}`, sent as `{"0": n, "1": m}`). `finish()` sends the counts
for you.

If the server is missing chunks at finalize (422 `MISSING_CHUNKS`), they are sent once more and the
item is finalized again. `chunked()` keeps every chunk it sent in a temporary spool file for this
(not in memory) and deletes the file once finalize returns. With the lower-level calls, pass a
`resend` source, `(channel, seq) -> bytes`; a `ChunkSpool` is one:

```python
from autessa.redact import ChunkSpool

with ChunkSpool() as spool:
    for seq, chunk in enumerate(chunks):
        spool.add(0, seq, chunk)
        redact.append_chunk(item_id, seq, 0, chunk)
    item = redact.finalize(item_id, total_chunks=len(chunks), resend=spool)
```

Chunks still missing after that raise `ValidationError` with code `MISSING_CHUNKS`; the message
names each channel and seq, and `err.details["missing"]` lists them as `{channel, seq}`.

Finalize only queues the item; a worker then joins the chunks. `finalize()` and `finish()` wait for the
finished item by default. With `wait=False` you get status `QUEUED` at once, and `wait_for_item(item_id)`
waits for the result:

| `status` | Meaning |
|---|---|
| `RECEIVING` | Taking chunks (`received_chunks` is set) |
| `QUEUED` | Finalized, waiting for a worker |
| `ASSEMBLING` | A worker is joining the chunks |
| `FAILED` | Assembly failed for good: `error_code` and `error` say why |
| `EXPIRED` | Never finalized, so its chunks were deleted (`error_code` is `ABANDONED`) |

After assembly the item moves through the normal statuses. Autessa sweeps uploads left untouched for 72
hours. `language` (`en`, `es` or `auto`) on `create_item` and `chunked` reaches transcription.

## Evidence for audits

```python
report = redact.get_evidence(item.item_id)            # signed JSON
pdf = redact.get_evidence(item.item_id, format="pdf")  # PDF bytes
report = redact.wait_for_evidence(item.item_id)       # waits until the second pass is done
print(redact.verify_evidence(report))                # {'valid': True, 'itemId': ...}
```

The second check runs on the first request. Until it is done you get the JSON document with
`status` `VERIFYING` (also when you asked for a PDF): ask again, or pass `wait_seconds=` (0 to 120).

The report lists what was redacted (types and times, never the values), the second check that no
protected digits remain, model versions and an HMAC signature, for PCI DSS and HIPAA audits.

## Reference

- `redact_file(file, types=, external_id=, audio_redaction="SILENCE"|"TONE", webhook_url=, wait=True, **options)`
- `redact_url(audio_url, fetch_auth=, ...)`
- `get_item(item_id)`, `get_item_by_external_id(external_id)`, `wait_for_item(item_id)`, `delete_item(item_id)`
- `fetch_transcript(item)`: download the redacted transcript JSON.
- `submit_job`, `get_job`, `list_jobs`, `list_job_items`, `wait_for_job`, `retry_failed`
- `list_review_queue`, `get_review_media`, `submit_review(item_id, "APPROVED"|"REDACTED_MORE", ranges=)`
- `create_uploads(files)`, `bucket_access()`
- `AsyncRedact`: the same methods, as coroutines (`AsyncChunkedUpload` for chunks).

`types=` picks what to redact; leave it out to use your company's redaction settings. Bad arguments
(such as a chunk over 5 MB, or a channel other than 0 or 1) raise `autessa.core.ValidationError` before
anything is sent.

Webhooks for finished items arrive at `webhook_url`. Errors raise `autessa.core.AutessaError`.

## License

Apache License 2.0.
