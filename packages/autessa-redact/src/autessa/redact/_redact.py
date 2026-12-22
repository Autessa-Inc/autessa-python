# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Autessa SecurePass: redact sensitive data from call recordings."""

from __future__ import annotations

import inspect
import json
import os
import tempfile
import threading
from collections.abc import AsyncIterator, Awaitable, Callable, Iterator, Mapping, Sequence
from pathlib import Path
from typing import IO, Any, Literal, Union

from autessa.core import AsyncFeature, SyncFeature, ValidationError, async_wait_until, build_body, path, wait_until
from autessa.core.models import (
    RedactAppendChunkResponse,
    RedactBucketAccess,
    RedactCreateItemRequest,
    RedactCreateItemResponse,
    RedactDeleteItemResponse,
    RedactFinalizeResponse,
    RedactItem,
    RedactJob,
    RedactRequest,
    RedactReviewMedia,
    RedactReviewRequest,
    RedactSubmitJobRequest,
    RedactSubmitJobResponse,
    RedactUploadsRequest,
    RedactUploadsResponse,
)
from autessa.core.pagination import AFTER

__all__ = [
    "Redact",
    "AsyncRedact",
    "ChunkedUpload",
    "AsyncChunkedUpload",
    "MAX_CHUNK_BYTES",
    "DONE_STATUSES",
    "AudioFormat",
    "TotalChunks",
    "ResendSource",
    "ChunkSpool",
    "MissingChunk",
    "missing_chunks",
]

#: The largest chunk the server accepts.
MAX_CHUNK_BYTES = 5 * 1024 * 1024
#: Default chunk size for :class:`ChunkedUpload`.
DEFAULT_CHUNK_BYTES = 1024 * 1024
#: Item statuses that mean "finished, one way or another". EXPIRED is a chunked item that was never finalized.
DONE_STATUSES = frozenset({"COMPLETED", "FAILED", "PURGED", "EXPIRED"})

AudioFormat = Literal["mulaw", "pcm16", "wav", "opus"]
FileInput = str | os.PathLike[str] | bytes | bytearray | IO[bytes]


def _read_file(file: FileInput, filename: str | None) -> tuple[str, bytes]:
    if isinstance(file, (bytes, bytearray)):
        return filename or "recording.wav", bytes(file)
    if isinstance(file, (str, os.PathLike)):
        p = Path(file)
        return filename or p.name, p.read_bytes()
    data = file.read()
    name = filename or Path(getattr(file, "name", "recording.wav")).name
    return name, data


def _types(types: Sequence[str] | None) -> list[str] | None:
    """The ``types`` list as sent (a single string becomes a one-item list)."""
    if isinstance(types, str):
        return [types]
    return list(types) if types is not None else None


def _invalid(message: str) -> ValidationError:
    return ValidationError(message, code="INVALID_REQUEST")


def _options(types: Sequence[str] | None, **fields: Any) -> dict[str, Any]:
    chosen = _types(types)
    if chosen is not None:
        fields["types"] = chosen
    return build_body(RedactRequest, **fields)


#: Chunks sent per channel (``{0: n, 1: m}``), or a bare count for mono.
TotalChunks = Union[int, Mapping[Union[int, str], int]]
#: Where finalize gets a chunk to send again: ``(channel, seq) -> bytes`` (or None
#: when it no longer has that chunk). The async client also accepts a coroutine function.
ResendSource = Callable[[int, int], Union[bytes, None, Awaitable[Union[bytes, None]]]]
#: One missing chunk, as ``(channel, seq)``.
MissingChunk = tuple[int, int]


def _finalize_body(total_chunks: TotalChunks | None) -> dict[str, Any]:
    """``totalChunks`` on the wire: a bare count for mono, ``{"0": n, "1": m}`` per channel for stereo."""
    if total_chunks is None:
        return {}
    if isinstance(total_chunks, bool):
        raise _invalid("total_chunks must be a count or a {channel: count} mapping.")
    if isinstance(total_chunks, int):
        return {"totalChunks": total_chunks}
    out: dict[str, int] = {}
    for channel, count in total_chunks.items():
        key = str(channel)
        if key not in ("0", "1"):
            raise _invalid("total_chunks channels must be 0 or 1.")
        out[key] = int(count)
    if set(out) == {"0"}:
        return {"totalChunks": out["0"]}
    return {"totalChunks": out}


def missing_chunks(err: ValidationError) -> list[MissingChunk] | None:
    """The chunks a 422 ``MISSING_CHUNKS`` names, or None when the error is something else."""
    details = err.details or {}
    keys = ("missing", "missingByChannel", "missingSeqs")
    if err.status != 422 or not (err.code == "MISSING_CHUNKS" or any(k in details for k in keys)):
        return None
    found: list[MissingChunk] = []
    for entry in details.get("missing") or []:
        if isinstance(entry, Mapping) and entry.get("seq") is not None:
            found.append((int(entry.get("channel") or 0), int(entry["seq"])))
    if not found and isinstance(details.get("missingByChannel"), Mapping):
        for channel, seqs in details["missingByChannel"].items():
            found.extend((int(channel), int(seq)) for seq in seqs or [])
    if not found:
        found.extend((0, int(seq)) for seq in details.get("missingSeqs") or [])
    return sorted(set(found))


def _missing_error(
    item_id: str, missing: Sequence[MissingChunk], cause: ValidationError, *, resent: bool
) -> ValidationError:
    named = ", ".join(f"channel {c} seq {q}" for c, q in missing) or "unknown chunks"
    what = "still missing after one resend" if resent else "missing (no resend source was given)"
    return ValidationError(
        f"Item {item_id}: chunks are {what}: {named}.",
        status=422,
        code="MISSING_CHUNKS",
        request_id=cause.request_id,
        details={**cause.details, "missing": [{"channel": c, "seq": q} for c, q in missing]},
        hint="Send those chunks with append_chunk, then finalize again.",
    )


