# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Talk to deployed Autessa agents over ``/clients/agents/*``."""

from __future__ import annotations

import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from pydantic import Field

from autessa.core import AsyncFeature, AutessaError, ConfigError, SyncFeature, ValidationError
from autessa.core.models import (
    AgentExecuteResponse,
    ClientGetConversationResponse,
    ClientGetConversationStatusResponse,
    ClientReviveConversationResponse,
    CreateAgentConversationResponse,
)

__all__ = [
    "Agents",
    "AsyncAgents",
    "AgentReply",
    "AgentError",
    "Conversation",
    "AsyncConversation",
    "Upload",
    "ConversationStatus",
    "OutputMode",
]

ConversationStatus = Literal["IN_PROGRESS", "CLOSED", "NOT_FOUND"]
UploadKind = Literal["FILE", "IMAGE", "AUDIO"]
OutputMode = Literal["TEXT", "AUDIO"]

#: The Content-Type each upload link expects, by file extension, when the link doesn't name one.
IMAGE_TYPES = {
    "png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "gif": "image/gif", "webp": "image/webp",
    "avif": "image/avif", "bmp": "image/bmp", "ico": "image/x-icon", "tiff": "image/tiff", "tif": "image/tiff",
    "heic": "image/heic", "heif": "image/heif",
}
FILE_TYPES = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "doc": "application/msword",
    "txt": "text/plain",
    "json": "application/json",
    "csv": "text/csv",
    "md": "text/markdown",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "xls": "application/vnd.ms-excel",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "ppt": "application/vnd.ms-powerpoint",
}
AUDIO_TYPE = "audio/wav"
_LINK_PATHS = {
    "FILE": "/clients/agents/generate-file-upload-link",
    "IMAGE": "/clients/agents/generate-image-upload-link",
    "AUDIO": "/clients/agents/generate-audio-upload-link",
}


class AgentError(AutessaError):
    """The agent answered, but with errors instead of a reply (``errors`` in the response)."""


class AgentReply(AgentExecuteResponse):
    """One agent turn. ``reply`` is the text of the agent's answer; ``output`` has every part."""

    conversation_id: str | None = Field(None, alias="conversationId")
    reply: str = ""


@dataclass(frozen=True)
class Upload:
    """A file uploaded for an agent. Pass it to ``send(..., attachments=[upload])``."""

    kind: UploadKind
    s3_uri: str
    mime_type: str
    file_name: str | None = None
    sample_rate: int | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def to_input(self) -> dict[str, Any]:
        """The multimodal input item the execute call takes."""
        item: dict[str, Any] = {"inputType": self.kind, "s3Uri": self.s3_uri, "mimeType": self.mime_type}
        if self.kind == "FILE" and self.file_name:
            item["fileName"] = self.file_name
        if self.kind == "AUDIO":
            fmt: dict[str, Any] = {"sampleSizeInBits": 16, "channels": 1, "signed": True, "bigEndian": False}
            if self.sample_rate:
                fmt["sampleRate"] = self.sample_rate
            item["audioFormat"] = fmt
        return item


def _check_errors(data: Any, what: str) -> None:
    errors = data.get("errors") if isinstance(data, Mapping) else None
    if errors:
        raise AgentError(f"{what}: {'; '.join(str(e) for e in errors)}", status=200, code="AGENT_ERROR",
                         details={"errors": list(errors)})


def _reply(data: Any, conversation_id: str) -> AgentReply:
    _check_errors(data, "The agent could not answer")
    reply = AgentReply.model_validate(data if isinstance(data, Mapping) else {})
    reply.conversation_id = reply.conversation_id or conversation_id
    reply.reply = "\n".join(o.content for o in reply.output or [] if o.output_type == "TEXT" and o.content)
    return reply


