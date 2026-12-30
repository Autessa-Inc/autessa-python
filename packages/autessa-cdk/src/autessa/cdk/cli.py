# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""``autessa-cdk``: build, diff, deploy, roll back, remove, list, pull and publish Autessa projects.

Run ``autessa-cdk --help`` or ``autessa-cdk <command> --help``.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, TextIO

import yaml

from autessa.core import AutessaError

from . import __version__
from .constructs import ConstructError
from .deploy import DeployClient, apply_key
from .diff import count_adopted, count_cost_bearing, count_destructive, count_widening, format_diff, format_outcome
from .harness import HarnessError, before_deploy, run_tests
from .harness import chat as harness_chat
from .harness import HARNESS_AGENT_NAME, deployed_chat
from .harness import dev as harness_dev
from .marketplace import RELEASES, publish
from .scaffold import TEMPLATES, ScaffoldError, init_project
from .stages import Stage, StageError, load_stages
from .build import (
    MANIFEST_INLINE_LIMIT,
    BuildError,
    load_project,
    manifest_bytes,
    manifest_hash,
    resolve_variables,
    build,
    write_build_output,
)

__all__ = ["main", "run"]

ClientFactory = Callable[[Stage], DeployClient]

# One exit-code table for every Autessa deploy CLI.
EXIT_OK = 0
#: A request failed, or the deployment FAILED.
EXIT_ERROR = 1
#: Bad command-line usage.
EXIT_USAGE = 2
#: Refused: a change widens access (deploy without --allow-widen, or diff --fail-on-widen).
EXIT_WIDENS = 3
#: Refused: a change costs money (deploy without --allow-purchase).
EXIT_PURCHASE = 4
#: Refused: a change takes over an existing resource (deploy without --adopt).
EXIT_ADOPT = 5
#: Refused: a change deletes data (deploy without --allow-destructive). When several refusals apply, the lowest wins.
EXIT_DESTRUCTIVE = 6
#: Refused: the offline checks found a problem (test --before-deploy, or deploy without --skip-checks).
EXIT_CHECKS = 7
EXIT_FAILED = EXIT_ERROR


def _default_client(stage: Stage) -> DeployClient:
    return DeployClient(stage.deploy_key(), tenant=stage.tenant)


class _Ctx:
    def __init__(self, args: argparse.Namespace, out: TextIO, err: TextIO, factory: ClientFactory) -> None:
        self.args = args
        self.out = out
        self.err = err
        self.factory = factory
        self.root = Path(args.dir).resolve()
        self.color = not getattr(args, "no_color", False) and out.isatty() and not os.environ.get("NO_COLOR")

    def say(self, text: str = "") -> None:
        print(text, file=self.out)

    def warn(self, text: str) -> None:
        print(text, file=self.err)


def _targets(ctx: _Ctx) -> list[Stage]:
    stages = load_stages(ctx.root, required=False)
    targets = stages.targets(ctx.args.stage)
    # Every tenant of a fanout group is checked before the first request to any of them.
    for target in targets:
        target.check_tenant()
    return targets


def _manifest_for(ctx: _Ctx, stage: Stage) -> tuple[dict[str, Any], Any]:
    """Build the project for a stage. The server fills the stage variables; checking them
    here first gives a plain error before anything is sent."""
    result = build(ctx.root, skip_build=getattr(ctx.args, "skip_build", False))
    for w in result.warnings:
        ctx.warn(f"Warning: {w}")
    resolve_variables(result.manifest, stage.variables)
    return result.manifest, result


def _upload(ctx: _Ctx, client: DeployClient, manifest: dict[str, Any], result: Any) -> str | None:
    """Upload the project's files (only what the server is missing). A manifest over 4 MB is
    uploaded too, and its hash is returned to send instead of the manifest; otherwise None."""
    files = dict(result.files)
    digest = None
    data = manifest_bytes(manifest)
    if len(data) > MANIFEST_INLINE_LIMIT:
        digest = manifest_hash(manifest)
        files[digest] = ("manifest.json", data)
    uploaded = client.sync_files(files)
    if uploaded:
        ctx.say(f"Uploaded {len(uploaded)} file(s).")
    return digest


