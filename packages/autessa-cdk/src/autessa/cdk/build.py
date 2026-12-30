# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Turn a project into a Manifest v2 (``.autessa/manifest.json``) plus its files."""

from __future__ import annotations

import copy
import hashlib
import json
import re
import runpy
import shutil
import subprocess
import warnings
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path
from typing import Any

import yaml

from .constructs import APP_CAPABILITIES, Project
from .firewall import firewall_problems
from .wire import to_server_manifest

__all__ = [
    "BuildError",
    "BuildResult",
    "load_project",
    "build",
    "write_build_output",
    "validate_manifest",
    "resolve_variables",
    "manifest_schema",
    "sha256",
    "manifest_bytes",
    "normalize_placeholders",
    "references_in",
    "MANIFEST_INLINE_LIMIT",
    "manifest_hash",
    "CONFIG_FILES",
]

CONFIG_FILES = ("autessa.config.py", "autessa.yaml", "autessa.yml")
#: Manifests up to this size go inline in preview and apply; bigger ones are uploaded as
#: manifest.json and sent by ``manifestHash`` instead.
MANIFEST_INLINE_LIMIT = 4 * 1024 * 1024
OUT_DIR = ".autessa"
SKIP_DIRS = {"node_modules", ".git", ".autessa", "__pycache__", ".venv"}
_PLACEHOLDER = re.compile(r"\{\{\s*([A-Za-z_][A-Za-z0-9_]*)\s*\}\}")
#: Older placeholder spellings, rewritten to ``{{name}}`` at build.
_LEGACY_PLACEHOLDERS = (
    re.compile(r"\{\{\s*var\.([A-Za-z_][A-Za-z0-9_]*)\s*\}\}"),
    re.compile(r"\$\{\s*var\.([A-Za-z_][A-Za-z0-9_]*)\s*\}"),
)


def normalize_placeholders(node: Any) -> Any:
    """Rewrite ``{{var.name}}`` and ``${var.name}`` to ``{{name}}``, the one form the server fills in."""
    if isinstance(node, str):
        for pattern in _LEGACY_PLACEHOLDERS:
            node = pattern.sub(lambda m: "{{" + m.group(1) + "}}", node)
        return node
    if isinstance(node, list):
        return [normalize_placeholders(v) for v in node]
    if isinstance(node, dict):
        return {k: normalize_placeholders(v) for k, v in node.items()}
    return node

#: Reference fields that must name another resource's logical id. (A tool's connectorRefs may also name a connection
#: the tenant already has, by its id, so they are not checked here.)
_TABLE, _QUEUE, _TOOL = ("tables", "table"), ("workQueues", "work queue"), ("tools", "tool")
#: What each field of these kinds must name.
_KIND_REFS = {
    "liveCounts": {"table": _TABLE},
    "changeLogs": {"table": _TABLE},
    "archives": {"analyticsTable": _TABLE},
    "bucketFeeds": {"queue": _QUEUE, "tool": _TOOL, "fileTools": _TOOL, "connectionTools": _TOOL},
    "checks": {"queue": _QUEUE, "tool": _TOOL},
    "uploadTables": {"table": _TABLE, "queue": _QUEUE, "tool": _TOOL},
    "notifyTargets": {"senderTools": _TOOL, "adminTools": _TOOL},
}

_REF_FIELDS = (
    "toolRefs",
    "boundTools",
    "verifierToolId",
    "agentRefs",
    "tableRefs",
    "triggerRefs",
    "mcpServerRef",
    "autessaDbTableRef",
    "tableRef",
    "targetRef",
    "authSecretRef",
    "agentRef",
)


#: What a project can name with ``{{ref:...}}``.
_REFERABLE_KINDS = ("tables", "tools", "agents", "managers", "scheduledEvents", "webhooks", "mcpServers", "externalConnectors", "workQueues", "externalAgents")
_REF_TOKEN = re.compile(r"\{\{\s*ref:([A-Za-z][A-Za-z0-9_.-]*)\s*\}\}")


def references_in(text: str) -> list[str]:
    """The logical ids a text's ``{{ref:...}}`` tokens name, each once, in order."""
    return list(dict.fromkeys(_REF_TOKEN.findall(text)))


class BuildError(ValueError):
    """The project could not be turned into a manifest. The message says why."""


DEFAULT_APP_ENTRY = "index.html"
_ALL_TABLES = "TABLE"


def _check_references(manifest: Mapping[str, Any], files: Mapping[str, tuple[str, bytes]]) -> None:
    """Refuse a ``{{ref:...}}`` that names nothing in the project, in a tool (settings and source) or an
    app's files, at build, before anything is sent."""
    resources = manifest.get("resources") or {}
    apps = manifest.get("apps") or []
    known = {r.get("logicalId") for kind in _REFERABLE_KINDS for r in resources.get(kind) or []}
    known |= {a.get("logicalId") for a in apps}

    def text_of(digest: Any) -> str:
        # latin-1: the tokens are ASCII, and an app's binary files must not fail to decode.
        return files[digest][1].decode("latin-1") if digest in files else ""

    problems: list[str] = []

    def check(where: str, text: str) -> None:
        for name in references_in(text):
            if name not in known:
                problems.append(
                    f"{where} names {{{{ref:{name}}}}}, which is not a project table, tool, agent, "
                    "external agent, manager, schedule, webhook, MCP server, work queue or app."
                )

    for tool in resources.get("tools") or []:
        where = f'Tool "{tool.get("logicalId")}"'
        check(where, json.dumps(tool))
        source = tool.get("source")
        check(where, text_of(source.get("hash") if isinstance(source, Mapping) else tool.get("sourceHash")))
    for app in apps:
        for f in app.get("files") or []:
            check(f'App "{app.get("logicalId")}", file {f.get("path")},', text_of(f.get("hash")))
    if problems:
        raise BuildError(" ".join(problems))