def _execute_body(
    agent_id: str,
    conversation_id: str,
    message: str | None,
    attachments: Sequence[Upload | Mapping[str, Any]] | None,
    prompt_variables: Mapping[str, str] | None,
    environment_variables: Mapping[str, str] | None = None,
    output_mode: OutputMode | None = None,
) -> dict[str, Any]:
    inputs: list[dict[str, Any]] = []
    if message and message.strip():
        inputs.append({"inputType": "TEXT", "content": message})
    for a in attachments or []:
        inputs.append(a.to_input() if isinstance(a, Upload) else dict(a))
    if not inputs:
        raise ValidationError("Give a message or an attachment.", code="INVALID_REQUEST")
    body: dict[str, Any] = {"agentId": agent_id, "conversationId": conversation_id, "input": inputs}
    if prompt_variables:
        body["promptTemplateVariables"] = dict(prompt_variables)
    if environment_variables:
        body["environmentVariables"] = dict(environment_variables)
    if output_mode:
        body["executionOutputMode"] = output_mode
    return body


def _create_body(agent_id: str, subject_id: str | None) -> dict[str, str]:
    return {"agentId": agent_id, **({"subjectId": subject_id} if subject_id else {})}


def _first_turn_env(external_id: str | None, metadata: Mapping[str, Any] | None) -> dict[str, str]:
    """Your own id and metadata, as the environment variables the agent's tools read."""
    env = {k: str(v).lower() if isinstance(v, bool) else str(v) for k, v in (metadata or {}).items()}
    if external_id is not None:
        env["externalId"] = external_id
    return env


def _conversation_id(data: Any) -> str:
    _check_errors(data, "Could not start a conversation")
    parsed = CreateAgentConversationResponse.model_validate(data if isinstance(data, Mapping) else {})
    if not parsed.conversation_id:
        raise AgentError("The server did not return a conversation id.", status=200, code="AGENT_ERROR")
    return parsed.conversation_id


def _read(source: str | os.PathLike[str] | bytes, file_name: str | None) -> tuple[bytes, str | None]:
    if isinstance(source, (bytes, bytearray)):
        return bytes(source), file_name
    p = Path(source)
    return p.read_bytes(), file_name or p.name


def _extension(file_name: str | None, extension: str | None) -> str | None:
    ext = extension or (file_name.rsplit(".", 1)[-1] if file_name and "." in file_name else None)
    return ext.lower().lstrip(".") if ext else None


def _upload_plan(kind: UploadKind, file_name: str | None, extension: str | None) -> tuple[dict[str, Any], str | None]:
    """The link request body, and the fallback Content-Type."""
    if kind == "AUDIO":
        return {}, AUDIO_TYPE
    ext = _extension(file_name, extension)
    table = IMAGE_TYPES if kind == "IMAGE" else FILE_TYPES
    if not ext or ext not in table:
        allowed = ", ".join(sorted(table))
        raise ValidationError(
            f"Give the {kind.lower()}'s file name or extension (one of {allowed}).", code="INVALID_REQUEST"
        )
    return {"fileExtension": ext}, table[ext]


def _link(data: Any, kind: UploadKind, fallback: str | None) -> tuple[str, str, str]:
    _check_errors(data, f"Could not get an upload link for the {kind.lower()}")
    link = data if isinstance(data, Mapping) else {}
    url, uri = link.get("uploadUrl"), link.get("s3Uri")
    if not url or not uri:
        raise AgentError("The server did not return an upload link.", status=200, code="AGENT_ERROR")
    return url, uri, link.get("mimeType") or fallback or "application/octet-stream"


class _Ids:
    """Remembers which agent each conversation belongs to (every agents call needs the agent id), and the
    variables to send with its first turn."""

    def __init__(self) -> None:
        self._by_conversation: dict[str, str] = {}
        self._first_turn: dict[str, dict[str, str]] = {}

    def remember(self, conversation_id: str, agent_id: str, env: dict[str, str] | None = None) -> None:
        self._by_conversation[conversation_id] = agent_id
        if env:
            self._first_turn[conversation_id] = env

    def env_for(self, conversation_id: str, given: Mapping[str, str] | None) -> dict[str, str]:
        return {**self._first_turn.get(conversation_id, {}), **(given or {})}

    def sent(self, conversation_id: str) -> None:
        self._first_turn.pop(conversation_id, None)

    def agent_for(self, conversation_id: str, agent_id: str | None) -> str:
        found = agent_id or self._by_conversation.get(conversation_id)
        if not found:
            raise ConfigError(
                f"Which agent is conversation {conversation_id} with? Pass agent_id=, or start it with this client.",
                code="AGENT_ID_REQUIRED",
            )
        self._by_conversation.setdefault(conversation_id, found)
        return found


