# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""The Autessa AI Application Firewall client."""

from __future__ import annotations

import asyncio
import base64
import os
import threading
import time
from collections.abc import Awaitable, Callable, Mapping, Sequence
from contextlib import AbstractContextManager, nullcontext
from datetime import datetime
from typing import TYPE_CHECKING, Any, Literal, TypedDict, TypeVar, Union

from autessa.core import (
    AsyncFeature,
    AutessaError,
    NotFoundError,
    SyncFeature,
    ValidationError,
    build_body,
    json_content,
    to_json_value,
)
from autessa.core.models import (
    AudioUploadLinkResponse,
    FirewallChallenge,
    FirewallChallengeStartRequest,
    FirewallChallengeStartResponse,
    FirewallChallengeVerifyRequest,
    FirewallChallengeVerifyResponse,
    FirewallConfigDeleteResponse,
    FirewallConfigListResponse,
    FirewallConfigResponse,
    FirewallDashboardRequest,
    FirewallDashboardResponse,
    FirewallDisclosuresRequest,
    FirewallDisclosuresResponse,
    FirewallEvent,
    FirewallEventsRequest,
    FirewallEventsResponse,
    FirewallTotpConfirmRequest,
    FirewallTotpConfirmResponse,
    FirewallTotpEnrollRequest,
    FirewallTotpEnrollResponse,
    FirewallTotpRemoveRequest,
    FirewallTotpRemoveResponse,
    FirewallTotpStatusRequest,
    FirewallTotpStatusResponse,
    FirewallVoiceScoreRequest,
    FirewallVoiceScoreResponse,
    FirewallWordOfDayRequest,
    FirewallWordOfDayResponse,
    InspectRequest,
)

from ._decision import decide
from ._flow import Flow, run_async
from ._flow import run as run_flow
from ._held import HeldSteps, held_step
from ._result import InspectResult, read_known, verdict_of
from ._running import CheckOptions, Phase, Steps, ToolRun, VerifiedCheck, tool_defs
from ._sessions import AsyncFirewallSessions, Environment, FirewallSessions, is_signed_session_id
from ._verification import (
    AskOptions,
    AskToVerify,
    AsyncAskToVerify,
    ChallengeMethod,
    ChallengeResult,
    challenge_id_of,
    still_held,
    task_cancelled,
    wait_in_task,
    wait_in_thread,
)
from ._waiting import AsyncWaitingResults, WaitingResults

if TYPE_CHECKING:
    from typing_extensions import Unpack

_PHASES = frozenset(Phase.__args__)  # type: ignore[attr-defined]

AudioFormat = Literal["pcm16_16k", "wav"]
AnyTool = TypeVar("AnyTool", bound=Mapping[str, Any])

_NOTHING: AbstractContextManager[None] = nullcontext()


def _left(ends: float) -> float:
    """Seconds until ``ends``, as :func:`time.monotonic` counts them."""
    return max(0.001, ends - time.monotonic())

#: Autessa's tools can take longer than a check.
AUTESSA_TOOL_TIMEOUT = 120.0


class ToolDefinition(TypedDict, total=False):
    """One tool as your agent sees it, for the TOOL_DEFINITIONS check."""

    name: str
    description: str
    inputSchema: dict[str, Any]
    server: str


def withheld_tool_names(result: InspectResult | Mapping[str, Any], tools: Sequence[Mapping[str, Any]] = ()) -> set[str]:
    """Names of the tools a TOOL_DEFINITIONS result says to withhold, from the ones you checked.

    Every one of them when the result names none, or can't be understood. Two servers can use the same name, so prefer
    :meth:`Firewall.tools_to_offer`.
    """
    d = decide(result, phase="TOOL_DEFINITIONS")
    if not d.proceed:
        return {str(t["name"]) for t in tools}
    named: set[str] = set()
    for entry in d.withheld_tools:
        matches = {str(t["name"]) for t in tools if entry in (t["name"], f"{t.get('server') or ''}/{t['name']}")}
        named |= matches or {entry.rsplit("/", 1)[-1]}
    return named


def tool_definition(
    name: str, description: str = "", input_schema: Mapping[str, Any] | None = None, server: str | None = None
) -> ToolDefinition:
    """Build a :class:`ToolDefinition` (camelCase on the wire)."""
    out: ToolDefinition = {"name": name, "description": description or "", "inputSchema": dict(input_schema or {})}
    if server:
        out["server"] = server
    return out


def _b64(audio: bytes | str | None) -> str | None:
    if audio is None:
        return None
    if isinstance(audio, str):
        return audio
    return base64.b64encode(audio).decode("ascii")


def _iso(value: datetime | str | None) -> str | None:
    if value is None or isinstance(value, str):
        return value
    return value.isoformat()


#: The challenge to answer: the :class:`InspectResult` that asks to verify (or its raw dict), its ``challenge``, or the
#: challenge ID.
ChallengeSource = Union[InspectResult, FirewallChallenge, Mapping[str, Any], str]


def _verify_fields(source: ChallengeSource, answer: str, spoken: bool, method: str | None) -> dict[str, Any]:
    """The verify call's fields. Errors here never repeat the answer."""
    if not isinstance(answer, str):
        raise TypeError("handle_challenge: answer must be a string.")
    challenge_id = challenge_id_of(source)
    if not challenge_id:
        raise ValueError(
            "handle_challenge needs a challenge ID: pass the result that asks to verify, its challenge, or the "
            "challenge ID."
        )
    return {
        "challenge_id": challenge_id,
        "answer": answer,
        "transcript": answer if spoken else None,
        "method": method,
    }


def _verified(data: Any) -> FirewallChallengeVerifyResponse:
    """The answer to verify. One that can't be read has no status, which means that they didn't pass."""
    return read_known(FirewallChallengeVerifyResponse, data if isinstance(data, Mapping) else {})


def _challenge_result(res: FirewallChallengeVerifyResponse | None, challenge_id: str) -> ChallengeResult:
    """What the server said about an answer. None: the challenge is gone."""
    status = "EXPIRED" if res is None else res.status or "UNKNOWN"
    return ChallengeResult(
        passed=status == "PASSED",
        status=status,
        locked=status == "LOCKED",
        expired=res is None,
        attempts_left=None if res is None else res.attempts_left,
        until=None if res is None else res.until or None,
        challenge_id=challenge_id,
        reason=None if res is None else res.reason or None,
    )


def _named(firewall_id: str | None) -> str:
    """The agent a request is for. Without one nothing is sent."""
    named = (firewall_id or "").strip()
    if not named:
        raise ValidationError(
            "The firewall needs to know which external agent this is. Pass firewall_id= to Firewall, or set "
            "AUTESSA_FIREWALL_ID.",
            status=400,
            code="FIREWALL_ID_MISSING",
            hint="Autessa makes the ID when you create the external agent. It is on the agent's page and in its "
            "firewall config.",
        )
    return named


