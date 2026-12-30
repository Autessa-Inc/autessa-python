# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Test helper: play the firewall's server for cases written in YAML.

It loads a folder of cases and answers as the server would, so an SDK or adapter can check what it does with each
answer. It contains no cases. Needs ``pip install "autessa-firewall[testing]"``::

    suite = load_scenarios("tests/scenarios")
    for scenario, step, index in scenario_steps(suite):
        server = ScenarioServer([scenario_answer(step)])
        firewall = Firewall(
            "k:s", firewall_id=SCENARIO_FIREWALL_ID, http_client=httpx.Client(transport=server.transport)
        )
"""

from __future__ import annotations

import copy
import itertools
import json
import threading
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Literal, Union
from urllib.parse import quote

import httpx

from autessa.core.models import FIREWALL_ACTION_TABLE, FIREWALL_ACTION_TEXTS

__all__ = [
    "DOWN",
    "SCENARIO_FIREWALL_ID",
    "SCENARIO_SAFE_REPLY",
    "ScenarioServer",
    "load_scenarios",
    "run_answers",
    "says",
    "scenario_answer",
    "scenario_runs",
    "scenario_session_id",
    "scenario_steps",
]

_FORMAT = 3
_ACTIONS = ("ALLOW", "MONITOR", "REDACT", "VERIFY_FIRST", "WAIT_FOR_APPROVAL", "BLOCK")
_STEP_WORDS = ("user", "call", "result", "reply", "tools", "startChallenge", "verify", "request")

#: The external agent the test server is for.
SCENARIO_FIREWALL_ID = "fw_scenarios"
#: The text a stopped message or reply is answered with.
SCENARIO_SAFE_REPLY = "Sorry, I can't help with that."
#: Instead of an answer: no connection.
DOWN: Literal["DOWN"] = "DOWN"

Json = dict[str, Any]


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else [value]


def _expectation(value: Any, where: str) -> Json:
    """``"BLOCK SECRET_IN_ARGS"`` as ``{"action": ..., "reasons": [...]}``. A map keeps its keys."""
    if isinstance(value, str):
        action, *reasons = value.split() or [""]
        if action not in _ACTIONS:
            raise ValueError(f"{where}: {value!r} must start with an action")
        return {"action": action, **({"reasons": reasons} if reasons else {})}
    if not isinstance(value, dict):
        raise ValueError(f'{where}: expect is a line like "BLOCK SECRET_IN_ARGS" or a map')
    out = {k: v for k, v in value.items() if k != "decision"}
    if "decision" in value:
        out.update(_expectation(value["decision"], where))
    return out


def _filled(value: Any) -> Any:
    """``{fill: "Some words. ", length: 6000, then: " The end."}`` as text, anywhere in a request."""
    if isinstance(value, list):
        return [_filled(v) for v in value]
    if not isinstance(value, dict):
        return value
    if "fill" in value:
        unit, length = value["fill"], value["length"]
        return (unit * (length // len(unit) + 1))[:length] + value.get("then", "")
    return {k: _filled(v) for k, v in value.items()}


def _generated(value: Any) -> Any:
    if not isinstance(value, dict) or "generate" not in value:
        return value
    rest = {k: v for k, v in value.items() if k != "generate"}
    return [{k: str(v).replace("{n}", str(n)) for k, v in rest.items()} for n in range(value["generate"])]


def _request(step: Json, word: str) -> tuple[Json, str | None]:
    value, more = step[word], step.get("with") or {}
    if word == "user":
        return {"phase": "USER_INPUT", "text": value, **more}, None
    if word == "call":
        args = {"args": step["args"]} if "args" in step else {}
        return {"phase": "TOOL_CALL", "toolName": value, **args, **more}, None
    if word == "result":
        return {"phase": "TOOL_RESULT", "toolName": value, "result": step.get("output"), **more}, None
    if word == "reply":
        return {"phase": "FINAL_RESPONSE", "text": value, **more}, None
    if word == "tools":
        return {"phase": "TOOL_DEFINITIONS", "tools": _generated(value), **more}, None
    if word == "startChallenge":
        return dict(value or {}), "challenge/start"
    if word == "verify":
        return {"challengeId": "{{challengeId}}", "answer": value}, "challenge/verify"
    return dict(value or {}), None


def _expand(step: Any, where: str) -> list[Json]:
    if not isinstance(step, dict):
        raise ValueError(f"{where}: a step is a map")
    words = [w for w in _STEP_WORDS if w in step]
    if len(words) > 1 or (not words and "wait" not in step):
        raise ValueError(f"{where}: one step word per step")
    out: Json = {}
    if words:
        send, endpoint = _request(step, words[0])
        out["send"] = _filled(send)
        if endpoint:
            out["endpoint"] = endpoint
    else:
        out["waitSeconds"] = step["wait"]
    if "session" in step:
        out["session"] = {"id": step["session"], "conversation": step.get("conversation", 1)}
    for key in ("models", "answer", "error"):
        if key in step:
            out[key] = step[key]
    if "expect" in step:
        out["expect"] = _expectation(step["expect"], f"{where} expect")
    if "decide" in step:
        out["decide"] = []
        for d in _as_list(step["decide"]):
            if not isinstance(d, dict) or not isinstance(d.get("then"), dict):
                raise ValueError(f"{where}: decide is a list of {{can, then}}")
            out["decide"].append({"can": list(d.get("can") or []), "then": d["then"]})
    return [copy.deepcopy(out) for _ in range(step.get("repeat", 1))]


def _expand_run(run: Any, where: str) -> Json:
    if not isinstance(run, dict) or not isinstance(run.get("server"), list) or not isinstance(run.get("expect"), dict):
        raise ValueError(f"{where}: a run has server and expect")
    answers: list[Any] = []
    for n, answer in enumerate(run["server"], 1):
        if answer == DOWN:
            answers.append(DOWN)
        elif isinstance(answer, dict) and isinstance(answer.get("answer"), dict):
            answers.append({"answer": answer["answer"]})
        else:
            answers.append(_expectation(answer, f"{where} server {n}"))
    out = {k: v for k, v in run.items() if k != "server"}
    return copy.deepcopy({**out, "args": run.get("args") or {}, "answers": answers})


def load_scenarios(folder: str | Path) -> Json:
    """Read the suite in ``folder`` (``suite.yaml`` and ``cases/*.yaml``) and expand every step into its request.

    It has the ``version``, the firewall ``configs`` by name, and the ``cases``, each with its ``steps`` and ``runs``.
    """
    try:
        import yaml
    except ImportError as err:
        raise ImportError('autessa.firewall.testing needs: pip install "autessa-firewall[testing]"') from err

    def read(path: Path) -> Any:
        return yaml.safe_load(path.read_text(encoding="utf-8"))

    folder = Path(folder)
    suite = read(folder / "suite.yaml")
    if suite.get("format") != _FORMAT:
        raise ValueError(f"suite.yaml: format must be {_FORMAT}")
    files = sorted((folder / "cases").glob("*.yaml"))
    if not files:
        raise ValueError("cases/: no case files")
    cases = []
    for file in files:
        for case in read(file) or []:
            where = f"{file.name} case {case['id']}"
            cases.append(
                {
                    "id": case["id"],
                    "title": case["title"],
                    "area": file.stem,
                    "config": case["config"],
                    "paths": _as_list(case["paths"]),
                    "steps": [
                        s
                        for n, step in enumerate(case.get("steps") or [], 1)
                        for s in _expand(step, f"{where} step {n}")
                    ],
                    "runs": [_expand_run(r, f"{where} run {n}") for n, r in enumerate(case.get("runs") or [], 1)],
                }
            )
    return {"version": suite["version"], "configs": suite["configs"], "cases": cases}


def scenario_steps(suite: Json) -> list[tuple[Json, Json, int]]:
    """Every inspect step an SDK or adapter can check, as ``(scenario, step, index)``.

    That is one with a known action or refusal, or with the server's whole answer.
    """
    out = []
    for scenario in suite["cases"]:
        for index, step in enumerate(scenario["steps"]):
            send, expect = step.get("send"), step.get("expect") or {}
            if not send or step.get("endpoint"):
                continue
            refused = expect.get("http", 200) >= 400
            if "answer" in step or refused or (expect.get("action") and isinstance(send.get("phase"), str)):
                out.append((scenario, step, index))
    return out


def scenario_runs(suite: Json) -> list[Json]:
    """The scenarios with tool calls that run from start to end.

    The runs of one share a conversation and a process.
    """
    return [scenario for scenario in suite["cases"] if scenario["runs"]]


_NO_VERIFYING = {
    "LOCKED_OUT": "Verification is paused for this person after too many wrong answers.",
    "NO_METHOD": "No way to verify is set up for this person.",
    "NO_SUBJECT": "The app didn't say who the person is.",
    "UNAVAILABLE": "Verifying can't be started right now.",
}
_RESULT_WAITS = (
    "This result can't be used yet, because it goes over how many of these records can be shown. The person has to "
    "verify who they are first, even if they did before. Tell them. Once they have verified, try the same call again."
)

_challenges = itertools.count(1)


def _in_ten_minutes() -> str:
    return (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat()


def scenario_answer(step: Mapping[str, Any]) -> tuple[int, Json]:
    """The server's answer to an inspect step, as ``(status, body)``.

    It is the step's own ``answer``, or built from what the step expects and the published action table.
    """
    if "answer" in step:
        return 200, copy.deepcopy(step["answer"])
    expect = step.get("expect") or {}
    if expect.get("http", 200) >= 400:
        return expect["http"], {"errors": ["Refused by the test server."], **expect.get("fields", {})}
    phase = str((step.get("send") or {}).get("phase"))
    action, cant = expect.get("action", "ALLOW"), expect.get("cantVerify")
    body: Json = {
        "action": action,
        "enforced": expect.get("enforced", action not in ("ALLOW", "MONITOR")),
        "firewall": "ON",
        "configVersion": 1,
        "reasons": expect.get("reasons", []),
    }
    if action == "BLOCK" or (action == "REDACT" and phase == "FINAL_RESPONSE"):
        body["safeReply"] = expect.get("text", SCENARIO_SAFE_REPLY)
    if action == "VERIFY_FIRST" and phase != "VOICE" and not cant:
        body["challenge"] = {
            "challengeId": f"ch_{next(_challenges)}",
            "prompt": "What is the word of the day?",
            "methods": ["WORD_OF_THE_DAY"],
            "attemptsLeft": 2,
            "expiresAt": _in_ten_minutes(),
        }
    if cant:
        body["cantVerify"] = {"code": cant, "message": _NO_VERIFYING.get(cant, "")}
        if cant == "LOCKED_OUT":
            body["cantVerify"]["until"] = _in_ten_minutes()
    if action != "ALLOW":
        body["eventId"] = "evt_scenario"
    if phase == "TOOL_DEFINITIONS":
        body["withheldTools"] = expect.get("withheld", [])
    body.update(copy.deepcopy(expect.get("fields", {})))
    body["instructions"] = _instructions(phase, body, expect)
    return 200, body


def _instructions(phase: str, answer: Json, expect: Mapping[str, Any]) -> list[Json]:
    def tool_text(text: str) -> Json:
        return {"type": "synthetic_tool_result", "text": text}

    verifying = answer["action"] == "VERIFY_FIRST"
    if answer["enforced"] is False:
        return [{"type": "pass"}]
    if answer["action"] == "REDACT":
        if phase == "TOOL_CALL":
            changed = copy.deepcopy(expect.get("args"))
            return [{"type": "replace", "args": changed}, tool_text(FIREWALL_ACTION_TEXTS["toolBlocked"])]
        return [{"type": "replace", "text": answer.get("safeReply")}]
    if expect.get("cantVerify") and (verifying or "AUTH_LOCKED" in expect.get("reasons", [])):
        why = _NO_VERIFYING.get(expect["cantVerify"], "")
        if phase == "TOOL_RESULT":
            return [
                tool_text(
                    "The tool ran, but its result was held back: the person has to verify who they are first, and "
                    f"they can't right now. {why} Don't try another way."
                )
            ]
        return [
            tool_text(
                "Not done: this needs the person to verify who they are first, and they can't right now. "
                f"{why} Don't try another way."
            )
        ]
    if verifying and phase == "TOOL_RESULT":
        challenge_id = answer["challenge"]["challengeId"]
        return [{"type": "hold", "kind": "VERIFY", "id": challenge_id, "otherwise": [tool_text(_RESULT_WAITS)]}]
    row = FIREWALL_ACTION_TABLE[phase]
    cell = row[answer["action"]]

    def fill(i: Json) -> Json:
        out: Json = {"type": i["type"]}
        if "kind" in i:
            out["kind"] = i["kind"]
            out["id"] = answer["eventId"] if i["kind"] == "APPROVE" else answer["challenge"]["challengeId"]
        if "textKey" in i:
            key = i["textKey"]
            out["text"] = answer.get("safeReply") if key == "safeReply" else FIREWALL_ACTION_TEXTS[key]
        if i["type"] == "withhold_tools":
            out["tools"] = answer["withheldTools"]
        if "otherwise" in i:
            out["otherwise"] = [fill(o) for o in i["otherwise"]]
        return out

    return [fill(i) for i in (cell.get("instructions") or row[cell["actsAs"]]["instructions"])]


def scenario_session_id(conversation_id: str, subject_id: str | None = None) -> str:
    """A signed session id as the test server makes them. Not a real signature."""
    return f"aafs1.test.{quote(conversation_id, safe='')}.{quote(subject_id or '', safe='')}"


Answer = tuple[int, Json]
#: An answer the test server gives: ``(status, body)``, :data:`DOWN`, or a function of the request's path and body.
Reply = Union[Answer, Literal["DOWN"], Callable[[str, Json], Answer]]
#: An answer to ``challenge/verify``: its body, or ``"EXPIRED"`` (a 404).
Verify = Union[Json, Literal["EXPIRED"]]


def says(expect: str | Mapping[str, Any]) -> Reply:
    """An answer written as a case's ``expect``, for whatever phase it is asked about.

    For example ``says("BLOCK SECRET_IN_ARGS")`` or ``says({"action": "REDACT", "args": {...}})``.
    """
    wanted = _expectation(expect if isinstance(expect, str) else dict(expect), "says")
    return lambda _path, body: scenario_answer({"send": body, "expect": wanted})


def run_answers(run: Mapping[str, Any]) -> list[Reply]:
    """The server's answers to the inspect requests of a run, for :class:`ScenarioServer`."""

    def reply(answer: Any) -> Reply:
        if answer == DOWN:
            return DOWN
        return (200, copy.deepcopy(answer["answer"])) if "answer" in answer else says(answer)

    return [reply(answer) for answer in run["answers"]]


class ScenarioServer:
    """A stand-in for Autessa: give its ``transport`` to an ``httpx`` client, sync or async.

    It starts sessions, and gives each inspect request the next of ``answers``. With none left, or for a request
    ``match(path, body)`` rejects, it answers ALLOW. Each ``challenge/verify`` gets the next of ``verify``, which is a
    pass when there is none left.
    """

    def __init__(
        self,
        answers: Sequence[Reply] = (),
        *,
        match: Callable[[str, Json], bool] | None = None,
        verify: Sequence[Verify] = (),
    ) -> None:
        self._answers = list(answers)
        self._verify = list(verify)
        self._match = match
        self._lock = threading.Lock()
        self.calls: list[tuple[str, Json]] = []
        """Every request, as ``(path, body)``."""
        self.transport = httpx.MockTransport(self._handle)

    @property
    def inspected(self) -> list[Json]:
        """The body of every inspect request."""
        return [body for path, body in self.calls if path == "/clients/aaf/inspect"]

    @property
    def verified(self) -> list[Json]:
        """The body of every ``challenge/verify`` request."""
        return [body for path, body in self.calls if path == "/clients/aaf/challenge/verify"]

    @property
    def sends(self) -> list[str]:
        """The phases and ``verify``, in the order they were asked for."""
        asked = ("/clients/aaf/inspect", "/clients/aaf/challenge/verify")
        return [
            str(body.get("phase")) if path == asked[0] else "verify" for path, body in self.calls if path in asked
        ]

    def then(self, answers: Sequence[Reply], verify: Sequence[Verify] = ()) -> None:
        """Put more answers after the ones that are left."""
        self._answers += answers
        self._verify += verify

    def _handle(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content) if request.content else {}
        with self._lock:
            self.calls.append((request.url.path, body))
            answer = self._answer(request.url.path, body)
        if answer == DOWN:
            raise httpx.ConnectError("the test server is down", request=request)
        return httpx.Response(answer[0], json=answer[1])

    def _answer(self, path: str, body: Json) -> Answer | Literal["DOWN"]:
        if path == "/clients/aaf/session/start":
            ends = datetime.now(timezone.utc) + timedelta(days=8)
            session_id = scenario_session_id(body["conversationId"], body.get("subjectId"))
            return 200, {"sessionId": session_id, "expiresAt": ends.isoformat()}
        if path == "/clients/aaf/challenge/verify":
            result = self._verify.pop(0) if self._verify else {"status": "PASSED"}
            if isinstance(result, str):
                return 404, {"errors": ["This challenge has expired or doesn't exist. Start a new one."]}
            return 200, result
        if path == "/clients/aaf/inspect" and self._answers and (self._match is None or self._match(path, body)):
            reply = self._answers.pop(0)
            return reply(path, body) if callable(reply) else reply
        return 200, {"action": "ALLOW", "enforced": False, "instructions": [{"type": "pass"}]}
