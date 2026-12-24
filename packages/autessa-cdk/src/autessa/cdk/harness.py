# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""The local runner: test a project with no account, against a fake Autessa that runs your tools.

Python drives it through a bundled Node runner, so your tools run on the same code in every
language. Node 18 or later must be on your PATH.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

import yaml

from .stages import StageError, load_stages
from .build import build, write_build_output

__all__ = [
    "Harness",
    "HarnessError",
    "RunResult",
    "TableHandle",
    "TestRun",
    "CheckRun",
    "before_deploy",
    "chat",
    "runner_env",
    "AgentChat",
    "ChatTurn",
    "DeployedChat",
    "deployed_chat",
    "HARNESS_AGENT_NAME",
    "no_harness_scope",
    "MODELS",
    "dev",
    "find_case_files",
    "read_env_test",
    "run_tests",
]

RUNNER = Path(__file__).parent / "_harness" / "harness-runner.cjs"
_CASE_FILE = re.compile(r"\.test\.(ya?ml|json)$")
_ENV_LINE = re.compile(r"^\s*(?:export\s+)?([^#=\s][^=\s]*)\s*=\s*(.*?)\s*$")
_TEXT_FILE = re.compile(r"\.(html?|js|jsx|ts|tsx|json|css)$")


class _CaseLoader(yaml.SafeLoader):
    """Reads a case file the same way in every language: a time stays text."""


_CaseLoader.yaml_implicit_resolvers = {
    k: [(tag, regex) for tag, regex in v if tag != "tag:yaml.org,2002:timestamp"]
    for k, v in yaml.SafeLoader.yaml_implicit_resolvers.items()
}


class HarnessError(RuntimeError):
    """The local runner could not do what was asked: a bad table name, no Node, and so on."""


#: Where an agent's model turns come from in the local runner: Autessa's models, or stubbed replies.
MODELS = ("autessa", "stub")


def runner_env(root: Path | str, stage: str | None = None) -> dict[str, str]:
    """The local runner's environment. Model turns use ``AUTESSA_API_KEY``; without it, the stage's
    deploy key is passed on as ``AUTESSA_DEPLOY_KEY``. Keys stay in the environment, never in files."""
    env = dict(os.environ)
    if not env.get("AUTESSA_API_KEY") and stage:
        try:
            # Model turns read and change nothing in the tenant, so this is the plain lookup, without deploy_key's
            # tenant checks.
            key = env.get(load_stages(root).targets(stage)[0].deploy_key_env)
        except StageError:
            key = None
        if key:
            env["AUTESSA_DEPLOY_KEY"] = key
    return env


def _models(models: str | None) -> str | None:
    if models is not None and models not in MODELS:
        raise HarnessError(f"models must be one of {', '.join(MODELS)}, not {models!r}.")
    return models


def read_env_test(root: Path | str) -> dict[str, str] | None:
    """Read ``.env.test``: ``name=value`` lines, where a key may be a secret's exact name."""
    path = Path(root) / ".env.test"
    if not path.exists():
        return None
    out: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = _ENV_LINE.match(line)
        if m:
            value = m.group(2)
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
                value = value[1:-1]
            out[m.group(1)] = value
    return out


def _node() -> str:
    node = shutil.which("node")
    if not node:
        raise HarnessError("The local runner needs Node 18 or later on your PATH. Install it from https://nodejs.org.")
    return node


def _load(root: Path, stage: str | None, variables: Mapping[str, Any] | None) -> tuple[Any, dict[str, Any]]:
    result = build(root, skip_build=True)
    write_build_output(result, root)
    sources = {h: data.decode("utf-8") for h, (rel, data) in result.files.items() if rel.endswith(".as")}
    values: dict[str, Any] = {}
    if stage:
        target = load_stages(root).targets(stage)[0]
        values.update(target.variables)
    values.update(variables or {})
    input_: dict[str, Any] = {"manifest": result.manifest, "sources": sources, "variables": values}
    try:
        names = [s.name for s in load_stages(root).stages]
    except StageError:
        names = []
    if names:
        # Messages that suggest a stage name the project's first one.
        input_["stages"] = names
    return result, input_