def cmd_build(ctx: _Ctx) -> int:
    result = build(ctx.root, skip_build=ctx.args.skip_build)
    for w in result.warnings:
        ctx.warn(f"Warning: {w}")
    path = write_build_output(result, ctx.root)
    res = result.manifest.get("resources", {})
    count = (
        sum(len(v) for v in res.values())
        + len(result.manifest.get("apps") or [])
        + sum(len(v) for v in result.manifest.get("permissions", {}).values())
    )
    ctx.say(f"Wrote {path.relative_to(ctx.root).as_posix()}: {count} resources, {len(result.files)} files.")
    return EXIT_OK


def _stage_options(stage: Any) -> dict[str, Any]:
    """The stage's variables, permission-drift mode and allowPhonePurchase, as the deploy API takes them."""
    return {
        "variables": dict(stage.variables or {}),
        "permission_drift": str(stage.drift).upper(),
        "allow_phone_purchase": bool(getattr(stage, "allow_phone_purchase", False)),
    }


def cmd_diff(ctx: _Ctx) -> int:
    worst = EXIT_OK
    for stage in _targets(ctx):
        manifest, result = _manifest_for(ctx, stage)
        client = ctx.factory(stage)
        digest = _upload(ctx, client, manifest, result)
        preview = client.preview(
            manifest, stage.name, prune=ctx.args.prune, manifest_hash=digest, **_stage_options(stage)
        )
        if ctx.args.json:
            ctx.say(json.dumps(preview.model_dump(by_alias=True, exclude_none=True, mode="json"), indent=2))
        else:
            ctx.say(format_diff(preview, stage=stage.label, color=ctx.color))
            ctx.say()
        if ctx.args.fail_on_widen and count_widening(preview):
            worst = EXIT_WIDENS
    return worst


def _confirm(ctx: _Ctx, question: str) -> bool:
    if ctx.args.yes:
        return True
    if not sys.stdin.isatty():
        ctx.warn("Not a terminal: pass --yes to deploy without a prompt.")
        return False
    try:
        answer = input(f"{question} [y/N] ").strip().lower()
    except EOFError:  # some shells (Git Bash on Windows) report a terminal that has nothing to read
        ctx.warn("No answer to read: pass --yes to deploy without a prompt.")
        return False
    return answer in ("y", "yes")


def cmd_test(ctx: _Ctx) -> int:
    args = ctx.args
    if args.before_deploy:
        checked = before_deploy(ctx.root, stage=args.stage, max_tools=args.max_tools)
        ctx.say(checked.report)
        return EXIT_CHECKS if checked.errors else EXIT_OK
    run = run_tests(ctx.root, stage=args.stage, only=args.only, models=args.models)
    ctx.say(run.report)
    return EXIT_OK if run.passed else EXIT_ERROR


def cmd_dev(ctx: _Ctx) -> int:
    args = ctx.args
    apps = [a.strip() for a in args.apps.split(",") if a.strip()] if args.apps else None
    return harness_dev(ctx.root, stage=args.stage, port=args.port, apps=apps, skip_build=args.skip_build,
                       models=_chosen_models(args, "autessa"))


def _chosen_models(args: argparse.Namespace, default: str) -> str:
    if getattr(args, "stub", False):
        return "stub"
    return getattr(args, "models", None) or default


def cmd_init(ctx: _Ctx) -> int:
    target = ctx.root / ctx.args.name
    written = init_project(ctx.args.template, ctx.args.name, target)
    ctx.say(f"Wrote {len(written)} files to {target}:")
    for path in written:
        ctx.say(f"  {path.relative_to(target).as_posix()}")
    ctx.say(f"Next: cd {ctx.args.name}, then autessa-cdk test, chat, diff --stage dev, deploy --stage dev.")
    return EXIT_OK


def _print_turn(ctx: _Ctx, turn: Any) -> None:
    for call in turn.tool_calls:
        args = json.dumps(call.get("arguments"), default=str)
        if call.get("ok"):
            ctx.say(f"  [tool] {call.get('name')}({args}) -> {call.get('result')}")
        else:
            ctx.say(f"  [tool] {call.get('name')}({args}) failed: {call.get('error')}")
    for line in turn.logs:
        ctx.say(f"  [log] {line}")
    if turn.error:
        return
    note = ""
    if turn.blocked:
        note = "  (blocked by the agent's firewall; this is its safe reply)"
    elif turn.stop_reason == "max_iterations":
        note = f"  (stopped after {turn.turns} model turns: the agent's maxIterations)"
    ctx.say(f"{ctx.args.agent}> {turn.reply if turn.reply is not None else ''}{note}")


