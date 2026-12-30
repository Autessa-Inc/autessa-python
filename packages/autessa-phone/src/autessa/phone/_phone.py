# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Phone numbers for Autessa agents, or for your own agent."""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator, Mapping, Sequence
from typing import Any, Literal

from autessa.core import AsyncFeature, NotFoundError, SyncFeature, build_body, path
from autessa.core.models import (
    ExternalAgentRouting,
    PhoneNumber,
    PhonePurchaseRequest,
    PhoneRouting,
    PhoneSearchRequest,
    PhoneSearchResponse,
)
from autessa.core.pagination import CURSOR

__all__ = ["Phone", "AsyncPhone", "external_agent_routing", "agent_routing"]

Mode = Literal["AUDIO", "TEXT"]
Capability = Literal["VOICE", "SMS"]


def external_agent_routing(
    url: str,
    mode: Mode = "AUDIO",
    *,
    auth_secret_name: str | None = None,
    voice: str | None = None,
    greeting: str | None = None,
    firewall_id: str | None = None,
    redact_after_call: bool | None = None,
) -> dict[str, Any]:
    """Routing that sends calls to your own agent's websocket (``wss://``).

    Args:
        url: Your websocket. Autessa connects to it for each call.
        mode: ``AUDIO`` (you get raw audio) or ``TEXT`` (Autessa does speech
            to text, text to speech and turn-taking; you get text).
        auth_secret_name: The name of an Autessa Secret. Its value is sent in
            the first message's ``auth`` field so you can check the caller is Autessa.
        firewall_id: Which external agent answers this number. Its firewall
            config then checks the caller's voice, their caller ID and, in
            TEXT mode, whether they press the agent. Send the ``callId`` your
            agent gets when a call starts with every step you check.
        redact_after_call: Redact the call recording with SecurePass after the call.
    """
    if not url.startswith("wss://"):
        raise ValueError("url must start with wss://")
    ext = build_body(
        ExternalAgentRouting,
        url=url,
        mode=mode,
        auth_secret_name=auth_secret_name,
        voice=voice,
        greeting=greeting,
        firewall_id=firewall_id,
        redact_after_call=redact_after_call,
    )
    return {"routingType": "EXTERNAL_AGENT", "externalAgent": ext}


def agent_routing(agent_id: str, *, voice: str | None = None, greeting: str | None = None) -> dict[str, Any]:
    """Routing that sends calls to an Autessa agent."""
    return build_body(PhoneRouting, routing_type="AGENT", agent_id=agent_id, voice=voice, greeting=greeting)


def _routing(
    agent_id: str | None, external_agent: Mapping[str, Any] | str | None, voice: str | None, greeting: str | None
) -> dict[str, Any]:
    if (agent_id is None) == (external_agent is None):
        raise ValueError("Pass exactly one of agent_id= or external_agent=.")
    if agent_id is not None:
        return agent_routing(agent_id, voice=voice, greeting=greeting)
    if isinstance(external_agent, str):
        routing = external_agent_routing(external_agent, voice=voice, greeting=greeting)
    elif "routingType" in external_agent:  # type: ignore[operator]
        routing = dict(external_agent)  # type: ignore[arg-type]
    else:
        ext = dict(external_agent)  # type: ignore[arg-type]
        routing = external_agent_routing(
            ext.pop("url"), ext.pop("mode", "AUDIO"), voice=ext.pop("voice", voice),
            greeting=ext.pop("greeting", greeting), **ext,
        )
    return routing


def _search_body(country: str, area_code: str | None, contains: str | None, capabilities: Sequence[str] | None, limit: int | None) -> dict[str, Any]:
    return build_body(
        PhoneSearchRequest,
        country=country,
        area_code=area_code,
        contains=contains,
        capabilities=list(capabilities) if capabilities is not None else None,
        limit=limit,
    )


def _first_available(found: PhoneSearchResponse, area_code: str | None) -> str:
    for option in found.available or []:
        if option.phone_number:
            return option.phone_number
    where = f" in area code {area_code}" if area_code else ""
    raise NotFoundError(f"No numbers are available{where}. Try another area code.", status=404, code="NO_NUMBERS")