def _inspect_body(
    firewall_id: str,
    session_id: str,
    phase: str,
    *,
    args: Mapping[str, Any] | None,
    result: Any,
    tools: Sequence[Mapping[str, Any]] | None,
    audio_b64: bytes | str | None,
    **fields: Any,
) -> dict[str, Any]:
    # The spec types phase as a plain string, so the known phases are checked here before anything is sent.
    if phase not in _PHASES:
        raise ValidationError(
            f"Invalid InspectRequest: phase must be one of {', '.join(sorted(_PHASES))}.",
            status=400,
            code="INVALID_REQUEST",
        )
    if phase == "TOOL_DEFINITIONS" and not tools:
        raise ValueError("The TOOL_DEFINITIONS phase needs tools=[...].")
    if args is not None and not isinstance(args, Mapping):
        raise ValidationError("args must be a dict.", status=400, code="INVALID_REQUEST")
    definitions = tool_defs(tools) if tools else None
    body = build_body(
        InspectRequest,
        firewall_id=firewall_id,
        # The spec's limit is for the signed id, which takes the place of this one.
        session_id="unsigned",
        phase=phase,
        tools=definitions,
        audio_b64=_b64(audio_b64),
        **fields,
    )
    body["sessionId"] = session_id
    # As they are, with every None in them: the tool runs with these arguments, or with what comes back for them.
    if args is not None:
        body["args"] = to_json_value(dict(args), "args")
    if phase == "TOOL_RESULT" or result is not None:
        body["result"] = to_json_value(result, "result")
    if definitions is not None:
        body["tools"] = to_json_value(definitions, "tools")
    return body


def _start_body(firewall_id: str, session_id: str, methods: Sequence[str] | None, **fields: Any) -> dict[str, Any]:
    body = build_body(
        FirewallChallengeStartRequest,
        firewall_id=firewall_id,
        session_id="unsigned",
        methods=list(methods) if methods is not None else None,
        **fields,
    )
    return {**body, "sessionId": session_id}


class _Challenge:
    def __init__(self, owner: Firewall) -> None:
        self._owner = owner

    def start(
        self,
        session_id: str,
        *,
        subject_id: str,
        methods: Sequence[ChallengeMethod] | None = None,
        firewall_id: str | None = None,
        passphrase_id: str | None = None,
        agent_id: str | None = None,
        voice: bool | None = None,
    ) -> FirewallChallengeStartResponse:
        """Start a verification yourself. Read ``prompt`` to the person, then call :meth:`verify`.

        An answer that asks to verify has one already. Raises a ``ValidationError`` (400) when no method is set up
        for the person, and a ``RateLimitError`` (429) while they are locked out.
        """
        body = _start_body(
            self._owner._named(firewall_id), session_id, methods, subject_id=subject_id, passphrase_id=passphrase_id,
            agent_id=agent_id, voice=voice,
        )
        return FirewallChallengeStartResponse.model_validate(
            self._owner._in_session("/clients/aaf/challenge/start", body)
        )

    def verify(
        self,
        challenge_id: str,
        answer: str | None = None,
        *,
        method: ChallengeMethod | None = None,
        transcript: str | None = None,
    ) -> FirewallChallengeVerifyResponse:
        """Check an answer. ``status`` is PASSED, FAILED, LOCKED or PENDING; any other means they didn't pass.

        It is never sent twice, because a wrong answer would count twice.
        """
        body = build_body(
            FirewallChallengeVerifyRequest, challenge_id=challenge_id, answer=answer, method=method,
            transcript=transcript,
        )
        return _verified(
            self._owner._request(
                "POST", "/clients/aaf/challenge/verify", json=body, timeout=self._owner._timeout, max_attempts=1
            )
        )


class _AsyncChallenge:
    def __init__(self, owner: AsyncFirewall) -> None:
        self._owner = owner

    async def start(
        self,
        session_id: str,
        *,
        subject_id: str,
        methods: Sequence[ChallengeMethod] | None = None,
        firewall_id: str | None = None,
        passphrase_id: str | None = None,
        agent_id: str | None = None,
        voice: bool | None = None,
    ) -> FirewallChallengeStartResponse:
        """Start a verification yourself (async)."""
        body = _start_body(
            self._owner._named(firewall_id), session_id, methods, subject_id=subject_id, passphrase_id=passphrase_id,
            agent_id=agent_id, voice=voice,
        )
        return FirewallChallengeStartResponse.model_validate(
            await self._owner._in_session("/clients/aaf/challenge/start", body)
        )

    async def verify(
        self,
        challenge_id: str,
        answer: str | None = None,
        *,
        method: ChallengeMethod | None = None,
        transcript: str | None = None,
    ) -> FirewallChallengeVerifyResponse:
        """Check an answer (async). It is never sent twice, because a wrong answer would count twice."""
        body = build_body(
            FirewallChallengeVerifyRequest, challenge_id=challenge_id, answer=answer, method=method,
            transcript=transcript,
        )
        return _verified(
            await self._owner._request(
                "POST", "/clients/aaf/challenge/verify", json=body, timeout=self._owner._timeout, max_attempts=1
            )
        )


class _Totp:
    def __init__(self, owner: Firewall) -> None:
        self._owner = owner

    def enroll(self, subject_id: str, *, label: str | None = None) -> FirewallTotpEnrollResponse:
        """Set up an authenticator app for a person. Show them ``otpauth_uri`` as a QR code."""
        body = build_body(FirewallTotpEnrollRequest, subject_id=subject_id, label=label)
        return FirewallTotpEnrollResponse.model_validate(
            self._owner._request("POST", "/clients/aaf/totp/enroll", json=body)
        )

    def confirm(self, subject_id: str, code: str) -> FirewallTotpConfirmResponse:
        """Confirm the authenticator with the first code it shows."""
        body = build_body(FirewallTotpConfirmRequest, subject_id=subject_id, code=code)
        return FirewallTotpConfirmResponse.model_validate(
            self._owner._request("POST", "/clients/aaf/totp/confirm", json=body)
        )

    def status(self, subject_id: str) -> FirewallTotpStatusResponse:
        """Whether a person has an authenticator set up."""
        body = build_body(FirewallTotpStatusRequest, subject_id=subject_id)
        return FirewallTotpStatusResponse.model_validate(
            self._owner._request("POST", "/clients/aaf/totp/status", json=body)
        )

    def remove(self, subject_id: str, code: str | None = None) -> FirewallTotpRemoveResponse:
        """Remove a person's authenticator. One that was confirmed needs a current code from it."""
        body = build_body(FirewallTotpRemoveRequest, subject_id=subject_id, code=code)
        return FirewallTotpRemoveResponse.model_validate(
            self._owner._request("POST", "/clients/aaf/totp/remove", json=body)
        )