def _prompted() -> Any:
    while True:
        try:
            yield input("you> ")
        except EOFError:
            return


def cmd_chat(ctx: _Ctx) -> int:
    args = ctx.args
    if args.stage:
        # The tenant's local-harness-agent answers with the agent's settings; its tools run in Autessa.
        try:
            deployed = deployed_chat(ctx.root, args.agent, stage=args.stage)
        except (HarnessError, StageError) as exc:
            ctx.warn(str(exc))
            return EXIT_ERROR
        ctx.warn(f"Chatting with {args.agent} in {args.stage} as {HARNESS_AGENT_NAME} "
                 f"(key from {deployed.credential_source}). Its tools run in Autessa.")
        try:
            return _converse(ctx, deployed, None)
        finally:
            deployed.close()
    models = _chosen_models(args, "autessa")
    app_user = {"email": args.as_user} if args.as_user else None
    h, conversation = harness_chat(ctx.root, args.agent, models=models, app_user=app_user)
    try:
        where = "stubbed replies" if models == "stub" else "Autessa, as the deployed agent would answer"
        return _converse(ctx, conversation, f"Chatting with {args.agent} ({where}). Its tools run here.")
    finally:
        h.close()


def _converse(ctx: _Ctx, conversation: Any, banner: str | None) -> int:
    args = ctx.args
    if args.message:
        messages: Any = iter(args.message)
    else:
        ctx.say(f"{banner + ' ' if banner else ''}Type exit or press Ctrl+D to stop.")
        messages = _prompted()
    for message in messages:
        if message.strip().lower() in ("exit", "quit"):
            break
        if not message.strip():
            continue
        turn = conversation.send(message)
        _print_turn(ctx, turn)
        if turn.error:
            ctx.warn(turn.error)
            return EXIT_ERROR
    return EXIT_OK


def cmd_deploy(ctx: _Ctx) -> int:
    worst = EXIT_OK
    if not ctx.args.skip_checks:
        checked = before_deploy(ctx.root, stage=ctx.args.stage, max_tools=_targets(ctx)[0].max_tools)
        if checked.errors:
            ctx.warn(checked.report)
            return EXIT_CHECKS
    for stage in _targets(ctx):
        manifest, result = _manifest_for(ctx, stage)
        client = ctx.factory(stage)
        digest = _upload(ctx, client, manifest, result)
        preview = client.preview(
            manifest, stage.name, prune=ctx.args.prune, manifest_hash=digest, **_stage_options(stage)
        )
        ctx.say(format_diff(preview, stage=stage.label, color=ctx.color))
        widening = count_widening(preview)
        if widening and not ctx.args.allow_widen:
            ctx.warn(f"Stopped: {widening} change(s) widen access. Review them, then deploy with --allow-widen.")
            return EXIT_WIDENS
        purchases = count_cost_bearing(preview)
        if purchases and not ctx.args.allow_purchase:
            ctx.warn(
                f"Stopped: {purchases} change(s) WILL PURCHASE (cost money). Review them, then deploy with --allow-purchase."
            )
            return EXIT_PURCHASE
        adoptions = count_adopted(preview)
        if adoptions and not ctx.args.adopt:
            ctx.warn(
                f"Stopped: {adoptions} change(s) ADOPT existing resources, and the project's version replaces them. "
                "Review them, then deploy with --adopt."
            )
            return EXIT_ADOPT
        deletions = count_destructive(preview)
        if deletions and not ctx.args.allow_destructive:
            ctx.warn(
                f"Stopped: {deletions} change(s) DELETE DATA (dropped columns). Review them, then deploy with --allow-destructive."
            )
            return EXIT_DESTRUCTIVE
        if not _confirm(ctx, f"Deploy to {stage.label}?"):
            ctx.say("Nothing deployed.")
            return EXIT_ERROR
        started = client.apply(
            manifest,
            stage.name,
            prune=ctx.args.prune,
            idempotency_key=apply_key(manifest, stage.name, ctx.args.prune),
            manifest_hash=digest,
            adopt=ctx.args.adopt,
            allow_destructive=ctx.args.allow_destructive,
            **_stage_options(stage),
        )
        ctx.say(f"Deployment {started.deployment_id} started.")
        if ctx.args.no_wait:
            continue
        done = client.wait_for_deployment(started.deployment_id or "", timeout=ctx.args.timeout)
        if done.status == "SUCCEEDED":
            ctx.say(f"Deployment {done.deployment_id} SUCCEEDED.")
        else:
            ctx.warn(f"Deployment {done.deployment_id} {done.status}: {done.error or 'no details'}")
            worst = EXIT_FAILED
        for line in format_outcome(done, preview):
            ctx.say(f"  {line}")
    return worst