class ChunkSpool:
    """Keeps every chunk sent in a temporary file, so finalize can send a missing one again.

    The audio lives on disk, not in memory. Pass it as ``resend`` to
    :meth:`Redact.finalize`, then :meth:`close` it (which deletes the file)::

        spool = ChunkSpool()
        spool.add(channel, seq, chunk)       # next to every append_chunk
        redact.finalize(item_id, total_chunks=..., resend=spool)
        spool.close()
    """

    def __init__(self) -> None:
        self._file: IO[bytes] | None = tempfile.TemporaryFile(prefix="autessa-chunks-")
        self._index: dict[MissingChunk, tuple[int, int]] = {}
        self._lock = threading.Lock()

    def add(self, channel: int, seq: int, data: bytes) -> None:
        """Remember one chunk."""
        with self._lock:
            if self._file is None:
                raise RuntimeError("This spool is closed.")
            self._file.seek(0, os.SEEK_END)
            offset = self._file.tell()
            self._file.write(data)
            self._index[(channel, seq)] = (offset, len(data))

    def get(self, channel: int, seq: int) -> bytes | None:
        """The chunk sent as (channel, seq), or None when it was never added."""
        with self._lock:
            where = self._index.get((channel, seq))
            if where is None or self._file is None:
                return None
            self._file.seek(where[0])
            return self._file.read(where[1])

    def __call__(self, channel: int, seq: int) -> bytes | None:
        return self.get(channel, seq)

    def __len__(self) -> int:
        return len(self._index)

    @property
    def closed(self) -> bool:
        """True once :meth:`close` deleted the file."""
        return self._file is None

    def close(self) -> None:
        """Delete the spooled audio."""
        with self._lock:
            if self._file is not None:
                self._file.close()
                self._file = None
            self._index.clear()

    def __enter__(self) -> ChunkSpool:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


def _evidence_params(format: str, wait_seconds: int | None) -> dict[str, Any]:
    if format not in ("json", "pdf"):
        raise _invalid('format must be "json" or "pdf".')
    if wait_seconds is not None and not 0 <= wait_seconds <= 120:
        raise _invalid("wait_seconds must be between 0 and 120.")
    return {"format": format, "waitSeconds": wait_seconds}


def _job_done(job: RedactJob) -> bool:
    return job.status == "COMPLETED"


def _item_done(item: RedactItem) -> bool:
    return (item.status or "") in DONE_STATUSES


def _evidence_done(evidence: Mapping[str, Any]) -> bool:
    return evidence.get("status") != "VERIFYING"


def _check_chunk(data: bytes, channel: int) -> None:
    if channel not in (0, 1):
        raise _invalid("channel must be 0 or 1.")
    if len(data) > MAX_CHUNK_BYTES:
        raise _invalid(f"A chunk can be at most {MAX_CHUNK_BYTES} bytes (got {len(data)}).")


