# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Synthetic data over ``/clients/synthetic-data/*``, plus helpers that turn rows into eval cases and test seeds."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from autessa.core import (
    AsyncFeature,
    AutessaError,
    SyncFeature,
    ValidationError,
    async_wait_until,
    build_body,
    path,
    wait_until,
)
from autessa.core.models import (
    AppendRowsRequest,
    CreateSyntheticDataJobRequest,
    CreateSyntheticDataJobResponse,
    ExcludeRowsRequest,
    GenerateRowsRequest,
    GenerateRowsResponse,
    PreviewRowsResponse,
    ProposeSchemaRequest,
    ProposeSchemaResponse,
    RegenerateBatchRequest,
    SyntheticDataJobSummaryDto,
)

__all__ = [
    "Synth",
    "AsyncSynth",
    "SynthJob",
    "SynthExport",
    "SynthError",
    "DONE_STATUSES",
    "REVIEW_STATUS",
    "to_eval_cases",
    "to_seed",
]

SynthJob = SyntheticDataJobSummaryDto
#: A job in one of these has stopped for good.
DONE_STATUSES = frozenset({"COMPLETED", "PARTIALLY_COMPLETED", "FAILED", "CANCELLED", "DISCARDED"})
#: A review job waits here for :meth:`Synth.approve` or :meth:`Synth.discard`.
REVIEW_STATUS = "AWAITING_REVIEW"
_TYPED_KEYS = (
    "textValue", "integerValue", "floatValue", "booleanValue", "multiSelectValue", "variableValue", "filePath",
    "presignedUrl",
)


class SynthError(AutessaError):
    """The server answered, but with errors instead of a result (``errors`` in the response)."""