class Agents(SyncFeature):
    """Talk to your deployed Autessa agents.

    The agent's own firewall runs on the server, on every turn.

    Example::

        from autessa.agents import Agents

        agents = Agents()
        first = agents.start("agt_7Qk2", "Where is order A1?")
        print(first.reply)
        print(agents.send(first.conversation_id, "And when will it arrive?").reply)
    """

    feature = "agents"

    def __init__(self, api_key: str | None = None, **options: Any) -> None:
        super().__init__(api_key, **options)
        self._ids = _Ids()

    def create(self, agent_id: str, *, external_id: str | None = None, metadata: Mapping[str, Any] | None = None,
               subject_id: str | None = None) -> str:
        """Open a conversation with no first message. Returns its id.

        ``external_id`` and ``metadata`` reach the agent's tools as environment variables
        (``externalId``, and one per metadata key) with the first message this client sends.

        ``subject_id`` is your own ID for the person who uses the agent, at most 200 characters. They then stay the same
        person in all their conversations: they can verify with the authenticator app they set up under this ID, and
        wrong answers, lockouts and limits for each person count for them. Without it, each conversation counts by
        itself. It can't change later in the conversation. Send it only from your own server, with an API key that isn't
        allowed on any website: anything else is refused (400).
        """
        data = self._request("POST", "/clients/agents/execute-create", json=_create_body(agent_id, subject_id))
        conversation_id = _conversation_id(data)
        self._ids.remember(conversation_id, agent_id, _first_turn_env(external_id, metadata))
        return conversation_id

    def start(
        self,
        agent_id: str,
        message: str,
        *,
        external_id: str | None = None,
        metadata: Mapping[str, Any] | None = None,
        attachments: Sequence[Upload | Mapping[str, Any]] | None = None,
        prompt_variables: Mapping[str, str] | None = None,
        environment_variables: Mapping[str, str] | None = None,
        output_mode: OutputMode | None = None,
        subject_id: str | None = None,
    ) -> AgentReply:
        """Start a conversation and send its first message. The reply carries ``conversation_id``.

        ``subject_id`` says who uses the agent, see :meth:`create`.
        """
        conversation_id = self.create(agent_id, external_id=external_id, metadata=metadata, subject_id=subject_id)
        return self.send(conversation_id, message, agent_id=agent_id, attachments=attachments,
                         prompt_variables=prompt_variables,
                         environment_variables=environment_variables, output_mode=output_mode)

    def send(
        self,
        conversation_id: str,
        message: str,
        *,
        agent_id: str | None = None,
        attachments: Sequence[Upload | Mapping[str, Any]] | None = None,
        prompt_variables: Mapping[str, str] | None = None,
        environment_variables: Mapping[str, str] | None = None,
        output_mode: OutputMode | None = None,
    ) -> AgentReply:
        """Send one message and wait for the agent's reply.

        ``agent_id`` is needed only for a conversation this client didn't start.
        ``prompt_variables`` fill the prompt's template variables and ``environment_variables``
        reach the agent's tools. ``output_mode`` is ``TEXT`` or ``AUDIO``.
        """
        agent = self._ids.agent_for(conversation_id, agent_id)
        env = self._ids.env_for(conversation_id, environment_variables)
        body = _execute_body(agent, conversation_id, message, attachments, prompt_variables, env, output_mode)
        reply = _reply(self._request("POST", "/clients/agents/execute", json=body), conversation_id)
        self._ids.sent(conversation_id)
        return reply

    def get(self, conversation_id: str, *, agent_id: str | None = None) -> ClientGetConversationResponse:
        """The conversation's details."""
        agent = self._ids.agent_for(conversation_id, agent_id)
        data = self._request("POST", "/clients/agents/conversation", json={"agentId": agent, "conversationId": conversation_id})
        _check_errors(data, "Could not read the conversation")
        return ClientGetConversationResponse.model_validate(data)

    def status(self, conversation_id: str, *, agent_id: str | None = None) -> ConversationStatus | None:
        """``IN_PROGRESS``, ``CLOSED`` or ``NOT_FOUND``."""
        agent = self._ids.agent_for(conversation_id, agent_id)
        body = {"agentId": agent, "conversationId": conversation_id}
        data = self._request("POST", "/clients/agents/conversation-status", json=body)
        _check_errors(data, "Could not read the conversation status")
        return ClientGetConversationStatusResponse.model_validate(data).status

    def close(self, conversation_id: str, *, agent_id: str | None = None) -> None:
        """End the conversation on the server."""
        agent = self._ids.agent_for(conversation_id, agent_id)
        data = self._request("POST", "/clients/agents/execute-close", json={"agentId": agent, "conversationId": conversation_id})
        _check_errors(data, "Could not close the conversation")

    def revive(self, conversation_id: str, *, agent_id: str | None = None) -> ClientReviveConversationResponse:
        """Reopen a closed conversation so it can take messages again."""
        agent = self._ids.agent_for(conversation_id, agent_id)
        data = self._request("POST", "/clients/agents/revive-conversation", json={"agentId": agent, "conversationId": conversation_id})
        _check_errors(data, "Could not revive the conversation")
        return ClientReviveConversationResponse.model_validate(data)

    def _upload(self, kind: UploadKind, agent_id: str, source: Any, file_name: str | None, extension: str | None,
                sample_rate: int | None = None) -> Upload:
        data, name = _read(source, file_name)
        body, fallback = _upload_plan(kind, name, extension)
        link = self._request("POST", _LINK_PATHS[kind], json=body, resource_id=agent_id)
        url, uri, mime = _link(link, kind, fallback)
        self._client.request("PUT", url, content=data, headers={"Content-Type": mime}, auth=False, raw=True,
                             feature=self.feature)
        return Upload(kind, uri, mime, file_name=name, sample_rate=sample_rate)

    def upload_file(self, agent_id: str, source: str | os.PathLike[str] | bytes, *, file_name: str | None = None,
                    extension: str | None = None) -> Upload:
        """Upload a document (pdf, docx, txt, csv, ...) for this agent. Bytes need ``file_name`` or ``extension``."""
        return self._upload("FILE", agent_id, source, file_name, extension)

    def upload_image(self, agent_id: str, source: str | os.PathLike[str] | bytes, *, file_name: str | None = None,
                     extension: str | None = None) -> Upload:
        """Upload an image (png, jpg, webp, ...) for this agent."""
        return self._upload("IMAGE", agent_id, source, file_name, extension)

    def upload_audio(self, agent_id: str, source: str | os.PathLike[str] | bytes, *, sample_rate: int | None = None) -> Upload:
        """Upload WAV audio (16-bit mono PCM) for this agent."""
        return self._upload("AUDIO", agent_id, source, None, None, sample_rate)

    def conversation(self, agent_id: str, *, external_id: str | None = None, metadata: Mapping[str, Any] | None = None,
                     subject_id: str | None = None) -> Conversation:
        """Open a conversation and get a small helper for it::

            with agents.conversation("agt_7Qk2") as c:
                print(c.send("Where is order A1?").reply)
        """
        conversation_id = self.create(agent_id, external_id=external_id, metadata=metadata, subject_id=subject_id)
        return Conversation(self, agent_id, conversation_id)


