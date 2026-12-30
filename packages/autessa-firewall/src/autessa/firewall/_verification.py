# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Asking the person to verify, and asking again."""

from __future__ import annotations

import asyncio
import contextvars
import inspect
import queue
import re
import threading
import time
from collections.abc import Awaitable, Callable, Hashable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Generic, Literal, TypeVar, Union

from autessa.core import AutessaError
from autessa.core.models import FirewallChallenge

from ._decision import STEP_STILL_HELD
from ._flow import Flow

T = TypeVar("T")

#: A way to verify in your own app, as named in Company Firewall Settings.
ChallengeMethod = Literal["AUTHENTICATOR_CODE", "WORD_OF_THE_DAY", "PASSPHRASE"]

#: How asking ended. ``PASSED``: they verified, and the step was checked again. ``DECLINED``: never mind. ``EXPIRED``:
#: nobody answered in time. ``LOCKED_OUT``: too many wrong answers. None of them says whether the step may go ahead.
VerificationOutcome = Literal["PASSED", "DECLINED", "EXPIRED", "LOCKED_OUT"]


@dataclass(frozen=True)
class VerifyQuestion:
    """What to ask the person."""

    challenge_id: str
    prompt: str | None = None
    """What to show or say to them."""
    methods: list[str] = field(default_factory=list)
    """How they may answer: ``AUTHENTICATOR_CODE``, ``WORD_OF_THE_DAY``, ``PASSPHRASE``."""
    attempts_left: int | None = None
    """Wrong answers they can still give before they are locked out."""
    expires_at: str | None = None
    """When it can't be answered any more (an ISO time). The client stops waiting then."""
    again: Literal["WRONG_ANSWER", "CODE_ALREADY_USED", "EXPIRED", "ANOTHER_METHOD"] | None = None
    """Set when this isn't the first question: the last answer was wrong, was an authenticator code that had been used
    before (``prompt`` then says to wait for the next one), came too late, or one more method is needed."""
    tool_name: str | None = None
    """The tool that waits for it, when it is about one."""
    signal: threading.Event = field(default_factory=threading.Event, repr=False, compare=False)
    """Set when nobody waits for the answer any more: close your dialog then."""


@dataclass(frozen=True)
class VerifyAnswer:
    """What the person answered, when a plain text doesn't say enough.

    Send the digits from a phone's keypad as ``VerifyAnswer("123456", spoken=False)``.
    """

    answer: str = field(repr=False)
    spoken: bool | None = None
    """Whether they said it. Left out: as the check's ``voice`` says."""
    method: ChallengeMethod | None = None


#: What ``ask`` returns: a text, a :class:`VerifyAnswer`, or None for "never mind". For None nothing is sent, and it
#: doesn't count as a wrong answer.
Answer = Union[str, VerifyAnswer, None]

#: Asks the person, outside the conversation: a masked field, a separate voice turn or the keypad. What they answer is a
#: secret, so never put it in the model's messages, the chat history or your logs.
AskToVerify = Callable[[VerifyQuestion], Answer]
#: The same for the async client, where it may be a coroutine.
AsyncAskToVerify = Callable[[VerifyQuestion], Union[Answer, Awaitable[Answer]]]


@dataclass(frozen=True)
class ChallengeResult:
    """What :meth:`Firewall.handle_challenge` found. It never includes the answer."""

    passed: bool
    """The answer was accepted. Run the original request again (the same ``check_*`` call, with the same conversation
    id) and do what the new result says. Never skip that second check: passing the challenge doesn't by itself allow
    the step."""
    status: str
    """``PASSED``, ``FAILED``, ``LOCKED``, ``PENDING`` or ``EXPIRED``. One this version doesn't know means that they
    didn't pass."""
    locked: bool
    """Too many wrong answers: the person can't verify with this agent until ``until``. Don't ask again."""
    expired: bool
    """It couldn't be answered any more. Check the step again for a new challenge."""
    attempts_left: int | None
    """Wrong answers left before the person is locked out, when the server counts them."""
    until: str | None
    """When a lockout ends (an ISO time)."""
    challenge_id: str
    """The challenge that was answered."""
    reason: str | None = None
    """With ``FAILED``: ``CODE_ALREADY_USED`` when the authenticator code was right but used before. Have them wait for
    the next one."""


#: Said before the question when they gave an authenticator code that was used before.
_CODE_USED = "That code was already used. Wait for the next one."

_NEVER_MIND = frozenset(
    {"never mind", "nevermind", "cancel", "cancel it", "cancel that", "forget it", "skip it", "skip this"}
)