@dataclass
class RunResult:
    """What one tool run did."""

    ok: bool
    response: str | None
    json: Any
    error: str | None
    error_category: str | None
    logs: list[str]
    calls: list[dict[str, Any]]
    changes: dict[str, Any]
    unstubbed: list[str]


class TableHandle:
    """One table in the fake."""

    def __init__(self, harness: "Harness", name: str) -> None:
        self._h = harness
        self._name = name

    def seed(self, *rows: Mapping[str, Any]) -> list[dict[str, Any]]:
        """Add rows directly, with no access checks. Returns them with their ids."""
        return self._h._call("seed", self._name, list(rows))

    def rows(self, **where: Any) -> list[dict[str, Any]]:
        return self._h._call("rows", self._name, where)

    def one(self, **where: Any) -> dict[str, Any] | None:
        found = self.rows(**where)
        return found[0] if found else None

    def count(self, **where: Any) -> int:
        return len(self.rows(**where))


class _Clock:
    def __init__(self, harness: "Harness") -> None:
        self._h = harness

    def set(self, iso: str) -> None:
        self._h._call("setClock", iso)

    def advance(self, by: str) -> None:
        """Move on by ``500ms``, ``30s``, ``5m``, ``2h`` or ``3d``."""
        self._h._call("advance", by)

    def now(self) -> str:
        return self._h._call("now")


