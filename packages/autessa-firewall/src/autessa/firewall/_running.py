# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""A step from start to end: tool calls, tool lists and verifying, for the sync and the async client alike."""

from __future__ import annotations

import asyncio
import copy
import threading
from collections import OrderedDict
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal, TypedDict, TypeVar

from autessa.core import AutessaError, ValidationError, path, to_json_value
from autessa.core.models import FIREWALL_ACTION_TEXTS, FirewallCantVerify, FirewallChallenge

from ._decision import UNCHECKED_CALL, UNCHECKED_RESULT, Decision, decide, fail_mode_applies
from ._flow import Flow
from ._result import InspectResult, bad_response, log_once, read_known
from ._verification import AskOptions, Settled, Turns, VerificationOutcome, ask_until_settled, message_of, still_held
from ._waiting import WaitingCall, _Results, canonical_json

T = TypeVar("T")

#: Where in a turn the check runs.
Phase = Literal["USER_INPUT", "TOOL_CALL", "TOOL_RESULT", "FINAL_RESPONSE", "VOICE", "TOOL_DEFINITIONS"]

#: The server takes at most this many tools at a time.
MAX_TOOLS_PER_CHECK = 200
#: Conversations whose tool list is remembered. One that is forgotten is only sent again.
MAX_LISTS = 1000

_TOOL_BLOCKED = FIREWALL_ACTION_TEXTS["toolBlocked"]
_RESULT_REMOVED = FIREWALL_ACTION_TEXTS["resultRemoved"]
#: What the model reads when a result has to wait for the person to verify, and can't be kept until then.
RESULT_NOT_KEPT = (
    "The tool ran, but its result was held back, and it is too large, or too many results wait already, to keep it "
    "until the person verifies. Ask for fewer records at a time."
)
_DECLINED = (
    "Not done: this needs the person to verify who they are, and they chose not to. Don't make the same call again "
    "unless they ask for it."
)
_MAY_HAVE_RUN = (
    "No answer came back, so it isn't known whether this was done. Don't do it again or try another way. Tell the "
    "person."
)
#: The reasons a person can't verify that don't pass by themselves.
_NOBODY_CAN = frozenset({"NO_SUBJECT", "NO_METHOD"})


class CheckOptions(TypedDict, total=False):
    """More about a step, for every ``check_*`` call. Send these whenever you have them."""

    subject_id: str | None
    """Your own id for the signed-in person. Take it from your server's sign-in, never from the browser or the model:
    Autessa can't check that it is the right person. The same one for the whole conversation. Without it nobody can
    verify, and limits for each person can't count."""
    firewall_id: str | None
    """Which external agent this is, when it isn't the client's own."""
    call_id: str | None
    """On a phone call to an Autessa number: the one your agent got when the call started. Without it, what was heard
    on the call can't hold a tool, and a message is charged twice."""
    voice: bool | None
    """True when the person speaks their answers. A verification is then worded for it."""
    origin: Mapping[str, Any] | None
    """Where the person is: ``{"ip": ..., "country": ..., "userAgent": ...}``."""
    tool_server: str | None
    """The MCP server the tool is on, by the same name in the tool list, its calls and its results. Leave it out for a
    tool of your own app."""
    tool_type: str | None
    """What kind of tool it is, such as ``SEND_EMAIL``."""
    tool_gated: bool | None
    """True when the tool needs a verified person. It can add protection, never remove it."""
    tool_disclosure: Mapping[str, Any] | None
    """Whether the tool returns sensitive records, and how to count them. It can add protection, never remove it."""
    caller_id_attestation: str | None
    """Twilio's ``StirVerstat`` for a phone caller."""


@dataclass(frozen=True)
class VerifiedCheck:
    """A step after asking the person, if it had to. The decision is made from the server's last answer."""

    verdict: InspectResult
    decision: Decision
    verification: VerificationOutcome | None = None
    """How asking ended. None when nobody was asked."""
    until: str | None = None
    """``LOCKED_OUT``: when the person can try again (an ISO time), when the server said so."""