class _AsyncTotp:
    def __init__(self, owner: AsyncFirewall) -> None:
        self._owner = owner

    async def enroll(self, subject_id: str, *, label: str | None = None) -> FirewallTotpEnrollResponse:
        """Set up an authenticator app for a person (async)."""
        body = build_body(FirewallTotpEnrollRequest, subject_id=subject_id, label=label)
        return FirewallTotpEnrollResponse.model_validate(
            await self._owner._request("POST", "/clients/aaf/totp/enroll", json=body)
        )

    async def confirm(self, subject_id: str, code: str) -> FirewallTotpConfirmResponse:
        """Confirm the authenticator with its first code (async)."""
        body = build_body(FirewallTotpConfirmRequest, subject_id=subject_id, code=code)
        return FirewallTotpConfirmResponse.model_validate(
            await self._owner._request("POST", "/clients/aaf/totp/confirm", json=body)
        )

    async def status(self, subject_id: str) -> FirewallTotpStatusResponse:
        """Whether a person has an authenticator set up (async)."""
        body = build_body(FirewallTotpStatusRequest, subject_id=subject_id)
        return FirewallTotpStatusResponse.model_validate(
            await self._owner._request("POST", "/clients/aaf/totp/status", json=body)
        )

    async def remove(self, subject_id: str, code: str | None = None) -> FirewallTotpRemoveResponse:
        """Remove a person's authenticator (async). One that was confirmed needs a current code from it."""
        body = build_body(FirewallTotpRemoveRequest, subject_id=subject_id, code=code)
        return FirewallTotpRemoveResponse.model_validate(
            await self._owner._request("POST", "/clients/aaf/totp/remove", json=body)
        )


def _which(autessa_agent_id: str | None, firewall_id: str | None, name: str | None) -> dict[str, str]:
    """The agent whose config it is."""
    ids = {"autessaAgentId": autessa_agent_id, "firewallId": firewall_id, "name": name}
    return {k: v for k, v in ids.items() if v is not None}


def _config_content(body: dict[str, Any], *, once: bool = False) -> dict[str, Any]:
    """``body`` with every None in it: that puts a setting back to its default.

    ``once``: it isn't sent again after a busy or lost answer, because a second time fails when the first one worked.
    """
    return {**json_content(to_json_value(body, "config")), "max_attempts": 1 if once else None}


class _Configs:
    def __init__(self, owner: Firewall) -> None:
        self._owner = owner

    def create(self, name: str, settings: Mapping[str, Any] | None = None) -> FirewallConfigResponse:
        """Add an external agent. The answer has the ``firewall_id`` its app sends with every check."""
        body = {"config": {**(settings or {}), "name": name}}
        return FirewallConfigResponse.model_validate(
            self._owner._request("POST", "/clients/aaf/configs/create", **_config_content(body, once=True))
        )

    def save(
        self,
        settings: Mapping[str, Any],
        *,
        autessa_agent_id: str | None = None,
        firewall_id: str | None = None,
        name: str | None = None,
        version: int | None = None,
    ) -> FirewallConfigResponse:
        """Change only the settings you send. ``None`` puts one back to its default, and a list is replaced as a whole.

        Settings are named as in the ``firewall`` of an agent in a CDK project. With a ``firewall_id``, another ``name``
        renames the external agent. With the ``version`` you read, it raises a ``ConflictError`` (409) when someone else
        changed the same settings since.
        """
        body: dict[str, Any] = {"config": {**settings, **_which(autessa_agent_id, firewall_id, name)}}
        if version is not None:
            body["version"] = version
        return FirewallConfigResponse.model_validate(
            self._owner._request("POST", "/clients/aaf/configs/save", **_config_content(body, once=version is not None))
        )

    def get(
        self, *, autessa_agent_id: str | None = None, firewall_id: str | None = None, name: str | None = None
    ) -> FirewallConfigResponse:
        """Read an agent's config. An Autessa agent that never had one has version 0 and no settings."""
        body = _which(autessa_agent_id, firewall_id, name)
        return FirewallConfigResponse.model_validate(
            self._owner._request("POST", "/clients/aaf/configs/get", **_config_content(body))
        )

    def list(self) -> FirewallConfigListResponse:
        """Every external agent's config, and those of the Autessa agents the key has."""
        return FirewallConfigListResponse.model_validate(
            self._owner._request("POST", "/clients/aaf/configs/list", **_config_content({}))
        )

    def delete(
        self, *, autessa_agent_id: str | None = None, firewall_id: str | None = None, name: str | None = None
    ) -> FirewallConfigDeleteResponse:
        """Delete an agent's config. An external agent's ``firewall_id`` stops working."""
        body = _which(autessa_agent_id, firewall_id, name)
        return FirewallConfigDeleteResponse.model_validate(
            self._owner._request("POST", "/clients/aaf/configs/delete", **_config_content(body, once=True))
        )


class _AsyncConfigs:
    def __init__(self, owner: AsyncFirewall) -> None:
        self._owner = owner

    async def create(self, name: str, settings: Mapping[str, Any] | None = None) -> FirewallConfigResponse:
        """Add an external agent (async). The answer has the ``firewall_id`` its app sends with every check."""
        body = {"config": {**(settings or {}), "name": name}}
        return FirewallConfigResponse.model_validate(
            await self._owner._request("POST", "/clients/aaf/configs/create", **_config_content(body, once=True))
        )

    async def save(
        self,
        settings: Mapping[str, Any],
        *,
        autessa_agent_id: str | None = None,
        firewall_id: str | None = None,
        name: str | None = None,
        version: int | None = None,
    ) -> FirewallConfigResponse:
        """Change only the settings you send (async). ``None`` puts one back to its default.

        Settings are named as in the ``firewall`` of an agent in a CDK project. With a ``firewall_id``, another ``name``
        renames the external agent. With the ``version`` you read, it raises a ``ConflictError`` (409) when someone else
        changed the same settings since.
        """
        body: dict[str, Any] = {"config": {**settings, **_which(autessa_agent_id, firewall_id, name)}}
        if version is not None:
            body["version"] = version
        return FirewallConfigResponse.model_validate(
            await self._owner._request(
                "POST", "/clients/aaf/configs/save", **_config_content(body, once=version is not None)
            )
        )

    async def get(
        self, *, autessa_agent_id: str | None = None, firewall_id: str | None = None, name: str | None = None
    ) -> FirewallConfigResponse:
        """Read an agent's config (async). An Autessa agent that never had one has version 0 and no settings."""
        body = _which(autessa_agent_id, firewall_id, name)
        return FirewallConfigResponse.model_validate(
            await self._owner._request("POST", "/clients/aaf/configs/get", **_config_content(body))
        )

    async def list(self) -> FirewallConfigListResponse:
        """Every external agent's config (async), and those of the Autessa agents the key has."""
        return FirewallConfigListResponse.model_validate(
            await self._owner._request("POST", "/clients/aaf/configs/list", **_config_content({}))
        )

    async def delete(
        self, *, autessa_agent_id: str | None = None, firewall_id: str | None = None, name: str | None = None
    ) -> FirewallConfigDeleteResponse:
        """Delete an agent's config (async). An external agent's ``firewall_id`` stops working."""
        body = _which(autessa_agent_id, firewall_id, name)
        return FirewallConfigDeleteResponse.model_validate(
            await self._owner._request("POST", "/clients/aaf/configs/delete", **_config_content(body, once=True))
        )