def _squash(logical_id: str) -> str:
    """Case, dashes and underscores don't matter when a permission names a table."""
    return logical_id.replace("-", "").replace("_", "").upper()


def _masked_columns(t: Mapping[str, Any]) -> list[str]:
    return [str(c.get("columnName")) for c in (t.get("schema") or {}).get("columnDefinitions") or [] if c.get("masked") is True]


def _masked_writer_warning(role: str, table: str, columns: list[str]) -> str:
    """A role that can write a masked column it reads masked: an app that saves the whole row writes the placeholder."""
    many = len(columns) > 1
    named = ", ".join('"' + c + '"' for c in columns)
    return (
        f"Role {role}: it can write the masked column{'s' if many else ''} {named} "
        f'of table "{table}" but reads {"them" if many else "it"} masked, so an app that saves the whole row it read '
        "writes the placeholder over the real value. Give the table a rowLevelSecurity policy for this role with a "
        "column rule for each: visibility VISIBLE to read and write it, or writable: false to leave it unread and unchanged."
    )


def _check_role_permissions(manifest: Mapping[str, Any], warnings: list[str] | None = None) -> None:
    """Refuse a role's permission strings here, the way the deploy API would, so it isn't a 400 at deploy.

    Also warns (into ``warnings``) about masked columns a role can write but reads masked.
    """
    warn = warnings.append if warnings is not None else (lambda _w: None)
    tables = {_squash(t["logicalId"]): t for t in (manifest.get("resources") or {}).get("tables") or [] if "logicalId" in t}
    permissions = manifest.get("permissions") or {}
    for role in permissions.get("roles") or []:
        written = [*(role.get("tablePolicies") or []), *(p for p in permissions.get("rowLevelSecurity") or [] if p.get("role") == role.get("logicalId"))]
        policies = {p.get("table") for p in written}
        for p in written:
            writes = p.get("writeCheck") is not None or "WRITE" in (p.get("operations") or [])
            t = tables.get(_squash(str(p.get("table"))))
            if not writes or t is None:
                continue
            rules = {str(r.get("columnName")): r for r in p.get("columnRules") or []}
            blind = [
                c
                for c in _masked_columns(t)
                if c not in rules
                or (rules[c].get("writable") is not False and str(rules[c].get("visibility") or "").upper() != "VISIBLE")
            ]
            if blind:
                warn(_masked_writer_warning(str(role.get("logicalId")), str(t["logicalId"]), blind))
        for raw in role.get("permissions") or []:
            permission = str(raw).strip().upper()
            suffix = "_WRITE" if permission.endswith("_WRITE") else "_READ" if permission.endswith("_READ") else None
            table = permission[: -len(suffix)] if suffix else ""
            if not suffix or (table != _ALL_TABLES and _squash(table) not in tables):
                raise BuildError(
                    f'Role {role.get("logicalId")}: permission "{raw}" must be <table>_READ or <table>_WRITE, '
                    "where <table> is a table in this project, or TABLE for all of them."
                )
            if suffix == "_WRITE":
                for t in tables.values() if table == _ALL_TABLES else [tables[_squash(table)]]:
                    masked = _masked_columns(t)
                    if t["logicalId"] not in policies and masked:
                        warn(_masked_writer_warning(str(role.get("logicalId")), str(t["logicalId"]), masked))
            if suffix == "_READ":  # a read-only policy names every column
                for t in tables.values() if table == _ALL_TABLES else [tables[_squash(table)]]:
                    if t["logicalId"] not in policies and not (t.get("schema") or {}).get("columnDefinitions"):
                        raise BuildError(
                            f'Role {role.get("logicalId")}: table "{t["logicalId"]}" lists no columns, so it can\'t be '
                            "made read-only. Write out its table policy."
                        )


@dataclass
class BuildResult:
    """A built project: the manifest and the files it points to."""

    manifest: dict[str, Any]
    #: content hash ("sha256:<hex>") -> (project-relative path, bytes)
    files: dict[str, tuple[str, bytes]] = field(default_factory=dict)
    #: Settings in the project that the deploy API does not take (they are left out).
    warnings: list[str] = field(default_factory=list)

    @property
    def hashes(self) -> list[str]:
        return sorted(self.files)


def sha256(data: bytes) -> str:
    """The content hash used for build files: ``sha256:<hex>``."""
    return "sha256:" + hashlib.sha256(data).hexdigest()


def manifest_bytes(manifest: Mapping[str, Any]) -> bytes:
    """The manifest as it is uploaded and hashed: sorted keys, no extra spaces, UTF-8."""
    return json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def manifest_hash(manifest: Mapping[str, Any]) -> str:
    """The manifest's content hash, ``sha256:<hex>`` (sent as ``manifestHash``)."""
    return sha256(manifest_bytes(manifest))


def manifest_schema() -> dict[str, Any]:
    """The Manifest v2 JSON Schema bundled with this package."""
    text = resources.files("autessa.cdk").joinpath("schema/manifest_v2.schema.json").read_text(encoding="utf-8")
    return json.loads(text)


#: Where each kind of resource has firewall settings.
_FIREWALL_FIELDS = {
    "agents": ("firewall", "permission", "voiceWatermark"),
    "managers": ("voiceWatermark",),
    "tools": ("authGate", "disclosure", "toolCallChecks"),
}


def _is_firewall_error(err: Any) -> bool:
    """Whether a schema error is about firewall settings, which ``firewall_problems`` checks. The schema knows no variables
    there, nor the null that puts a setting back to its default, and its messages repeat the value."""
    at = list(err.absolute_path)
    if at[:1] == ["firewallPolicies"]:
        return True
    if at[:1] != ["resources"] or len(at) < 2:
        return False
    if at[1] in ("externalAgents", "companyFirewallSettings"):
        return err.validator != "required" and at[-1] != "logicalId"
    return any(name in at[2:] for name in _FIREWALL_FIELDS.get(at[1], ()))