class SynthExport(BaseModel):
    """A link to a finished dataset file. It expires after a few minutes; download it with :meth:`Synth.download`."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)
    download_url: str | None = Field(None, alias="downloadUrl")


def _ok(data: Any, what: str) -> Any:
    errors = data.get("errors") if isinstance(data, Mapping) else None
    if errors:
        raise SynthError(f"{what}: {'; '.join(str(e) for e in errors)}", status=200, code="SYNTH_ERROR",
                         details={"errors": list(errors)})
    return data


def _job(data: Any, what: str) -> SynthJob:
    data = _ok(data, what)
    job = data.get("job") if isinstance(data, Mapping) else None
    return SynthJob.model_validate(job or {})


def _examples(examples: Sequence[Mapping[str, Any]] | str | None) -> str | None:
    if examples is None or isinstance(examples, str):
        return examples
    return json.dumps([dict(e) for e in examples])


def _columns(columns: Sequence[Any] | None) -> list[Any] | None:
    if columns is None:
        return None
    return [c.model_dump(by_alias=True, exclude_none=True, mode="json") if isinstance(c, BaseModel) else dict(c)
            for c in columns]


def _proposed_columns(proposed: ProposeSchemaResponse) -> list[Any]:
    """The columns a schema proposal drafted; the quick route needs them, and a description alone has none."""
    columns = proposed.schema_.column_definitions if proposed.schema_ else None
    if not columns:
        raise ValidationError("No columns could be proposed for that description; pass columns.", code="INVALID_REQUEST")
    return list(columns)


def _generate_body(description: str | None, columns: Any, row_count: int | None, examples: Any) -> dict[str, Any]:
    if not description and not columns:
        raise ValidationError("Give a description, columns, or both.", code="INVALID_REQUEST")
    return build_body(GenerateRowsRequest, description=description, column_definitions=_columns(columns),
                      row_count=row_count, sample_rows_json=_examples(examples))


def _job_body(
    description: str | None,
    row_count: int | None,
    columns: Any,
    examples: Any,
    name: str | None,
    table_id: str | None,
    create_table: Mapping[str, Any] | None,
    target_type: str | None,
    write_mode: str | None,
    file_format: str | None,
) -> dict[str, Any]:
    return build_body(
        CreateSyntheticDataJobRequest,
        description=description,
        row_count=row_count,
        column_definitions=_columns(columns),
        sample_rows_json=_examples(examples),
        name=name,
        table_id=table_id,
        create_table=dict(create_table) if create_table else None,
        target_type=target_type,
        write_mode=write_mode,
        file_format=file_format,
    )


def _waited(job: SynthJob, stop_at_review: bool) -> bool:
    return job.status in DONE_STATUSES or (stop_at_review and job.status == REVIEW_STATUS)


def _jobs(data: Any) -> list[SynthJob]:
    data = _ok(data, "Could not list jobs")
    return [SynthJob.model_validate(j) for j in (data.get("jobs") if isinstance(data, Mapping) else None) or []]


class Synth(SyncFeature):
    """Generate synthetic data with Autessa.

    Example::

        from autessa.synth import Synth

        synth = Synth()
        rows = synth.generate(description="Support tickets for a phone company", row_count=5).rows
    """

    feature = "synth"

    def propose_schema(self, description: str, *, examples: Sequence[Mapping[str, Any]] | str | None = None) -> ProposeSchemaResponse:
        """Suggest table columns for a dataset you describe (and optional example rows)."""
        body = build_body(ProposeSchemaRequest, description=description, sample_rows_json=_examples(examples))
        return ProposeSchemaResponse.model_validate(
            _ok(self._request("POST", "/clients/synthetic-data/schema/propose", json=body), "Could not propose a schema")
        )

    def generate(
        self,
        *,
        description: str | None = None,
        columns: Sequence[Any] | None = None,
        row_count: int | None = None,
        examples: Sequence[Mapping[str, Any]] | str | None = None,
    ) -> GenerateRowsResponse:
        """A few rows right away (the quick route). For many rows, use :meth:`create_job`.

        With only a description, the columns are proposed first (:meth:`propose_schema`), then the rows generated.
        """
        if not columns and description:
            columns = _proposed_columns(self.propose_schema(description, examples=examples))
        body = _generate_body(description, columns, row_count, examples)
        return GenerateRowsResponse.model_validate(
            _ok(self._request("POST", "/clients/synthetic-data/generate", json=body), "Could not generate rows")
        )

    def create_job(
        self,
        *,
        row_count: int,
        description: str | None = None,
        columns: Sequence[Any] | None = None,
        examples: Sequence[Mapping[str, Any]] | str | None = None,
        name: str | None = None,
        table_id: str | None = None,
        create_table: Mapping[str, Any] | None = None,
        target_type: str | None = None,
        write_mode: str | None = None,
        file_format: str | None = None,
    ) -> CreateSyntheticDataJobResponse:
        """Generate many rows in the background, into a table or a dataset file.

        ``write_mode`` ``REVIEW`` stops at ``AWAITING_REVIEW`` so you can :meth:`preview`,
        :meth:`exclude_rows` and :meth:`approve` first.
        """
        body = _job_body(description, row_count, columns, examples, name, table_id, create_table, target_type,
                         write_mode, file_format)
        return CreateSyntheticDataJobResponse.model_validate(
            _ok(self._request("POST", "/clients/synthetic-data/jobs", json=body), "Could not create the job")
        )

    def get_job(self, job_id: str) -> SynthJob:
        """A job's status, progress and batches."""
        return _job(self._request("GET", path("/clients/synthetic-data/jobs/{j}", j=job_id)), "Could not read the job")

    def list_jobs(self) -> list[SynthJob]:
        """Your company's synthetic-data jobs."""
        return _jobs(self._request("GET", "/clients/synthetic-data/jobs"))

    def wait_for_job(self, job_id: str, *, timeout: float | None = 1800.0, interval: float = 3.0,
                     stop_at_review: bool = True) -> SynthJob:
        """Wait until the job is done, or waiting for review (unless ``stop_at_review=False``)."""
        return wait_until(lambda: self.get_job(job_id), lambda j: _waited(j, stop_at_review), timeout=timeout,
                          interval=interval, what=f"synthetic-data job {job_id}")

    def preview(self, job_id: str, *, batch_index: int | None = None) -> PreviewRowsResponse:
        """The staged rows of one batch (the first by default). ``next_batch_index`` pages on."""
        data = self._request("GET", path("/clients/synthetic-data/jobs/{j}/preview", j=job_id),
                             params={"batchIndex": batch_index})
        return PreviewRowsResponse.model_validate(_ok(data, "Could not preview the rows"))

    def approve(self, job_id: str) -> SynthJob:
        """Write a reviewed job's rows."""
        return _job(self._request("POST", path("/clients/synthetic-data/jobs/{j}/approve", j=job_id)), "Could not approve")

    def discard(self, job_id: str) -> SynthJob:
        """Throw a reviewed job's rows away."""
        return _job(self._request("POST", path("/clients/synthetic-data/jobs/{j}/discard", j=job_id)), "Could not discard")

    def cancel(self, job_id: str) -> SynthJob:
        """Stop a running job."""
        return _job(self._request("POST", path("/clients/synthetic-data/jobs/{j}/cancel", j=job_id)), "Could not cancel")

    def append(self, job_id: str, additional_row_count: int) -> SynthJob:
        """Generate more rows into the same job."""
        body = build_body(AppendRowsRequest, job_id=job_id, additional_row_count=additional_row_count)
        return _job(self._request("POST", path("/clients/synthetic-data/jobs/{j}/append", j=job_id), json=body),
                    "Could not append rows")

    def exclude_rows(self, job_id: str, batch_id: str, row_indexes: Sequence[int]) -> SynthJob:
        """Leave these rows of a staged batch out of the write."""
        body = build_body(ExcludeRowsRequest, job_id=job_id, batch_id=batch_id, row_indexes=list(row_indexes))
        return _job(self._request("POST", path("/clients/synthetic-data/jobs/{j}/exclude-rows", j=job_id), json=body),
                    "Could not exclude rows")

    def regenerate_batch(self, job_id: str, batch_id: str) -> SynthJob:
        """Make a staged batch again."""
        body = build_body(RegenerateBatchRequest, job_id=job_id, batch_id=batch_id)
        return _job(
            self._request("POST", path("/clients/synthetic-data/jobs/{j}/regenerate-batch", j=job_id), json=body),
            "Could not regenerate the batch",
        )

    def export(self, job_id: str, *, format: str | None = None) -> SynthExport:  # noqa: A002 - the API's name
        """A download link for a finished dataset file. ``format`` asks for a file format (``csv``, ``json``, ...)."""
        data = self._request("GET", path("/clients/synthetic-data/jobs/{j}/export", j=job_id), params={"format": format})
        return SynthExport.model_validate(_ok(data, "Could not export the job"))

    def download(self, url: str) -> bytes:
        """Download an export link's file."""
        return self._client.request("GET", url, auth=False, raw=True, feature=self.feature).content