class Redact(SyncFeature):
    """Redact card numbers, SSNs and other sensitive data from call audio.

    Redaction always runs on the whole recording. You can send it as one file,
    as a link, as a batch job, or in chunks while a call is still going
    (``create_item`` / ``append_chunk`` / ``finalize``).

    Example::

        from autessa.redact import Redact

        redact = Redact()
        item = redact.redact_file("call.wav")
        print(item.status, item.redacted_audio_url)
    """

    feature = "redact"

    # -- one recording -----------------------------------------------------

    def redact_file(
        self,
        file: FileInput,
        *,
        filename: str | None = None,
        types: Sequence[str] | None = None,
        external_id: str | None = None,
        audio_redaction: Literal["SILENCE", "TONE"] | None = None,
        webhook_url: str | None = None,
        wait: bool = True,
        timeout: float | None = 900.0,
        **options: Any,
    ) -> RedactItem:
        """Upload one recording, redact it, and return the finished item.

        Args:
            file: A path, bytes, or an open binary file.
            types: What to redact (for example ``["CARD_NUMBER", "SSN"]``).
                Leave it out to use your company's settings.
            external_id: Your own id for this recording.
            audio_redaction: Replace redacted audio with ``SILENCE`` or a ``TONE``.
            wait: Wait until redaction finishes (default). If False, return
                as soon as the server accepts the file.
            timeout: Seconds to wait before raising ``AutessaTimeoutError``.
            options: Any other ``RedactRequest`` field, in snake_case
                (for example ``retain_original_days=0``).
        """
        name, data = _read_file(file, filename)
        opts = _options(
            types, external_id=external_id, audio_redaction=audio_redaction, webhook_url=webhook_url, **options
        )
        files: dict[str, Any] = {"file": (name, data, "application/octet-stream")}
        if opts:
            files["options"] = (None, json.dumps(opts), "application/json")
        # The server holds this call while it redacts, so the client's default timeout is too short.
        item = RedactItem.model_validate(
            self._request("POST", "/clients/call-redaction/redact", files=files, timeout=timeout)
        )
        return self._maybe_wait(item, wait, timeout)

    def redact_url(
        self,
        audio_url: str,
        *,
        types: Sequence[str] | None = None,
        external_id: str | None = None,
        fetch_auth: Mapping[str, Any] | None = None,
        wait: bool = True,
        timeout: float | None = 900.0,
        **options: Any,
    ) -> RedactItem:
        """Redact a recording Autessa can download from ``audio_url``."""
        body = _options(types, audio_url=audio_url, external_id=external_id, fetch_auth=fetch_auth, **options)
        item = RedactItem.model_validate(self._request("POST", "/clients/call-redaction/redact", json=body, timeout=timeout))
        return self._maybe_wait(item, wait, timeout)

    def _maybe_wait(self, item: RedactItem, wait: bool, timeout: float | None) -> RedactItem:
        if not wait or _item_done(item) or not item.item_id:
            return item
        return self.wait_for_item(item.item_id, timeout=timeout)

    def get_item(self, item_id: str) -> RedactItem:
        """Get one item."""
        return RedactItem.model_validate(
            self._request("GET", path("/clients/call-redaction/items/{i}", i=item_id))
        )

    def get_item_by_external_id(self, external_id: str) -> RedactItem:
        """Get the most recent item with your ``external_id``."""
        return RedactItem.model_validate(
            self._request("GET", "/clients/call-redaction/items", params={"externalId": external_id})
        )

    def delete_item(self, item_id: str, *, wait_seconds: int | None = None) -> RedactDeleteItemResponse:
        """Delete an item's audio and transcript for good."""
        return RedactDeleteItemResponse.model_validate(
            self._request(
                "DELETE",
                path("/clients/call-redaction/items/{i}", i=item_id),
                params={"waitSeconds": wait_seconds},
            )
        )

    def wait_for_item(self, item_id: str, *, timeout: float | None = 900.0, interval: float = 2.0) -> RedactItem:
        """Wait until an item is COMPLETED, FAILED, PURGED or EXPIRED, and return it.

        A chunked item goes QUEUED, ASSEMBLING, then through the normal statuses. If it can't be
        assembled it ends FAILED with ``error_code`` and ``error``.
        """
        return wait_until(
            lambda: self.get_item(item_id), _item_done, timeout=timeout, interval=interval, what=f"item {item_id}"
        )

    def get_evidence(
        self, item_id: str, *, format: Literal["json", "pdf"] = "json", wait_seconds: int | None = None
    ) -> Any:
        """The signed evidence report for one redacted item.

        It lists what was redacted, by type and time span (never the values
        themselves), the second-pass check that no protected digits remain,
        model and rule versions, timestamps, and an HMAC ``signature``, for
        PCI DSS and HIPAA audits.

        The second pass runs on the first request. Until it finishes the
        server answers 202 and this returns the JSON document with ``status``
        ``VERIFYING`` (even when ``format="pdf"``); ask again, or pass
        ``wait_seconds`` (0 to 120) to wait on the server. Once it is done
        ``status`` is ``READY`` (or ``UNAVAILABLE`` / ``FAILED`` with a
        ``reason``).

        Returns the JSON document as a dict, or the PDF as bytes with
        ``format="pdf"`` once it is ready. Check a document with
        :meth:`verify_evidence`.
        """
        accept = "application/pdf, application/json" if format == "pdf" else "application/json"
        return self._request(
            "GET",
            path("/clients/call-redaction/items/{i}/evidence", i=item_id),
            params=_evidence_params(format, wait_seconds),
            headers={"Accept": accept},
        )

    def wait_for_evidence(
        self, item_id: str, *, timeout: float | None = 600.0, interval: float = 2.0
    ) -> dict[str, Any]:
        """Wait until the second pass is done and return the evidence document.

        Its ``status`` is then ``READY``, or ``UNAVAILABLE`` or ``FAILED`` with a ``reason``.
        """
        return wait_until(
            lambda: self.get_evidence(item_id), _evidence_done, timeout=timeout, interval=interval,
            what=f"evidence for item {item_id}",
        )

    def verify_evidence(self, evidence: Mapping[str, Any]) -> dict[str, Any]:
        """Check an evidence document's signature: ``{"valid": bool, "itemId": ...}``.

        ``valid`` is True only when the document was signed with your
        company's key over exactly this content.
        """
        return dict(self._request("POST", "/clients/call-redaction/evidence/verify", json=dict(evidence)))

    def fetch_transcript(self, item: RedactItem) -> Any:
        """Download an item's redacted transcript (JSON) from its ``transcript_url``."""
        if not item.transcript_url:
            return None
        return self._client.request("GET", item.transcript_url, auth=False, feature=self.feature)

    # -- chunked upload ---------------------------------------------------

    def create_item(
        self,
        format: AudioFormat,
        sample_rate_hz: int,
        channels: Literal[1, 2] = 1,
        *,
        external_id: str | None = None,
        language: Literal["en", "es", "auto"] | None = None,
        webhook_url: str | None = None,
        types: Sequence[str] | None = None,
        audio_redaction: Literal["SILENCE", "TONE"] | None = None,
        payment_segment: bool | None = None,
        redact_all_channels: bool | None = None,
        keep: Sequence[str | Mapping[str, Any]] | None = None,
        tuning: Mapping[str, Any] | None = None,
        vocabulary: Mapping[str, Any] | None = None,
        retain_original_days: int | None = None,
    ) -> RedactCreateItemResponse:
        """Start a chunked item.

        Send audio with :meth:`append_chunk`, then call :meth:`finalize`.
        Nothing is redacted until finalize; then the whole recording is processed.

        The redaction options are the same as :meth:`redact_file`'s. With card types,
        ``payment_segment=False`` silences only the card details, not the whole payment stretch;
        ``keep`` lists values never to redact, such as your own phone number.
        """
        body = build_body(
            RedactCreateItemRequest,
            format=format,
            sample_rate_hz=sample_rate_hz,
            channels=channels,
            external_id=external_id,
            language=language,
            webhook_url=webhook_url,
            types=_types(types),
            audio_redaction=audio_redaction,
            payment_segment=payment_segment,
            redact_all_channels=redact_all_channels,
            keep=list(keep) if keep is not None else None,
            tuning=dict(tuning) if tuning is not None else None,
            vocabulary=dict(vocabulary) if vocabulary is not None else None,
            retain_original_days=retain_original_days,
        )
        return RedactCreateItemResponse.model_validate(
            self._request("POST", "/clients/call-redaction/items", json=body)
        )

    def append_chunk(self, item_id: str, seq: int, channel: int, data: bytes) -> RedactAppendChunkResponse:
        """Upload one chunk (at most 5 MB).

        ``seq`` starts at 0 and counts up per channel. Sending the same
        (seq, channel) again is safe.
        """
        _check_chunk(data, channel)
        return RedactAppendChunkResponse.model_validate(
            self._request(
                "PUT",
                path("/clients/call-redaction/items/{i}/chunks/{s}", i=item_id, s=seq),
                params={"channel": channel},
                content=bytes(data),
                headers={"Content-Type": "application/octet-stream"},
            )
        )

    def finalize(
        self,
        item_id: str,
        *,
        total_chunks: TotalChunks | None = None,
        resend: ResendSource | None = None,
        wait: bool = True,
        timeout: float | None = 900.0,
    ) -> RedactItem:
        """Close a chunked item and redact the full recording.

        ``total_chunks`` is the number of chunks sent: a bare int for mono, or
        ``{0: n, 1: m}`` per channel for stereo. The server then rejects a short
        upload instead of redacting part of a call.

        When the server reports missing chunks (422 ``MISSING_CHUNKS``), each is
        sent once more from ``resend`` (``(channel, seq) -> bytes``, for example a
        :class:`ChunkSpool`) and the item is finalized again. Chunks still missing
        after that (or with no ``resend``) raise ``ValidationError`` with code
        ``MISSING_CHUNKS`` naming each channel and seq; ``err.details["missing"]``
        lists them as ``{channel, seq}``.

        Finalize only queues the item: a worker joins the chunks afterwards. This waits for the
        finished item (same shape as :meth:`get_item`). With ``wait`` False it returns at once with
        status ``QUEUED``; follow it with :meth:`wait_for_item`.
        """
        body = _finalize_body(total_chunks)
        url = path("/clients/call-redaction/items/{i}/finalize", i=item_id)
        try:
            data = self._request("POST", url, json=body)
        except ValidationError as err:
            missing = missing_chunks(err)
            if missing is None:
                raise
            if resend is None:
                raise _missing_error(item_id, missing, err, resent=False) from None
            for channel, seq in missing:
                chunk = resend(channel, seq)
                if isinstance(chunk, (bytes, bytearray)):
                    self.append_chunk(item_id, seq, channel, bytes(chunk))
            try:
                data = self._request("POST", url, json=body)
            except ValidationError as again:
                still = missing_chunks(again)
                if still is None:
                    raise
                raise _missing_error(item_id, still, again, resent=True) from None
        queued = RedactFinalizeResponse.model_validate(data)
        if not wait:
            return RedactItem(item_id=queued.item_id or item_id, status=queued.status or "QUEUED")
        return self.wait_for_item(item_id, timeout=timeout)

    def chunked(
        self,
        format: AudioFormat,
        sample_rate_hz: int,
        channels: Literal[1, 2] = 1,
        *,
        chunk_bytes: int = DEFAULT_CHUNK_BYTES,
        **create_options: Any,
    ) -> ChunkedUpload:
        """Create a chunked item and return a :class:`ChunkedUpload` that sends chunks for you.

        Example::

            with redact.chunked("pcm16", 16000, channels=2) as upload:
                upload.write(caller_audio, channel=0)
                upload.write(agent_audio, channel=1)
            print(upload.result.redacted_audio_url)
        """
        created = self.create_item(format, sample_rate_hz, channels, **create_options)
        return ChunkedUpload(self, created.item_id or "", channels=channels, chunk_bytes=chunk_bytes)

    # -- batch jobs --------------------------------------------------------

    def submit_job(
        self,
        items: Sequence[Mapping[str, Any]] | None = None,
        *,
        types: Sequence[str] | None = None,
        webhook_url: str | None = None,
        **options: Any,
    ) -> RedactSubmitJobResponse:
        """Queue a batch. Give exactly one source: ``items`` (each with ``audio_url``
        or ``upload_id``), ``manifest_url``, ``manifest_upload_id``, ``zip_upload_id``,
        ``zip_s3_uri`` or ``s3_prefix``."""
        chosen = _types(types)
        if chosen is not None:
            options["types"] = chosen
        body = build_body(
            RedactSubmitJobRequest,
            items=[dict(i) for i in items] if items is not None else None,
            webhook_url=webhook_url,
            **options,
        )
        return RedactSubmitJobResponse.model_validate(self._request("POST", "/clients/call-redaction/jobs", json=body))

    def get_job(self, job_id: str) -> RedactJob:
        """Get a job and its counts."""
        return RedactJob.model_validate(self._request("GET", path("/clients/call-redaction/jobs/{j}", j=job_id)))

    def list_jobs(self, *, page_size: int | None = None, limit: int | None = None) -> Iterator[RedactJob]:
        """Every batch job, newest first (pages are fetched as you go)."""
        for raw in self._client.paginate(
            "GET", "/clients/call-redaction/jobs", style=AFTER, items_key="jobs",
            page_size=page_size, limit=limit, feature=self.feature,
        ):
            yield RedactJob.model_validate(raw)

    def list_job_items(
        self,
        job_id: str,
        *,
        status: str | None = None,
        needs_review: bool | None = None,
        page_size: int | None = None,
        limit: int | None = None,
    ) -> Iterator[RedactItem]:
        """Every item in a job."""
        for raw in self._client.paginate(
            "GET", path("/clients/call-redaction/jobs/{j}/items", j=job_id), style=AFTER, items_key="items",
            params={"status": status, "needsReview": needs_review}, page_size=page_size, limit=limit,
            feature=self.feature,
        ):
            yield RedactItem.model_validate(raw)

    def wait_for_job(self, job_id: str, *, timeout: float | None = 3600.0, interval: float = 5.0) -> RedactJob:
        """Wait until a job is COMPLETED and return it."""
        return wait_until(
            lambda: self.get_job(job_id), _job_done, timeout=timeout, interval=interval, what=f"job {job_id}"
        )

    def retry_failed(self, job_id: str) -> dict[str, Any]:
        """Re-run a job's FAILED items. Returns ``{jobId, retried}``."""
        return self._request("POST", path("/clients/call-redaction/jobs/{j}/retry-failed", j=job_id))

    # -- uploads and review ------------------------------------------------

    def create_uploads(self, files: Sequence[Mapping[str, Any]], *, upload_id: str | None = None) -> RedactUploadsResponse:
        """Get links to upload recordings to (each file: ``{"filename", "external_id"}``)."""
        body = build_body(RedactUploadsRequest, files=[dict(f) for f in files], upload_id=upload_id)
        return RedactUploadsResponse.model_validate(self._request("POST", "/clients/call-redaction/uploads", json=body))

    def bucket_access(self) -> RedactBucketAccess:
        """The role policies that let Autessa read recordings from your own bucket."""
        return RedactBucketAccess.model_validate(self._request("GET", "/clients/call-redaction/bucket-access"))

    def list_review_queue(self, *, page_size: int | None = None, limit: int | None = None) -> Iterator[RedactItem]:
        """Calls waiting for a person to review."""
        for raw in self._client.paginate(
            "GET", "/clients/call-redaction/review", style=AFTER, items_key="items",
            page_size=page_size, limit=limit, feature=self.feature,
        ):
            yield RedactItem.model_validate(raw)

    def get_review_media(self, item_id: str) -> RedactReviewMedia:
        """Audio and transcript links for reviewing one call."""
        return RedactReviewMedia.model_validate(
            self._request("GET", path("/clients/call-redaction/items/{i}/review-media", i=item_id))
        )

    def submit_review(
        self,
        item_id: str,
        decision: Literal["APPROVED", "REDACTED_MORE"],
        *,
        ranges: Sequence[Mapping[str, Any]] | None = None,
        note: str | None = None,
    ) -> RedactItem:
        """Approve a call, or redact more (``ranges`` of ``{start_ms, end_ms, channel}``)."""
        body = build_body(
            RedactReviewRequest, decision=decision, ranges=[dict(r) for r in ranges] if ranges else None, note=note
        )
        return RedactItem.model_validate(
            self._request("POST", path("/clients/call-redaction/items/{i}/review", i=item_id), json=body)
        )