def _check_firewall(manifest: Mapping[str, Any]) -> None:
    """Refuse what the deploy API would about the firewall, in the same words."""
    problems = firewall_problems(manifest)
    if problems:
        raise BuildError(" ".join(problems))


def validate_manifest(manifest: Mapping[str, Any], schema: Mapping[str, Any] | None = None) -> None:
    """Check a manifest against the Manifest v2 schema. Raises :class:`BuildError` listing every problem."""
    import jsonschema

    _check_firewall(manifest)
    validator = jsonschema.Draft202012Validator(schema or manifest_schema())
    errors = sorted(
        (e for e in validator.iter_errors(manifest) if not _is_firewall_error(e)), key=lambda e: list(e.absolute_path)
    )
    if errors:
        lines = []
        for err in errors[:20]:
            where = "/".join(str(p) for p in err.absolute_path) or "(top)"
            lines.append(f"  {where}: {err.message}")
        more = f"\n  ...and {len(errors) - 20} more" if len(errors) > 20 else ""
        raise BuildError("The manifest does not match the Manifest v2 schema:\n" + "\n".join(lines) + more)


class _WordLoader(yaml.SafeLoader):
    """Reads plain words as the other languages do. ON, OFF, YES and NO are text, and only ``true`` and ``false`` are
    booleans; a date or a time such as 12:30 is text; and 010 is ten."""


_YAML = "tag:yaml.org,2002:"
_WordLoader.yaml_implicit_resolvers = {
    k: [(tag, regex) for tag, regex in v if tag not in (_YAML + "bool", _YAML + "timestamp", _YAML + "int", _YAML + "float")]
    for k, v in yaml.SafeLoader.yaml_implicit_resolvers.items()
}
for _tag, _pattern, _first in (
    ("bool", r"^(?:true|True|TRUE|false|False|FALSE)$", "tTfF"),
    ("int", r"^[-+]?[0-9]+$", "-+0123456789"),
    ("float", r"^[-+]?(?:\.[0-9]+|[0-9]+(?:\.[0-9]*)?)(?:[eE][-+]?[0-9]+)?$", "-+.0123456789"),
):
    _WordLoader.add_implicit_resolver(_YAML + _tag, re.compile(_pattern), list(_first))
_WordLoader.add_constructor(_YAML + "int", lambda loader, node: int(loader.construct_scalar(node)))


def _keep_firewall_words(data: dict[str, Any], words: dict[str, Any]) -> None:
    """Put the firewall settings of ``words`` into ``data``, the same file read with YAML's older rules: there ``status: ON``
    is ``true``. Everything else in the file stays as it was read."""

    def copy_over(to: Any, source: Any, fields: Sequence[str]) -> None:
        if isinstance(to, dict) and isinstance(source, dict):
            to.update({name: source[name] for name in fields if name in source})

    def inside(entry: Any, name: str) -> Any:
        return entry.get(name) if isinstance(entry, dict) else None

    resources_, theirs = data.get("resources"), words.get("resources")
    if not isinstance(resources_, dict) or not isinstance(theirs, dict):
        return
    copy_over(resources_, theirs, ("externalAgents", "companyFirewallSettings"))
    for kind, settings in (("agents", "agent"), ("managers", "manager"), ("tools", "tool")):
        for entry, source in zip(resources_.get(kind) or [], theirs.get(kind) or []):
            copy_over(entry, source, ("firewall",))
            mine, other = inside(entry, settings), inside(source, settings)
            if kind == "tools":
                copy_over(mine, other, _FIREWALL_FIELDS["tools"])
                continue
            copy_over(inside(mine, "voiceConfig"), inside(other, "voiceConfig"), ("voiceWatermark",))
            if kind == "agents" and isinstance(inside(mine, "tools"), list):
                for tool, tool_source in zip(mine["tools"], other["tools"]):
                    copy_over(tool, tool_source, ("permission",))


def load_project(root: Path) -> tuple[dict[str, Any], str]:
    """Load the project in ``root`` and return (manifest fragment, config file name).

    ``autessa.config.py`` must create a :class:`Project` (named ``project`` or
    ``app``, or the only one it makes). ``autessa.yaml`` holds the same
    shape as the manifest: ``metadata``, ``resources``, ``permissions`` and
    ``variables``.
    """
    for name in CONFIG_FILES:
        path = root / name
        if not path.exists():
            continue
        if name.endswith(".py"):
            namespace = runpy.run_path(str(path), run_name="autessa_config")
            project = namespace.get("project") or namespace.get("app")
            if not isinstance(project, Project):
                found = [v for v in namespace.values() if isinstance(v, Project)]
                if len(found) != 1:
                    raise BuildError(f"{name} must create one Project (call it `project`).")
                project = found[0]
            return project.to_fragment(), name
        text = path.read_text(encoding="utf-8")
        data = yaml.safe_load(text) or {}
        if not isinstance(data, dict):
            raise BuildError(f"{name} must be a mapping.")
        _keep_firewall_words(data, yaml.load(text, Loader=_WordLoader))  # noqa: S506 - a SafeLoader subclass
        if "project" in data and "metadata" not in data:
            data["metadata"] = {"name": data.pop("project")}
        return data, name
    raise BuildError(f"No project found in {root}. Add autessa.config.py or autessa.yaml.")


def _all_logical_ids(frag: Mapping[str, Any]) -> dict[str, str]:
    ids: dict[str, str] = {}

    def add(kind: str, items: Any) -> None:
        for item in items or []:
            lid = item.get("logicalId")
            if not lid:
                raise BuildError(f"A {kind} entry has no logicalId.")
            if lid in ids:
                raise BuildError(f"The logical id {lid!r} is used twice ({ids[lid]} and {kind}).")
            ids[lid] = kind

    for kind, items in (frag.get("resources") or {}).items():
        add(kind, items)
    for kind, items in (frag.get("permissions") or {}).items():
        # Server-shaped grants and row-level security entries have no logicalId.
        add(kind, [i for i in items or [] if kind == "roles" or (isinstance(i, Mapping) and "logicalId" in i)])
    add("apps", frag.get("apps"))
    return ids