class AsyncSynth(AsyncFeature):
    """Async version of :class:`Synth`."""

    feature = "synth"

    async def propose_schema(self, description: str, *,
                             examples: Sequence[Mapping[str, Any]] | str | None = None) -> ProposeSchemaResponse:
        """Suggest table columns for a dataset you describe."""
        body = build_body(ProposeSchemaRequest, description=description, sample_rows_json=_examples(examples))
        data = await self._request("POST", "/clients/synthetic-data/schema/propose", json=body)
        return ProposeSchemaResponse.model_validate(_ok(data, "Could not propose a schema"))

    async def generate(
        self,
        *,
        description: str | None = None,
        columns: Sequence[Any] | None = None,
        row_count: int | None = None,
        examples: Sequence[Mapping[str, Any]] | str | None = None,
    ) -> GenerateRowsResponse:
        """A few rows right away. With only a description, the columns are proposed first."""
        if not columns and description:
            columns = _proposed_columns(await self.propose_schema(description, examples=examples))
        body = _generate_body(description, columns, row_count, examples)
        data = await self._request("POST", "/clients/synthetic-data/generate", json=body)
        return GenerateRowsResponse.model_validate(_ok(data, "Could not generate rows"))

    async def create_job(
        self,
        *,
        row_count: int,
        description: str | None = None,
        columns: Sequence[Any] | None = None,
        examples: Sequence[Mapping[str, Any]] | str | None = None,
        name: str | None = None,
        table_id: str | None = None,
        create_table: Mapping[str, Any] | None = None,
        target_type: str | None = None,
        write_mode: str | None = None,
        file_format: str | None = None,
    ) -> CreateSyntheticDataJobResponse:
        """Generate many rows in the background."""
        body = _job_body(description, row_count, columns, examples, name, table_id, create_table, target_type,
                         write_mode, file_format)
        data = await self._request("POST", "/clients/synthetic-data/jobs", json=body)
        return CreateSyntheticDataJobResponse.model_validate(_ok(data, "Could not create the job"))

    async def get_job(self, job_id: str) -> SynthJob:
        """A job's status, progress and batches."""
        return _job(await self._request("GET", path("/clients/synthetic-data/jobs/{j}", j=job_id)), "Could not read the job")

    async def list_jobs(self) -> list[SynthJob]:
        """Your company's synthetic-data jobs."""
        return _jobs(await self._request("GET", "/clients/synthetic-data/jobs"))

    async def wait_for_job(self, job_id: str, *, timeout: float | None = 1800.0, interval: float = 3.0,
                           stop_at_review: bool = True) -> SynthJob:
        """Wait until the job is done, or waiting for review."""
        return await async_wait_until(lambda: self.get_job(job_id), lambda j: _waited(j, stop_at_review),
                                      timeout=timeout, interval=interval, what=f"synthetic-data job {job_id}")

    async def preview(self, job_id: str, *, batch_index: int | None = None) -> PreviewRowsResponse:
        """The staged rows of one batch."""
        data = await self._request("GET", path("/clients/synthetic-data/jobs/{j}/preview", j=job_id),
                                   params={"batchIndex": batch_index})
        return PreviewRowsResponse.model_validate(_ok(data, "Could not preview the rows"))

    async def approve(self, job_id: str) -> SynthJob:
        """Write a reviewed job's rows."""
        return _job(await self._request("POST", path("/clients/synthetic-data/jobs/{j}/approve", j=job_id)),
                    "Could not approve")

    async def discard(self, job_id: str) -> SynthJob:
        """Throw a reviewed job's rows away."""
        return _job(await self._request("POST", path("/clients/synthetic-data/jobs/{j}/discard", j=job_id)),
                    "Could not discard")

    async def cancel(self, job_id: str) -> SynthJob:
        """Stop a running job."""
        return _job(await self._request("POST", path("/clients/synthetic-data/jobs/{j}/cancel", j=job_id)),
                    "Could not cancel")

    async def append(self, job_id: str, additional_row_count: int) -> SynthJob:
        """Generate more rows into the same job."""
        body = build_body(AppendRowsRequest, job_id=job_id, additional_row_count=additional_row_count)
        return _job(await self._request("POST", path("/clients/synthetic-data/jobs/{j}/append", j=job_id), json=body),
                    "Could not append rows")

    async def exclude_rows(self, job_id: str, batch_id: str, row_indexes: Sequence[int]) -> SynthJob:
        """Leave these rows of a staged batch out of the write."""
        body = build_body(ExcludeRowsRequest, job_id=job_id, batch_id=batch_id, row_indexes=list(row_indexes))
        return _job(
            await self._request("POST", path("/clients/synthetic-data/jobs/{j}/exclude-rows", j=job_id), json=body),
            "Could not exclude rows",
        )

    async def regenerate_batch(self, job_id: str, batch_id: str) -> SynthJob:
        """Make a staged batch again."""
        body = build_body(RegenerateBatchRequest, job_id=job_id, batch_id=batch_id)
        return _job(
            await self._request("POST", path("/clients/synthetic-data/jobs/{j}/regenerate-batch", j=job_id), json=body),
            "Could not regenerate the batch",
        )

    async def export(self, job_id: str, *, format: str | None = None) -> SynthExport:  # noqa: A002
        """A download link for a finished dataset file."""
        data = await self._request("GET", path("/clients/synthetic-data/jobs/{j}/export", j=job_id),
                                   params={"format": format})
        return SynthExport.model_validate(_ok(data, "Could not export the job"))

    async def download(self, url: str) -> bytes:
        """Download an export link's file."""
        resp = await self._client.request("GET", url, auth=False, raw=True, feature=self.feature)
        return resp.content