class Phone(SyncFeature):
    """Get a phone number and route it to an Autessa agent or your own agent.

    Example::

        from autessa.phone import Phone

        phone = Phone()
        number = phone.setup_assistant(external_agent="wss://agent.example.com/call", area_code="415")
        print("Call", number.phone_number)
    """

    feature = "phone"

    def list_numbers(self, *, page_size: int | None = None, limit: int | None = None) -> Iterator[PhoneNumber]:
        """Every number your company holds."""
        for raw in self._client.paginate(
            "GET", "/clients/phone/numbers", style=CURSOR, page_size=page_size, limit=limit, feature=self.feature
        ):
            yield PhoneNumber.model_validate(raw)

    def search_numbers(
        self,
        *,
        country: str = "US",
        area_code: str | None = None,
        contains: str | None = None,
        capabilities: Sequence[Capability] | None = ("VOICE",),
        limit: int | None = 10,
    ) -> PhoneSearchResponse:
        """Numbers you can buy."""
        body = _search_body(country, area_code, contains, capabilities, limit)
        return PhoneSearchResponse.model_validate(self._request("POST", "/clients/phone/numbers/search", json=body))

    def purchase_number(self, phone_number: str, *, routing: Mapping[str, Any] | None = None) -> PhoneNumber:
        """Buy a number. The key needs the ``PHONE_MANAGE`` permission (company admin)."""
        body = build_body(PhonePurchaseRequest, phone_number=phone_number, routing=dict(routing) if routing else None)
        return PhoneNumber.model_validate(self._request("POST", "/clients/phone/numbers/purchase", json=body))

    def set_routing(self, number_id: str, routing: Mapping[str, Any]) -> PhoneNumber:
        """Change where a number's calls go (see :func:`agent_routing` and :func:`external_agent_routing`)."""
        body = build_body(PhoneRouting, **{k: v for k, v in dict(routing).items()})
        return PhoneNumber.model_validate(
            self._request("POST", path("/clients/phone/numbers/{n}/routing", n=number_id), json=body)
        )

    def setup_assistant(
        self,
        *,
        agent_id: str | None = None,
        external_agent: Mapping[str, Any] | str | None = None,
        area_code: str | None = None,
        country: str = "US",
        voice: str | None = None,
        greeting: str | None = None,
    ) -> PhoneNumber:
        """Buy a number and route it, in one call.

        Args:
            agent_id: Send calls to this Autessa agent, or
            external_agent: send them to your own agent: a ``wss://`` URL, or
                a dict like ``{"url": ..., "mode": "TEXT", "firewall_id": "fw_..."}``.
            area_code: The area code you want (any if left out).
        """
        routing = _routing(agent_id, external_agent, voice, greeting)
        found = self.search_numbers(country=country, area_code=area_code, limit=5)
        return self.purchase_number(_first_available(found, area_code), routing=routing)

    def connect_external_agent(self, number_id: str, url: str, mode: Mode = "AUDIO", **options: Any) -> PhoneNumber:
        """Route a number you already have to your own agent's websocket.

        ``options`` are those of :func:`external_agent_routing` (``firewall_id``,
        ``redact_after_call``, ``auth_secret_name``, ``voice``, ``greeting``).
        """
        return self.set_routing(number_id, external_agent_routing(url, mode, **options))


class AsyncPhone(AsyncFeature):
    """Async version of :class:`Phone`."""

    feature = "phone"

    async def list_numbers(self, *, page_size: int | None = None, limit: int | None = None) -> AsyncIterator[PhoneNumber]:
        """Every number your company holds (async iterator)."""
        async for raw in self._client.paginate(
            "GET", "/clients/phone/numbers", style=CURSOR, page_size=page_size, limit=limit, feature=self.feature
        ):
            yield PhoneNumber.model_validate(raw)

    async def search_numbers(
        self,
        *,
        country: str = "US",
        area_code: str | None = None,
        contains: str | None = None,
        capabilities: Sequence[Capability] | None = ("VOICE",),
        limit: int | None = 10,
    ) -> PhoneSearchResponse:
        """Numbers you can buy (async)."""
        body = _search_body(country, area_code, contains, capabilities, limit)
        return PhoneSearchResponse.model_validate(
            await self._request("POST", "/clients/phone/numbers/search", json=body)
        )

    async def purchase_number(self, phone_number: str, *, routing: Mapping[str, Any] | None = None) -> PhoneNumber:
        """Buy a number (async)."""
        body = build_body(PhonePurchaseRequest, phone_number=phone_number, routing=dict(routing) if routing else None)
        return PhoneNumber.model_validate(await self._request("POST", "/clients/phone/numbers/purchase", json=body))

    async def set_routing(self, number_id: str, routing: Mapping[str, Any]) -> PhoneNumber:
        """Change where a number's calls go (async)."""
        body = build_body(PhoneRouting, **dict(routing))
        return PhoneNumber.model_validate(
            await self._request("POST", path("/clients/phone/numbers/{n}/routing", n=number_id), json=body)
        )

    async def setup_assistant(
        self,
        *,
        agent_id: str | None = None,
        external_agent: Mapping[str, Any] | str | None = None,
        area_code: str | None = None,
        country: str = "US",
        voice: str | None = None,
        greeting: str | None = None,
    ) -> PhoneNumber:
        """Buy a number and route it (async)."""
        routing = _routing(agent_id, external_agent, voice, greeting)
        found = await self.search_numbers(country=country, area_code=area_code, limit=5)
        return await self.purchase_number(_first_available(found, area_code), routing=routing)

    async def connect_external_agent(self, number_id: str, url: str, mode: Mode = "AUDIO", **options: Any) -> PhoneNumber:
        """Route a number to your own agent's websocket (async)."""
        return await self.set_routing(number_id, external_agent_routing(url, mode, **options))