def _check_refs(frag: Mapping[str, Any], ids: Mapping[str, str]) -> None:
    problems: list[str] = []

    def walk(node: Any, owner: str) -> None:
        if isinstance(node, dict):
            owner = node.get("logicalId", owner)
            for key, value in node.items():
                if key in _REF_FIELDS:
                    refs = value if isinstance(value, list) else [value]
                    for ref in refs:
                        if isinstance(ref, str) and ref and not _PLACEHOLDER.search(ref) and ref not in ids:
                            problems.append(f"{owner}.{key} points to {ref!r}, which is not in the project")
                else:
                    walk(value, owner)
        elif isinstance(node, list):
            for value in node:
                walk(value, owner)

    walk(frag.get("resources"), "")
    for key in (frag.get("resources") or {}).get("appKeys") or []:
        for scope in key.get("scopes") or []:
            if scope.get("ref") not in ids:
                problems.append(f"{key['logicalId']}.scopes points to {scope.get('ref')!r}, which is not in the project")
    for content in (frag.get("resources") or {}).get("content") or []:
        if ids.get(str(content.get("table"))) != "tables":
            problems.append(f"{content['logicalId']}.table points to {content.get('table')!r}, which is not a project table")
    for step in (frag.get("resources") or {}).get("upgradeSteps") or []:
        if ids.get(str(step.get("tool"))) != "tools":
            problems.append(f"{step['logicalId']}.tool points to {step.get('tool')!r}, which is not a project tool")
    for kind, fields in _KIND_REFS.items():
        for entry in (frag.get("resources") or {}).get(kind) or []:
            for field_name, (wanted, called) in fields.items():
                value = entry.get(field_name)
                for ref in value if isinstance(value, list) else [value]:
                    if ref is not None and ids.get(str(ref)) != wanted:
                        problems.append(f"{entry['logicalId']}.{field_name} points to {ref!r}, which is not a project {called}")
    for archive in (frag.get("resources") or {}).get("archives") or []:
        source = archive.get("source") or {}
        if "table" in source and ids.get(str(source["table"])) != "tables":
            problems.append(f"{archive['logicalId']}.source.table points to {source['table']!r}, which is not a project table")
        if "changeLog" in source and ids.get(str(source["changeLog"])) != "changeLogs":
            problems.append(
                f"{archive['logicalId']}.source.changeLog points to {source['changeLog']!r}, which is not a project change log")
    into = [a.get("analyticsTable") for a in (frag.get("resources") or {}).get("archives") or []]
    for twice in sorted({str(t) for t in into if into.count(t) > 1}):
        problems.append(f"Two archives copy into the table {twice!r}")
    for kind, called in (("changeLogs", "change logs"), ("uploadTables", "upload tables")):
        tables = [e.get("table") for e in (frag.get("resources") or {}).get(kind) or []]
        for twice in sorted({str(t) for t in tables if tables.count(t) > 1}):
            problems.append(f"The table {twice!r} has two {called}")
    perms = frag.get("permissions") or {}
    walk(perms.get("rowLevelSecurity"), "")
    for grant in perms.get("grants") or []:
        res = grant.get("resource")
        if res and res not in ids:
            problems.append(f"{grant.get('logicalId')}.resource points to {res!r}, which is not in the project")
    for scope in perms.get("apiKeyScopes") or []:
        for g in scope.get("grants") or []:
            if g.get("resource") not in ids:
                problems.append(f"{scope.get('logicalId')} grants {g.get('resource')!r}, which is not in the project")
    role_only = perms.get("roleOnlyTables") or []
    for table in role_only:
        if ids.get(str(table)) != "tables":
            problems.append(f"roleOnlyTables names {table!r}, which is not a project table")
    for role in perms.get("roles") or []:
        table = (role.get("members") or {}).get("table")
        if table is None:
            continue
        if ids.get(str(table)) != "tables":
            problems.append(f"{role['logicalId']}.members points to {table!r}, which is not a project table")
        elif table not in role_only:
            problems.append(
                f"{role['logicalId']}.members come from {table!r}, so give it role_only=True. "
                "Otherwise anyone who can write to it could give themselves the role"
            )
    for rls in perms.get("rowLevelSecurity") or []:
        for role in (rls.get("roles") or []) + ([rls["role"]] if rls.get("role") else []):
            if role not in ids:
                problems.append(f"{rls.get('logicalId')}.roles points to {role!r}, which is not in the project")
    if problems:
        raise BuildError("Some references are broken:\n  " + "\n  ".join(problems))


#: The ids a trigger's action names, in its execution request.
_TRIGGER_TARGETS = (
    ("invokeToolActionConfig", "toolExecutionRequest", "toolId"),
    ("invokeAgentActionConfig", "agentExecutionRequest", "agentId"),
    ("invokeManagerActionConfig", "managerExecutionRequest", "managerId"),
)


def _check_dependencies(frag: Mapping[str, Any], ids: Mapping[str, str]) -> None:
    """Refuse what a resource needs deployed first (``resourceDependencies``) or a trigger runs, when it isn't in the
    project. The checks before this one name most broken references more exactly; this catches the rest."""
    problems: list[str] = []
    for lid, needs in (frag.get("resourceDependencies") or {}).items():
        if lid not in ids:
            problems.append(f"resourceDependencies names {lid!r}, which is not in the project")
        for ref in needs or []:
            if isinstance(ref, str) and ref not in ids and not _PLACEHOLDER.search(ref):
                problems.append(f"{lid} refers to {ref!r}, which is not in the project")
    for trg in (frag.get("resources") or {}).get("triggers") or []:
        for key, request, field_name in _TRIGGER_TARGETS:
            ref = ((trg.get(key) or {}).get(request) or {}).get(field_name)
            if isinstance(ref, str) and ref not in ids and not _PLACEHOLDER.search(ref):
                problems.append(f"Trigger {trg.get('logicalId')} runs {ref!r}, which is not in the project")
    if problems:
        raise BuildError("Some references are broken:\n  " + "\n  ".join(problems))