class AsyncAgents(AsyncFeature):
    """Async version of :class:`Agents`."""

    feature = "agents"

    def __init__(self, api_key: str | None = None, **options: Any) -> None:
        super().__init__(api_key, **options)
        self._ids = _Ids()

    async def create(self, agent_id: str, *, external_id: str | None = None,
                     metadata: Mapping[str, Any] | None = None, subject_id: str | None = None) -> str:
        """Open a conversation with no first message. Returns its id.

        ``external_id`` and ``metadata`` reach the agent's tools as environment variables
        (``externalId``, and one per metadata key) with the first message this client sends.

        ``subject_id`` says who uses the agent, see :meth:`Agents.create`.
        """
        data = await self._request("POST", "/clients/agents/execute-create",
                                   json=_create_body(agent_id, subject_id))
        conversation_id = _conversation_id(data)
        self._ids.remember(conversation_id, agent_id, _first_turn_env(external_id, metadata))
        return conversation_id

    async def start(
        self,
        agent_id: str,
        message: str,
        *,
        external_id: str | None = None,
        metadata: Mapping[str, Any] | None = None,
        attachments: Sequence[Upload | Mapping[str, Any]] | None = None,
        prompt_variables: Mapping[str, str] | None = None,
        environment_variables: Mapping[str, str] | None = None,
        output_mode: OutputMode | None = None,
        subject_id: str | None = None,
    ) -> AgentReply:
        """Start a conversation and send its first message. ``subject_id`` says who uses the agent."""
        conversation_id = await self.create(agent_id, external_id=external_id, metadata=metadata, subject_id=subject_id)
        return await self.send(conversation_id, message, agent_id=agent_id, attachments=attachments,
                               prompt_variables=prompt_variables,
                               environment_variables=environment_variables, output_mode=output_mode)

    async def send(
        self,
        conversation_id: str,
        message: str,
        *,
        agent_id: str | None = None,
        attachments: Sequence[Upload | Mapping[str, Any]] | None = None,
        prompt_variables: Mapping[str, str] | None = None,
        environment_variables: Mapping[str, str] | None = None,
        output_mode: OutputMode | None = None,
    ) -> AgentReply:
        """Send one message and wait for the agent's reply."""
        agent = self._ids.agent_for(conversation_id, agent_id)
        env = self._ids.env_for(conversation_id, environment_variables)
        body = _execute_body(agent, conversation_id, message, attachments, prompt_variables, env, output_mode)
        reply = _reply(await self._request("POST", "/clients/agents/execute", json=body), conversation_id)
        self._ids.sent(conversation_id)
        return reply

    async def get(self, conversation_id: str, *, agent_id: str | None = None) -> ClientGetConversationResponse:
        """The conversation's details."""
        agent = self._ids.agent_for(conversation_id, agent_id)
        data = await self._request("POST", "/clients/agents/conversation",
                                   json={"agentId": agent, "conversationId": conversation_id})
        _check_errors(data, "Could not read the conversation")
        return ClientGetConversationResponse.model_validate(data)

    async def status(self, conversation_id: str, *, agent_id: str | None = None) -> ConversationStatus | None:
        """``IN_PROGRESS``, ``CLOSED`` or ``NOT_FOUND``."""
        agent = self._ids.agent_for(conversation_id, agent_id)
        data = await self._request("POST", "/clients/agents/conversation-status",
                                   json={"agentId": agent, "conversationId": conversation_id})
        _check_errors(data, "Could not read the conversation status")
        return ClientGetConversationStatusResponse.model_validate(data).status

    async def close(self, conversation_id: str, *, agent_id: str | None = None) -> None:
        """End the conversation on the server."""
        agent = self._ids.agent_for(conversation_id, agent_id)
        data = await self._request("POST", "/clients/agents/execute-close",
                                   json={"agentId": agent, "conversationId": conversation_id})
        _check_errors(data, "Could not close the conversation")

    async def revive(self, conversation_id: str, *, agent_id: str | None = None) -> ClientReviveConversationResponse:
        """Reopen a closed conversation."""
        agent = self._ids.agent_for(conversation_id, agent_id)
        data = await self._request("POST", "/clients/agents/revive-conversation",
                                   json={"agentId": agent, "conversationId": conversation_id})
        _check_errors(data, "Could not revive the conversation")
        return ClientReviveConversationResponse.model_validate(data)

    async def _upload(self, kind: UploadKind, agent_id: str, source: Any, file_name: str | None,
                      extension: str | None, sample_rate: int | None = None) -> Upload:
        data, name = _read(source, file_name)
        body, fallback = _upload_plan(kind, name, extension)
        link = await self._request("POST", _LINK_PATHS[kind], json=body, resource_id=agent_id)
        url, uri, mime = _link(link, kind, fallback)
        await self._client.request("PUT", url, content=data, headers={"Content-Type": mime}, auth=False, raw=True,
                                   feature=self.feature)
        return Upload(kind, uri, mime, file_name=name, sample_rate=sample_rate)

    async def upload_file(self, agent_id: str, source: str | os.PathLike[str] | bytes, *,
                          file_name: str | None = None, extension: str | None = None) -> Upload:
        """Upload a document for this agent."""
        return await self._upload("FILE", agent_id, source, file_name, extension)

    async def upload_image(self, agent_id: str, source: str | os.PathLike[str] | bytes, *,
                           file_name: str | None = None, extension: str | None = None) -> Upload:
        """Upload an image for this agent."""
        return await self._upload("IMAGE", agent_id, source, file_name, extension)

    async def upload_audio(self, agent_id: str, source: str | os.PathLike[str] | bytes, *,
                           sample_rate: int | None = None) -> Upload:
        """Upload WAV audio for this agent."""
        return await self._upload("AUDIO", agent_id, source, None, None, sample_rate)

    async def conversation(self, agent_id: str, *, external_id: str | None = None,
                           metadata: Mapping[str, Any] | None = None,
                           subject_id: str | None = None) -> AsyncConversation:
        """Open a conversation and get a small helper for it."""
        conversation_id = await self.create(agent_id, external_id=external_id, metadata=metadata, subject_id=subject_id)
        return AsyncConversation(self, agent_id, conversation_id)