def cmd_rollback(ctx: _Ctx) -> int:
    worst = EXIT_OK
    for stage in _targets(ctx):
        client = ctx.factory(stage)
        started = client.rollback(stage.name, to_deployment_id=ctx.args.to)
        ctx.say(f"Rollback {started.deployment_id} started for {stage.label}.")
        if ctx.args.no_wait:
            continue
        done = client.wait_for_deployment(started.deployment_id or "", timeout=ctx.args.timeout)
        ctx.say(f"Rollback {done.deployment_id} {done.status}.")
        if done.status not in ("SUCCEEDED", "ROLLED_BACK"):
            worst = EXIT_FAILED
    return worst


def _format_removal(preview: Any, label: str) -> str:
    lines = [f'Remove project "{preview.project}" from {label}:']
    for step in preview.steps:
        rows = f"  ({step.rows:,} rows)" if step.rows is not None else ""
        mark = "  DELETES DATA" if step.destructive else ""
        note = f"  {step.note}" if step.note else ""
        lines.append(f"  {step.action or '':<8} {step.kind or '':<16} {step.logical_id or ''}{rows}{mark}{note}")
    for w in preview.warnings or []:
        lines.append(f"  warning: {w}")
    if preview.deletes_data:
        lines.append("This DELETES DATA: the tables above go with all their rows.")
    if preview.needs_operator_approval:
        lines.append("An Autessa operator approves this removal before it runs.")
    return "\n".join(lines)


def _typed_project_name(ctx: _Ctx, project: str, label: str) -> str | None:
    if ctx.args.confirm is not None:
        return ctx.args.confirm
    if not sys.stdin.isatty():
        ctx.warn(f"Not a terminal: pass --confirm {project} to remove it without a prompt.")
        return None
    try:
        return input(f'Type the project name ("{project}") to remove it from {label}: ').strip()
    except EOFError:
        ctx.warn(f"No answer to read: pass --confirm {project} to remove it without a prompt.")
        return None


def cmd_remove(ctx: _Ctx) -> int:
    args = ctx.args
    project = args.project
    if not project:
        fragment, _ = load_project(ctx.root)
        project = (fragment.get("metadata") or {}).get("name")
        if not project:
            raise BuildError("The project has no name. Pass --project.")
    worst = EXIT_OK
    for stage in _targets(ctx):
        client = ctx.factory(stage)
        preview = client.remove_preview(project, stage.name, revoke_deploy_keys=args.revoke_deploy_keys)
        if args.json:
            ctx.say(json.dumps(preview.model_dump(by_alias=True, exclude_none=True, mode="json"), indent=2))
        else:
            ctx.say(_format_removal(preview, stage.label))
        if preview.nothing_to_remove:
            ctx.say(f'Project "{project}" has nothing left in {stage.label}.')
            continue
        if args.preview:
            continue
        if not preview.fingerprint:
            ctx.warn("The preview has no fingerprint, so nothing can be removed.")
            return EXIT_ERROR
        typed = _typed_project_name(ctx, project, stage.label)
        if typed != project:
            if typed is not None:
                ctx.warn(f'That is not "{project}". Nothing removed.')
            else:
                ctx.say("Nothing removed.")
            return EXIT_ERROR
        started = client.remove(
            project, stage.name, confirm=typed, fingerprint=preview.fingerprint, revoke_deploy_keys=args.revoke_deploy_keys
        )
        ctx.say(f"Removal {started.deployment_id} started for {stage.label}.")
        if args.no_wait:
            continue
        done = client.wait_for_deployment(started.deployment_id or "", timeout=args.timeout)
        if done.status == "SUCCEEDED":
            ctx.say(f"Removal {done.deployment_id} SUCCEEDED.")
        else:
            ctx.warn(f"Removal {done.deployment_id} {done.status}: {done.error or 'no details'}")
            worst = EXIT_FAILED
    return worst