def _check_upload_keys(frag: Mapping[str, Any]) -> None:
    """Upload keys act with no person behind them, so the role they act under must be the narrowest kind: held by
    nobody, and only able to write its own table. The deploy API refuses anything wider; this says so at build."""
    perms = frag.get("permissions") or {}
    roles = {r.get("logicalId"): r for r in perms.get("roles") or [] if isinstance(r, Mapping)}
    problems: list[str] = []
    for upload in (frag.get("resources") or {}).get("uploadTables") or []:
        keys = upload.get("uploadKeys")
        if keys is None:
            continue
        where = f'Upload table "{upload.get("logicalId")}": uploadKeys '
        if not isinstance(keys, Mapping) or not keys.get("managedBy") or not keys.get("actsAs"):
            problems.append(where + "needs managedBy (the project role whose people make the keys) and actsAs (the "
                            "project role the keys act under).")
            continue
        if not upload.get("uploadKeysOnly"):
            problems.append(where + "needs uploadKeysOnly, so its keys can only send files.")
        managed_by, acts_as, table = str(keys["managedBy"]), str(keys["actsAs"]), str(upload.get("table"))
        if managed_by == acts_as:
            problems.append(where + "needs two roles: the keys can't act under the role of the people who make them.")
            continue
        if managed_by not in roles:
            problems.append(where + f'managedBy names "{managed_by}", which isn\'t a project role.')
        role = roles.get(acts_as)
        if role is None:
            problems.append(where + f'actsAs names "{acts_as}", which isn\'t a project role.')
            continue
        narrow = where + f'actsAs role "{acts_as}" must be only "{table}_WRITE": '
        if role.get("assignments") or role.get("members") is not None:
            problems.append(narrow + "nobody may hold it but the keys.")
            continue
        wider = [p for p in role.get("permissions") or [] if _squash(str(p).strip()) != _squash(f"{table}_WRITE")]
        if wider:
            problems.append(narrow + f'it also has "{wider[0]}".')
            continue
        policies = role.get("tablePolicies") or []
        others = [t for t in (p.get("table") or p.get("tableRef") for p in policies) if t != table]
        if others:
            problems.append(narrow + f'it also reaches table "{others[0]}".')
            continue
        if len(policies) > 1:
            problems.append(narrow + "it has more than one policy.")
            continue
        rls_tables = []
        for rule in perms.get("rowLevelSecurity") or []:
            if acts_as == rule.get("role") or acts_as in (rule.get("roles") or []):
                rls_tables.append(rule.get("table") or rule.get("tableRef"))
        if any(t != table for t in rls_tables):
            problems.append(narrow + f'rowLevelSecurity gives it table "{next(t for t in rls_tables if t != table)}".')
            continue
        if not policies and not role.get("permissions") and not rls_tables:
            problems.append(narrow + "it has no policy, so its keys couldn't add a file.")
    if problems:
        raise BuildError("Upload keys are set up wrong:\n  " + "\n  ".join(problems))


#: Most values one side of a directory rule may list (departments plus titles), and the longest value.
_DIRECTORY_MAX_VALUES = 100
_DIRECTORY_MAX_LENGTH = 255
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+$")


def _directory_problems(lid: str, directory: Any) -> list[str]:
    """Problems with one team's ``directory`` rule; it must name at least one value, on a side that names one."""
    if not isinstance(directory, Mapping):
        return [f"Team {lid}: directory must be {{ members?, leads? }}."]
    out: list[str] = []
    for k in directory:
        if k not in ("members", "leads"):
            out.append(f'Team {lid}: directory has no "{k}". It takes members and leads.')
    sides = 0
    for side in ("members", "leads"):
        match = directory.get(side)
        if side not in directory:
            continue
        sides += 1
        if not isinstance(match, Mapping):
            out.append(f"Team {lid}: directory {side} must be {{ departments?, titles? }}.")
            continue
        count = 0
        for k in match:
            if k not in ("departments", "titles"):
                out.append(f'Team {lid}: directory {side} has no "{k}". It takes departments and titles.')
        for field_name in ("departments", "titles"):
            if field_name not in match:
                continue
            values = match[field_name]
            if not isinstance(values, list):
                out.append(f"Team {lid}: directory {side}.{field_name} must be a list.")
                continue
            seen: set[str] = set()
            for v in values:
                text = v.strip() if isinstance(v, str) else ""
                if not text:
                    out.append(f"Team {lid}: directory {side}.{field_name} has an empty value.")
                elif len(text) > _DIRECTORY_MAX_LENGTH:
                    out.append(f"Team {lid}: a directory {side}.{field_name} value is longer than {_DIRECTORY_MAX_LENGTH} characters.")
                elif text.lower() in seen:
                    out.append(f'Team {lid}: directory {side}.{field_name} lists "{text}" twice.')
                else:
                    seen.add(text.lower())
            count += len(values)
        if count == 0:
            out.append(f"Team {lid}: directory {side} names no department or title.")
        if count > _DIRECTORY_MAX_VALUES:
            out.append(f"Team {lid}: directory {side} may list at most {_DIRECTORY_MAX_VALUES} values.")
    if sides == 0:
        out.append(f"Team {lid}: a directory rule needs at least one department or title, for members or for leads.")
    return out