# -- plain-data helpers (no other Autessa package needed) ------------------------------------


def _plain_value(value: Any) -> Any:
    if isinstance(value, BaseModel):
        value = value.model_dump(by_alias=True, exclude_none=True)
    if isinstance(value, Mapping) and any(k in value for k in _TYPED_KEYS):
        for key in _TYPED_KEYS:
            if value.get(key) is not None:
                found = value[key]
                return sorted(found) if key == "multiSelectValue" and isinstance(found, (set, frozenset)) else found
        return None
    return value


def _plain_row(row: Any) -> dict[str, Any]:
    if isinstance(row, BaseModel):
        row = row.model_dump(by_alias=True, exclude_none=True)
    if not isinstance(row, Mapping):
        raise ValidationError(f"Each row must be a mapping of column to value, not {type(row).__name__}.",
                              code="INVALID_REQUEST")
    if isinstance(row.get("columnData"), Mapping):
        row = row["columnData"]
    return {str(k): _plain_value(v) for k, v in row.items()}


def to_seed(rows: Sequence[Any], table: str | None = None) -> list[dict[str, Any]] | dict[str, list[dict[str, Any]]]:
    """Rows as plain ``{column: value}`` dicts, for a CDK test file's ``seed:`` block or ``table(x).seed(*rows)``.

    Typed cells (``{"textValue": ...}``) become their values. With ``table``, returns
    ``{table: rows}``, the shape of a case file's ``seed:``.
    """
    plain = [_plain_row(r) for r in rows]
    return {table: plain} if table else plain