def cmd_deployments(ctx: _Ctx) -> int:
    for stage in _targets(ctx):
        client = ctx.factory(stage)
        ctx.say(f"Deployments for {stage.label}:")
        rows = list(client.list_deployments(stage.name, limit=ctx.args.limit))
        if not rows:
            ctx.say("  none")
        for d in rows:
            ctx.say(f"  {d.deployment_id}  {d.status:<11}  {d.started_at or '':<25}  {d.finished_at or ''}")
    return EXIT_OK


def cmd_pull(ctx: _Ctx) -> int:
    stages = _targets(ctx)
    if len(stages) != 1:
        raise StageError("pull works on one stage, not a fanout group.")
    stage = stages[0]
    client = ctx.factory(stage)
    resources = [r for r in (ctx.args.resources or "").split(",") if r] or None
    exported = client.export(resources=resources, include=ctx.args.include.split(","), stage=stage.name)
    raw = exported.manifest
    manifest = raw.model_dump(by_alias=True, exclude_none=True, mode="json") if hasattr(raw, "model_dump") else dict(raw or {})
    out_file = ctx.root / "autessa.yaml"
    if out_file.exists() and not ctx.args.force:
        raise BuildError("autessa.yaml already exists. Pass --force to replace it.")
    keys = ("project", "metadata", "resources", "apps", "permissions", "variables")
    project = {k: manifest[k] for k in keys if k in manifest}
    written = 0
    for f in exported.files or []:
        rel = f.path or ""
        target = (ctx.root / rel).resolve()
        if ctx.root not in target.parents:
            raise BuildError(f"Refusing to write outside the project: {rel}")
        if target.exists() and not ctx.args.force:
            raise BuildError(f"{rel} already exists. Pass --force to replace it.")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(client.download(f.url or ""))
        written += 1
    out_file.write_text(yaml.safe_dump(project, sort_keys=False), encoding="utf-8")
    ctx.say(f"Wrote autessa.yaml and {written} file(s) from {stage.label}.")
    return EXIT_OK


def cmd_publish(ctx: _Ctx) -> int:
    args = ctx.args
    try:
        stage, result = publish(
            ctx.root,
            stage=args.stage,
            version=args.listing_version,
            changelog=args.changelog,
            release=args.release,
            notes=args.notes,
            client_factory=ctx.factory,
        )
    except ValueError as exc:  # a missing or wrong listing (ListingError), stage, version or release
        ctx.warn(f"Error: {exc}")
        return EXIT_ERROR
    if args.json:
        data = {"stage": stage.label, **result.model_dump(by_alias=True, exclude_none=True, mode="json")}
        ctx.say(json.dumps(data, indent=2))
        return EXIT_OK
    what = "already has" if result.unchanged else "created with" if result.created else "published"
    status = f" ({result.review_status})" if result.review_status else ""
    ctx.say(f"{stage.label} -> {result.slug} {what} version {result.version}{status}")
    for w in result.warnings or []:
        ctx.warn(f"warning: {w}")
    return EXIT_OK


MODEL_CHOICES = ("autessa", "stub")


def _model_options(sp: argparse.ArgumentParser) -> None:
    group = sp.add_mutually_exclusive_group()
    group.add_argument("--models", choices=MODEL_CHOICES,
                       help="Where agents' model turns come from: autessa (default; needs AUTESSA_API_KEY) or stub.")
    group.add_argument("--stub", action="store_true", help="Use stubbed model replies (the same as --models stub).")