def _check_teams(frag: Mapping[str, Any], ids: Mapping[str, str]) -> None:
    """Refuse project teams the deploy API would: a team needs a name, no two teams share a name (roles and grants name
    a team by it), ``managedBy`` names a project team (the team itself is allowed), ``leads`` are email addresses, a
    directory rule names at least one department or title, and someone runs the team: ``leads``, ``managedBy``, or a
    directory rule with a ``leads`` side."""
    problems: list[str] = []
    by_name: dict[str, str] = {}
    for t in (frag.get("permissions") or {}).get("teams") or []:
        lid = str(t.get("logicalId"))
        name = t.get("name").strip() if isinstance(t.get("name"), str) else ""
        if not name:
            problems.append(f"Team {lid} needs a name.")
        elif name.lower() in by_name:
            problems.append(
                f'Teams {by_name[name.lower()]} and {lid} are both named "{name}". Roles and grants name a team by its '
                "name, so each needs its own."
            )
        else:
            by_name[name.lower()] = lid
        managed_by = t.get("managedBy")
        if managed_by is not None and ids.get(str(managed_by)) != "teams":
            problems.append(
                f'Team {lid}: managedBy names "{managed_by}", which isn\'t a project team. Name a Team in this project, '
                "or the team itself."
            )
        leads = t.get("leads")
        if leads is not None and not isinstance(leads, list):
            problems.append(f"Team {lid}: leads must be a list of email addresses.")
        seen: set[str] = set()
        for e in leads if isinstance(leads, list) else []:
            email = e.strip() if isinstance(e, str) else ""
            # A {{variable}} is filled in at deploy, so it can't be checked here.
            if not _PLACEHOLDER.search(email) and not _EMAIL.match(email):
                problems.append(f'Team {lid}: leads lists "{e}", which isn\'t an email address.')
            elif email.lower() in seen:
                problems.append(f'Team {lid}: leads lists "{email}" twice.')
            else:
                seen.add(email.lower())
        directory = t.get("directory")
        if directory is not None:
            problems.extend(_directory_problems(lid, directory))
        has_rule_leads = isinstance(directory, Mapping) and directory.get("leads") is not None
        if not (isinstance(leads, list) and leads) and managed_by is None and not has_rule_leads:
            problems.append(
                f"Team {lid} would have nobody to run it: give it leads (company members' emails), a managedBy team, "
                "or a directory rule with a leads side."
            )
    if problems:
        raise BuildError("Teams are set up wrong:\n  " + "\n  ".join(problems))


def work_queue_grant_refusal(logical_id: str) -> str:
    """Why the deploy API refused a grant on a work queue, up to 0.4.0.

    .. deprecated:: Work queues are shared like any other resource now: a grant may name one, and the build no longer
       refuses it. A queue a deploy creates is private (to the person deploying, company admins and what the project's
       grants share it with), so grant ``USE`` on it to whoever runs the tools that add its work. Kept so 0.4.0 code
       still runs; it will be removed in a later release.
    """
    warnings.warn(
        "work_queue_grant_refusal is deprecated: the build no longer refuses grants on work queues.",
        DeprecationWarning,
        stacklevel=2,
    )
    return (
        f'A grant names work queue "{logical_id}". Work queues have no sharing: anyone in the company may add work to '
        "one, and each item runs as the person who added it, so grant USE on the tools its items run instead."
    )


#: Resource kinds that have no sharing, so no grant may name them.
_UNSHARED_KINDS = (
    "content", "upgradeSteps", "liveCounts", "changeLogs", "bucketFeeds", "checks", "uploadTables", "notifyTargets",
    "metrics", "alarms", "archives", "externalAgents", "companyFirewallSettings",
)
_SECRET_GRANT_LEVELS = (
    "Secrets are shared for use: give USE, or REVEAL on a secret marked revealable. Manage a secret in Autessa."
)
_APP_KEY_GRANT_LEVELS = "App keys are use-only: give USE. Nobody can view, rotate or widen a key through a grant."
_REVEAL_ONLY_SECRETS = "REVEAL is only for secretRefs."


def _grant_refusal(logical_id: str, kind: str | None, level: Any) -> str | None:
    """Why the deploy API would refuse a grant of ``level`` on ``logical_id`` of ``kind``, or None.

    A secretRef takes VIEW or USE (READ and WRITE are the same: Use) or REVEAL; an app key takes VIEW or USE; REVEAL is
    only for secretRefs; and content, upgrade steps, live counts, change logs, bucket feeds, checks, upload tables,
    notify targets, metrics, alarms, external agents and Company Firewall Settings have no sharing. Whether a secret is
    sealed is known only in the tenant: the deploy preview refuses REVEAL on one.
    """
    if kind in _UNSHARED_KINDS:
        return (
            f'A grant names "{logical_id}" ({kind}), which has no sharing. Grants can name types, secretRefs, appKeys, '
            "phoneNumbers and workQueues among the project's other resources."
        )
    lvl = level.strip().upper() if isinstance(level, str) else ""
    if kind == "secretRefs":
        ok = lvl in ("VIEW", "READ", "USE", "WRITE", "REVEAL")
        return None if ok else f'Grant on "{logical_id}": {_SECRET_GRANT_LEVELS}'
    if kind == "appKeys":
        return None if lvl in ("VIEW", "READ", "USE", "WRITE") else f'Grant on "{logical_id}": {_APP_KEY_GRANT_LEVELS}'
    return f'Grant on "{logical_id}": {_REVEAL_ONLY_SECRETS}' if lvl == "REVEAL" else None


def _check_grants(frag: Mapping[str, Any], ids: Mapping[str, str]) -> None:
    """Refuse a grant the deploy API would: a level the resource's kind doesn't offer, or a kind with no sharing."""
    problems = [
        p
        for g in (frag.get("permissions") or {}).get("grants") or []
        if (p := _grant_refusal(str(g.get("resource")), ids.get(str(g.get("resource"))), g.get("level"))) is not None
    ]
    if problems:
        raise BuildError(" ".join(problems))