class AsyncRedact(AsyncFeature):
    """Async version of :class:`Redact`. Every method is a coroutine."""

    feature = "redact"

    async def redact_file(
        self,
        file: FileInput,
        *,
        filename: str | None = None,
        types: Sequence[str] | None = None,
        external_id: str | None = None,
        audio_redaction: Literal["SILENCE", "TONE"] | None = None,
        webhook_url: str | None = None,
        wait: bool = True,
        timeout: float | None = 900.0,
        **options: Any,
    ) -> RedactItem:
        """Upload one recording and redact it (async). See :meth:`Redact.redact_file`."""
        name, data = _read_file(file, filename)
        opts = _options(
            types, external_id=external_id, audio_redaction=audio_redaction, webhook_url=webhook_url, **options
        )
        files: dict[str, Any] = {"file": (name, data, "application/octet-stream")}
        if opts:
            files["options"] = (None, json.dumps(opts), "application/json")
        item = RedactItem.model_validate(await self._request("POST", "/clients/call-redaction/redact", files=files, timeout=timeout))
        return await self._maybe_wait(item, wait, timeout)

    async def redact_url(
        self,
        audio_url: str,
        *,
        types: Sequence[str] | None = None,
        external_id: str | None = None,
        fetch_auth: Mapping[str, Any] | None = None,
        wait: bool = True,
        timeout: float | None = 900.0,
        **options: Any,
    ) -> RedactItem:
        """Redact a recording from a link (async)."""
        body = _options(types, audio_url=audio_url, external_id=external_id, fetch_auth=fetch_auth, **options)
        item = RedactItem.model_validate(await self._request("POST", "/clients/call-redaction/redact", json=body, timeout=timeout))
        return await self._maybe_wait(item, wait, timeout)

    async def _maybe_wait(self, item: RedactItem, wait: bool, timeout: float | None) -> RedactItem:
        if not wait or _item_done(item) or not item.item_id:
            return item
        return await self.wait_for_item(item.item_id, timeout=timeout)

    async def get_item(self, item_id: str) -> RedactItem:
        """Get one item (async)."""
        return RedactItem.model_validate(
            await self._request("GET", path("/clients/call-redaction/items/{i}", i=item_id))
        )

    async def get_item_by_external_id(self, external_id: str) -> RedactItem:
        """Get the most recent item with your ``external_id`` (async)."""
        return RedactItem.model_validate(
            await self._request("GET", "/clients/call-redaction/items", params={"externalId": external_id})
        )

    async def delete_item(self, item_id: str, *, wait_seconds: int | None = None) -> RedactDeleteItemResponse:
        """Delete an item for good (async)."""
        return RedactDeleteItemResponse.model_validate(
            await self._request(
                "DELETE",
                path("/clients/call-redaction/items/{i}", i=item_id),
                params={"waitSeconds": wait_seconds},
            )
        )

    async def wait_for_item(self, item_id: str, *, timeout: float | None = 900.0, interval: float = 2.0) -> RedactItem:
        """Wait until an item is finished (async)."""
        return await async_wait_until(
            lambda: self.get_item(item_id), _item_done, timeout=timeout, interval=interval, what=f"item {item_id}"
        )

    async def get_evidence(
        self, item_id: str, *, format: Literal["json", "pdf"] = "json", wait_seconds: int | None = None
    ) -> Any:
        """The signed evidence report for one redacted item (async). See :meth:`Redact.get_evidence`."""
        accept = "application/pdf, application/json" if format == "pdf" else "application/json"
        return await self._request(
            "GET",
            path("/clients/call-redaction/items/{i}/evidence", i=item_id),
            params=_evidence_params(format, wait_seconds),
            headers={"Accept": accept},
        )

    async def wait_for_evidence(
        self, item_id: str, *, timeout: float | None = 600.0, interval: float = 2.0
    ) -> dict[str, Any]:
        """Wait until the second pass is done and return the evidence document (async).

        Its ``status`` is then ``READY``, or ``UNAVAILABLE`` or ``FAILED`` with a ``reason``.
        """
        return await async_wait_until(
            lambda: self.get_evidence(item_id), _evidence_done, timeout=timeout, interval=interval,
            what=f"evidence for item {item_id}",
        )

    async def verify_evidence(self, evidence: Mapping[str, Any]) -> dict[str, Any]:
        """Check an evidence document's signature (async). See :meth:`Redact.verify_evidence`."""
        return dict(await self._request("POST", "/clients/call-redaction/evidence/verify", json=dict(evidence)))

    async def fetch_transcript(self, item: RedactItem) -> Any:
        """Download an item's redacted transcript JSON (async)."""
        if not item.transcript_url:
            return None
        return await self._client.request("GET", item.transcript_url, auth=False, feature=self.feature)

    async def create_item(
        self,
        format: AudioFormat,
        sample_rate_hz: int,
        channels: Literal[1, 2] = 1,
        *,
        external_id: str | None = None,
        language: Literal["en", "es", "auto"] | None = None,
        webhook_url: str | None = None,
        types: Sequence[str] | None = None,
        audio_redaction: Literal["SILENCE", "TONE"] | None = None,
        payment_segment: bool | None = None,
        redact_all_channels: bool | None = None,
        keep: Sequence[str | Mapping[str, Any]] | None = None,
        tuning: Mapping[str, Any] | None = None,
        vocabulary: Mapping[str, Any] | None = None,
        retain_original_days: int | None = None,
    ) -> RedactCreateItemResponse:
        """Start a chunked item (async). See :meth:`Redact.create_item`."""
        body = build_body(
            RedactCreateItemRequest,
            format=format,
            sample_rate_hz=sample_rate_hz,
            channels=channels,
            external_id=external_id,
            language=language,
            webhook_url=webhook_url,
            types=_types(types),
            audio_redaction=audio_redaction,
            payment_segment=payment_segment,
            redact_all_channels=redact_all_channels,
            keep=list(keep) if keep is not None else None,
            tuning=dict(tuning) if tuning is not None else None,
            vocabulary=dict(vocabulary) if vocabulary is not None else None,
            retain_original_days=retain_original_days,
        )
        return RedactCreateItemResponse.model_validate(
            await self._request("POST", "/clients/call-redaction/items", json=body)
        )

    async def append_chunk(self, item_id: str, seq: int, channel: int, data: bytes) -> RedactAppendChunkResponse:
        """Upload one chunk, at most 5 MB (async)."""
        _check_chunk(data, channel)
        return RedactAppendChunkResponse.model_validate(
            await self._request(
                "PUT",
                path("/clients/call-redaction/items/{i}/chunks/{s}", i=item_id, s=seq),
                params={"channel": channel},
                content=bytes(data),
                headers={"Content-Type": "application/octet-stream"},
            )
        )

    async def finalize(
        self,
        item_id: str,
        *,
        total_chunks: TotalChunks | None = None,
        resend: ResendSource | None = None,
        wait: bool = True,
        timeout: float | None = 900.0,
    ) -> RedactItem:
        """Close a chunked item and redact the full recording (async).

        Same as :meth:`Redact.finalize`; ``resend`` may also be a coroutine function.
        """
        body = _finalize_body(total_chunks)
        url = path("/clients/call-redaction/items/{i}/finalize", i=item_id)
        try:
            data = await self._request("POST", url, json=body)
        except ValidationError as err:
            missing = missing_chunks(err)
            if missing is None:
                raise
            if resend is None:
                raise _missing_error(item_id, missing, err, resent=False) from None
            for channel, seq in missing:
                chunk = resend(channel, seq)
                if inspect.isawaitable(chunk):
                    chunk = await chunk
                if isinstance(chunk, (bytes, bytearray)):
                    await self.append_chunk(item_id, seq, channel, bytes(chunk))
            try:
                data = await self._request("POST", url, json=body)
            except ValidationError as again:
                still = missing_chunks(again)
                if still is None:
                    raise
                raise _missing_error(item_id, still, again, resent=True) from None
        queued = RedactFinalizeResponse.model_validate(data)
        if not wait:
            return RedactItem(item_id=queued.item_id or item_id, status=queued.status or "QUEUED")
        return await self.wait_for_item(item_id, timeout=timeout)

    async def chunked(
        self,
        format: AudioFormat,
        sample_rate_hz: int,
        channels: Literal[1, 2] = 1,
        *,
        chunk_bytes: int = DEFAULT_CHUNK_BYTES,
        **create_options: Any,
    ) -> AsyncChunkedUpload:
        """Create a chunked item and return an :class:`AsyncChunkedUpload`."""
        created = await self.create_item(format, sample_rate_hz, channels, **create_options)
        return AsyncChunkedUpload(self, created.item_id or "", channels=channels, chunk_bytes=chunk_bytes)

    async def submit_job(
        self,
        items: Sequence[Mapping[str, Any]] | None = None,
        *,
        types: Sequence[str] | None = None,
        webhook_url: str | None = None,
        **options: Any,
    ) -> RedactSubmitJobResponse:
        """Queue a batch (async). See :meth:`Redact.submit_job`."""
        chosen = _types(types)
        if chosen is not None:
            options["types"] = chosen
        body = build_body(
            RedactSubmitJobRequest,
            items=[dict(i) for i in items] if items is not None else None,
            webhook_url=webhook_url,
            **options,
        )
        return RedactSubmitJobResponse.model_validate(
            await self._request("POST", "/clients/call-redaction/jobs", json=body)
        )

    async def get_job(self, job_id: str) -> RedactJob:
        """Get a job and its counts (async)."""
        return RedactJob.model_validate(
            await self._request("GET", path("/clients/call-redaction/jobs/{j}", j=job_id))
        )

    async def list_jobs(self, *, page_size: int | None = None, limit: int | None = None) -> AsyncIterator[RedactJob]:
        """Every batch job, newest first (async iterator)."""
        async for raw in self._client.paginate(
            "GET", "/clients/call-redaction/jobs", style=AFTER, items_key="jobs",
            page_size=page_size, limit=limit, feature=self.feature,
        ):
            yield RedactJob.model_validate(raw)

    async def list_job_items(
        self,
        job_id: str,
        *,
        status: str | None = None,
        needs_review: bool | None = None,
        page_size: int | None = None,
        limit: int | None = None,
    ) -> AsyncIterator[RedactItem]:
        """Every item in a job (async iterator)."""
        async for raw in self._client.paginate(
            "GET", path("/clients/call-redaction/jobs/{j}/items", j=job_id), style=AFTER, items_key="items",
            params={"status": status, "needsReview": needs_review}, page_size=page_size, limit=limit,
            feature=self.feature,
        ):
            yield RedactItem.model_validate(raw)

    async def wait_for_job(self, job_id: str, *, timeout: float | None = 3600.0, interval: float = 5.0) -> RedactJob:
        """Wait until a job is COMPLETED (async)."""
        return await async_wait_until(
            lambda: self.get_job(job_id), _job_done, timeout=timeout, interval=interval, what=f"job {job_id}"
        )

    async def retry_failed(self, job_id: str) -> dict[str, Any]:
        """Re-run a job's FAILED items (async)."""
        return await self._request("POST", path("/clients/call-redaction/jobs/{j}/retry-failed", j=job_id))

    async def create_uploads(
        self, files: Sequence[Mapping[str, Any]], *, upload_id: str | None = None
    ) -> RedactUploadsResponse:
        """Get upload links (async)."""
        body = build_body(RedactUploadsRequest, files=[dict(f) for f in files], upload_id=upload_id)
        return RedactUploadsResponse.model_validate(
            await self._request("POST", "/clients/call-redaction/uploads", json=body)
        )

    async def bucket_access(self) -> RedactBucketAccess:
        """Role policies for reading your bucket (async)."""
        return RedactBucketAccess.model_validate(await self._request("GET", "/clients/call-redaction/bucket-access"))

    async def list_review_queue(
        self, *, page_size: int | None = None, limit: int | None = None
    ) -> AsyncIterator[RedactItem]:
        """Calls waiting for review (async iterator)."""
        async for raw in self._client.paginate(
            "GET", "/clients/call-redaction/review", style=AFTER, items_key="items",
            page_size=page_size, limit=limit, feature=self.feature,
        ):
            yield RedactItem.model_validate(raw)

    async def get_review_media(self, item_id: str) -> RedactReviewMedia:
        """Audio and transcript links for review (async)."""
        return RedactReviewMedia.model_validate(
            await self._request("GET", path("/clients/call-redaction/items/{i}/review-media", i=item_id))
        )

    async def submit_review(
        self,
        item_id: str,
        decision: Literal["APPROVED", "REDACTED_MORE"],
        *,
        ranges: Sequence[Mapping[str, Any]] | None = None,
        note: str | None = None,
    ) -> RedactItem:
        """Approve a call or redact more (async)."""
        body = build_body(
            RedactReviewRequest, decision=decision, ranges=[dict(r) for r in ranges] if ranges else None, note=note
        )
        return RedactItem.model_validate(
            await self._request("POST", path("/clients/call-redaction/items/{i}/review", i=item_id), json=body)
        )


