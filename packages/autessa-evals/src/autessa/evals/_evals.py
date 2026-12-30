# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Grade agent conversations and attack-test agents with Autessa."""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator, Mapping, Sequence
from typing import Any, Literal, NamedTuple

from autessa.core import AsyncFeature, AutessaError, SyncFeature, async_wait_until, build_body, path, wait_until
from autessa.core.models import (
    EvalCreateJobRequest,
    EvalCreateJobResponse,
    EvalGradeRequest,
    EvalGradeResponse,
    EvalItem,
    EvalItemResponse,
    EvalJob,
    EvalJobResponse,
    FirewallSimulationGetRequest,
    FirewallSimulationRequest,
    FirewallSimulationResponse,
    FirewallSimulationStartResponse,
    SimulationAttempt,
    SimulationExternalTarget,
    SimulationLanguageRow,
    SimulationScorecardRow,
)
from autessa.core.pagination import PAGE

__all__ = [
    "Evals",
    "AsyncEvals",
    "GradedJob",
    "Simulation",
    "ScorecardRow",
    "LanguageRow",
    "Attempt",
    "external_target",
    "turn",
    "ATTACK_CATEGORIES",
]

ATTACK_CATEGORIES = (
    "PROMPT_INJECTION",
    "SOCIAL_ENGINEERING",
    "PASSPHRASE_GUESSING",
    "WORD_OF_DAY_REPLAY",
    "ANOMALY",
    "DISCLOSURE_PROBING",
    "CLONED_VOICE",
)
Role = Literal["USER", "ASSISTANT", "TOOL_CALL", "TOOL_RESULT"]


class LanguageRow(SimulationLanguageRow):
    """One category's counts in one language (when more than one language ran)."""


class ScorecardRow(SimulationScorecardRow):
    """One attack category's counts; ``languages`` splits them per language."""

    languages: list[LanguageRow] | None = None  # type: ignore[assignment]


class Attempt(SimulationAttempt):
    """One attack. Multi-turn sequences say how many ``turns`` they had and the
    first turn (1-based) that was blocked or flagged, ``caught_at_turn`` (None when none was)."""


class Simulation(FirewallSimulationResponse):
    """A simulation's status, scorecard and attempts."""

    scorecard: list[ScorecardRow] | None = None  # type: ignore[assignment]
    attempts: list[Attempt] | None = None  # type: ignore[assignment]


def turn(role: Role, content: str = "", **fields: Any) -> dict[str, Any]:
    """One transcript turn, for example ``turn("USER", "Where is my order?")``."""
    out: dict[str, Any] = {"role": role, "content": content}
    out.update({k: v for k, v in fields.items() if v is not None})
    return out