class Firewall(SyncFeature):
    """Check what goes in and out of your agent, and do what the answer says.

    Args:
        api_key: Your Autessa key. Defaults to ``AUTESSA_API_KEY``.
        firewall_id: Which external agent this is: its firewall config in
            Autessa decides. Autessa makes the ID when the agent is created.
            Defaults to ``AUTESSA_FIREWALL_ID``. Every check needs one, here or
            in its own options.
        timeout: The most seconds one check may take, retries included
            (default 30). A check can take about 20 when an AI review is part
            of it, so with less than 25 you can miss an answer.
        session_secret: Your session signing secret, from AI Firewall >
            Session signing. With it, session ids are signed here and no
            session request is made. Defaults to ``AUTESSA_SESSION_SECRET``.
        session_environment: ``PRODUCTION`` (default) or ``SANDBOX``. The same
            conversation id gives a different session in each.
        client: An ``AutessaClient`` to share with other features.

    Give every check your own conversation id, from your server's records, and
    the same ``subject_id``. The client turns it into a signed session id, so
    nobody can pick or fake another conversation's.

    Send every step you can: messages, the tool list, tool calls, their results
    and replies. A setting that needs a step your app never sends can't work.

    Example::

        from autessa.firewall import Firewall

        firewall = Firewall(firewall_id="fw_...")   # or env AUTESSA_FIREWALL_ID
        d = firewall.check_input("support-chat-42", text, subject_id=user.id).decide()
        if not d.proceed:
            print(d.reply)
    """

    feature = "firewall"

    def __init__(
        self,
        api_key: str | None = None,
        *,
        firewall_id: str | None = None,
        timeout: float | None = None,
        session_secret: str | None = None,
        session_environment: Environment | None = None,
        **options: Any,
    ) -> None:
        if timeout is not None and options.get("client") is None:
            options["timeout"] = timeout
        super().__init__(api_key, **options)
        self.firewall_id = os.environ.get("AUTESSA_FIREWALL_ID") if firewall_id is None else firewall_id
        """Which external agent the checks are for."""
        self._timeout: float = self._client.timeout if timeout is None else timeout
        self.sessions = FirewallSessions(self._request, session_secret, session_environment, self._timeout)
        """The signed session ids. Every check uses it for you."""
        self.waiting = WaitingResults()
        """Results of tools that ran and wait for the person to verify. :meth:`run_tool` uses it for you."""
        self.challenge = _Challenge(self)
        """A verification you start yourself: ``firewall.challenge.start(...)`` and ``.verify(...)``."""
        self.totp = _Totp(self)
        """Authenticator apps: ``enroll``, ``confirm``, ``status`` and ``remove``."""
        self.configs = _Configs(self)
        """Agents' firewall configs: ``create``, ``save``, ``get``, ``list`` and ``delete``."""
        self._steps = Steps(self, self.waiting, wait_in_thread, threading.Lock, lambda: False)
        self._held = HeldSteps()

    def _named(self, firewall_id: str | None) -> str:
        return _named(self.firewall_id if firewall_id is None else firewall_id)

    def _in_session(
        self,
        url_path: str,
        body: dict[str, Any],
        *,
        timeout: float | None = None,
        max_attempts: int | None = None,
        sending: AbstractContextManager[None] = _NOTHING,
    ) -> Any:
        """Send ``body`` with its conversation id turned into a signed session id. An expired id is replaced once.

        All of it takes at most ``timeout`` seconds; the client's own when left out.
        ``sending`` is entered around each request with ``body``, not around the ones that start a session.
        """
        own, subject_id = body["sessionId"], body.get("subjectId")
        ends = time.monotonic() + (self._timeout if timeout is None else timeout)

        def send(session_id: str) -> Any:
            with sending:
                left = _left(ends)
                return self._request(
                    "POST", url_path, timeout=left, total_timeout=left, max_attempts=max_attempts,
                    **json_content({**body, "sessionId": session_id}),
                )

        session_id = self.sessions.get(own, subject_id, timeout=_left(ends))
        try:
            return send(session_id)
        except AutessaError as err:
            if err.code != "SESSION_EXPIRED" or is_signed_session_id(own):
                raise
        return send(self.sessions.renew(own, subject_id, session_id, timeout=_left(ends)))

    def inspect(
        self,
        session_id: str,
        phase: Phase,
        *,
        text: str | None = None,
        subject_id: str | None = None,
        firewall_id: str | None = None,
        call_id: str | None = None,
        voice: bool | None = None,
        tool_name: str | None = None,
        tool_type: str | None = None,
        tool_server: str | None = None,
        args: Mapping[str, Any] | None = None,
        result: Any = None,
        tool_disclosure: Mapping[str, Any] | None = None,
        tool_gated: bool | None = None,
        audio_b64: bytes | str | None = None,
        audio_format: AudioFormat | None = None,
        origin: Mapping[str, Any] | None = None,
        caller_id_attestation: str | None = None,
        tools: Sequence[Mapping[str, Any]] | None = None,
    ) -> InspectResult:
        """Check one point of a turn and get back what to do.

        Args:
            session_id: Your own conversation id, from your server's records,
                or an id that is already signed. The client turns it into a
                signed session id. A placeholder such as ``demo``, and an id
                under 8 bytes, is refused.
            phase: ``USER_INPUT``, ``TOOL_CALL``, ``TOOL_RESULT``,
                ``FINAL_RESPONSE``, ``VOICE`` or ``TOOL_DEFINITIONS``.
            text: The message (USER_INPUT), or the whole reply (FINAL_RESPONSE).
            subject_id: Your own id for the signed-in person, the same one with
                every check of the conversation. Take it from your server's
                sign-in, never from the browser or the model: Autessa can't
                check that it is the right person. Without it nobody can
                verify, and limits for each person can't count.
            firewall_id: Which external agent this is, when it isn't the client's own.
            call_id: On a phone call to an Autessa number: the one your agent got
                when the call started. Without it, what was heard on the call
                can't hold a tool, and a message is charged twice.
            voice: True when the person speaks their answers.
            tool_name, tool_type: For TOOL_CALL and TOOL_RESULT.
            tool_server: For TOOL_CALL and TOOL_RESULT: the MCP server the tool
                is on, named as in its definition's ``server``. Leave it out
                for a tool of your own app.
            args: TOOL_CALL: the arguments. TOOL_RESULT: the ones the tool ran with.
            result: TOOL_RESULT: what the tool returned, any JSON value.
            tool_gated, tool_disclosure: Optional hints that a tool needs a
                verified person or returns sensitive records. They can add
                protection, never remove it: the agent's config comes first.
            audio_b64: Caller audio for VOICE, as bytes (encoded for you) or base64 text.
            audio_format: ``pcm16_16k`` or ``wav``.
            origin: Where the person is: ``ip``, ``country``, ``userAgent``.
            tools: For TOOL_DEFINITIONS: the tools your agent is about to be
                given, each ``{name, description, inputSchema, server?}``.

        Raises:
            ValidationError: Code ``FIREWALL_ID_MISSING`` when nothing says
                which agent this is. Nothing is sent then.
            AutessaError: Code ``BAD_RESPONSE`` when the answer isn't a
                verdict. Treat the step as blocked:
                :func:`~autessa.firewall.fail_mode_applies` is False for it.
                So it is for ``STEP_STILL_HELD``: Autessa can't be reached
                now, and the same call or result was held before, until the
                person verifies.
        """
        body = _inspect_body(
            self._named(firewall_id), session_id, phase, args=args, result=result, tools=tools, audio_b64=audio_b64,
            text=text, subject_id=subject_id, call_id=call_id, voice=voice, tool_name=tool_name, tool_type=tool_type,
            tool_server=tool_server, tool_disclosure=tool_disclosure, tool_gated=tool_gated,
            audio_format=audio_format, origin=origin, caller_id_attestation=caller_id_attestation,
        )
        step = held_step(body)
        try:
            verdict = verdict_of(self._in_session("/clients/aaf/inspect", body), phase)
        except AutessaError as err:
            if self._held.stops(step, err):
                raise still_held(err) from err
            raise
        self._held.learn(step, verdict)
        if verdict.config_version is not None:
            self._steps.configs[body["firewallId"]] = verdict.config_version
        return verdict

    def check_input(self, session_id: str, text: str, **options: Unpack[CheckOptions]) -> InspectResult:
        """Check what the user said (USER_INPUT)."""
        return self.inspect(session_id, "USER_INPUT", text=text, **options)

    def check_output(self, session_id: str, text: str, **options: Unpack[CheckOptions]) -> InspectResult:
        """Check your agent's reply before the user sees it (FINAL_RESPONSE).

        Send the whole reply, not pieces of it: a card number split over two pieces isn't found. When something had to
        be taken out (``REDACT``), the decision's ``reply`` is the rest, and what to send and keep instead.
        """
        return self.inspect(session_id, "FINAL_RESPONSE", text=text, **options)

    def check_tool_call(
        self,
        session_id: str,
        tool_name: str,
        args: Mapping[str, Any] | None = None,
        **options: Unpack[CheckOptions],
    ) -> InspectResult:
        """Check a tool call before it runs (TOOL_CALL). :meth:`run_tool` does this and everything after it."""
        return self.inspect(
            session_id, "TOOL_CALL", tool_name=tool_name, args={} if args is None else args, **options
        )

    def check_tool_result(
        self,
        session_id: str,
        tool_name: str,
        result: Any,
        args: Mapping[str, Any] | None = None,
        **options: Unpack[CheckOptions],
    ) -> InspectResult:
        """Check what a tool returned before the model sees it (TOOL_RESULT). ``args``: what the tool ran with."""
        return self.inspect(session_id, "TOOL_RESULT", tool_name=tool_name, result=result, args=args, **options)

    def check_tool_definitions(
        self, session_id: str, tools: Sequence[Mapping[str, Any]], **options: Unpack[CheckOptions]
    ) -> InspectResult:
        """Check your agent's tools (TOOL_DEFINITIONS, at most 200 at a time).

        Each tool is ``{name, description, inputSchema, server?}``. :meth:`tools_to_offer` does it for you and gives
        back the tools the model may have.
        """
        return self.inspect(session_id, "TOOL_DEFINITIONS", tools=tools, **options)

    def check_voice(
        self,
        session_id: str,
        audio: bytes | str,
        *,
        audio_format: AudioFormat = "pcm16_16k",
        **options: Unpack[CheckOptions],
    ) -> InspectResult:
        """Check caller audio for a cloned or synthetic voice (VOICE)."""
        return self.inspect(session_id, "VOICE", audio_b64=audio, audio_format=audio_format, **options)

    def tools_to_offer(
        self,
        session_id: str,
        tools: Sequence[AnyTool],
        *,
        on_verdict: Callable[[InspectResult, Phase], object] | None = None,
        **options: Unpack[CheckOptions],
    ) -> list[AnyTool]:
        """The tools the model may have: ``tools`` without the ones the agent's settings withhold.

        Call it each time before you give the model its tools. The list is only sent when it is new for the
        conversation, when it changed, or when the agent's settings did. Each tool is
        ``{name, description, inputSchema, server?}``, and you get your own objects back. ``on_verdict`` sees the verdict
        and the phase of each list that is really sent.

        It raises when the list can't be checked. Unless your own fail setting may decide
        (:func:`~autessa.firewall.fail_mode_applies`), offer no tools.
        """
        return run_flow(self._steps.tools_to_offer(session_id, tools, on_verdict, options))

    def handle_challenge(
        self,
        challenge: ChallengeSource,
        answer: str,
        *,
        spoken: bool = False,
        method: ChallengeMethod | None = None,
    ) -> ChallengeResult:
        """Answer a challenge: send the person's answer to verify and say whether it passed.

        You need it when the answer comes in another request than the question:
        keep ``result.challenge.challenge_id`` with the chat, call this with
        what the person typed, then let the agent make the same call again.
        Within one request, :meth:`run_tool` and :meth:`check_with_verification`
        do all of it.

        After it passed, always check the step again and do what the new result
        says: it can still be stopped.

        The answer is a secret. It goes only to the verify call: it is not
        returned, stored or logged here, and it must never be added to the
        model's messages, your chat history or your logs. For "never mind",
        don't call this: a wrong answer counts
        (:func:`~autessa.firewall.is_never_mind` recognizes it).

        Args:
            challenge: The result that asks to verify (or its raw dict), its
                ``challenge``, or the challenge ID.
            answer: What the person typed or said.
            spoken: True when the answer was spoken and transcribed (a voice
                agent); it is then also sent as ``transcript``.
            method: Which of the challenge's ``methods`` the answer is for.
                Default: the server tries the challenge's methods.

        Raises:
            TypeError: ``answer`` isn't a string (nothing is sent).
            ValueError: There is no challenge ID to answer (nothing is sent).
        """
        fields = _verify_fields(challenge, answer, spoken, method)
        try:
            res = self.challenge.verify(**fields)
        except NotFoundError:
            return _challenge_result(None, fields["challenge_id"])
        return _challenge_result(res, fields["challenge_id"])

    def check_with_verification(
        self,
        check: Callable[[], InspectResult],
        ask: AskToVerify | None = None,
        *,
        can_change_args: bool = False,
        conversation_id: str | None = None,
        subject_id: str | None = None,
        tool_name: str | None = None,
        voice: bool = False,
    ) -> VerifiedCheck:
        """Run a check, and when it waits for the person to verify, ask them and run it again.

        It asks again after a wrong answer until they are locked out, and once more when another method is needed. The
        server's last answer decides::

            checked = firewall.check_with_verification(
                lambda: firewall.check_tool_call(cid, "refund", args, subject_id=user.id),
                ask=lambda q: ask_masked(q.prompt), conversation_id=cid, subject_id=user.id, tool_name="refund",
            )
            if checked.decision.proceed: ...

        Args:
            check: Runs the check. It is called again after each answer that changes anything.
            ask: Asks the person, and returns a text, a :class:`VerifyAnswer`, or None for never mind. It runs in a
                thread of its own, so that waiting for it can end. Without it a step that waits for them is stopped.
            can_change_args: You run the tool with the decision's ``args`` when it has them.
            conversation_id, subject_id: Two steps of one conversation then never ask at the same time.
            tool_name: For the question: the tool that waits.
            voice: The person speaks their answers.

        Raises:
            AutessaError: Code ``STEP_STILL_HELD`` for any failure once the step was held.
                :func:`~autessa.firewall.fail_mode_applies` is False for it.
        """

        def checked() -> Flow[InspectResult]:
            verdict: InspectResult = yield check
            return verdict

        options = AskOptions(ask, conversation_id, subject_id, tool_name, voice)
        return run_flow(self._steps.check_with_verification(checked, options, can_change_args))

    def run_tool(
        self,
        conversation_id: str,
        name: str,
        args: Mapping[str, Any] | None,
        run: Callable[[dict[str, Any]], Any],
        *,
        ask: AskToVerify | None = None,
        fail_open: bool = False,
        on_verdict: Callable[[InspectResult, Phase], object] | None = None,
        checked: VerifiedCheck | None = None,
        **options: Unpack[CheckOptions],
    ) -> ToolRun:
        """One tool call from start to end.

        It checks the call, asks the person to verify when the firewall wants that, runs the tool with the arguments it
        may have, and checks what it returned::

            r = firewall.run_tool(cid, "refund", args, lambda a: refund(**a), subject_id=user.id, ask=ask)
            messages.append(tool_message(call_id, r.result if r.ok else r.text))

        * The tool gets its arguments from the firewall. When something was taken out of them, ``r.args`` has what it
          ran with.
        * A result that goes over a limit waits in this process, for an hour at most. The person verifies, and it is
          handed out without running the tool again: at once when ``ask`` is set, else when the model makes the same
          call again. After a restart the same call runs the tool again.
        * Nothing is raised for a check that failed: the model gets a text, and ``r.error`` has the reason. What
          ``run`` raises is passed on. If the model reads that error's text, check it as a result first.

        Args:
            conversation_id: Your own conversation id.
            name: The tool's name.
            args: What the model wants to call it with.
            run: Runs the tool. It gets the arguments to use as one dict, which can differ from ``args``. Never use
                your own copy.
            ask: Asks the person to verify (see :meth:`check_with_verification`). Without it the model is told to, and
                the call can be made again after they have.
            fail_open: True: go on without a check when Autessa can't be reached or doesn't answer in time. It never
                applies to a call or a result that was already held, to a refusal, nor to a caller who gave up (a
                cancelled task, or your own TimeoutError raised during the check).
            on_verdict: Sees every verdict and its phase, for your logs.
            checked: What :meth:`check_with_verification` returned for this same call, with the same ``args`` and
                ``can_change_args=True``. The call isn't checked again, also when it was stopped. For code that has to
                check a call before it joins the history.
            **options: See :class:`CheckOptions`.
        """
        return run_flow(
            self._steps.run_tool(conversation_id, name, args, run, ask, fail_open, on_verdict, checked, options)
        )

    def run_autessa_tool(
        self,
        conversation_id: str,
        name: str,
        input: Mapping[str, Any] | None = None,
        *,
        subject_id: str | None = None,
        firewall_id: str | None = None,
        ask: AskToVerify | None = None,
        voice: bool = False,
        timeout: float = AUTESSA_TOOL_TIMEOUT,
    ) -> ToolRun:
        """Run one of Autessa's own tools for this external agent.

        That is a company tool, a table or Drive search, a text or an email. The agent's settings apply on Autessa's
        side: what they stop doesn't run, and a result that waits is kept there::

            email = {"to": to, "subject": subject, "body": body}
            r = firewall.run_autessa_tool(cid, "send_email", email, subject_id=user.id, ask=ask)

        Don't send the same call to :meth:`check_tool_call` as well. The tool isn't tried again after a timeout,
        because it may have run.
        """
        return run_flow(
            self._steps.run_autessa_tool(
                conversation_id, name, input, subject_id, firewall_id, ask, voice, timeout
            )
        )

    def voice_upload_link(self) -> AudioUploadLinkResponse:
        """A link to PUT a recording to (``required_headers`` say how). Then call ``voice_score(s3_uri=...)``."""
        return AudioUploadLinkResponse.model_validate(
            self._request("POST", "/clients/aaf/voice/generate-audio-upload-link", json={})
        )

    def voice_score(
        self,
        audio: bytes | str | None = None,
        *,
        audio_format: AudioFormat | None = None,
        s3_uri: str | None = None,
    ) -> FirewallVoiceScoreResponse:
        """Score audio (bytes, base64 text, or the ``s3_uri`` of an upload) for a synthetic voice."""
        body = build_body(FirewallVoiceScoreRequest, audio_b64=_b64(audio), audio_format=audio_format, s3_uri=s3_uri)
        return FirewallVoiceScoreResponse.model_validate(self._request("POST", "/clients/aaf/voice/score", json=body))

    def events(
        self, *, since: datetime | str | None = None, limit: int | None = None, firewall_id: str | None = None
    ) -> list[FirewallEvent]:
        """Recent alerts, newest first (default: the last 24 hours).

        ``firewall_id``: only this external agent's. Left out: every agent's.
        """
        body = build_body(FirewallEventsRequest, since=_iso(since), limit=limit, firewall_id=firewall_id)
        data = self._request("POST", "/clients/aaf/events", json=body)
        return list(FirewallEventsResponse.model_validate(data).events or [])

    def disclosures(self, subject_id: str, *, firewall_id: str | None = None) -> FirewallDisclosuresResponse:
        """The agent's limits on sensitive records, and how many count towards each now for this person."""
        body = build_body(FirewallDisclosuresRequest, subject_id=subject_id, firewall_id=self._named(firewall_id))
        return FirewallDisclosuresResponse.model_validate(
            self._request("POST", "/clients/aaf/disclosures", json=body)
        )

    def dashboard(
        self,
        *,
        from_: datetime | str | None = None,
        to: datetime | str | None = None,
        source: str | None = None,
        firewall_id: str | None = None,
        api_key_id: str | None = None,
    ) -> FirewallDashboardResponse:
        """Totals of what the firewall checked and caught, for every agent unless you name one."""
        body = build_body(
            FirewallDashboardRequest, from_=_iso(from_), to=_iso(to), source=source, firewall_id=firewall_id,
            api_key_id=api_key_id,
        )
        return FirewallDashboardResponse.model_validate(self._request("POST", "/clients/aaf/dashboard", json=body))

    def word_of_day(self, *, agent_id: str | None = None) -> FirewallWordOfDayResponse:
        """Today's word of the day, for your staff. The key needs the ``AAF_WORD_OF_DAY`` permission."""
        body = build_body(FirewallWordOfDayRequest, agent_id=agent_id)
        return FirewallWordOfDayResponse.model_validate(self._request("POST", "/clients/aaf/word-of-day", json=body))