class _ChunkBuffers:
    def __init__(self, item_id: str, channels: int, chunk_bytes: int) -> None:
        if not 1 <= chunk_bytes <= MAX_CHUNK_BYTES:
            raise _invalid(f"chunk_bytes must be between 1 and {MAX_CHUNK_BYTES}.")
        self.item_id = item_id
        self.channels = channels
        self.chunk_bytes = chunk_bytes
        self.buffers: dict[int, bytearray] = {c: bytearray() for c in range(channels)}
        self.next_seq: dict[int, int] = {c: 0 for c in range(channels)}
        self.bytes_sent = 0
        self.result: RedactItem | None = None
        self.finished = False
        self.closed = False

    def add(self, data: bytes, channel: int) -> None:
        if self.finished:
            raise RuntimeError("This upload is already finalized.")
        if channel not in self.buffers:
            raise _invalid(f"channel must be one of {sorted(self.buffers)} for this item.")
        self.buffers[channel].extend(data)

    def full_chunks(self) -> Iterator[tuple[int, int, bytes]]:
        for channel, buf in self.buffers.items():
            while len(buf) >= self.chunk_bytes:
                chunk = bytes(buf[: self.chunk_bytes])
                del buf[: self.chunk_bytes]
                yield self._take(channel, chunk)

    def rest(self) -> Iterator[tuple[int, int, bytes]]:
        yield from self.full_chunks()
        for channel, buf in self.buffers.items():
            if buf:
                chunk = bytes(buf)
                buf.clear()
                yield self._take(channel, chunk)

    def start_finish(self) -> None:
        if self.closed:
            raise RuntimeError("This upload is closed.")
        self.finished = True

    def close(self) -> None:
        self.finished = self.closed = True
        for buf in self.buffers.values():
            buf.clear()

    def totals(self) -> TotalChunks:
        """Chunks sent: a bare count for mono, per channel for stereo."""
        if self.channels == 1:
            return self.next_seq[0]
        return dict(self.next_seq)

    def _take(self, channel: int, chunk: bytes) -> tuple[int, int, bytes]:
        seq = self.next_seq[channel]
        self.next_seq[channel] = seq + 1
        self.bytes_sent += len(chunk)
        return seq, channel, chunk


