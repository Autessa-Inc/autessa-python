# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""The firewall's answer to one check."""

from __future__ import annotations

import copy
import logging
import threading
from collections.abc import Mapping, Sequence
from typing import Any, TypeVar

import pydantic
from pydantic import BaseModel, Field, PrivateAttr, ValidatorFunctionWrapHandler, field_validator

from autessa.core import AutessaError
from autessa.core.models import FirewallInspectResponse, FirewallInstruction

from ._decision import Decision, decide, stops

M = TypeVar("M", bound=BaseModel)


class InspectResult(FirewallInspectResponse):
    """What the firewall answered to one check.

    :meth:`decide` says what to do, so you never compare actions::

        d = firewall.check_input(conversation_id, text).decide()
        if not d.proceed:
            return d.reply

    Or use one property per case:

    * :attr:`allowed`: go on.
    * :attr:`needs_challenge`: the person has to verify first, then check again.
    * :attr:`needs_approval`: an admin must approve this first.
    * :attr:`blocked`: it must not go ahead as it is, and there is nothing to wait for.

    A field this version doesn't know is kept (``model_extra``).
    """

    action: str | None = None
    """In the words of the agent's firewall config: ``ALLOW``, ``MONITOR``, ``REDACT``, ``VERIFY_FIRST`` or ``BLOCK``.

    A newer server can send one this version doesn't know. It stops the step, as a BLOCK does.
    """
    event_id: str | None = Field(None, alias="eventId")
    """The recorded event, when one was recorded. When :attr:`needs_approval`, it is the approval ID."""
    warnings: list[str] | None = None
    """Advice about this request, as plain sentences for your logs.

    Sent when a check that is on can't work with what was sent (for example limits for each person with no
    ``subject_id``). None when there is none. The decision is not affected. The client also logs each distinct warning
    once per process on the ``autessa.firewall`` logger, at WARNING level.
    """
    redacted_text: str | None = Field(None, alias="redactedText")
    """The checked text with the personal data the firewall recognizes masked; None when nothing was.

    It is only advice, and there whatever the agent's settings are. Never put it in place of a message or a tool's
    result. A reply that has to change comes as the decision's ``reply``.
    """

    _phase: str | None = PrivateAttr(default=None)

    @field_validator("enforced", mode="before")
    @classmethod
    def _enforced_as_sent(cls, value: Any) -> Any:
        """Only a real ``false`` means that nothing is stopped, never a text or a number that looks like one."""
        return value if isinstance(value, bool) else None

    @field_validator("config_version", mode="before")
    @classmethod
    def _version_as_sent(cls, value: Any) -> Any:
        return value if isinstance(value, int) and not isinstance(value, bool) else None

    @field_validator("instructions", mode="wrap")
    @classmethod
    def _instructions_as_sent(cls, value: Any, read: ValidatorFunctionWrapHandler) -> Any:
        """A list that can't be read stays as it was sent: ``decide`` then stops the step. Without it, it wouldn't."""
        if value is None or not isinstance(value, (list, tuple)):
            return value
        try:
            return read(value)
        except pydantic.ValidationError:
            return [i.model_dump(by_alias=True) if isinstance(i, FirewallInstruction) else i for i in value]

    @field_validator("withheld_tools", mode="before")
    @classmethod
    def _names_only(cls, value: Any) -> Any:
        return [t for t in value if isinstance(t, str) and t] if isinstance(value, (list, tuple)) else None

    @field_validator("warnings", mode="before")
    @classmethod
    def _warnings_as_text(cls, value: Any) -> Any:
        """Advisory only, so a shape this client doesn't know never fails the whole check."""
        if value is None:
            return None
        if isinstance(value, str):
            return [value]
        if not isinstance(value, (list, tuple)):
            return None
        kept: list[str] = []
        for entry in value:
            if isinstance(entry, str):
                kept.append(entry)
            elif isinstance(entry, Mapping) and isinstance(entry.get("message"), str):
                kept.append(entry["message"])
        return kept

    @field_validator("safe_reply", "redacted_text", mode="before")
    @classmethod
    def _empty_is_none(cls, value: Any) -> Any:
        return value or None

    def decide(
        self, *, can_verify: bool = False, can_approve: bool = False, can_change_args: bool = False
    ) -> Decision:
        """What to do with this step. Say what you can do; the rest is handled as a BLOCK.

        See :func:`autessa.firewall.decide`.
        """
        return decide(self, can_verify=can_verify, can_approve=can_approve, can_change_args=can_change_args)

    @property
    def _waits_for(self) -> str | None:
        hold = self.decide(can_verify=True, can_approve=True).hold
        return hold.kind if hold is not None else None

    @property
    def allowed(self) -> bool:
        """True when nothing needs to stop or change: ``not`` :attr:`stops`."""
        return not self.stops

    @property
    def blocked(self) -> bool:
        """True when this must not go ahead as it is, and there is nothing to wait for."""
        return self.stops and self._waits_for is None

    @property
    def needs_challenge(self) -> bool:
        """True when the person has to verify first (see :attr:`challenge`)."""
        return self._waits_for == "VERIFY"

    @property
    def needs_approval(self) -> bool:
        """True when an admin must approve this before it goes ahead."""
        return self._waits_for == "APPROVE"

    @property
    def stops(self) -> bool:
        """True when this must not go ahead as it is. See :func:`autessa.firewall.stops`."""
        return stops(self)

    def reply_or(self, default: str) -> str:
        """:attr:`safe_reply` when the server sent one, else ``default``."""
        return self.safe_reply or default

    @property
    def finding_kinds(self) -> list[str]:
        """The ``kind`` of each finding (for example ``HIDDEN_INSTRUCTIONS``), else its ``code``."""
        return [str(f.kind or f.code) for f in self.findings or [] if f.kind or f.code]