def _check_app_capabilities(apps: Sequence[Mapping[str, Any]]) -> None:
    """Refuse an app capability the deploy API doesn't know, or one listed twice."""
    problems: list[str] = []
    for app in apps:
        caps = app.get("capabilities")
        if caps is None:
            continue
        lid = str(app.get("logicalId"))
        if not isinstance(caps, list):
            problems.append(f"App {lid}: capabilities must be a list.")
            continue
        seen: set[str] = set()
        for c in caps:
            if c not in APP_CAPABILITIES:
                problems.append(f'App {lid}: "{c}" is not an app capability. Use {", ".join(APP_CAPABILITIES)}.')
            elif c in seen:
                problems.append(f"App {lid}: capabilities lists {c} twice.")
            else:
                seen.add(c)
    if problems:
        raise BuildError(" ".join(problems))


#: A metric name the platform keeps for itself.
_RESERVED_METRIC_NAMES = ("ProjectAlarmsInAlarm",)


def _check_metrics(frag: Mapping[str, Any]) -> None:
    """The project's metrics and alarms, checked together the way the deploy API does."""
    res = frag.get("resources") or {}
    metrics = [m for m in res.get("metrics") or [] if isinstance(m, Mapping)]
    alarms = [a for a in res.get("alarms") or [] if isinstance(a, Mapping)]
    problems: list[str] = []
    if len(metrics) > 50:
        problems.append(f"The project declares {len(metrics)} metrics; at most 50.")
    if len(alarms) > 50:
        problems.append(f"The project declares {len(alarms)} alarms; at most 50.")
    by_name: dict[str, Mapping[str, Any]] = {}
    by_id: dict[str, Mapping[str, Any]] = {}
    for m in metrics:
        name = str(m.get("name") or m.get("logicalId"))
        if name.lower() in (n.lower() for n in _RESERVED_METRIC_NAMES):
            problems.append(f'Metric "{m.get("logicalId")}": "{name}" is a name the platform keeps for its own metrics. Pick another.')
        if name.lower() in by_name:
            problems.append(f'Two metrics are named "{name}".')
        by_name.setdefault(name.lower(), m)
        by_id[str(m.get("logicalId"))] = m
    names = {str(m.get("name") or m.get("logicalId")): m for m in metrics}
    for a in alarms:
        watched = str(a.get("metric"))
        m = names.get(watched) or by_id.get(watched)
        if m is None:
            problems.append(f'Alarm "{a.get("logicalId")}" watches "{watched}", which isn\'t one of the project\'s metrics.')
            continue
        for dim in a.get("dimensions") or {}:
            if dim not in (m.get("dimensions") or []):
                problems.append(
                    f'Alarm "{a.get("logicalId")}": the metric "{m.get("name") or m.get("logicalId")}" has no dimension "{dim}".'
                )
    if problems:
        raise BuildError("Metrics and alarms are set up wrong:\n  " + "\n  ".join(problems))


def _app_sources(root: Path, app: Mapping[str, Any], run_build: bool) -> list[tuple[str, bytes]]:
    """The app's source files, as ``autessa app push`` sends them: (app-relative path, bytes).

    Autessa builds the app itself, so the sources are sent, not a build. ``build_command``
    still runs first when it is set (for example to generate files), and its ``out_dir`` is
    left out.
    """
    folder = (root / app["dir"]).resolve()
    if not folder.is_dir():
        raise BuildError(f"App {app['logicalId']}: folder {app['dir']} does not exist.")
    command = app.get("buildCommand")
    if command and run_build:
        result = subprocess.run(command, cwd=folder, shell=True)
        if result.returncode != 0:
            raise BuildError(f"App {app['logicalId']}: `{command}` failed (exit {result.returncode}).")
    skip = set(SKIP_DIRS)
    if app.get("outDir"):
        skip.add(Path(app["outDir"]).parts[0])
    out = []
    for path in sorted(folder.rglob("*")):
        rel = path.relative_to(folder)
        if any(part in skip for part in rel.parts) or not path.is_file():
            continue
        out.append((rel.as_posix(), path.read_bytes()))
    if not out:
        raise BuildError(f"App {app['logicalId']}: folder {app['dir']} has no files.")
    return out


_GRANT_KINDS = {"tools": "tools", "agents": "agents", "managers": "managers", "tables": "tables"}


def _app_grants(app: Mapping[str, Any], ids: Mapping[str, str]) -> dict[str, Any] | None:
    """Check an app's ``grants``: every name is a project resource of that kind, and the app is not
    COMPANY_MEMBERS (those apps act as each viewer, so grants don't apply)."""
    grants = app.get("grants")
    if grants is None:
        return None
    lid = app.get("logicalId")
    if not isinstance(grants, Mapping):
        raise BuildError(f"App {lid}: grants must be a mapping of tools, agents, managers and tables.")
    mode = str((app.get("auth") or {}).get("mode") or "").upper()
    if mode == "COMPANY_MEMBERS":
        raise BuildError(f"App {lid}: grants don't apply to a COMPANY_MEMBERS app, which acts as each viewer.")
    problems: list[str] = []
    for key in grants:
        if key not in _GRANT_KINDS:
            problems.append(f"grants has an unknown kind {key!r}")

    def check(kind: str, name: Any) -> None:
        if not isinstance(name, str) or ids.get(name) != _GRANT_KINDS[kind]:
            problems.append(f"grants {kind} names {name!r}, which is not a {kind[:-1]} in the project")

    for kind in ("tools", "agents", "managers"):
        for name in grants.get(kind) or []:
            check(kind, name)
    for entry in grants.get("tables") or []:
        check("tables", entry.get("table") if isinstance(entry, Mapping) else entry)
    if problems:
        raise BuildError(f"App {lid}: " + "; ".join(problems) + ".")
    return dict(grants)