class ChunkedUpload:
    """Sends audio for one chunked item in fixed-size chunks.

    Write audio as it arrives with :meth:`write`; full chunks go out right
    away, so a long call is never held in memory. :meth:`finish` sends what is
    left, finalizes, and returns the redacted item. Used as a context manager,
    it finishes on exit (and stores the item in :attr:`result`).
    """

    def __init__(self, redact: Redact, item_id: str, *, channels: int = 1, chunk_bytes: int = DEFAULT_CHUNK_BYTES):
        self._redact = redact
        self._state = _ChunkBuffers(item_id, channels, chunk_bytes)
        self._spool = ChunkSpool()

    @property
    def item_id(self) -> str:
        return self._state.item_id

    @property
    def chunks_sent(self) -> dict[int, int]:
        """Chunks sent so far, per channel."""
        return dict(self._state.next_seq)

    @property
    def bytes_sent(self) -> int:
        """Audio bytes sent so far, all channels."""
        return self._state.bytes_sent

    @property
    def result(self) -> RedactItem | None:
        """The finished item, after :meth:`finish`."""
        return self._state.result

    def write(self, data: bytes, channel: int = 0) -> None:
        """Add audio for a channel. Sends every full chunk."""
        self._state.add(data, channel)
        for seq, ch, chunk in self._state.full_chunks():
            self._send(seq, ch, chunk)

    def flush(self) -> None:
        """Send everything buffered now, even a part-full chunk."""
        for seq, ch, chunk in self._state.rest():
            self._send(seq, ch, chunk)

    def _send(self, seq: int, channel: int, chunk: bytes) -> None:
        self._spool.add(channel, seq, chunk)
        self._redact.append_chunk(self.item_id, seq, channel, chunk)

    def finish(self, *, wait: bool = True, timeout: float | None = 900.0) -> RedactItem:
        """Send the rest, finalize, and return the item (redacted, if ``wait``).

        Chunks the server reports missing are sent once more from a temporary
        spool file, which is deleted when this returns or raises.
        """
        self._state.start_finish()
        try:
            self.flush()
            self._state.result = self._redact.finalize(
                self.item_id, total_chunks=self._state.totals(), resend=self._spool, wait=wait, timeout=timeout
            )
        finally:
            self._spool.close()
        return self._state.result

    def close(self) -> None:
        """Give up on this upload and delete its temporary audio file.

        For an upload you won't :meth:`finish` (which deletes the file itself). The item is not
        finalized. Safe to call more than once, and after :meth:`finish`.
        """
        self._state.close()
        self._spool.close()

    def __enter__(self) -> ChunkedUpload:
        return self

    def __exit__(self, exc_type: object, *exc: object) -> None:
        if exc_type is None and not self._state.finished:
            self.finish()
        else:
            self.close()