EXIT_CODES_HELP = """exit codes:
  0  OK
  1  A request failed, a test failed, or the deployment FAILED
  2  Bad command-line usage
  3  Refused: a change widens access (deploy without --allow-widen, or diff --fail-on-widen)
  4  Refused: a change costs money (deploy without --allow-purchase)
  5  Refused: a change takes over an existing resource (deploy without --adopt)
  6  Refused: a change deletes data (deploy without --allow-destructive)
  7  Refused: the offline checks found a problem (test --before-deploy, or deploy without --skip-checks)
When several refusals apply, the lowest code wins."""


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="autessa-cdk", description="The Autessa CDK: test, build, preview and deploy Autessa projects.",
                                epilog=EXIT_CODES_HELP, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--version", action="version", version=f"autessa-cdk {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    def common(sp: argparse.ArgumentParser, stage: bool = True) -> None:
        sp.add_argument("--dir", default=".", help="The project folder (default: here).")
        sp.add_argument("--no-color", action="store_true", help="Plain text output.")
        if stage:
            sp.add_argument("--stage", required=True, help="A stage or fanout group from autessa.stages.yaml.")

    s = sub.add_parser("build", help="Write .autessa/manifest.json and .autessa/files/ (add .autessa/ to .gitignore).")
    common(s, stage=False)
    s.add_argument("--skip-build", action="store_true", help="Don't run the apps' build commands (use what is already built).")
    s.set_defaults(func=cmd_build)

    d = sub.add_parser("diff", help="Preview what a deploy would change.")
    common(d)
    d.add_argument("--prune", action="store_true", help="Include deletes of resources removed from the project.")
    d.add_argument("--json", action="store_true", help="Print the raw preview as JSON.")
    d.add_argument("--fail-on-widen", action="store_true", help="Exit 3 if any change widens access.")
    d.add_argument("--skip-build", action="store_true", help="Don't run the apps' build commands.")
    d.set_defaults(func=cmd_diff)

    dep = sub.add_parser("deploy", help="Apply the project to a stage.")
    common(dep)
    dep.add_argument("--prune", action="store_true", help="Delete resources removed from the project.")
    dep.add_argument("--yes", "-y", action="store_true", help="Do not ask for confirmation.")
    dep.add_argument("--no-wait", action="store_true", help="Return once the deploy has started.")
    dep.add_argument("--allow-widen", action="store_true", help="Apply changes that widen access (refused without it).")
    dep.add_argument("--allow-purchase", action="store_true",
                     help="Apply changes that cost money, such as buying a phone number (refused without it).")
    dep.add_argument("--adopt", action="store_true",
                     help="Take over resources already in the tenant under the project's names (refused without it).")
    dep.add_argument("--allow-destructive", action="store_true",
                     help="Delete the columns the project dropped, with their data (refused without it).")
    dep.add_argument("--timeout", type=float, default=1800.0, help="Seconds to wait (default 1800).")
    dep.add_argument("--skip-build", action="store_true", help="Don't run the apps' build commands.")
    dep.add_argument("--skip-checks", action="store_true", help="Do not run the offline checks first.")
    dep.set_defaults(func=cmd_deploy)

    t = sub.add_parser("test", help="Run tests/*.test.yaml against a fake Autessa: no account, no network.")
    common(t, stage=False)
    t.add_argument("--stage", help="Use this stage's variables.")
    t.add_argument("--only", help="Only cases whose name contains this.")
    t.add_argument("--before-deploy", action="store_true", help="Run the offline checks instead (exit 7 on a problem).")
    t.add_argument("--max-tools", type=int, help="The company's tool limit (default: the stage's limits.maxTools, then 200).")
    t.add_argument("--models", choices=MODEL_CHOICES,
                   help="Where agents' model turns come from (default: stubbed, unless a case sets models).")
    t.set_defaults(func=cmd_test)

    dv = sub.add_parser("dev", help="Serve the project's apps locally against a fake Autessa, with sample data.")
    common(dv, stage=False)
    dv.add_argument("--stage", help="Use this stage's variables.")
    dv.add_argument("--port", type=int, default=5400, help="The first app's port (default 5400).")
    dv.add_argument("--apps", help="Comma list of app logicalIds (default all).")
    dv.add_argument("--skip-build", action="store_true", help="Serve what is already built.")
    _model_options(dv)
    dv.set_defaults(func=cmd_dev)

    ch = sub.add_parser("chat", help="Talk to a project agent locally: Autessa answers as it would the deployed "
                                     "agent and its tools run here (or stubs answer). With --stage, chat with it "
                                     "in that stage's tenant.")
    common(ch, stage=False)
    ch.add_argument("agent", help="The agent's logicalId (or name).")
    ch.add_argument("--stage", help="Chat with it in this stage's tenant, with the stage's deploy key (it needs "
                                    "\"Chat with agents from your machine\"): it sets up the tenant's local-harness-agent "
                                    "with the "
                                    "agent's settings and talks to it; the agent's tools run in Autessa.")
    ch.add_argument("--as-user", help="The signed-in app user's email the agent sees (for agents that read it).")
    ch.add_argument("--message", "-m", action="append",
                    help="Send this message instead of reading from the terminal (repeat for more turns).")
    _model_options(ch)
    ch.set_defaults(func=cmd_chat)

    it = sub.add_parser("init", help="Start a new project from a template.")
    it.add_argument("template", choices=TEMPLATES, help="What to start: agent.")
    it.add_argument("name", help="The project's name; its folder is made here.")
    it.add_argument("--dir", default=".", help="Where to make the project folder (default: here).")
    it.set_defaults(func=cmd_init)

    r = sub.add_parser("rollback", help="Go back to an earlier deployment.")
    common(r)
    r.add_argument("--to", help="The deployment id to return to (default: the last good one).")
    r.add_argument("--yes", "-y", action="store_true")
    r.add_argument("--no-wait", action="store_true")
    r.add_argument("--timeout", type=float, default=1800.0)
    r.set_defaults(func=cmd_rollback)

    rm = sub.add_parser("remove", help="Remove the whole project from a stage: deletes everything it deployed there, "
                                       "tables with all their rows, after you type the project's name.")
    common(rm)
    rm.add_argument("--project", help="The project to remove (default: the project in --dir).")
    rm.add_argument("--confirm", help="The project's name, for pipelines and scripts that can't answer the prompt.")
    rm.add_argument("--preview", action="store_true", help="Only show what would be removed.")
    rm.add_argument("--revoke-deploy-keys", action="store_true",
                    help="Also revoke the deploy keys that deploy only this project.")
    rm.add_argument("--json", action="store_true", help="Print the preview as JSON.")
    rm.add_argument("--no-wait", action="store_true", help="Return once the removal has started.")
    rm.add_argument("--timeout", type=float, default=1800.0, help="Seconds to wait (default 1800).")
    rm.set_defaults(func=cmd_remove)

    ls = sub.add_parser("deployments", help="List past deployments.")
    common(ls)
    ls.add_argument("--limit", type=int, default=20)
    ls.set_defaults(func=cmd_deployments)

    pl = sub.add_parser("pull", help="Export a tenant into project files (autessa.yaml + sources).")
    common(pl)
    pl.add_argument("--resources", help="Comma-separated logical ids or kinds; what they depend on comes too (default: everything).")
    pl.add_argument("--include", default="source,apps", help="What to download (default: source,apps).")
    pl.add_argument("--force", action="store_true", help="Replace existing files.")
    pl.set_defaults(func=cmd_pull)

    pb = sub.add_parser("publish", help="Publish what the stage has deployed to the Marketplace, as the listing in "
                                         "autessa.listing.yaml (created the first time, then a new version each time). "
                                         "Needs the stage's deploy key with \"Publish to Marketplace\".")
    common(pb)
    pb.add_argument("--listing-version", help="The version, e.g. 1.2.0 (default 1.0.0, then the next patch); "
                                              "one the listing already has changes nothing.")
    pb.add_argument("--changelog", help="What changed in this version.")
    pb.add_argument("--release", choices=RELEASES,
                    help="draft (default, private to your company's listing editors), company (shown to your company) "
                         "or review (submitted; public listings wait for Autessa's review).")
    pb.add_argument("--notes", help="With --release review: notes for the reviewers.")
    pb.add_argument("--json", action="store_true", help="Print the result as JSON.")
    pb.set_defaults(func=cmd_publish)
    return p


def run(
    argv: Sequence[str] | None = None,
    *,
    out: TextIO | None = None,
    err: TextIO | None = None,
    client_factory: ClientFactory | None = None,
) -> int:
    """Run the CLI and return its exit code.

    0 ok, 1 error (a request failed or the deployment FAILED), 2 usage, 3 refused because a change
    widens access, 4 refused because a change costs money, 5 refused because a change takes over an
    existing resource, 6 refused because a change deletes data (the lowest wins when several apply),
    7 refused because the offline checks found a problem.
    """
    try:
        args = _parser().parse_args(argv)
    except SystemExit as exc:  # argparse: --help and --version exit 0, usage errors 2
        return EXIT_OK if exc.code in (0, None) else EXIT_USAGE
    ctx = _Ctx(args, out or sys.stdout, err or sys.stderr, client_factory or _default_client)
    try:
        return int(args.func(ctx))
    except (BuildError, ConstructError, StageError) as exc:
        ctx.warn(f"Error: {exc}")
        return EXIT_ERROR
    except AutessaError as exc:
        ctx.warn(f"Autessa error: {exc}")
        return EXIT_ERROR
    except HarnessError as exc:
        ctx.warn(f"Error: {exc}")
        return EXIT_ERROR
    except ScaffoldError as exc:
        ctx.warn(f"Error: {exc}")
        return EXIT_USAGE


def main() -> None:
    """Entry point for the ``autessa-cdk`` command."""
    raise SystemExit(run())