def read_known(model: type[M], data: Any) -> M:
    """``data`` as ``model``, without the parts that can't be read as what they should be.

    So a field that changes its shape on the server never turns every check into an error. What decides about a step
    has validators of its own, which keep it or make it stop.
    """
    copied = False
    while True:
        try:
            return model.model_validate(data)
        except pydantic.ValidationError as err:
            if not copied:
                data, copied = copy.deepcopy(data), True
            # From the last one to the first, so that taking one out of a list doesn't move the others.
            if not any([_drop(data, e["loc"]) for e in reversed(err.errors())]):
                raise


def _drop(data: Any, loc: Sequence[int | str]) -> bool:
    """Take out what ``loc`` points at, or the closest thing around it that is there."""
    found: tuple[Any, int | str] | None = None
    at = data
    for step in loc:
        if isinstance(at, dict) and step in at:
            found = at, step
        elif isinstance(at, list) and isinstance(step, int) and step < len(at):
            found = at, step
        else:
            break
        at = at[step]
    if found is None:
        return False
    del found[0][found[1]]
    return True


_log = logging.getLogger("autessa.firewall")
#: What was already logged in this process. The server's warnings are a few fixed sentences; the cap is a backstop.
_logged: set[str] = set()
_logged_lock = threading.Lock()
_MAX_LOGGED = 100


def log_once(message: str) -> None:
    """Log each distinct message once per process, as a warning. Never fails the call."""
    with _logged_lock:
        if message in _logged or len(_logged) >= _MAX_LOGGED:
            return
        _logged.add(message)
    try:
        _log.warning("%s", message)
    except Exception:  # noqa: BLE001 - a broken log handler must not break a check
        pass


def bad_response(why: str) -> AutessaError:
    return AutessaError(
        f"The firewall's response {why}, so it can't be trusted. Check AUTESSA_BASE_URL and any proxy in between.",
        status=200,
        code="BAD_RESPONSE",
    )


def verdict_of(data: Any, phase: str) -> InspectResult:
    """Read an inspect answer. Anything that can't be read as a verdict raises, so it never counts as allowed."""
    if not isinstance(data, Mapping):
        raise bad_response("was not a JSON object")
    if data.get("errors"):
        raise bad_response("carried errors")
    if not isinstance(data.get("action"), str) or not data["action"]:
        raise bad_response("had no action")
    try:
        result = read_known(InspectResult, data)
    except pydantic.ValidationError:
        raise bad_response("could not be read") from None
    result._phase = phase  # so stops and decide() can tell a tool call apart
    for warning in result.warnings or []:
        if warning:
            log_once(f"Firewall inspect warning: {warning}")
    return result