def is_never_mind(answer: str) -> bool:
    """True when an answer to a verification only says never mind, in English. Nothing should be sent for it."""
    return re.sub(r"[^a-z0-9]+", " ", answer.lower()).strip() in _NEVER_MIND


#: A question is open for at least and at most this long (seconds), so a clock that is off neither skips it nor waits
#: forever.
MIN_WAIT = 60.0
MAX_WAIT = 10 * 60.0
#: Far above what a server lets anybody try. Past it, the step stays held.
MAX_QUESTIONS = 25


class _Nobody:
    """Nobody answered in time. Not a text, so no answer can be mistaken for it."""


NOBODY = _Nobody()


@dataclass(frozen=True)
class AskOptions:
    """How to ask about one step."""

    ask: Callable[[VerifyQuestion], Any] | None = None
    conversation_id: str | None = None
    subject_id: str | None = None
    tool_name: str | None = None
    voice: bool = False


@dataclass(frozen=True)
class Settled(Generic[T]):
    """How a held step came out."""

    answer: T
    """The server's last answer."""
    verification: VerificationOutcome | None = None
    until: str | None = None
    """``LOCKED_OUT``: when the person can try again."""


def _wait_for(challenge: FirewallChallenge) -> float:
    try:
        ends = datetime.fromisoformat(str(challenge.expires_at).replace("Z", "+00:00"))
        if ends.tzinfo is None:
            ends = ends.replace(tzinfo=timezone.utc)
        return min(MAX_WAIT, max(MIN_WAIT, ends.timestamp() - time.time()))
    except (ValueError, OverflowError, OSError):
        return MAX_WAIT


def ask_until_settled(
    first: T,
    again: Callable[[], Flow[T]],
    holds: Callable[[T], FirewallChallenge | None],
    handle: Callable[..., Any],
    wait_for_answer: Callable[..., Any],
    options: AskOptions,
) -> Flow[Settled[T]]:
    """Ask the person about a held step, and have it checked again after each answer that changes anything.

    It ends when the server no longer waits for them, or when they stop. The server's last answer decides, never this
    loop.

    Args:
        first: The answer that holds the step.
        again: Checks the same step again.
        holds: The challenge an answer waits for; None when it waits for none.
        handle: ``handle_challenge``.
        wait_for_answer: :func:`wait_in_thread` or :func:`wait_in_task`.
    """
    answer = first
    verification: VerificationOutcome | None = None
    why: Literal["WRONG_ANSWER", "CODE_ALREADY_USED", "EXPIRED", "ANOTHER_METHOD"] | None = None
    left: int | None = None
    for _ in range(MAX_QUESTIONS):
        challenge = holds(answer)
        if challenge is None or not challenge.challenge_id:
            return Settled(answer, verification)
        if why not in ("WRONG_ANSWER", "CODE_ALREADY_USED"):
            left = challenge.attempts_left
        question = VerifyQuestion(
            challenge_id=challenge.challenge_id,
            prompt=" ".join(filter(None, [_CODE_USED if why == "CODE_ALREADY_USED" else None, challenge.prompt])) or None,
            methods=list(challenge.methods or []),
            attempts_left=left,
            expires_at=challenge.expires_at or None,
            again=why,
            tool_name=options.tool_name,
        )
        wait = _wait_for(challenge)
        said = yield lambda: wait_for_answer(options.ask, question, wait)
        if said is NOBODY:
            return Settled(answer, "EXPIRED")
        given = VerifyAnswer(said) if isinstance(said, str) else said
        if given is None:
            return Settled(answer, "DECLINED")
        if not isinstance(given, VerifyAnswer) or not isinstance(given.answer, str):
            raise TypeError("ask must return a text, a VerifyAnswer, or None for never mind.")
        if not given.answer.strip() or is_never_mind(given.answer):
            return Settled(answer, "DECLINED")
        spoken = options.voice if given.spoken is None else given.spoken
        result: ChallengeResult = yield lambda: handle(
            question.challenge_id, given.answer, spoken=spoken, method=given.method
        )
        if result.status == "FAILED":
            why = "CODE_ALREADY_USED" if result.reason == "CODE_ALREADY_USED" else "WRONG_ANSWER"
            left = result.attempts_left
            continue
        answer = yield from again()
        if result.locked:
            return Settled(answer, "LOCKED_OUT", result.until)
        if result.passed:
            verification = "PASSED"
        why = "ANOTHER_METHOD" if result.passed else "EXPIRED" if result.expired else None
    return Settled(answer, "DECLINED")