def build(root: Path | str = ".", *, skip_build: bool = False, fragment: Mapping[str, Any] | None = None) -> BuildResult:
    """Build the manifest for the project in ``root`` (without writing anything).

    Args:
        skip_build: Don't run the apps' ``build_command`` (use what is already built).
        fragment: Use this manifest fragment instead of loading the project.
    """
    root = Path(root).resolve()
    if fragment is None:
        fragment, _ = load_project(root)
    frag = normalize_placeholders(copy.deepcopy(dict(fragment)))
    resources_ = frag.setdefault("resources", {})
    ids = _all_logical_ids(frag)
    _check_refs(frag, ids)
    _check_teams(frag, ids)
    _check_grants(frag, ids)
    _check_upload_keys(frag)
    _check_metrics(frag)

    files: dict[str, tuple[str, bytes]] = {}

    def add_file(rel: str, data: bytes) -> str:
        digest = sha256(data)
        files[digest] = (rel, data)
        return digest

    for kind in ("tools", "types", "content"):
        for item in resources_.get(kind) or []:
            src = item.get("source")
            if isinstance(src, Mapping):  # already {path, hash}: hash the file on disk again
                src = src.get("path")
            if not src:
                continue
            path = (root / src).resolve()
            if not path.is_file():
                raise BuildError(f"{item['logicalId']}: source file {src} does not exist.")
            item["sourceHash"] = add_file(Path(src).as_posix(), path.read_bytes())

    app_warnings: list[str] = []
    apps: list[dict[str, Any]] = [dict(a) for a in frag.get("apps") or [] if "dir" not in a]
    for app in apps:
        _app_grants(app, ids)
    for app in list(resources_.get("customApps") or []) + [a for a in frag.get("apps") or [] if "dir" in a]:
        app_files = []
        for rel, data in _app_sources(root, app, not skip_build):
            digest = add_file(f"{Path(app['dir']).as_posix().rstrip('/')}/{rel}", data)
            app_files.append({"path": rel, "hash": digest, "size": len(data)})
        spec: dict[str, Any] = {"logicalId": app["logicalId"], "name": app.get("name") or app["logicalId"]}
        if app.get("description"):
            spec["description"] = app["description"]
        spec.update(files=app_files, publish=app.get("publish", True))
        if app.get("deleteMissingFiles") is not None:  # left out, the platform deletes missing files
            spec["deleteMissingFiles"] = app["deleteMissingFiles"]
        entry = app.get("entry")
        if entry not in (None, DEFAULT_APP_ENTRY):
            if not any(f["path"] == entry for f in app_files):
                raise BuildError(f"App {app['logicalId']}: entry {entry!r} is not one of its files.")
            spec["entry"] = entry
        for key in ("customDomain", "auth"):
            if app.get(key):
                spec[key] = app[key]
        if app.get("capabilities") is not None:
            spec["capabilities"] = list(app["capabilities"])
        grants = _app_grants(app, ids)
        if grants is not None:
            spec["grants"] = grants
        apps.append(spec)

    _check_app_capabilities(apps)
    _check_dependencies(frag, ids)

    by_path = {rel: digest for digest, (rel, _data) in files.items()}
    file_refs = [
        {"path": rel, "hash": digest, "size": len(data)}
        for digest, (rel, data) in sorted(files.items(), key=lambda kv: kv[1][0])
    ]
    manifest, warnings = to_server_manifest(
        frag, files=file_refs, apps=apps, source_hash=lambda p: by_path.get(Path(p).as_posix())
    )
    _check_role_permissions(manifest, warnings)
    _check_firewall({**manifest, "firewallPolicies": frag.get("firewallPolicies")})
    _check_references(manifest, files)
    validate_manifest(manifest)
    return BuildResult(manifest=manifest, files=files, warnings=app_warnings + warnings)


def write_build_output(result: BuildResult, root: Path | str = ".") -> Path:
    """Write ``.autessa/manifest.json`` and ``.autessa/files/`` and return the manifest path."""
    out = Path(root).resolve() / OUT_DIR
    files_dir = out / "files"
    if files_dir.exists():
        shutil.rmtree(files_dir)
    files_dir.mkdir(parents=True, exist_ok=True)
    for _digest, (rel, data) in result.files.items():
        dest = files_dir / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    manifest_path = out / "manifest.json"
    manifest_path.write_text(json.dumps(result.manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    gitignore = out / ".gitignore"
    if not gitignore.exists():
        gitignore.write_text("*\n", encoding="utf-8")
    return manifest_path


def resolve_variables(manifest: Mapping[str, Any], values: Mapping[str, Any]) -> dict[str, Any]:
    """Fill ``{{name}}`` placeholders with a stage's values, to see locally what the server will apply.

    ``diff`` and ``deploy`` do not use this to send: they send the stage's variables and
    the server fills them in. They call it only to report a missing required variable early.

    A string that is only a placeholder takes the value's own type (a number
    stays a number). Placeholders for names that are neither declared nor
    given are left as they are. Raises :class:`BuildError` when a required
    variable has no value.
    """
    raw = manifest.get("variables") or {}
    declared = dict(raw) if isinstance(raw, Mapping) else {v["name"]: v for v in raw}
    merged: dict[str, Any] = {}
    for name, var in declared.items():
        var = var or {}
        if "defaultValue" in var or "default" in var:
            merged[name] = var.get("defaultValue", var.get("default"))
    merged.update(values)
    missing = [n for n, v in declared.items() if (v or {}).get("required") and merged.get(n) is None]
    if missing:
        raise BuildError(f"No value for required variable(s): {', '.join(sorted(missing))}. Set them in the stage.")

    def fill(node: Any) -> Any:
        if isinstance(node, str):
            whole = _PLACEHOLDER.fullmatch(node.strip())
            if whole and whole.group(1) in merged:
                return merged[whole.group(1)]
            return _PLACEHOLDER.sub(
                lambda m: str(merged[m.group(1)]) if m.group(1) in merged else m.group(0), node
            )
        if isinstance(node, list):
            return [fill(v) for v in node]
        if isinstance(node, dict):
            return {k: (v if k == "variables" else fill(v)) for k, v in node.items()}
        return node

    return fill(dict(manifest))