class AsyncChunkedUpload:
    """Async version of :class:`ChunkedUpload`."""

    def __init__(
        self, redact: AsyncRedact, item_id: str, *, channels: int = 1, chunk_bytes: int = DEFAULT_CHUNK_BYTES
    ):
        self._redact = redact
        self._state = _ChunkBuffers(item_id, channels, chunk_bytes)
        self._spool = ChunkSpool()

    @property
    def item_id(self) -> str:
        return self._state.item_id

    @property
    def chunks_sent(self) -> dict[int, int]:
        """Chunks sent so far, per channel."""
        return dict(self._state.next_seq)

    @property
    def bytes_sent(self) -> int:
        """Audio bytes sent so far, all channels."""
        return self._state.bytes_sent

    @property
    def result(self) -> RedactItem | None:
        """The finished item, after :meth:`finish`."""
        return self._state.result

    async def write(self, data: bytes, channel: int = 0) -> None:
        """Add audio for a channel. Sends every full chunk."""
        self._state.add(data, channel)
        for seq, ch, chunk in list(self._state.full_chunks()):
            await self._send(seq, ch, chunk)

    async def flush(self) -> None:
        """Send everything buffered now, even a part-full chunk."""
        for seq, ch, chunk in list(self._state.rest()):
            await self._send(seq, ch, chunk)

    async def _send(self, seq: int, channel: int, chunk: bytes) -> None:
        self._spool.add(channel, seq, chunk)
        await self._redact.append_chunk(self.item_id, seq, channel, chunk)

    async def finish(self, *, wait: bool = True, timeout: float | None = 900.0) -> RedactItem:
        """Send the rest, finalize (sending missing chunks once more), and return the item."""
        self._state.start_finish()
        try:
            await self.flush()
            self._state.result = await self._redact.finalize(
                self.item_id, total_chunks=self._state.totals(), resend=self._spool, wait=wait, timeout=timeout
            )
        finally:
            self._spool.close()
        return self._state.result

    def close(self) -> None:
        """Give up on this upload and delete its temporary audio file.

        For an upload you won't :meth:`finish` (which deletes the file itself). The item is not
        finalized. Safe to call more than once, and after :meth:`finish`.
        """
        self._state.close()
        self._spool.close()

    async def __aenter__(self) -> AsyncChunkedUpload:
        return self

    async def __aexit__(self, exc_type: object, *exc: object) -> None:
        if exc_type is None and not self._state.finished:
            await self.finish()
        else:
            self.close()