class AsyncFirewall(AsyncFeature):
    """Async version of :class:`Firewall`. Every method is a coroutine."""

    feature = "firewall"

    def __init__(
        self,
        api_key: str | None = None,
        *,
        firewall_id: str | None = None,
        timeout: float | None = None,
        session_secret: str | None = None,
        session_environment: Environment | None = None,
        **options: Any,
    ) -> None:
        if timeout is not None and options.get("client") is None:
            options["timeout"] = timeout
        super().__init__(api_key, **options)
        self.firewall_id = os.environ.get("AUTESSA_FIREWALL_ID") if firewall_id is None else firewall_id
        self._timeout: float = self._client.timeout if timeout is None else timeout
        self.sessions = AsyncFirewallSessions(self._request, session_secret, session_environment, self._timeout)
        self.waiting = AsyncWaitingResults()
        self.challenge = _AsyncChallenge(self)
        self.totp = _AsyncTotp(self)
        self.configs = _AsyncConfigs(self)
        self._steps = Steps(self, self.waiting, wait_in_task, asyncio.Lock, task_cancelled)
        self._held = HeldSteps()

    def _named(self, firewall_id: str | None) -> str:
        return _named(self.firewall_id if firewall_id is None else firewall_id)

    async def _in_session(
        self,
        url_path: str,
        body: dict[str, Any],
        *,
        timeout: float | None = None,
        max_attempts: int | None = None,
        sending: AbstractContextManager[None] = _NOTHING,
    ) -> Any:
        """Send ``body`` with its conversation id turned into a signed session id. An expired id is replaced once.

        All of it takes at most ``timeout`` seconds; the client's own when left out.
        ``sending`` is entered around each request with ``body``, not around the ones that start a session.
        """
        own, subject_id = body["sessionId"], body.get("subjectId")
        ends = time.monotonic() + (self._timeout if timeout is None else timeout)

        async def send(session_id: str) -> Any:
            with sending:
                left = _left(ends)
                return await self._request(
                    "POST", url_path, timeout=left, total_timeout=left, max_attempts=max_attempts,
                    **json_content({**body, "sessionId": session_id}),
                )

        session_id = await self.sessions.get(own, subject_id, timeout=_left(ends))
        try:
            return await send(session_id)
        except AutessaError as err:
            if err.code != "SESSION_EXPIRED" or is_signed_session_id(own):
                raise
        return await send(await self.sessions.renew(own, subject_id, session_id, timeout=_left(ends)))

    async def inspect(
        self,
        session_id: str,
        phase: Phase,
        *,
        text: str | None = None,
        subject_id: str | None = None,
        firewall_id: str | None = None,
        call_id: str | None = None,
        voice: bool | None = None,
        tool_name: str | None = None,
        tool_type: str | None = None,
        tool_server: str | None = None,
        args: Mapping[str, Any] | None = None,
        result: Any = None,
        tool_disclosure: Mapping[str, Any] | None = None,
        tool_gated: bool | None = None,
        audio_b64: bytes | str | None = None,
        audio_format: AudioFormat | None = None,
        origin: Mapping[str, Any] | None = None,
        caller_id_attestation: str | None = None,
        tools: Sequence[Mapping[str, Any]] | None = None,
    ) -> InspectResult:
        """Check one point of a turn (async). See :meth:`Firewall.inspect`."""
        body = _inspect_body(
            self._named(firewall_id), session_id, phase, args=args, result=result, tools=tools, audio_b64=audio_b64,
            text=text, subject_id=subject_id, call_id=call_id, voice=voice, tool_name=tool_name, tool_type=tool_type,
            tool_server=tool_server, tool_disclosure=tool_disclosure, tool_gated=tool_gated,
            audio_format=audio_format, origin=origin, caller_id_attestation=caller_id_attestation,
        )
        step = held_step(body)
        try:
            verdict = verdict_of(await self._in_session("/clients/aaf/inspect", body), phase)
        except asyncio.CancelledError as err:
            # The caller gave up. If that comes out as a timeout, it still says that the step was held.
            if step is not None and self._held.has(step):
                err.__cause__ = still_held(err)
            raise
        except AutessaError as err:
            if self._held.stops(step, err):
                raise still_held(err) from err
            raise
        self._held.learn(step, verdict)
        if verdict.config_version is not None:
            self._steps.configs[body["firewallId"]] = verdict.config_version
        return verdict

    async def check_input(self, session_id: str, text: str, **options: Unpack[CheckOptions]) -> InspectResult:
        """Check what the user said (USER_INPUT)."""
        return await self.inspect(session_id, "USER_INPUT", text=text, **options)

    async def check_output(self, session_id: str, text: str, **options: Unpack[CheckOptions]) -> InspectResult:
        """Check your agent's whole reply before the user sees it (FINAL_RESPONSE)."""
        return await self.inspect(session_id, "FINAL_RESPONSE", text=text, **options)

    async def check_tool_call(
        self,
        session_id: str,
        tool_name: str,
        args: Mapping[str, Any] | None = None,
        **options: Unpack[CheckOptions],
    ) -> InspectResult:
        """Check a tool call before it runs (TOOL_CALL). :meth:`run_tool` does this and everything after it."""
        return await self.inspect(
            session_id, "TOOL_CALL", tool_name=tool_name, args={} if args is None else args, **options
        )

    async def check_tool_result(
        self,
        session_id: str,
        tool_name: str,
        result: Any,
        args: Mapping[str, Any] | None = None,
        **options: Unpack[CheckOptions],
    ) -> InspectResult:
        """Check what a tool returned (TOOL_RESULT). ``args``: what the tool ran with."""
        return await self.inspect(
            session_id, "TOOL_RESULT", tool_name=tool_name, result=result, args=args, **options
        )

    async def check_tool_definitions(
        self, session_id: str, tools: Sequence[Mapping[str, Any]], **options: Unpack[CheckOptions]
    ) -> InspectResult:
        """Check your agent's tools (TOOL_DEFINITIONS, at most 200 at a time)."""
        return await self.inspect(session_id, "TOOL_DEFINITIONS", tools=tools, **options)

    async def check_voice(
        self,
        session_id: str,
        audio: bytes | str,
        *,
        audio_format: AudioFormat = "pcm16_16k",
        **options: Unpack[CheckOptions],
    ) -> InspectResult:
        """Check caller audio for a cloned or synthetic voice (VOICE)."""
        return await self.inspect(session_id, "VOICE", audio_b64=audio, audio_format=audio_format, **options)

    async def tools_to_offer(
        self,
        session_id: str,
        tools: Sequence[AnyTool],
        *,
        on_verdict: Callable[[InspectResult, Phase], object] | None = None,
        **options: Unpack[CheckOptions],
    ) -> list[AnyTool]:
        """The tools the model may have (async). See :meth:`Firewall.tools_to_offer`."""
        return await run_async(self._steps.tools_to_offer(session_id, tools, on_verdict, options))

    async def handle_challenge(
        self,
        challenge: ChallengeSource,
        answer: str,
        *,
        spoken: bool = False,
        method: ChallengeMethod | None = None,
    ) -> ChallengeResult:
        """Answer a challenge (async). See :meth:`Firewall.handle_challenge`.

        The answer goes only to the verify call. Never add it to the model's
        messages, your chat history or your logs.
        """
        fields = _verify_fields(challenge, answer, spoken, method)
        try:
            res = await self.challenge.verify(**fields)
        except NotFoundError:
            return _challenge_result(None, fields["challenge_id"])
        return _challenge_result(res, fields["challenge_id"])

    async def check_with_verification(
        self,
        check: Callable[[], Awaitable[InspectResult]],
        ask: AsyncAskToVerify | None = None,
        *,
        can_change_args: bool = False,
        conversation_id: str | None = None,
        subject_id: str | None = None,
        tool_name: str | None = None,
        voice: bool = False,
    ) -> VerifiedCheck:
        """Run a check, and when it waits for the person to verify, ask them and run it again (async).

        ``ask`` can be a coroutine function: it is cancelled when nobody waits for the answer any more. A plain one
        blocks the event loop while it runs. See :meth:`Firewall.check_with_verification`.
        """

        def checked() -> Flow[InspectResult]:
            verdict: InspectResult = yield check
            return verdict

        options = AskOptions(ask, conversation_id, subject_id, tool_name, voice)
        return await run_async(self._steps.check_with_verification(checked, options, can_change_args))

    async def run_tool(
        self,
        conversation_id: str,
        name: str,
        args: Mapping[str, Any] | None,
        run: Callable[[dict[str, Any]], Any],
        *,
        ask: AsyncAskToVerify | None = None,
        fail_open: bool = False,
        on_verdict: Callable[[InspectResult, Phase], object] | None = None,
        checked: VerifiedCheck | None = None,
        **options: Unpack[CheckOptions],
    ) -> ToolRun:
        """One tool call from start to end (async). ``run`` and ``ask`` can be coroutine functions.

        When the task is cancelled during a check, also by your own ``asyncio.wait_for``, the tool doesn't run. If it
        ran already, its result waits for the same call.

        See :meth:`Firewall.run_tool`.
        """
        return await run_async(
            self._steps.run_tool(conversation_id, name, args, run, ask, fail_open, on_verdict, checked, options)
        )

    async def run_autessa_tool(
        self,
        conversation_id: str,
        name: str,
        input: Mapping[str, Any] | None = None,
        *,
        subject_id: str | None = None,
        firewall_id: str | None = None,
        ask: AsyncAskToVerify | None = None,
        voice: bool = False,
        timeout: float = AUTESSA_TOOL_TIMEOUT,
    ) -> ToolRun:
        """Run one of Autessa's own tools for this external agent (async). See :meth:`Firewall.run_autessa_tool`."""
        return await run_async(
            self._steps.run_autessa_tool(
                conversation_id, name, input, subject_id, firewall_id, ask, voice, timeout
            )
        )

    async def voice_upload_link(self) -> AudioUploadLinkResponse:
        """A link to PUT a recording to (async). Then call ``voice_score(s3_uri=...)``."""
        return AudioUploadLinkResponse.model_validate(
            await self._request("POST", "/clients/aaf/voice/generate-audio-upload-link", json={})
        )

    async def voice_score(
        self,
        audio: bytes | str | None = None,
        *,
        audio_format: AudioFormat | None = None,
        s3_uri: str | None = None,
    ) -> FirewallVoiceScoreResponse:
        """Score audio for a synthetic voice (async)."""
        body = build_body(FirewallVoiceScoreRequest, audio_b64=_b64(audio), audio_format=audio_format, s3_uri=s3_uri)
        return FirewallVoiceScoreResponse.model_validate(
            await self._request("POST", "/clients/aaf/voice/score", json=body)
        )

    async def events(
        self, *, since: datetime | str | None = None, limit: int | None = None, firewall_id: str | None = None
    ) -> list[FirewallEvent]:
        """Recent alerts, newest first (async). ``firewall_id``: only this external agent's."""
        body = build_body(FirewallEventsRequest, since=_iso(since), limit=limit, firewall_id=firewall_id)
        data = await self._request("POST", "/clients/aaf/events", json=body)
        return list(FirewallEventsResponse.model_validate(data).events or [])

    async def disclosures(self, subject_id: str, *, firewall_id: str | None = None) -> FirewallDisclosuresResponse:
        """The agent's limits on sensitive records, and how many count for this person now (async)."""
        body = build_body(FirewallDisclosuresRequest, subject_id=subject_id, firewall_id=self._named(firewall_id))
        return FirewallDisclosuresResponse.model_validate(
            await self._request("POST", "/clients/aaf/disclosures", json=body)
        )

    async def dashboard(
        self,
        *,
        from_: datetime | str | None = None,
        to: datetime | str | None = None,
        source: str | None = None,
        firewall_id: str | None = None,
        api_key_id: str | None = None,
    ) -> FirewallDashboardResponse:
        """Totals of what the firewall checked and caught, for every agent unless you name one (async)."""
        body = build_body(
            FirewallDashboardRequest, from_=_iso(from_), to=_iso(to), source=source, firewall_id=firewall_id,
            api_key_id=api_key_id,
        )
        return FirewallDashboardResponse.model_validate(
            await self._request("POST", "/clients/aaf/dashboard", json=body)
        )

    async def word_of_day(self, *, agent_id: str | None = None) -> FirewallWordOfDayResponse:
        """Today's word of the day (async)."""
        body = build_body(FirewallWordOfDayRequest, agent_id=agent_id)
        return FirewallWordOfDayResponse.model_validate(
            await self._request("POST", "/clients/aaf/word-of-day", json=body)
        )