@dataclass(frozen=True)
class ToolRun:
    """What came of one tool call."""

    ok: bool
    """True: give the model ``result``. False: give it ``text``."""
    args: dict[str, Any]
    """The arguments that count for this call. Keep them in the conversation's history instead of the ones the model
    sent."""
    ran: bool
    """Whether the tool ran just now. False too when a result that waited was handed out. With an ``error`` from
    ``run_autessa_tool``, True means that it may have."""
    waits: bool = False
    """The tool ran and its result waits. The same call, made again, asks for it without running the tool again."""
    result: Any = None
    """What the tool returned. Set only when ``ok``."""
    text: str | None = None
    """What the model reads instead. Set only when not ``ok``."""
    verification: VerificationOutcome | None = None
    """How asking the person ended, when they were asked."""
    cant_verify: FirewallCantVerify | None = None
    """The person has to verify and can't: why (``code``, ``message``), and ``until`` when they are locked out."""
    error: Exception | None = None
    """The check failed. With ``fail_open`` the tool may have run all the same."""
    is_error: bool = False
    """``run_autessa_tool``: the tool ran, and ``result`` is the error it reported."""


@dataclass
class _List:
    """A tool list that was checked."""

    of: str
    config: int | None
    withheld: list[str] | None
    """As ``server/name``; None = offer none."""


@dataclass(frozen=True)
class _Asked:
    verification: VerificationOutcome | None = None
    cant_verify: FirewallCantVerify | None = None


def _why(check: VerifiedCheck, before: _Asked = _Asked()) -> _Asked:
    return _Asked(check.verification or before.verification, check.verdict.cant_verify)


