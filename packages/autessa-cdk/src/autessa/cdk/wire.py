# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Turn the project fragment the constructs build into the deploy API's Manifest v2.

The deploy API applies resources in the marketplace bundle shape: each resource keeps its
``logicalId``, tables carry an AutessaDB ``schema``, tools a ``tool`` plus ``source``,
agents an ``agent`` with ``toolRefs``. Types carry their ``.as`` source by hash, secret
references only a name, and phone numbers a ``number`` or ``requirement`` plus ``routing``. Apps go in the top-level ``apps`` list as source
files, grants name their principal by type, row-level security is written per table and
role, and firewall settings are attached to agents.

Entries that already have the server's shape (for example a pulled ``autessa.yaml``)
pass through unchanged.
"""

from __future__ import annotations

import copy
from collections.abc import Callable, Mapping
from typing import Any

__all__ = ["to_server_manifest", "RESOURCE_KINDS"]

#: Resource kinds the deploy API takes, in apply order.
RESOURCE_KINDS = (
    "secretRefs",
    "types",
    "tables",
    "tools",
    "agents",
    "managers",
    "scheduledEvents",
    "webhooks",
    "mcpServers",
    "externalConnectors",
    "phoneNumbers",
    "appKeys",
)

_PRINCIPAL_TYPES = {"ROLE": "ROLE", "GROUP": "TEAM", "TEAM": "TEAM", "MEMBER": "USER", "USER": "USER", "COMPANY": "COMPANY"}


def _drop_none(d: Mapping[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in d.items() if v is not None and v != [] and v != {}}


def _default_value(column_type: str, value: Any) -> dict[str, Any]:
    if isinstance(value, bool):
        return {"columnType": column_type, "booleanValue": value}
    if isinstance(value, int):
        return {"columnType": column_type, "integerValue": value}
    if isinstance(value, float):
        return {"columnType": column_type, "floatValue": value}
    if isinstance(value, (list, tuple)):
        return {"columnType": column_type, "multiSelectValue": list(value)}
    return {"columnType": column_type, "textValue": str(value)}


def _column(col: Mapping[str, Any], vectorized: set[str]) -> dict[str, Any]:
    if "columnName" in col:
        return dict(col)
    ctype = col.get("type")
    out = {
        "columnName": col.get("name"),
        "columnType": ctype,
        "required": False if col.get("nullable") is None else not col["nullable"],
        "indexed": col.get("indexed"),
        "masked": bool(col.get("masked") or col.get("sensitive")) or None,
        "allowedValues": col.get("options"),
        "vectorizeField": True if col.get("name") in vectorized else None,
    }
    if col.get("nullable") is None:
        out.pop("required")
    if col.get("default") is not None:
        out["defaultValue"] = _default_value(str(ctype), col["default"])
    return _drop_none(out)


def _trigger(trg: Mapping[str, Any]) -> dict[str, Any]:
    out = {k: v for k, v in trg.items() if k not in ("logicalId", "tableRef")}
    return _drop_none(out)


def _table(t: Mapping[str, Any], triggers: list[dict[str, Any]]) -> dict[str, Any]:
    if "schema" in t:
        return dict(t)
    vectorized = set(t.get("vectorize") or [])
    schema = _drop_none(
        {
            "tableName": t.get("name") or t["logicalId"],
            "columnDefinitions": [_column(c, vectorized) for c in t.get("columns") or []],
            "dbTriggers": [_trigger(x) for x in triggers] or None,
            "knowledgeBase": t.get("knowledgeBase"),
            "indexes": t.get("indexes"),
        }
    )
    return _drop_none({"logicalId": t["logicalId"], "schema": schema, "seedData": t.get("seedData")})


def _tool(t: Mapping[str, Any], source_hash: Callable[[str], str | None]) -> dict[str, Any]:
    if "sourceHash" not in t and isinstance(t.get("source"), Mapping):
        out = dict(t)
        digest = source_hash(str(out["source"].get("path") or ""))
        if digest:
            out["source"] = {**out["source"], "hash": digest}
        return out
    tool = dict(t.get("tool") or {})
    tool.setdefault("name", t.get("name") or t["logicalId"])
    if t.get("inputSchema") is not None:
        tool.setdefault("inputSchema", t["inputSchema"])
    if t.get("outputSchema") is not None:
        tool.setdefault("outputSchema", t["outputSchema"])
    out: dict[str, Any] = {"logicalId": t["logicalId"], "tool": tool, "connectorRefs": t.get("connectorRefs")}
    src = t.get("source")
    if isinstance(src, Mapping):
        src = src.get("path")
    if isinstance(src, str):
        digest = t.get("sourceHash") or source_hash(src)
        if digest:
            out["source"] = {"path": src, "hash": digest}
    return _drop_none(out)


def _type(t: Mapping[str, Any], source_hash: Callable[[str], str | None]) -> dict[str, Any]:
    out: dict[str, Any] = {
        "logicalId": t["logicalId"],
        "name": t.get("name"),
        "description": t.get("description"),
        "script": t.get("script"),
    }
    src = t.get("source")
    if isinstance(src, Mapping):
        path = src.get("path")
        digest = (source_hash(str(path)) if path else None) or src.get("hash") or t.get("sourceHash")
        out["source"] = _drop_none({"path": path, "hash": digest})
    elif isinstance(src, str):
        digest = t.get("sourceHash") or source_hash(src)
        out["source"] = {"path": src, "hash": digest} if digest else src
    elif t.get("sourceHash"):
        out["sourceHash"] = t["sourceHash"]
    return _drop_none(out)


def _secret_ref(s: Mapping[str, Any]) -> dict[str, Any]:
    # A name only: a secret's value is never part of a manifest.
    return _drop_none({"logicalId": s["logicalId"], "name": s.get("name"), "description": s.get("description")})


def _phone_number(n: Mapping[str, Any]) -> dict[str, Any]:
    out = dict(n)
    routing = out.get("routing")
    if isinstance(routing, Mapping):
        routing = dict(routing)
        if isinstance(routing.get("externalAgent"), Mapping):
            routing["externalAgent"] = _drop_none(routing["externalAgent"])
        out["routing"] = _drop_none(routing)
    if isinstance(out.get("requirement"), Mapping):
        out["requirement"] = _drop_none(out["requirement"])
    return _drop_none(out)


def _principal(p: Mapping[str, Any], role_names: Mapping[str, str]) -> dict[str, Any]:
    if "type" in p:
        return dict(p)
    kind = str(p.get("kind", "")).upper()
    ptype = _PRINCIPAL_TYPES.get(kind, kind)
    ref = p.get("ref")
    if ptype == "USER":
        return {"type": "USER", "email": ref}
    if ptype == "ROLE":
        return {"type": "ROLE", "name": role_names.get(str(ref), ref)}
    if ptype == "COMPANY":
        return {"type": "COMPANY"}
    return {"type": ptype, "name": ref}


def _permissions(perms: Mapping[str, Any], warnings: list[str]) -> dict[str, Any]:
    roles_in = perms.get("roles") or []
    role_names = {r["logicalId"]: r.get("name") or r["logicalId"] for r in roles_in}
    roles = []
    for r in roles_in:
        roles.append(
            _drop_none(
                {
                    "logicalId": r["logicalId"],
                    "name": r.get("name"),
                    "description": r.get("description"),
                    "tablePolicies": r.get("tablePolicies"),
                    "assignments": r.get("assignments"),
                    "permissions": r.get("permissions"),
                }
            )
        )
    grants = []
    for g in perms.get("grants") or []:
        grants.append(
            {"resource": g.get("resource"), "principal": _principal(g.get("principal") or {}, role_names), "level": g.get("level")}
        )
    rls = []
    for rule in perms.get("rowLevelSecurity") or []:
        if "role" in rule and "table" in rule:
            rls.append(dict(rule))
            continue
        ops = {str(o).upper() for o in rule.get("operations") or ["READ"]}
        for role in rule.get("roles") or []:
            entry: dict[str, Any] = {"table": rule.get("tableRef"), "role": role}
            if rule.get("predicate") is not None:
                entry["rowPredicate"] = rule["predicate"]
            if ops & {"WRITE", "DELETE"}:
                entry["writeCheck"] = "SAME_AS_READ"
            rls.append(entry)
        if not rule.get("roles"):
            warnings.append(f"Row-level security {rule.get('logicalId')}: no roles, so it applies to nobody.")
    scopes = []
    for s in perms.get("apiKeyScopes") or []:
        if "keyName" in s:
            scopes.append(dict(s))
            continue
        scopes.append(
            {
                "logicalId": s["logicalId"],
                "keyName": s.get("name") or s["logicalId"],
                "resources": [g["resource"] for g in s.get("grants") or [] if g.get("resource")],
            }
        )
    return _drop_none({"grants": grants, "roles": roles, "rowLevelSecurity": rls, "apiKeyScopes": scopes})


def _variables(variables: Any) -> dict[str, Any]:
    if isinstance(variables, Mapping):
        return {k: dict(v or {}) for k, v in variables.items()}
    out: dict[str, Any] = {}
    for v in variables or []:
        spec = _drop_none(
            {
                "description": v.get("description"),
                "defaultValue": None if v.get("default") is None else str(v["default"]),
                "required": v.get("required"),
            }
        )
        out[v["name"]] = spec
    return out


def to_server_manifest(
    frag: Mapping[str, Any],
    *,
    files: list[dict[str, Any]],
    apps: list[dict[str, Any]],
    source_hash: Callable[[str], str | None] = lambda _p: None,
) -> tuple[dict[str, Any], list[str]]:
    """Build the deploy API's Manifest v2 from a project fragment.

    Args:
        frag: The fragment (``metadata``, ``resources``, ``permissions``, ``firewallPolicies``, ``variables``).
        files: Every file by content hash: ``[{path, hash, size}]``.
        apps: The apps, already turned into ``{logicalId, name, description, files, publish}`` and any of
            ``entry``, ``customDomain`` and ``auth``.
        source_hash: Looks up the hash of a project file by its path.

    Returns:
        (manifest, warnings): warnings name settings the deploy API does not take.
    """
    frag = copy.deepcopy(dict(frag))
    warnings: list[str] = []
    res_in = dict(frag.get("resources") or {})
    triggers_by_table: dict[str, list[dict[str, Any]]] = {}
    for trg in res_in.pop("triggers", None) or []:
        triggers_by_table.setdefault(str(trg.get("tableRef")), []).append(trg)
    res_in.pop("customApps", None)

    policies = {p["logicalId"]: p for p in frag.get("firewallPolicies") or [] if "agent" not in p}
    firewall: list[dict[str, Any]] = [dict(p) for p in frag.get("firewallPolicies") or [] if "agent" in p]
    resources: dict[str, Any] = {}
    for kind in RESOURCE_KINDS:
        items = res_in.pop(kind, None) or []
        out = []
        for item in items:
            if kind == "tables":
                out.append(_table(item, triggers_by_table.pop(item["logicalId"], [])))
            elif kind == "tools":
                out.append(_tool(item, source_hash))
            elif kind == "types":
                out.append(_type(item, source_hash))
            elif kind == "secretRefs":
                out.append(_secret_ref(item))
            elif kind == "phoneNumbers":
                out.append(_phone_number(item))
            elif kind == "agents":
                agent = dict(item)
                ref = agent.pop("firewallPolicyRef", None)
                if ref:
                    policy = policies.get(ref)
                    setting = (policy or {}).get("policy") or (policy or {}).get("setting") or {}
                    firewall.append({"logicalId": f"{ref}.{agent['logicalId']}", "agent": agent["logicalId"], "setting": setting})
                if agent.get("name") and isinstance(agent.get("agent"), dict):
                    agent["agent"].setdefault("name", agent.pop("name"))
                out.append(agent)
            elif kind == "managers":
                mgr = dict(item)
                if mgr.get("name") and isinstance(mgr.get("manager"), dict):
                    mgr["manager"].setdefault("name", mgr.pop("name"))
                out.append(mgr)
            else:
                out.append(dict(item))
        if out:
            resources[kind] = out
    for lid in triggers_by_table:
        warnings.append(f"Triggers on {lid}: that table is not in the project; skipped.")
    for kind in res_in:
        if res_in[kind]:
            warnings.append(f"resources.{kind} is not a kind the deploy API takes; skipped.")
    attached = {f["logicalId"].split(".", 1)[0] for f in firewall}
    for lid in policies:
        if lid not in attached:
            warnings.append(f"Firewall policy {lid} is not used by any agent; skipped.")

    metadata = dict(frag.get("metadata") or {})
    manifest: dict[str, Any] = {"schemaVersion": 2}
    if metadata.get("name"):
        manifest["project"] = metadata["name"]
    if metadata:
        manifest["metadata"] = metadata
    manifest["resources"] = resources
    if apps:
        manifest["apps"] = apps
    perms = _permissions(frag.get("permissions") or {}, warnings)
    if perms:
        manifest["permissions"] = perms
    if firewall:
        manifest["firewallPolicies"] = firewall
    variables = _variables(frag.get("variables"))
    if variables:
        manifest["variables"] = variables
    if frag.get("resourceDependencies"):
        manifest["resourceDependencies"] = frag["resourceDependencies"]
    manifest["files"] = files
    return manifest, warnings
