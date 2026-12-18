# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Test helper: play the firewall's server for cases written in YAML.

It loads a folder of cases and answers as the server would, so an SDK or adapter can check what it does with each
answer. It contains no cases. Needs ``pip install "autessa-firewall[testing]"``::

    suite = load_scenarios("tests/scenarios")
    for scenario, step, index in scenario_steps(suite):
        server = ScenarioServer([scenario_answer(suite, scenario, step)])
        firewall = Firewall("k:s", http_client=httpx.Client(transport=server.transport))
"""

from __future__ import annotations

import copy
import json
from collections.abc import Callable, Sequence
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Union
from urllib.parse import quote

import httpx

from autessa.core.models import FIREWALL_ACTION_TABLE, FIREWALL_ACTION_TEXTS

__all__ = [
    "SCENARIO_SAFE_REPLY",
    "ScenarioServer",
    "load_scenarios",
    "scenario_answer",
    "scenario_expectation",
    "scenario_session_id",
    "scenario_steps",
]

_FORMAT = 2
_ACTIONS = ("ALLOW", "FLAG", "CHALLENGE", "REQUIRE_APPROVAL", "BLOCK")
_STEP_WORDS = ("user", "call", "result", "reply", "tools", "startChallenge", "verify", "request")

#: The safe reply the answers carry.
SCENARIO_SAFE_REPLY = "The safe reply of the test policy."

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
    if "models" in step:
        out["models"] = step["models"]
    if "fails" in step:
        out["fails"] = _as_list(step["fails"])
    if "expect" in step:
        out["expect"] = _expectation(step["expect"], f"{where} expect")
    if "differs" in step:
        out["differs"] = []
        for differs in _as_list(step["differs"]):
            path = next(k for k in differs if k != "until")
            out["differs"].append({"path": path, "expect": _expectation(differs[path], f"{where} differs")})
    return [copy.deepcopy(out) for _ in range(step.get("repeat", 1))]


def load_scenarios(folder: str | Path) -> Json:
    """Read the suite in ``folder`` (``suite.yaml`` and ``cases/*.yaml``) and expand every step into its request."""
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
            steps = [s for n, step in enumerate(case["steps"], 1) for s in _expand(step, f"{where} step {n}")]
            cases.append(
                {
                    "id": case["id"],
                    "title": case["title"],
                    "area": file.stem,
                    "policy": case["policy"],
                    "paths": _as_list(case["paths"]),
                    "steps": steps,
                }
            )
    return {"version": suite["version"], "policies": suite["policies"], "cases": cases}


def scenario_expectation(step: Json) -> Json | None:
    """What the step comes out as on the inspect API."""
    for differs in step.get("differs", []):
        if differs["path"] == "api":
            return differs["expect"]
    return step.get("expect")


def scenario_steps(suite: Json) -> list[tuple[Json, Json, int]]:
    """Every step an SDK or adapter can check, as ``(scenario, step, index)``.

    That is an inspect request on the API path with a known action or refusal.
    """
    out = []
    for scenario in suite["cases"]:
        if "api" not in scenario["paths"]:
            continue
        for index, step in enumerate(scenario["steps"]):
            expect = scenario_expectation(step)
            if not step.get("send") or step.get("endpoint") or not expect:
                continue
            refused = expect.get("http", 200) >= 400
            if refused or (expect.get("action") and isinstance(step["send"].get("phase"), str)):
                out.append((scenario, step, index))
    return out


def _instructions(phase: str, answer: Json) -> list[Json]:
    if answer["enforced"] is False:
        return [{"type": "pass"}]
    row = FIREWALL_ACTION_TABLE[phase]
    cell = row[answer["action"]]

    def fill(i: Json) -> Json:
        out: Json = {"type": i["type"]}
        if "kind" in i:
            out["kind"] = i["kind"]
            out["id"] = answer["eventId"] if i["kind"] == "APPROVE" else answer["challenge"]["challengeId"]
        if "textKey" in i:
            key = i["textKey"]
            out["text"] = answer["safeReply"] if key == "safeReply" else FIREWALL_ACTION_TEXTS[key]
        if i["type"] == "withhold_tools":
            out["tools"] = answer["withheldTools"]
        if "otherwise" in i:
            out["otherwise"] = [fill(o) for o in i["otherwise"]]
        return out

    return [fill(i) for i in (cell.get("instructions") or row[cell["actsAs"]]["instructions"])]


def scenario_answer(suite: Json, scenario: Json, step: Json, *, without_instructions: bool = False) -> tuple[int, Json]:
    """The server's answer to a step, as ``(status, body)``.

    It is built from what the case expects and the published action table. ``without_instructions`` leaves
    ``instructions`` out, as a server that doesn't send them yet.
    """
    expect = scenario_expectation(step) or {}
    if expect.get("http", 200) >= 400:
        return expect["http"], {"errors": ["Refused by the test server."], **expect.get("fields", {})}
    send = step.get("send") or {}
    action = expect.get("action", "ALLOW")
    policy = suite["policies"].get(scenario["policy"]) or {}
    body: Json = {
        "action": action,
        "enforced": expect.get("enforced", policy.get("mode") == "ENFORCE"),
        "reasons": expect.get("reasons", []),
        "safeReply": SCENARIO_SAFE_REPLY,
    }
    if action == "CHALLENGE":
        body["challenge"] = {
            "challengeId": "ch_scenario",
            "prompt": "What is the word of the day?",
            "methods": ["WORD_OF_DAY"],
        }
    if action != "ALLOW":
        body["eventId"] = "evt_scenario"
    if send.get("phase") == "TOOL_DEFINITIONS" and action == "BLOCK":
        body["withheldTools"] = [
            f"{t['server']}/{t['name']}" if t.get("server") else str(t.get("name")) for t in send.get("tools") or []
        ]
    body.update(expect.get("fields", {}))
    if not without_instructions:
        body["instructions"] = _instructions(str(send.get("phase")), body)
    return 200, body


def scenario_session_id(conversation_id: str, subject_id: str | None = None) -> str:
    """A signed session id as the test server makes them. Not a real signature."""
    return f"aafs1.test.{quote(conversation_id, safe='')}.{quote(subject_id or '', safe='')}"


Answer = tuple[int, Json]
Reply = Union[Answer, Callable[[str, Json], Answer]]


class ScenarioServer:
    """A stand-in for Autessa: give its ``transport`` to an ``httpx`` client, sync or async.

    It starts sessions, passes every challenge, and gives each inspect request the next of ``answers``. With none
    left, or for a request ``match(path, body)`` rejects, it answers ALLOW.
    """

    def __init__(
        self,
        answers: Sequence[Reply] = (),
        *,
        match: Callable[[str, Json], bool] | None = None,
        verify: Json | None = None,
    ) -> None:
        self._answers = list(answers)
        self._match = match
        self._verify = verify or {"status": "PASSED"}
        self.calls: list[tuple[str, Json]] = []
        """Every request, as ``(path, body)``."""
        self.transport = httpx.MockTransport(self._handle)

    @property
    def inspected(self) -> list[Json]:
        """The body of every inspect request."""
        return [body for path, body in self.calls if path == "/clients/aaf/inspect"]

    def _handle(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content) if request.content else {}
        self.calls.append((request.url.path, body))
        status, answer = self._answer(request.url.path, body)
        return httpx.Response(status, json=answer)

    def _answer(self, path: str, body: Json) -> Answer:
        if path == "/clients/aaf/session/start":
            ends = datetime.now(timezone.utc) + timedelta(days=8)
            session_id = scenario_session_id(body["conversationId"], body.get("subjectId"))
            return 200, {"sessionId": session_id, "expiresAt": ends.isoformat()}
        if path == "/clients/aaf/challenge/verify":
            return 200, self._verify
        if path == "/clients/aaf/inspect" and self._answers and (self._match is None or self._match(path, body)):
            reply = self._answers.pop(0)
            return reply(path, body) if callable(reply) else reply
        return 200, {"action": "ALLOW", "enforced": True, "instructions": [{"type": "pass"}]}