class Conversation:
    """One conversation with one agent. Closing it (or leaving a ``with`` block) ends it on the server."""

    def __init__(self, agents: Agents, agent_id: str, conversation_id: str) -> None:
        self.agents, self.agent_id, self.id = agents, agent_id, conversation_id

    def send(self, message: str, *, attachments: Sequence[Upload | Mapping[str, Any]] | None = None,
             prompt_variables: Mapping[str, str] | None = None,
             environment_variables: Mapping[str, str] | None = None,
             output_mode: OutputMode | None = None) -> AgentReply:
        return self.agents.send(self.id, message, agent_id=self.agent_id, attachments=attachments,
                                prompt_variables=prompt_variables,
                                environment_variables=environment_variables, output_mode=output_mode)

    def get(self) -> ClientGetConversationResponse:
        return self.agents.get(self.id, agent_id=self.agent_id)

    def status(self) -> ConversationStatus | None:
        return self.agents.status(self.id, agent_id=self.agent_id)

    def revive(self) -> ClientReviveConversationResponse:
        return self.agents.revive(self.id, agent_id=self.agent_id)

    def close(self) -> None:
        self.agents.close(self.id, agent_id=self.agent_id)

    def __enter__(self) -> Conversation:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


class AsyncConversation:
    """Async version of :class:`Conversation`."""

    def __init__(self, agents: AsyncAgents, agent_id: str, conversation_id: str) -> None:
        self.agents, self.agent_id, self.id = agents, agent_id, conversation_id

    async def send(self, message: str, *, attachments: Sequence[Upload | Mapping[str, Any]] | None = None,
                   prompt_variables: Mapping[str, str] | None = None,
                   environment_variables: Mapping[str, str] | None = None,
                   output_mode: OutputMode | None = None) -> AgentReply:
        return await self.agents.send(self.id, message, agent_id=self.agent_id, attachments=attachments,
                                      prompt_variables=prompt_variables,
                                      environment_variables=environment_variables, output_mode=output_mode)

    async def get(self) -> ClientGetConversationResponse:
        return await self.agents.get(self.id, agent_id=self.agent_id)

    async def status(self) -> ConversationStatus | None:
        return await self.agents.status(self.id, agent_id=self.agent_id)

    async def revive(self) -> ClientReviveConversationResponse:
        return await self.agents.revive(self.id, agent_id=self.agent_id)

    async def close(self) -> None:
        await self.agents.close(self.id, agent_id=self.agent_id)

    async def __aenter__(self) -> AsyncConversation:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.close()