def tool_defs(tools: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """The definitions as they are sent. ``input_schema`` and ``parameters`` are other names for ``inputSchema``."""
    defs = []
    for t in tools:
        d: dict[str, Any] = {"name": t["name"]}
        if t.get("description") is not None:
            d["description"] = t["description"]
        schema = t.get("inputSchema", t.get("input_schema", t.get("parameters")))
        if schema is not None:
            d["inputSchema"] = schema
        if t.get("server"):
            d["server"] = t["server"]
        defs.append(d)
    return defs


@dataclass
class Steps:
    """The flows of one client.

    Args:
        firewall: The :class:`Firewall` or :class:`AsyncFirewall`: its own ``check_*`` calls are what a flow yields.
        waiting: Its results that wait.
        wait_for_answer: Asks the person, and stops waiting after a while.
        new_lock: Makes a lock of the client's kind.
        gave_up: Whether the caller doesn't want this any more.
    """

    firewall: Any
    waiting: _Results
    wait_for_answer: Callable[..., Any]
    new_lock: Callable[[], Any]
    gave_up: Callable[[], Any]
    #: The version of each agent's config, as the last answer had it.
    configs: dict[str, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self._asking = Turns(self.new_lock)
        self._listing = Turns(self.new_lock)
        #: The tool lists that were checked, by conversation, the least recently used first.
        self._lists: OrderedDict[tuple[str, str, str], _List] = OrderedDict()
        self._lists_guard = threading.Lock()

    # -- verifying --------------------------------------------------------

    def check_with_verification(
        self, check: Callable[[], Flow[InspectResult]], options: AskOptions, can_change_args: bool
    ) -> Flow[VerifiedCheck]:
        def holds(v: InspectResult) -> FirewallChallenge | None:
            hold = decide(v, can_verify=True, can_change_args=can_change_args).hold
            if hold is None or hold.kind != "VERIFY":
                return None
            return (v.challenge or FirewallChallenge.model_validate({})).model_copy(update={"challenge_id": hold.id})

        settled = yield from self._settle(check, holds, options)
        decision = decide(settled.answer, can_change_args=can_change_args)
        return VerifiedCheck(settled.answer, decision, settled.verification, settled.until)

    def _settle(
        self, check: Callable[[], Flow[T]], holds: Callable[[T], FirewallChallenge | None], options: AskOptions
    ) -> Flow[Settled[T]]:
        """The first answer, or the last one after asking the person."""
        first = yield from check()
        if options.ask is None or holds(first) is None:
            return Settled(first)
        conversation = object() if options.conversation_id is None else options.conversation_id

        def ask(waited: bool) -> Flow[Settled[T]]:
            # The person may just have verified for the step before this one.
            held = (yield from check()) if waited else first
            return (
                yield from ask_until_settled(
                    held, check, holds, self.firewall.handle_challenge, self.wait_for_answer, options
                )
            )

        try:
            return (yield from self._asking.take((conversation, options.subject_id or ""), ask))
        except asyncio.CancelledError as err:
            # The caller gave up. If that comes out as a timeout, it still says that the step was held.
            err.__cause__ = still_held(err)
            raise
        except Exception as err:
            raise still_held(err) from err

    # -- running a tool ---------------------------------------------------

    def run_tool(
        self,
        conversation_id: str,
        name: str,
        args: Mapping[str, Any] | None,
        run: Callable[[dict[str, Any]], Any],
        ask: Callable[..., Any] | None,
        fail_open: bool,
        on_verdict: Callable[[InspectResult, Phase], Any] | None,
        already: VerifiedCheck | None,
        about: CheckOptions,
    ) -> Flow[ToolRun]:
        fw = self.firewall
        asking = AskOptions(ask, conversation_id, about.get("subject_id"), name, about.get("voice") is True)

        def seen(phase: Phase, check: Callable[[], Any]) -> Flow[InspectResult]:
            verdict: InspectResult = yield check
            if on_verdict is not None:
                yield lambda: on_verdict(verdict, phase)
            return verdict

        sent = dict(args or {})
        allowed = sent
        error: Exception | None = None
        asked = _Asked()
        try:
            call = already or (
                yield from self.check_with_verification(
                    lambda: seen("TOOL_CALL", lambda: fw.check_tool_call(conversation_id, name, sent, **about)),
                    asking,
                    can_change_args=True,
                )
            )
            if not call.decision.proceed:
                why = _why(call)
                return ToolRun(
                    ok=False, args=sent, ran=False,
                    text=_text(call.verification, call.decision.tool_result, _TOOL_BLOCKED),
                    verification=why.verification, cant_verify=why.cant_verify,
                )
            if call.decision.args is not None:
                allowed = call.decision.args
            asked = _Asked(call.verification)
        except Exception as err:  # noqa: BLE001 - whatever went wrong, the tool wasn't cleared to run
            error = err
            if not (yield from self._may_fail_open(fail_open, err)):
                log_once(f"the call of {name} couldn't be checked, so it didn't run: {message_of(err)}")
                return ToolRun(ok=False, args=sent, ran=False, text=UNCHECKED_CALL, error=err)
            log_once(f"Autessa couldn't be reached, and tools run without a check (fail_open): {message_of(err)}")

        # As they are now: the tool may change the dict it gets.
        ran_with = copy.deepcopy(allowed)
        waiting = WaitingCall(
            conversation_id=conversation_id,
            subject_id=about.get("subject_id"),
            firewall_id=self.firewall_id(about),
            tool_server=about.get("tool_server"),
            tool_name=name,
            args=ran_with,
        )

        def give_out(result: Any, ran: bool) -> Flow[ToolRun]:
            def keep() -> bool:
                return not ran or self.waiting.keep(waiting, result)

            try:
                return (yield from checked(result, ran, keep))
            except BaseException:
                # The caller gave up, such as a cancelled task. The result waits, so the tool isn't run again for it.
                keep()
                raise

        def checked(result: Any, ran: bool, keep: Callable[[], bool]) -> Flow[ToolRun]:
            try:
                out = yield from self.check_with_verification(
                    lambda: seen(
                        "TOOL_RESULT",
                        lambda: fw.check_tool_result(conversation_id, name, result, args=ran_with, **about),
                    ),
                    asking,
                    can_change_args=False,
                )
            except Exception as err:  # noqa: BLE001 - whatever went wrong, the result wasn't cleared
                if ran and (yield from self._may_fail_open(fail_open, err)):
                    log_once(
                        "Autessa couldn't be reached, and results are used without a check (fail_open): "
                        f"{message_of(err)}"
                    )
                    return ToolRun(
                        ok=True, args=ran_with, ran=ran, result=result, verification=asked.verification, error=err
                    )
                log_once(f"the result of {name} couldn't be checked, so it was held back: {message_of(err)}")
                return ToolRun(
                    ok=False, args=ran_with, ran=ran, waits=keep(), text=UNCHECKED_RESULT,
                    verification=asked.verification, error=err,
                )
            why = _why(out, asked)
            if out.decision.proceed:
                return ToolRun(
                    ok=True, args=ran_with, ran=ran, result=result, verification=why.verification,
                    cant_verify=why.cant_verify, error=error,
                )
            text = _text(out.verification, out.decision.tool_result, _RESULT_REMOVED)
            # Somebody can still verify for it. Any other result that was stopped isn't kept.
            code = why.cant_verify.code if why.cant_verify is not None else None
            later = out.verdict.action == "VERIFY_FIRST" and code not in _NOBODY_CAN
            kept = keep() if later or not ran else False
            if later and not kept:
                text = RESULT_NOT_KEPT
            return ToolRun(
                ok=False, args=ran_with, ran=ran, waits=kept, text=text, verification=why.verification,
                cant_verify=why.cant_verify,
            )

        def ask_again(result: Any) -> Flow[tuple[bool, ToolRun]]:
            out = yield from give_out(result, ran=False)
            return out.ok, out

        before = yield from self.waiting._release(waiting, ask_again)
        if before is not None:
            return before.value
        result = yield lambda: run(allowed)
        return (yield from give_out(result, ran=True))

    def _may_fail_open(self, fail_open: bool, err: Exception) -> Flow[bool]:
        """Whether a step may go on without a check after ``err``.

        Never for a caller who gave up: they don't want the tool run, and that says nothing about whether Autessa can
        be reached. The client's own errors are all AutessaErrors, so a bare TimeoutError is the caller's too.
        """
        if not fail_open or not isinstance(err, AutessaError) or not fail_mode_applies(err):
            return False
        gave_up: bool = yield self.gave_up
        return not gave_up

    def firewall_id(self, about: Mapping[str, Any]) -> str | None:
        own: str | None = about.get("firewall_id")
        return self.firewall.firewall_id if own is None else own

    # -- tool lists -------------------------------------------------------

    def tools_to_offer(
        self,
        session_id: str,
        tools: Sequence[Mapping[str, Any]],
        on_verdict: Callable[[InspectResult, Phase], Any] | None,
        about: CheckOptions,
    ) -> Flow[list[Any]]:
        if not tools:
            return []
        firewall_id = self.firewall._named(about.get("firewall_id"))
        definitions = tool_defs(tools)
        key = (firewall_id, session_id, about.get("subject_id") or "")
        of = canonical_json(definitions)

        def look(waited: bool) -> Flow[_List]:
            with self._lists_guard:
                known = self._lists.pop(key, None)
            if known is None or known.of != of or known.config != self.configs.get(firewall_id):
                known = yield from self._checked_list(firewall_id, session_id, definitions, of, on_verdict, about)
            with self._lists_guard:
                self._lists[key] = known
                if len(self._lists) > MAX_LISTS:
                    self._lists.popitem(last=False)
            return known

        withheld = (yield from self._listing.take(key, look)).withheld
        if withheld is None:
            return []
        return [
            t
            for t in tools
            if t["name"] not in withheld
            and (f"{t['server']}/{t['name']}" if t.get("server") else t["name"]) not in withheld
        ]

    def _checked_list(
        self,
        firewall_id: str,
        session_id: str,
        tools: list[dict[str, Any]],
        of: str,
        on_verdict: Callable[[InspectResult, Phase], Any] | None,
        about: CheckOptions,
    ) -> Flow[_List]:
        """Check a whole list, in parts when it is long.

        It is remembered with the version of the settings that its first part was checked with: when they change
        halfway, the list is sent again the next time.
        """
        withheld: list[str] = []
        none = False
        config: int | None = None
        for start in range(0, len(tools), MAX_TOOLS_PER_CHECK):
            part = tools[start : start + MAX_TOOLS_PER_CHECK]
            verdict = yield lambda: self.firewall.check_tool_definitions(session_id, part, **about)
            if start == 0:
                config = self.configs.get(firewall_id) if verdict.config_version is None else verdict.config_version
            if on_verdict is not None:
                yield lambda: on_verdict(verdict, "TOOL_DEFINITIONS")
            d = decide(verdict, phase="TOOL_DEFINITIONS")
            withheld += d.withheld_tools
            none = none or not d.proceed
        return _List(of, config, None if none else withheld)

    # -- Autessa's own tools ----------------------------------------------

    def run_autessa_tool(
        self,
        conversation_id: str,
        name: str,
        input: Mapping[str, Any] | None,
        subject_id: str | None,
        firewall_id: str | None,
        ask: Callable[..., Any] | None,
        voice: bool,
        timeout: float,
    ) -> Flow[ToolRun]:
        fw = self.firewall
        args = dict(input or {})
        body: dict[str, Any] = {"sessionId": conversation_id, "firewallId": fw._named(firewall_id)}
        if subject_id:
            body["subjectId"] = subject_id
        if voice:
            body["voice"] = True
        url_path = path("/clients/agent-tools/{name}/invoke", name=name)
        request = _ToolRequest()
        last: Mapping[str, Any] = {}

        def invoke() -> Flow[Mapping[str, Any]]:
            nonlocal last
            sent = {**body, "input": to_json_value(args, "input")}
            # Never sent twice after no answer: it may have run.
            res = yield lambda: fw._in_session(
                url_path, sent, timeout=timeout, max_attempts=1, sending=request
            )
            if not isinstance(res, Mapping) or not ("output" in res or "isError" in res or _stopped(res) is not None):
                raise bad_response("had no output")
            request.open = False
            last = res
            return res

        def holds(res: Mapping[str, Any]) -> FirewallChallenge | None:
            stopped = _stopped(res)
            if stopped is None or stopped.get("action") != "VERIFY_FIRST":
                return None
            challenge = stopped.get("challenge")
            return read_known(FirewallChallenge, challenge) if isinstance(challenge, Mapping) else None

        try:
            settled = yield from self._settle(
                invoke, holds, AskOptions(ask, conversation_id, subject_id, name, voice)
            )
        except Exception as err:  # noqa: BLE001 - the model reads what is known about it
            log_once(f"{name} couldn't be run: {message_of(err)}")
            # The person couldn't be asked, or their answer not checked: the last answer says how far the tool got.
            if not request.open and (_stopped(last) or {}).get("phase") == "TOOL_RESULT":
                return ToolRun(
                    ok=False, args=_ran_with(last, args), ran=True, waits=True, text=UNCHECKED_RESULT, error=err
                )
            return ToolRun(
                ok=False, args=args, ran=request.open,
                text=_MAY_HAVE_RUN if request.open else _what_is_wrong(err) or UNCHECKED_CALL, error=err,
            )
        res = settled.answer
        args = _ran_with(res, args)
        output, stopped = res.get("output"), _stopped(res)
        if stopped is None:
            return ToolRun(
                ok=True, args=args, ran=True, result=output, verification=settled.verification,
                is_error=bool(res.get("isError")),
            )
        said = output.get("error") if isinstance(output, Mapping) else None
        afterwards = stopped.get("phase") == "TOOL_RESULT"
        why = stopped.get("cantVerify")
        cant_verify = read_known(FirewallCantVerify, why) if isinstance(why, Mapping) else None
        return ToolRun(
            ok=False,
            args=args,
            ran=afterwards,
            waits=afterwards
            and stopped.get("action") == "VERIFY_FIRST"
            and (cant_verify.code if cant_verify is not None else None) not in _NOBODY_CAN,
            text=said if isinstance(said, str) and said else _RESULT_REMOVED if afterwards else _TOOL_BLOCKED,
            verification=settled.verification,
            cant_verify=cant_verify,
        )


class _ToolRequest:
    """Around each request that runs a tool. ``open``: it has no answer, so nobody knows whether the tool ran."""

    def __init__(self) -> None:
        self.open = False

    def __enter__(self) -> None:
        self.open = True

    def __exit__(self, _type: object, err: BaseException | None, _traceback: object) -> None:
        # A refusal comes before the tool runs.
        if isinstance(err, AutessaError) and 400 <= err.status < 500 and err.status != 408:
            self.open = False


def _text(verification: VerificationOutcome | None, said: str | None, otherwise: str) -> str:
    """What the model reads about a step that was stopped."""
    return _DECLINED if verification == "DECLINED" else said or otherwise


def _what_is_wrong(err: Exception) -> str | None:
    """What the model reads when one of Autessa's tools refused its arguments, so that it can correct them."""
    if not isinstance(err, ValidationError) or err.code.startswith(("SESSION_", "CONVERSATION_", "FIREWALL_")):
        return None
    return f"Not done: {err.message.rstrip('. ')}. Correct the arguments and make the call again."


def _ran_with(res: Mapping[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    """The input an Autessa tool ran with: ``args``, unless something was taken out of them."""
    changed = res.get("changed")
    given = changed.get("input") if isinstance(changed, Mapping) else None
    return dict(given) if isinstance(given, Mapping) else args


def _stopped(res: Mapping[str, Any]) -> Mapping[str, Any] | None:
    """Why the call was stopped; None when it wasn't. Whatever is there counts, also when it can't be read."""
    stopped = res.get("stopped")
    if stopped is None or stopped is False:
        return None
    return stopped if isinstance(stopped, Mapping) else {}