class Harness:
    """A fake Autessa running one project. Use as a context manager, or call :meth:`close`.

    Example::

        with Harness.load("my-project") as h:
            h.table("Orders").seed({"orderId": "A1", "total": 20})
            result = h.run("CheckRefund", {"orderId": "A1"}, as_="SupportStaff")
            assert result.json["eligible"] is True
    """

    def __init__(self, input_: Mapping[str, Any], env: Mapping[str, str] | None = None) -> None:
        """``env`` is the runner's environment: where it finds the key for Autessa's models
        (``AUTESSA_API_KEY``, else ``AUTESSA_DEPLOY_KEY``) and ``AUTESSA_BASE_URL``. Default: this process's."""
        self._callbacks: dict[str, Callable[[Any], Any]] = {}
        self._proc = subprocess.Popen(
            [_node(), str(RUNNER), "session"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", env=None if env is None else dict(env),
        )
        self._send(input_)
        self._read()
        self.clock = _Clock(self)

    @classmethod
    def load(
        cls,
        root: Path | str = ".",
        *,
        stage: str | None = None,
        variables: Mapping[str, Any] | None = None,
        secrets: Mapping[str, str] | None = None,
        time_limit_seconds: float | None = None,
        models: str | None = None,
    ) -> "Harness":
        """Build the project in ``root`` and start the fake. Secrets come from ``.env.test``.

        ``models`` is where agents' model turns come from: ``autessa`` (Autessa's models, with
        ``AUTESSA_API_KEY``) or ``stub``. Left out, the local runner decides (stubbed for tests).
        """
        root = Path(root).resolve()
        _, input_ = _load(root, stage, variables)
        input_["secrets"] = {**(read_env_test(root) or {}), **dict(secrets or {})}
        if _models(models):
            input_["models"] = models
        if time_limit_seconds is not None:
            input_["timeLimitSeconds"] = time_limit_seconds
        return cls(input_, env=runner_env(root, stage))

    def _send(self, o: Any) -> None:
        assert self._proc.stdin is not None
        self._proc.stdin.write(json.dumps(o) + "\n")
        self._proc.stdin.flush()

    def _read(self) -> dict[str, Any]:
        assert self._proc.stdout is not None
        while True:
            line = self._proc.stdout.readline()
            if not line:
                detail = self._proc.stderr.read() if self._proc.stderr else ""
                raise HarnessError(f"The local runner stopped unexpectedly. {detail}".strip())
            msg = json.loads(line)
            if "callback" in msg:
                self._send({"reply": self._callbacks[msg["callback"]](msg["request"])})
                continue
            return msg

    def _call(self, method: str, *args: Any) -> Any:
        self._send({"method": method, "args": list(args)})
        msg = self._read()
        if msg.get("error"):
            raise HarnessError(msg["error"])
        return msg.get("result")

    def table(self, name: str) -> TableHandle:
        self._call("rows", name, {})
        return TableHandle(self, name)

    def run(self, tool: str, inputs: Mapping[str, Any] | None = None, *, as_: Any = None) -> RunResult:
        """Run one tool. ``as_`` is a project role, or ``{"role": ..., "user": {...}}``,
        ``{"anonymous": True}`` or ``{"system": True}``. Default: the table owner."""
        options = {} if as_ is None else {"as": as_}
        r = self._call("run", tool, dict(inputs or {}), options)
        return RunResult(
            ok=r["ok"], response=r["response"], json=r["json"], error=r["error"], error_category=r["errorCategory"],
            logs=r["logs"], calls=r["calls"], changes=r["changes"], unstubbed=r["unstubbed"],
        )

    def stub(self, kind: str, reply: Any, when: Mapping[str, Any] | None = None, times: int | None = None) -> "Harness":
        """Answer calls of ``kind`` (llm, agent, http, sms, email, tool, sdk, helper). The newest stub wins.
        ``reply`` may be a function of the request."""
        spec: dict[str, Any] = {"kind": kind}
        if when is not None:
            spec["when"] = dict(when)
        if times is not None:
            spec["times"] = times
        if callable(reply):
            cid = f"cb{len(self._callbacks)}"
            self._callbacks[cid] = reply
            spec["callback"] = cid
        else:
            spec["reply"] = reply
        self._call("stub", spec)
        return self

    def llm(self, reply: Any, when: Mapping[str, Any] | None = None) -> "Harness":
        return self.stub("llm", reply, when)

    def agent(self, reply: Any, when: Mapping[str, Any] | None = None) -> "Harness":
        return self.stub("agent", reply, when)

    def http(self, when: Mapping[str, Any], reply: Any) -> "Harness":
        return self.stub("http", reply, when)

    def tool(self, name: str, reply: Any) -> "Harness":
        return self.stub("tool", reply, {"tool": name})

    def sdk(self, path: str, reply: Any) -> "Harness":
        return self.stub("sdk", reply, {"path": path})

    def calls(self, kind: str | None = None) -> list[dict[str, Any]]:
        """Every recorded call, or those of one kind."""
        return self._call("calls", kind)

    def snapshot(self) -> None:
        """Mark now as the point :meth:`changes` compares against."""
        self._call("snapshot")

    def changes(self) -> dict[str, Any]:
        """What changed in each table since the last snapshot."""
        return self._call("changes")

    def reset(self) -> None:
        """Empty tables, no stubs or calls, the default clock."""
        self._call("reset")

    def close(self) -> None:
        if self._proc.poll() is None:
            if self._proc.stdin:
                self._proc.stdin.close()
            try:
                self._proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._proc.kill()
        for stream in (self._proc.stdout, self._proc.stderr):
            if stream:
                stream.close()

    def __enter__(self) -> "Harness":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


def find_case_files(root: Path | str) -> list[Path]:
    """``tests/**/*.test.yaml`` (or ``.yml``, ``.json``)."""
    tests = Path(root) / "tests"
    if not tests.exists():
        return []
    return sorted(p for p in tests.rglob("*") if p.is_file() and _CASE_FILE.search(p.name))


@dataclass
class TestRun:
    """The outcome of :func:`run_tests`."""

    __test__ = False
    results: list[dict[str, Any]]
    passed: bool
    report: str


def run_tests(
    root: Path | str = ".", *, stage: str | None = None, only: str | None = None, models: str | None = None
) -> TestRun:
    """Run every case file in the project against the fake. Model turns stay stubbed unless a case
    or file sets ``models: autessa``, or ``models="autessa"`` is given."""
    root = Path(root).resolve()
    files = find_case_files(root)
    with Harness.load(root, stage=stage, models=models) as h:
        problems = h._call("problems")
        if problems:
            raise HarnessError(" ".join(problems))
        results = []
        for f in files:
            doc = yaml.load(f.read_text(encoding="utf-8"), Loader=_CaseLoader)  # noqa: S506 - a SafeLoader subclass
            results.append(h._call("runCases", doc, f.relative_to(root).as_posix(), only))
        if not files:
            return TestRun([], True, "No test files found. Add tests/<name>.test.yaml.")
        report = h._call("report")
    return TestRun(results, report["passed"], report["text"])


@dataclass
class CheckRun:
    """The outcome of :func:`before_deploy`."""

    errors: list[dict[str, str]]
    warnings: list[dict[str, str]]
    counts: dict[str, int]
    report: str = field(default="")


def before_deploy(root: Path | str = ".", *, stage: str | None = None, max_tools: int | None = None) -> CheckRun:
    """Build, then every check that doesn't need a tenant. Nothing leaves this machine."""
    root = Path(root).resolve()
    result, input_ = _load(root, stage, None)
    env = read_env_test(root)
    app_text: dict[str, str] = {}
    for app in result.manifest.get("apps") or []:
        for f in app.get("files") or []:
            entry = result.files.get(f.get("hash"))
            if entry and _TEXT_FILE.search(str(f.get("path"))):
                app_text[f["hash"]] = entry[1].decode("latin-1")
    limit = max_tools
    if limit is None and stage:
        limit = load_stages(root).targets(stage)[0].max_tools
    check: dict[str, Any] = {
        "manifest": result.manifest,
        "sources": input_["sources"],
        "appText": app_text,
        "localSecrets": sorted(env) if env is not None else None,
        "variables": input_["variables"] if stage else None,
    }
    if limit is not None:
        check["maxTools"] = limit
    with Harness(input_) as h:
        r = h._call("check", check)
    return CheckRun(errors=r["errors"], warnings=r["warnings"], counts=r["counts"], report=r["text"])


def dev(
    root: Path | str = ".",
    *,
    stage: str | None = None,
    port: int = 5400,
    apps: Sequence[str] | None = None,
    skip_build: bool = False,
    models: str | None = "autessa",
) -> int:
    """Serve the project's apps against the fake until stopped. Sample data comes from ``autessa.dev.yaml``.
    Agents use Autessa's models unless ``models="stub"``."""
    root = Path(root).resolve()
    result, input_ = _load(root, stage, None)
    input_["secrets"] = read_env_test(root) or {}
    if _models(models):
        input_["models"] = models
    dirs = []
    for app in _project_apps(root):
        entry = {"logicalId": app["logicalId"], "dir": app["dir"]}
        if app.get("outDir") or app.get("out_dir"):
            entry["outDir"] = app.get("outDir") or app.get("out_dir")
        dirs.append(entry)
    spec: dict[str, Any] = {"input": input_, "apps": dirs, "projectDir": str(root), "port": port, "skipBuild": skip_build}
    if apps:
        spec["only"] = list(apps)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "dev.json"
        path.write_text(json.dumps(spec), encoding="utf-8")
        return subprocess.call([_node(), str(RUNNER), "dev", str(path)], env=runner_env(root, stage))


@dataclass
class ChatTurn:
    """One agent turn in :func:`chat`, as the local runner reports it.

    ``reply`` is the agent's answer (the policy's safe reply when ``blocked``). ``stop_reason`` is
    ``end_turn``, ``blocked``, ``max_iterations``, ``error`` or the model's own. ``tool_calls`` are the
    calls the agent made, each ``{id, name, tool, arguments, ok, result, error}``, already run here.
    When ``error`` is set the turn failed (for example ``The model turn failed (503).``).
    """

    conversation_id: str
    reply: str | None
    blocked: bool
    stop_reason: str | None
    error: str | None
    error_category: str | None
    tool_calls: list[dict[str, Any]]
    turns: int
    logs: list[str]
    raw: dict[str, Any]

    @property
    def ok(self) -> bool:
        return self.error is None


def _chat_turn(raw: dict[str, Any]) -> ChatTurn:
    return ChatTurn(
        conversation_id=raw["conversationId"], reply=raw.get("reply"), blocked=bool(raw.get("blocked")),
        stop_reason=raw.get("stopReason"), error=raw.get("error"), error_category=raw.get("errorCategory"),
        tool_calls=list(raw.get("toolCalls") or []), turns=int(raw.get("turns") or 0),
        logs=list(raw.get("logs") or []), raw=raw,
    )


class AgentChat:
    """A local conversation with one project agent, run in the local runner against the project's tools.
    Each :meth:`send` continues the same conversation."""

    def __init__(self, harness: Harness, agent: str, models: str, *, as_: Any = None,
                 app_user: Mapping[str, str] | None = None) -> None:
        self.harness, self.agent, self.models, self.as_ = harness, agent, models, as_
        self.app_user = dict(app_user) if app_user else None
        self.conversation_id: str | None = None

    def send(self, message: str) -> ChatTurn:
        opts: dict[str, Any] = {"models": self.models}
        if self.conversation_id:
            opts["conversationId"] = self.conversation_id
        if self.as_ is not None:
            opts["as"] = self.as_
        if self.app_user:
            opts["appUser"] = self.app_user
        turn = _chat_turn(self.harness._call("chat", self.agent, message, opts))
        self.conversation_id = turn.conversation_id
        return turn


def chat(
    root: Path | str = ".",
    agent: str = "",
    *,
    stage: str | None = None,
    models: str = "autessa",
    app_user: Mapping[str, str] | None = None,
) -> tuple[Harness, AgentChat]:
    """Start a local conversation with the project agent ``agent``.

    ``models="autessa"`` (the default) asks Autessa for each turn, and Autessa answers it the way it answers
    the deployed agent: the request carries the agent's settings as the manifest has them, the conversation,
    the tools' schemas and the variables' values (``stage`` picks the values; else the defaults). The key is
    ``AUTESSA_API_KEY``, else the stage's deploy key, at ``AUTESSA_BASE_URL``. ``models="stub"`` answers from
    stubs (a placeholder when none matches). ``app_user`` (``{"email": ...}`` or ``{"id": ...}``) is the
    signed-in app user the agent sees. Tool calls run in the local runner, after ``autessa.dev.yaml``'s seed when
    there is one. Close the returned :class:`Harness` when done.
    """
    root = Path(root).resolve()
    if not _models(models):
        raise HarnessError("models must be autessa or stub.")
    result, input_ = _load(root, stage, None)
    known = [a.get("logicalId") for a in (result.manifest.get("resources") or {}).get("agents") or []]
    if agent not in known:
        raise HarnessError(f"No agent {agent!r} in this project. Agents: {', '.join(known) or 'none'}.")
    input_["secrets"] = read_env_test(root) or {}
    input_["models"] = models
    if models == "stub":
        # As in dev: a model turn with no matching stub gets a placeholder reply instead of an error.
        input_["lenientStubs"] = True
    h = Harness(input_, env=runner_env(root, stage))
    dev_file = root / "autessa.dev.yaml"
    if dev_file.exists():
        try:
            # The dev seed's sample rows, clock and run steps apply here too.
            h._call("devInit", yaml.load(dev_file.read_text(encoding="utf-8"), Loader=_CaseLoader) or {}, [])  # noqa: S506
        except BaseException:
            h.close()
            raise
    return h, AgentChat(h, agent, models, app_user=app_user)


#: The tenant's agent ``chat --stage`` sets up and talks to.
HARNESS_AGENT_NAME = "local-harness-agent"
_HARNESS_AGENT_PATH = "/clients/deploy/harness-agent"


#: What ``chat --stage`` says when the deploy key may not chat.
def no_harness_scope(stage: str) -> str:
    return (f"The {stage} deploy key can't chat with agents. A company admin can give it the \"Chat with agents "
            "from your machine\" permission in Autessa, then try again.")


def _deployed_error(exc: Exception, stage: str) -> str:
    status = getattr(exc, "status", None)
    message = str(getattr(exc, "message", None) or exc)
    if status == 401:
        return f"Autessa refused the {stage} deploy key (401). Check the key, then try again."
    if status == 403 and re.search(r"HARNESS_CHAT|scope", message, re.IGNORECASE):
        return no_harness_scope(stage)
    return message


def _reported_tool_calls(extra: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Tool calls, when the response reports them: ``toolCalls: [{name, arguments, result | error}]``."""
    out: list[dict[str, Any]] = []
    for i, t in enumerate(extra.get("toolCalls") or []):
        if not isinstance(t, Mapping):
            continue
        error = t.get("error")
        result = t.get("result")
        if result is not None and not isinstance(result, str):
            result = json.dumps(result, separators=(",", ":"))
        out.append({"id": str(t.get("id") or f"call-{i + 1}"), "name": str(t.get("name") or ""), "tool": None,
                    "arguments": t.get("arguments") or {}, "ok": error is None, "result": result,
                    "error": None if error is None else str(error.get("message", error) if isinstance(error, Mapping) else error)})
    return out


def _reply_text(raw: Mapping[str, Any]) -> str:
    """The reply's text: every TEXT part, joined."""
    output = raw.get("output") if isinstance(raw.get("output"), list) else []
    return "".join(o["content"] for o in output
                   if isinstance(o, Mapping) and (o.get("outputType") or "TEXT") == "TEXT"
                   and isinstance(o.get("content"), str))


class DeployedChat:
    """A conversation with the tenant's ``local-harness-agent``, set up with one project agent's settings
    (``chat --stage``). Its tools run in Autessa. Each :meth:`send` continues the same conversation and returns a
    :class:`ChatTurn`; :meth:`close` ends it."""

    def __init__(self, agent: str, stage: str, client: Any, credential_source: str) -> None:
        self.agent, self.stage, self._client = agent, stage, client
        #: Where the deploy key came from (the variable's name, never the key).
        self.credential_source = credential_source
        self.conversation_id: str | None = None

    def _failed(self, error: str) -> ChatTurn:
        return ChatTurn(conversation_id=self.conversation_id or "", reply=None, blocked=False, stop_reason="error",
                        error=error, error_category="AGENT_FAILED", tool_calls=[], turns=0, logs=[], raw={})

    def send(self, message: str) -> ChatTurn:
        from autessa.core import AutessaError

        body: dict[str, Any] = {"message": message}
        if self.conversation_id:
            body["conversationId"] = self.conversation_id
        try:
            raw = self._client.request("POST", f"{_HARNESS_AGENT_PATH}/messages", json=body)
        except AutessaError as exc:
            return self._failed(_deployed_error(exc, self.stage))
        raw = dict(raw) if isinstance(raw, Mapping) else {}
        if isinstance(raw.get("conversationId"), str):
            self.conversation_id = raw["conversationId"]
        errors = raw.get("errors")
        if isinstance(errors, list) and errors:
            return self._failed("; ".join(str(e) for e in errors))
        blocked = raw.get("blocked") is True
        safe = raw.get("safeReply") if isinstance(raw.get("safeReply"), str) else None
        reply = _reply_text(raw)
        return ChatTurn(conversation_id=self.conversation_id or "",
                        reply=(safe if safe is not None else reply) if blocked else reply,
                        blocked=blocked, stop_reason="blocked" if blocked else "end_turn", error=None,
                        error_category=None, tool_calls=_reported_tool_calls(raw), turns=1, logs=[], raw=raw)

    def close(self) -> None:
        """Ends the conversation, if one started. A failure is ignored: the conversation ends on its own."""
        conversation_id, self.conversation_id = self.conversation_id, None
        try:
            if conversation_id:
                self._client.request("POST", f"{_HARNESS_AGENT_PATH}/close", json={"conversationId": conversation_id})
        except Exception:  # noqa: BLE001, S110
            pass
        finally:
            self._client.close()


def deployed_chat(
    root: Path | str = ".",
    agent: str = "",
    *,
    stage: str,
    env: Mapping[str, str] | None = None,
) -> DeployedChat:
    """Chat with ``agent`` in ``stage``'s tenant (``chat --stage``). With the stage's deploy key (its
    ``deployKeyEnv``; it needs the "Chat with agents from your machine" permission), sets up the tenant's
    ``local-harness-agent`` with the agent's entry as build writes it, the stage's variable values and the agent's
    firewall setting (it is created the first time), then talks to it. Its tools, table and MCP server are the ones
    deployed to the stage, and they run in Autessa. Nothing is deployed: deploy history and rollback don't change.
    ``agent`` is the agent's logicalId or name. Call :meth:`DeployedChat.close` when done."""
    from autessa.core import AutessaClient, AutessaError, extra_headers_from_env, merge_headers

    root = Path(root).resolve()
    env = os.environ if env is None else env
    target = load_stages(root).targets(stage)[0]
    try:
        key = target.deploy_key(env)
    except StageError as exc:
        raise HarnessError(str(exc)) from None
    credential_source = target.deploy_key_env if env.get(target.deploy_key_env) else "AUTESSA_DEPLOY_KEY"

    # The agent's entry exactly as the deploy sends it, with the stage's variable values and firewall setting.
    manifest = build(root, skip_build=True).manifest
    agents = [a for a in (manifest.get("resources") or {}).get("agents") or [] if isinstance(a, Mapping)]
    entry = next((a for a in agents if a.get("logicalId") == agent), None) \
        or next((a for a in agents if _agent_name(a) == agent), None)
    if entry is None:
        known = ", ".join(str(a.get("logicalId")) for a in agents) or "none"
        raise HarnessError(f"No agent \"{agent}\" in this project. Agents: {known}.")
    variables: dict[str, Any] = {}
    for name, v in (manifest.get("variables") or {}).items():
        if isinstance(v, Mapping) and v.get("defaultValue") is not None:
            variables[name] = v["defaultValue"]
    variables.update(target.variables)
    firewall = next((f.get("setting") for f in manifest.get("firewallPolicies") or []
                     if isinstance(f, Mapping) and f.get("agent") == entry.get("logicalId")), None)

    body: dict[str, Any] = {"stage": target.name, "agent": entry, "variables": variables}
    if firewall is not None:
        body["firewall"] = firewall
    from .deploy import TENANT_HEADER

    client = AutessaClient(
        key,
        base_url=env.get("AUTESSA_BASE_URL") or None,
        feature="harness-chat",
        headers=merge_headers(extra_headers_from_env(env), {TENANT_HEADER: target.tenant} if target.tenant else {}),
    )
    try:
        client.request("PUT", _HARNESS_AGENT_PATH, json=body)
    except AutessaError as exc:
        client.close()
        raise HarnessError(_deployed_error(exc, stage)) from None
    return DeployedChat(agent, stage, client, credential_source)


def _project_apps(root: Path) -> list[dict[str, Any]]:
    from .build import load_project

    frag, _ = load_project(root)
    # App constructs are in resources.customApps; autessa.yaml lists its apps at the top level. build reads both too.
    apps = list((frag.get("resources") or {}).get("customApps") or []) + list(frag.get("apps") or [])
    return [a for a in apps if a.get("dir")]


def _agent_name(entry: Mapping[str, Any]) -> Any:
    """An agent's name: in its settings, where the deploy reads it (a top-level name from an older file too)."""
    settings = entry.get("agent")
    name = settings.get("name") if isinstance(settings, Mapping) else None
    return name or entry.get("name") or entry.get("logicalId")