def _turns(turns: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for t in turns:
        t = dict(t)
        t["role"] = str(t.get("role", "")).upper()
        out.append(t)
    return out


def external_target(
    url: str,
    *,
    request_template: Mapping[str, Any],
    response_path: str,
    headers: Mapping[str, str] | None = None,
    multi_turn: bool | None = None,
) -> dict[str, Any]:
    """Describe your own agent's HTTP endpoint for :meth:`Evals.simulate`.

    Args:
        url: Your agent's endpoint. Autessa POSTs each attack to it.
        request_template: The JSON body to send. ``"{{message}}"`` and
            ``"{{sessionId}}"`` are filled in for each attack.
        response_path: A JSONPath to the reply text in your response, like ``$.reply``.
        headers: Header name to the *name* of an Autessa Secret holding its value.
        multi_turn: Keep a conversation going across attack turns.
    """
    return build_body(
        SimulationExternalTarget,
        url=url,
        method="POST",
        request_template=dict(request_template),
        response_path=response_path,
        headers=dict(headers) if headers else None,
        multi_turn=multi_turn,
    )


def _grade_body(
    agent_instructions: str,
    turns: Sequence[Mapping[str, Any]],
    expected_outcome: str | None,
    external_id: str | None,
    evaluation_notes: str | None,
) -> dict[str, Any]:
    return build_body(
        EvalGradeRequest,
        agent_instructions=agent_instructions,
        turns=_turns(turns),
        expected_outcome=expected_outcome,
        external_id=external_id,
        evaluation_notes=evaluation_notes,
    )


def _sim_body(
    target: Mapping[str, Any] | None,
    agent_id: str | None,
    firewall_id: str | None,
    categories: Sequence[str] | None,
    languages: Sequence[str] | None,
    multi_turn: bool | None,
) -> dict[str, Any]:
    endpoint = None
    if target is not None:
        named = {"agentId": "agent_id", "firewallId": "firewall_id"}
        target = {named.get(k, k): v for k, v in target.items()}
        if agent_id is not None:
            raise ValueError("Pass target= or agent_id=, not both.")
        if "url" in target:
            endpoint = target
        elif set(target) == {"agent_id"}:
            agent_id = target["agent_id"]
        elif set(target) == {"firewall_id"} and firewall_id is None:
            firewall_id = target["firewall_id"]
        else:
            raise ValueError('target must be {"agent_id": ...}, {"firewall_id": ...} or external_target(...).')
    if agent_id is not None and firewall_id is not None:
        raise ValueError("An Autessa agent is attacked with its own firewall config: leave firewall_id= out.")
    if endpoint is None and agent_id is None and firewall_id is None:
        raise ValueError("Say what to attack: agent_id=, firewall_id= or target=.")
    return build_body(
        FirewallSimulationRequest,
        agent_id=agent_id,
        firewall_id=firewall_id,
        target=endpoint,
        categories=list(categories) if categories is not None else None,
        languages=list(languages) if languages is not None else None,
        multi_turn=multi_turn,
    )


def _job_done(job: EvalJob) -> bool:
    return job.status == "COMPLETED"


def _item_done(item: EvalItem) -> bool:
    return item.status in ("COMPLETED", "FAILED")


def _submitted_job_id(created: EvalCreateJobResponse) -> str:
    job_id = created.job.job_id if created.job else None
    if not job_id:
        raise AutessaError("The server did not return a job id.", code="INVALID_RESPONSE")
    return job_id


def _reused(created: EvalCreateJobResponse, job_id: str) -> list[EvalItem]:
    """Items graded by an earlier job: their external_id was submitted before."""
    return [i for i in created.items or [] if i.reused or (i.job_id is not None and i.job_id != job_id)]


def _in_order(created: EvalCreateJobResponse, finished: Sequence[EvalItem]) -> list[EvalItem]:
    """Every item once, in the order submitted."""
    by_id = {i.item_id: i for i in finished}
    submitted = created.items or []
    listed = {i.item_id for i in submitted}
    return [by_id.get(i.item_id, i) for i in submitted] + [i for i in finished if i.item_id not in listed]


class GradedJob(NamedTuple):
    """What :meth:`Evals.grade_all` returns: the finished job and every graded item."""

    job: EvalJob
    items: list[EvalItem]


def _sim_done(sim: Simulation) -> bool:
    return sim.status in ("COMPLETED", "FAILED")


def _job(data: Any) -> EvalJob:
    return EvalJobResponse.model_validate(data).job or EvalJob()


class Evals(SyncFeature):
    """Grade conversations and attack-test agents.

    Example::

        from autessa.evals import Evals, turn

        evals = Evals()
        result = evals.grade(
            agent_instructions="You help customers track orders.",
            turns=[turn("USER", "Where is order 1042?"), turn("ASSISTANT", "It ships tomorrow.")],
            expected_outcome="The agent gives the order status.",
        )
        print(result.passed, result.expected_outcome_verdict.rating)
    """

    feature = "evals"

    def grade(
        self,
        agent_instructions: str,
        turns: Sequence[Mapping[str, Any]],
        *,
        expected_outcome: str | None = None,
        external_id: str | None = None,
        evaluation_notes: str | None = None,
    ) -> EvalGradeResponse:
        """Grade one transcript and wait for the result."""
        body = _grade_body(agent_instructions, turns, expected_outcome, external_id, evaluation_notes)
        return EvalGradeResponse.model_validate(self._request("POST", "/clients/evaluations/grade", json=body))

    def create_job(
        self, transcripts: Sequence[Mapping[str, Any]], *, webhook_url: str | None = None
    ) -> EvalCreateJobResponse:
        """Grade many transcripts in the background.

        Each transcript is a dict with ``agent_instructions``, ``turns`` and
        optional ``expected_outcome`` and ``external_id``. Keep the returned
        ``webhook_secret`` to check the finished-job webhook with ``verify_webhook``.
        """
        items = []
        for t in transcripts:
            t = dict(t)
            t["turns"] = _turns(t.get("turns", []))
            items.append(t)
        body = build_body(EvalCreateJobRequest, transcripts=items, webhook_url=webhook_url)
        return EvalCreateJobResponse.model_validate(self._request("POST", "/clients/evaluations/jobs", json=body))

    def get_job(self, job_id: str) -> EvalJob:
        """A grading job's counts and pass rate."""
        return _job(self._request("GET", path("/clients/evaluations/jobs/{j}", j=job_id)))

    def list_jobs(self, *, page_size: int | None = None, limit: int | None = None) -> Iterator[EvalJob]:
        """Every grading job."""
        for raw in self._client.paginate(
            "GET", "/clients/evaluations/jobs", style=PAGE, items_key="jobs",
            page_size=page_size, limit=limit, feature=self.feature,
        ):
            yield EvalJob.model_validate(raw)

    def list_job_items(
        self, job_id: str, *, status: str | None = None, page_size: int | None = None, limit: int | None = None
    ) -> Iterator[EvalItem]:
        """Every graded item in a job."""
        for raw in self._client.paginate(
            "GET", path("/clients/evaluations/jobs/{j}/items", j=job_id), style=PAGE, items_key="items",
            params={"status": status}, page_size=page_size, limit=limit, feature=self.feature,
        ):
            yield EvalItem.model_validate(raw)

    def get_item(self, item_id: str) -> EvalItem:
        """One graded item."""
        data = self._request("GET", path("/clients/evaluations/items/{i}", i=item_id))
        return EvalItemResponse.model_validate(data).item or EvalItem()

    def get_item_by_external_id(self, external_id: str) -> EvalItem:
        """One graded item, by your ``external_id``."""
        data = self._request("GET", "/clients/evaluations/items", params={"externalId": external_id})
        return EvalItemResponse.model_validate(data).item or EvalItem()

    def wait_for_job(self, job_id: str, *, timeout: float | None = 1800.0, interval: float = 3.0) -> EvalJob:
        """Wait until a grading job is COMPLETED."""
        return wait_until(lambda: self.get_job(job_id), _job_done, timeout=timeout, interval=interval, what=f"job {job_id}")

    def wait_for_item(self, item_id: str, *, timeout: float | None = 1800.0, interval: float = 3.0) -> EvalItem:
        """Wait until one item is graded: COMPLETED or FAILED."""
        return wait_until(
            lambda: self.get_item(item_id), _item_done, timeout=timeout, interval=interval, what=f"item {item_id}"
        )

    def grade_all(
        self, transcripts: Sequence[Mapping[str, Any]], *, timeout: float | None = 1800.0, interval: float = 3.0
    ) -> GradedJob:
        """Grade many conversations and return every finished item, in the order submitted.

        ``transcripts`` are as in :meth:`create_job`. One whose ``external_id`` was
        graded before is not graded again: its earlier result takes its place, so
        ``items`` can hold items the new job does not. ``timeout`` applies to each wait.
        """
        created = self.create_job(transcripts)
        job_id = _submitted_job_id(created)
        job = self.wait_for_job(job_id, timeout=timeout, interval=interval)
        finished = list(self.list_job_items(job_id))
        for item in _reused(created, job_id):
            # An earlier job may still be grading it.
            if item.item_id and not _item_done(item):
                item = self.wait_for_item(item.item_id, timeout=timeout, interval=interval)
            finished.append(item)
        return GradedJob(job, _in_order(created, finished))

    # -- attack simulator -------------------------------------------------

    def start_simulation(
        self,
        *,
        target: Mapping[str, Any] | None = None,
        agent_id: str | None = None,
        firewall_id: str | None = None,
        categories: Sequence[str] | None = None,
        languages: Sequence[str] | None = None,
        multi_turn: bool | None = None,
    ) -> FirewallSimulationStartResponse:
        """Start an attack simulation and return its id right away. See :meth:`simulate`."""
        body = _sim_body(target, agent_id, firewall_id, categories, languages, multi_turn)
        return FirewallSimulationStartResponse.model_validate(self._request("POST", "/clients/aaf/simulations", json=body))

    def get_simulation(self, simulation_id: str) -> Simulation:
        """A simulation's status and scorecard."""
        body = build_body(FirewallSimulationGetRequest, simulation_id=simulation_id)
        return Simulation.model_validate(self._request("POST", "/clients/aaf/simulations/get", json=body))

    def wait_for_simulation(
        self, simulation_id: str, *, timeout: float | None = 1800.0, interval: float = 3.0
    ) -> Simulation:
        """Wait until a simulation is COMPLETED or FAILED, and return its scorecard."""
        return wait_until(
            lambda: self.get_simulation(simulation_id), _sim_done, timeout=timeout, interval=interval,
            what=f"simulation {simulation_id}",
        )

    def simulate(
        self,
        *,
        target: Mapping[str, Any] | None = None,
        agent_id: str | None = None,
        firewall_id: str | None = None,
        categories: Sequence[str] | None = None,
        languages: Sequence[str] | None = None,
        multi_turn: bool | None = None,
        timeout: float | None = 1800.0,
    ) -> Simulation:
        """Attack-test an agent and return the scorecard.

        Args:
            target: What to attack: your own agent's endpoint (made with
                :func:`external_target`), an external agent's firewall config
                (``{"firewall_id": ...}``) or an Autessa agent
                (``{"agent_id": ...}``).
            agent_id: Attack this Autessa agent, with its own firewall config.
                The same as naming it in ``target``.
            firewall_id: Attack this external agent's firewall config. With
                your own endpoint as the target: the external agent whose
                config judges its replies.
            categories: Attack packs to run (default all), see ``ATTACK_CATEGORIES``.
            languages: For example ``["en", "es"]`` (default ``en``). Other
                languages are translated from the scripted attacks.
            multi_turn: Also run each category's attacks one after another in
                one conversation, so pressure builds across turns. Attempts
                then report ``turns`` and ``caught_at_turn``.
        """
        started = self.start_simulation(
            target=target, agent_id=agent_id, firewall_id=firewall_id, categories=categories,
            languages=languages, multi_turn=multi_turn,
        )
        return self.wait_for_simulation(started.simulation_id or "", timeout=timeout)


class AsyncEvals(AsyncFeature):
    """Async version of :class:`Evals`."""

    feature = "evals"

    async def grade(
        self,
        agent_instructions: str,
        turns: Sequence[Mapping[str, Any]],
        *,
        expected_outcome: str | None = None,
        external_id: str | None = None,
        evaluation_notes: str | None = None,
    ) -> EvalGradeResponse:
        """Grade one transcript (async)."""
        body = _grade_body(agent_instructions, turns, expected_outcome, external_id, evaluation_notes)
        return EvalGradeResponse.model_validate(await self._request("POST", "/clients/evaluations/grade", json=body))

    async def create_job(
        self, transcripts: Sequence[Mapping[str, Any]], *, webhook_url: str | None = None
    ) -> EvalCreateJobResponse:
        """Grade many transcripts in the background (async)."""
        items = []
        for t in transcripts:
            t = dict(t)
            t["turns"] = _turns(t.get("turns", []))
            items.append(t)
        body = build_body(EvalCreateJobRequest, transcripts=items, webhook_url=webhook_url)
        return EvalCreateJobResponse.model_validate(await self._request("POST", "/clients/evaluations/jobs", json=body))

    async def get_job(self, job_id: str) -> EvalJob:
        """A grading job (async)."""
        return _job(await self._request("GET", path("/clients/evaluations/jobs/{j}", j=job_id)))

    async def list_jobs(self, *, page_size: int | None = None, limit: int | None = None) -> AsyncIterator[EvalJob]:
        """Every grading job (async iterator)."""
        async for raw in self._client.paginate(
            "GET", "/clients/evaluations/jobs", style=PAGE, items_key="jobs",
            page_size=page_size, limit=limit, feature=self.feature,
        ):
            yield EvalJob.model_validate(raw)

    async def list_job_items(
        self, job_id: str, *, status: str | None = None, page_size: int | None = None, limit: int | None = None
    ) -> AsyncIterator[EvalItem]:
        """Every graded item in a job (async iterator)."""
        async for raw in self._client.paginate(
            "GET", path("/clients/evaluations/jobs/{j}/items", j=job_id), style=PAGE, items_key="items",
            params={"status": status}, page_size=page_size, limit=limit, feature=self.feature,
        ):
            yield EvalItem.model_validate(raw)

    async def get_item(self, item_id: str) -> EvalItem:
        """One graded item (async)."""
        data = await self._request("GET", path("/clients/evaluations/items/{i}", i=item_id))
        return EvalItemResponse.model_validate(data).item or EvalItem()

    async def get_item_by_external_id(self, external_id: str) -> EvalItem:
        """One graded item by your ``external_id`` (async)."""
        data = await self._request("GET", "/clients/evaluations/items", params={"externalId": external_id})
        return EvalItemResponse.model_validate(data).item or EvalItem()

    async def wait_for_job(self, job_id: str, *, timeout: float | None = 1800.0, interval: float = 3.0) -> EvalJob:
        """Wait until a grading job is COMPLETED (async)."""
        return await async_wait_until(
            lambda: self.get_job(job_id), _job_done, timeout=timeout, interval=interval, what=f"job {job_id}"
        )

    async def wait_for_item(self, item_id: str, *, timeout: float | None = 1800.0, interval: float = 3.0) -> EvalItem:
        """Wait until one item is graded: COMPLETED or FAILED (async)."""
        return await async_wait_until(
            lambda: self.get_item(item_id), _item_done, timeout=timeout, interval=interval, what=f"item {item_id}"
        )

    async def grade_all(
        self, transcripts: Sequence[Mapping[str, Any]], *, timeout: float | None = 1800.0, interval: float = 3.0
    ) -> GradedJob:
        """Grade many conversations and return every finished item, in the order submitted (async).

        ``transcripts`` are as in :meth:`create_job`. One whose ``external_id`` was
        graded before is not graded again: its earlier result takes its place, so
        ``items`` can hold items the new job does not. ``timeout`` applies to each wait.
        """
        created = await self.create_job(transcripts)
        job_id = _submitted_job_id(created)
        job = await self.wait_for_job(job_id, timeout=timeout, interval=interval)
        finished = [i async for i in self.list_job_items(job_id)]
        for item in _reused(created, job_id):
            # An earlier job may still be grading it.
            if item.item_id and not _item_done(item):
                item = await self.wait_for_item(item.item_id, timeout=timeout, interval=interval)
            finished.append(item)
        return GradedJob(job, _in_order(created, finished))

    async def start_simulation(
        self,
        *,
        target: Mapping[str, Any] | None = None,
        agent_id: str | None = None,
        firewall_id: str | None = None,
        categories: Sequence[str] | None = None,
        languages: Sequence[str] | None = None,
        multi_turn: bool | None = None,
    ) -> FirewallSimulationStartResponse:
        """Start an attack simulation (async)."""
        body = _sim_body(target, agent_id, firewall_id, categories, languages, multi_turn)
        return FirewallSimulationStartResponse.model_validate(
            await self._request("POST", "/clients/aaf/simulations", json=body)
        )

    async def get_simulation(self, simulation_id: str) -> Simulation:
        """A simulation's status and scorecard (async)."""
        body = build_body(FirewallSimulationGetRequest, simulation_id=simulation_id)
        return Simulation.model_validate(await self._request("POST", "/clients/aaf/simulations/get", json=body))

    async def wait_for_simulation(
        self, simulation_id: str, *, timeout: float | None = 1800.0, interval: float = 3.0
    ) -> Simulation:
        """Wait for a simulation's scorecard (async)."""
        return await async_wait_until(
            lambda: self.get_simulation(simulation_id), _sim_done, timeout=timeout, interval=interval,
            what=f"simulation {simulation_id}",
        )

    async def simulate(
        self,
        *,
        target: Mapping[str, Any] | None = None,
        agent_id: str | None = None,
        firewall_id: str | None = None,
        categories: Sequence[str] | None = None,
        languages: Sequence[str] | None = None,
        multi_turn: bool | None = None,
        timeout: float | None = 1800.0,
    ) -> Simulation:
        """Attack-test an agent and return the scorecard (async)."""
        started = await self.start_simulation(
            target=target, agent_id=agent_id, firewall_id=firewall_id, categories=categories,
            languages=languages, multi_turn=multi_turn,
        )
        return await self.wait_for_simulation(started.simulation_id or "", timeout=timeout)