def wait_in_thread(ask: Callable[[VerifyQuestion], Any], question: VerifyQuestion, wait: float) -> Any:
    """What ``ask`` returns, or :data:`NOBODY` after ``wait`` seconds.

    ``ask`` runs in a thread of its own (with the caller's context variables), because nothing else can stop waiting
    for it.
    """
    came: queue.SimpleQueue[tuple[Any, BaseException | None]] = queue.SimpleQueue()
    context = contextvars.copy_context()

    def work() -> None:
        try:
            came.put((context.run(ask, question), None))
        except BaseException as err:  # noqa: BLE001 - raised again below, where somebody waits
            came.put((None, err))

    threading.Thread(target=work, name="autessa-verify", daemon=True).start()
    ends = time.monotonic() + wait
    try:
        while True:
            try:
                # In short waits, so that Ctrl+C works on Windows too.
                said, err = came.get(timeout=max(0.0, min(0.5, ends - time.monotonic())))
            except queue.Empty:
                if time.monotonic() >= ends:
                    return NOBODY
                continue
            if err is not None:
                raise err
            return said
    finally:
        question.signal.set()


async def wait_in_task(ask: Callable[[VerifyQuestion], Any], question: VerifyQuestion, wait: float) -> Any:
    """What ``ask`` returns, or :data:`NOBODY` after ``wait`` seconds. A coroutine is then cancelled."""
    try:
        said = ask(question)
        if not inspect.isawaitable(said):
            return said
        task = asyncio.ensure_future(said)
        try:
            done, _ = await asyncio.wait({task}, timeout=wait)
            if not done:
                return NOBODY
            if task.cancelled():
                raise RuntimeError("the question was cancelled")
            return task.result()
        finally:
            if not task.done():
                task.add_done_callback(lambda t: t.cancelled() or t.exception())
                task.cancel()
    finally:
        question.signal.set()


async def task_cancelled() -> bool:
    """Whether somebody cancelled this task. A cancellation that hasn't arrived yet is raised here."""
    await asyncio.sleep(0)
    task = asyncio.current_task()
    cancelling = getattr(task, "cancelling", None)  # Python 3.11 and later
    return cancelling is not None and cancelling() > 0


def message_of(err: BaseException) -> str:
    return err.message if isinstance(err, AutessaError) else str(err) or type(err).__name__


def still_held(err: BaseException) -> AutessaError:
    """The error for a held step that couldn't be verified or checked again. No fail setting lets the step go ahead."""
    if isinstance(err, AutessaError) and err.code == STEP_STILL_HELD:
        return err
    message = message_of(err)
    return AutessaError(
        f"The person has to verify first, and that couldn't be finished, so the step stays stopped. ({message})",
        status=err.status if isinstance(err, AutessaError) else 0,
        code=STEP_STILL_HELD,
    )


class _Turn:
    def __init__(self, lock: Any) -> None:
        self.lock = lock
        self.users = 0


class Turns:
    """One at a time for each key: calls that wait side by side are answered by one verification."""

    def __init__(self, new_lock: Callable[[], Any]) -> None:
        self._new_lock = new_lock
        self._guard = threading.Lock()
        self._turns: dict[Hashable, _Turn] = {}

    def take(self, key: Hashable, work: Callable[[bool], Flow[T]]) -> Flow[T]:
        """Run ``work`` after everything before it with the same key. It gets whether it had to wait."""
        with self._guard:
            turn = self._turns.setdefault(key, _Turn(self._new_lock()))
            waited = turn.users > 0
            turn.users += 1
        try:
            yield turn.lock.acquire
            try:
                return (yield from work(waited))
            finally:
                turn.lock.release()
        finally:
            with self._guard:
                turn.users -= 1
                if turn.users == 0:
                    del self._turns[key]


def challenge_id_of(source: Any) -> str | None:
    """The challenge ID in an answer that asks to verify, its ``challenge``, a raw dict of either, or the ID."""
    if isinstance(source, str):
        return source.strip() or None
    if isinstance(source, Mapping):
        nested = source.get("challenge")
        if nested is not None:
            return None if isinstance(nested, str) else challenge_id_of(nested)
        cid = source.get("challengeId", source.get("challenge_id"))
    elif isinstance(source, FirewallChallenge):
        cid = source.challenge_id
    else:
        challenge = getattr(source, "challenge", None)
        cid = challenge.challenge_id if isinstance(challenge, FirewallChallenge) else None
    return (cid.strip() or None) if isinstance(cid, str) else None