EvalField = Literal["user", "assistant", "turns", "expected_outcome", "external_id", "agent_instructions"]


def to_eval_cases(
    rows: Sequence[Any],
    mapping: Mapping[EvalField, str],
    *,
    agent_instructions: str | None = None,
) -> list[dict[str, Any]]:
    """Turn rows into grading cases: ``Evals.grade(**case)`` or ``Evals.create_job(cases)``.

    ``mapping`` names the column for each part of a case:

    * ``user`` (the user's message) and optional ``assistant`` (the reply to grade), or
      ``turns`` (a column holding a list of ``{role, content}`` turns, or its JSON);
    * optional ``expected_outcome``, ``external_id`` and ``agent_instructions``.

    ``agent_instructions=`` gives every case the same instructions when no column does.
    """
    unknown = set(mapping) - {"user", "assistant", "turns", "expected_outcome", "external_id", "agent_instructions"}
    if unknown:
        raise ValidationError(f"Unknown mapping keys: {', '.join(sorted(unknown))}.", code="INVALID_REQUEST")
    if "turns" not in mapping and "user" not in mapping:
        raise ValidationError("Map the user's message (user) or a list of turns (turns).", code="INVALID_REQUEST")
    cases: list[dict[str, Any]] = []
    for i, raw in enumerate(rows):
        row = _plain_row(raw)

        def col(key: str) -> Any:
            name = mapping.get(key)  # type: ignore[call-overload]
            if name is None:
                return None
            if name not in row:
                raise ValidationError(f"Row {i} has no column {name!r} (mapped from {key}).", code="INVALID_REQUEST")
            return row[name]

        if "turns" in mapping:
            turns = col("turns")
            if isinstance(turns, str):
                turns = json.loads(turns)
            turns = [{**dict(t), "role": str(dict(t).get("role", "")).upper()} for t in turns or []]
        else:
            turns = [{"role": "USER", "content": str(col("user") or "")}]
            if mapping.get("assistant"):
                turns.append({"role": "ASSISTANT", "content": str(col("assistant") or "")})
        instructions = col("agent_instructions") or agent_instructions
        if not instructions:
            raise ValidationError("Give agent_instructions=, or map a column to agent_instructions.",
                                  code="INVALID_REQUEST")
        case: dict[str, Any] = {"agent_instructions": instructions, "turns": turns}
        for key in ("expected_outcome", "external_id"):
            value = col(key)
            if value is not None:
                case[key] = str(value)
        cases.append(case)
    return cases
