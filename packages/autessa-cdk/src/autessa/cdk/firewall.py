# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""What a project says about the AI Application Firewall, checked offline.

That is an agent's ``firewall``, external agents, Company Firewall Settings, what an agent may do with its tools, and a
tool's own settings. The names, values and limits come from the deploy API's schema, so nothing here lists them. What
depends on several settings or on the tenant, the deploy preview checks.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

__all__ = [
    "FIREWALL_POLICY_GONE",
    "FIREWALL_SETTINGS",
    "firewall_config_problems",
    "firewall_problems",
    "firewall_references",
    "company_firewall_problems",
    "old_tool_settings",
    "permission_problems",
    "setting_problems",
    "tool_setting_problems",
]

#: Every firewall setting there is, from the deploy API's schema: ``agentFirewall``, ``companyFirewallSettings``,
#: ``authGate``, ``disclosure`` and ``toolCallChecks``.
FIREWALL_SETTINGS: Mapping[str, Mapping[str, Any]] = json.loads(
    (Path(__file__).parent / "schema" / "firewall-settings.json").read_text(encoding="utf-8")
)["settings"]

_PERMISSION = FIREWALL_SETTINGS["agentFirewall"]["properties"]["tools"]["properties"]["defaults"]["properties"]["permission"]
_ON_OFF = FIREWALL_SETTINGS["agentFirewall"]["properties"]["status"]
_REF = re.compile(r"\{\{\s*ref:([A-Za-z][A-Za-z0-9_.-]*)\s*\}\}")
_MAX_NAME = 120


def _is_placeholder(value: Any) -> bool:
    """A ``{{variable}}`` is filled in at deploy, so only the deploy preview can check it."""
    return isinstance(value, str) and "{{" in value


def _is_whole(value: Any) -> bool:
    return not isinstance(value, bool) and (isinstance(value, int) or (isinstance(value, float) and value.is_integer()))


def _length(text: str) -> int:
    """As the deploy API counts: a character outside the basic plane, such as an emoji, is two."""
    return len(text.encode("utf-16-le", "surrogatepass")) // 2


def _choices(values: list[str]) -> str:
    return values[0] if len(values) == 1 else f"{', '.join(values[:-1])} or {values[-1]}"


def _objects(value: Any) -> list[tuple[int, Mapping[str, Any]]]:
    """The objects in a list, each with its place in it. A variable can stand in for the list, or for one of them."""
    return [(i, v) for i, v in enumerate(value) if isinstance(v, Mapping)] if isinstance(value, (list, tuple)) else []


def _inside(value: Any, name: str) -> Any:
    return value.get(name) if isinstance(value, Mapping) else None


#: Settings somebody may look for in an agent's ``verification``, and where they are.
_COMPANY_VERIFICATION = {"methods", "passphrase", "verifiedForMinutes", "maxAttempts", "lockoutMinutes", "lockoutEnds"}
_WHERE_TO_SET_IT = (
    "How people verify is set for the whole company, in Company Firewall Settings. verification.skipMethods lists the "
    "ways that this agent doesn't use."
)


def setting_problems(schema: Mapping[str, Any], value: Any, path: str = "", *, show: bool = True) -> list[str]:
    """What is wrong with ``value``, in the words the deploy API uses.

    ``None`` puts a setting back to its default, so it is never wrong. ``show=False`` never repeats a value.
    """
    if value is None or _is_placeholder(value):
        return []
    properties = schema.get("properties")
    if properties:
        if not isinstance(value, Mapping):
            return [f"{path or 'The settings'} must be an object."]
        out: list[str] = []
        for name, v in value.items():
            at = f"{path}.{name}" if path else str(name)
            if name in properties:
                out.extend(setting_problems(properties[name], v, at, show=show))
            elif path == "verification" and name in _COMPANY_VERIFICATION:
                out.append(f'"{at}" isn\'t a setting. {_WHERE_TO_SET_IT}')
            else:
                has = f"{path} has" if path else "The settings are"
                out.append(f'"{at}" isn\'t a setting. {has} {", ".join(properties)}.')
        return out
    if "enum" in schema:
        allowed = f"{path} must be {_choices(schema['enum'])}"
        if value in schema["enum"]:
            return []
        return [f'{allowed}, not "{value}".' if show and isinstance(value, str) else f"{allowed}."]
    if "items" in schema:
        if not isinstance(value, (list, tuple)):
            return [f"{path} must be a list."]
        most = schema.get("maxItems", len(value))
        out = [f"{path} can have at most {most} entries."] if len(value) > most else []
        for i, v in enumerate(value[:most]):
            out.extend(setting_problems(schema["items"], v, f"{path}[{i}]", show=show))
        return out
    if "minimum" in schema:
        if not _is_whole(value):
            return [f"{path} must be a whole number."]
        inside = schema["minimum"] <= value <= schema["maximum"]
        return [] if inside else [f"{path} must be {schema['minimum']} to {schema['maximum']}."]
    if schema.get("type") == "string":
        if not isinstance(value, str):
            return [f"{path} must be text."]
        if not value.strip():
            return [f"{path} can't be empty."]
        most = schema["maxLength"]
        return [f"{path} can be at most {most} characters."] if _length(value) > most else []
    return []


# -- what is gone ---------------------------------------------------------------

FIREWALL_POLICY_GONE = (
    "Firewall policies are gone: each agent has its own firewall config. Set it on the agent, for example "
    "firewall: { userInputs: { promptInjection: 'BLOCK' } }."
)

_OLD_TOOL_SETTINGS = (
    ("authGate", "enabled", "status"),
    ("authGate", "freshnessMinutes", "verifiedForMinutes"),
    ("authGate", "passphraseId", "passphrase"),
    ("disclosure", "path", "recordPath"),
    ("disclosure", "sensitive", "returnsSensitiveData"),
)
_OLD_METHODS = {"TOTP": "AUTHENTICATOR_CODE", "PUSH_APPROVE": "APPROVE_ON_PHONE", "WORD_OF_DAY": "WORD_OF_THE_DAY"}


def old_tool_settings(tool: Any) -> list[str]:
    """The old names in a tool's settings, each with the one that took its place."""

    def names(of: str) -> list[str]:
        block = _inside(tool, of)
        return [
            f"{of}.{old} is now {of}.{now}"
            for where, old, now in _OLD_TOOL_SETTINGS
            if where == of and isinstance(block, Mapping) and old in block
        ]

    methods = _inside(_inside(tool, "authGate"), "methods")
    old = [m for m in methods if isinstance(m, str) and m in _OLD_METHODS] if isinstance(methods, (list, tuple)) else []
    return [*names("authGate"), *(f"the method {m} is now {_OLD_METHODS[m]}" for m in old), *names("disclosure")]


# -- one resource ---------------------------------------------------------------


def tool_setting_problems(tool: Any) -> list[str]:
    """The problems with a tool's ``authGate``, ``disclosure`` and ``toolCallChecks``."""
    old = old_tool_settings(tool)
    if old:
        return [
            f"has settings with their old names: {', '.join(old)}. On and off are ON and OFF, and returnsSensitiveData "
            "is YES, NO or UNKNOWN."
        ]
    return [
        problem
        for block in ("disclosure", "authGate", "toolCallChecks")
        for problem in setting_problems(FIREWALL_SETTINGS[block], _inside(tool, block), block)
    ]


def permission_problems(tools: Any) -> list[str]:
    """The problems with what an agent may do with each of its ``tools``."""
    return [
        problem
        for i, tool in _objects(tools)
        for problem in setting_problems(_PERMISSION, tool.get("permission"), f"tools[{i}].permission")
    ]


#: Text that somebody wrote, where WAIT_FOR_APPROVAL is only a word.
_WRITTEN = re.compile(
    r"\.list\[\d+\]$|\.(rule|tool|mcpServer|recordPath|passphrase)$|^blockedResponseText$"
)


def _approvals(value: Any, path: str = "") -> Iterator[str]:
    """Where a config says WAIT_FOR_APPROVAL, except in text that somebody wrote."""
    if isinstance(value, (list, tuple)):
        for i, v in enumerate(value):
            yield from _approvals(v, f"{path}[{i}]")
    elif isinstance(value, Mapping):
        for k, v in value.items():
            yield from _approvals(v, f"{path}.{k}" if path else str(k))
    elif value == "WAIT_FOR_APPROVAL" and not _WRITTEN.search(path):
        yield path


def firewall_config_problems(config: Any, *, external: bool) -> list[str]:
    """The problems with an agent's firewall config. ``external``: the agent runs in the customer's own app."""
    if isinstance(config, str) or (isinstance(config, Mapping) and "policy" in config):
        return [FIREWALL_POLICY_GONE]
    problems = setting_problems(FIREWALL_SETTINGS["agentFirewall"], config)
    if problems or not isinstance(config, Mapping):
        return problems
    if external:
        for at in _approvals(config):
            problems.append(
                f"{at} can't be WAIT_FOR_APPROVAL on an external agent, because approving needs a company admin who "
                f"signs in to Autessa. Use VERIFY_FIRST or {'BLOCKED' if at.endswith('permission') else 'BLOCK'}."
            )
    for i, tool in _objects(_inside(config.get("tools"), "list")):
        at = f"tools.list[{i}]"
        if "tool" not in tool:
            problems.append(f"{at}.tool is needed: the tool's name.")
        if external:
            if "mcpServerId" in tool:
                problems.append(f"{at}.mcpServerId is for an Autessa agent. Use mcpServer, the server's name in the app.")
        elif "mcpServer" in tool:
            problems.append(f"{at}.mcpServer is for an external agent. Use mcpServerId, the ID of the server in Autessa.")
        elif "mcpServerId" not in tool:
            problems.append(
                f"{at}.mcpServerId is needed: two servers can use the same tool name. A tool that was added to Autessa "
                "is set up in its own config instead."
            )
    if external:
        problems += [
            f"data.sensitiveRecordLimits[{i}].toolId is for an Autessa agent. Use tool, the name the app calls the tool by."
            for i, limit in _objects(_inside(config.get("data"), "sensitiveRecordLimits"))
            if "toolId" in limit
        ]
    return problems


def firewall_references(config: Any) -> tuple[list[str], list[str]]:
    """The project's tools and MCP servers that a config names, by logical id: ``(tools, MCP servers)``."""
    tools, data = _inside(config, "tools"), _inside(config, "data")
    entries = [e for _, e in [*_objects(_inside(tools, "list")), *_objects(_inside(data, "sensitiveRecordLimits"))]]

    def named(field: str) -> list[str]:
        ids = [e.get(field) for e in entries]
        return list(dict.fromkeys(x for x in ids if isinstance(x, str) and not _is_placeholder(x)))

    return named("toolId"), named("mcpServerId")


def company_firewall_problems(value: Any) -> list[str]:
    """The problems with Company Firewall Settings. Never repeats a value: it may be a passphrase."""
    if isinstance(value, Mapping) and "passphrases" in value:
        return [
            "passphrases never go in a project. Add one in Company Firewall Settings or with an API key, and give its "
            "name here, with passphrase."
        ]
    problems = setting_problems(FIREWALL_SETTINGS["companyFirewallSettings"], value, show=False)
    methods = _inside(value, "methods")
    if problems or not isinstance(methods, (list, tuple)):
        return problems
    known = [m for m in methods if isinstance(m, str) and not _is_placeholder(m)]
    return [f"{m} is in methods twice." for m in dict.fromkeys(known) if known.count(m) > 1]


def external_agent_name_is_wrong(name: Any) -> bool:
    return not isinstance(name, str) or not name.strip() or _length(name) > _MAX_NAME


# -- the whole manifest ---------------------------------------------------------


def firewall_problems(manifest: Mapping[str, Any]) -> list[str]:
    """Every problem with what the manifest says about the firewall."""
    out: list[str] = []
    res = manifest.get("resources") or {}
    kind_of = {str(r.get("logicalId")): kind for kind, entries in res.items() for _, r in _objects(entries)}

    def entries(kind: str) -> list[Mapping[str, Any]]:
        return [r for _, r in _objects(res.get(kind))]

    def say(where: str, problems: list[str]) -> None:
        out.extend(f"{where}{p}" for p in problems)

    def watermark(settings: Any) -> list[str]:
        mark = _inside(_inside(settings, "voiceConfig"), "voiceWatermark")
        return setting_problems(_ON_OFF, mark, "voiceConfig.voiceWatermark")

    if manifest.get("firewallPolicies"):
        out.append(FIREWALL_POLICY_GONE)
    names: dict[str, str] = {}
    for a in entries("agents"):
        where = f'Agent "{a.get("logicalId")}"'
        if a.get("firewallPolicy") is not None or a.get("firewallPolicyRef") is not None:
            out.append(f"{where}: {FIREWALL_POLICY_GONE}")
        agent = a.get("agent")
        if isinstance(_inside(agent, "name"), str):
            names[agent["name"].lower()] = str(a.get("logicalId"))
        say(f"{where}: ", permission_problems(_inside(agent, "tools")))
        say(f"{where}: ", watermark(agent))
        if a.get("firewall") is None:
            continue
        problems = firewall_config_problems(a["firewall"], external=False)
        say(f"{where}, firewall: ", problems)
        if problems:
            continue
        tools, servers = firewall_references(a["firewall"])
        for ref in tools:
            if kind_of.get(ref) != "tools":
                out.append(f'{where}, firewall: toolId "{ref}" isn\'t a tool in the project.')
        for ref in servers:
            if kind_of.get(ref) != "mcpServers":
                out.append(f'{where}, firewall: mcpServerId "{ref}" isn\'t an MCP server in the project.')
    for m in entries("managers"):
        where = f'Multi-Agent "{m.get("logicalId")}"'
        say(f"{where}: ", watermark(m.get("manager")))
        if "firewall" in m:
            out.append(f"{where} can't have a firewall. A Multi-Agent uses the firewall configs of its agents.")
    for t in entries("tools"):
        problems = tool_setting_problems(t.get("tool"))
        old = bool(problems) and problems[0].startswith("has settings")
        say(f'Tool "{t.get("logicalId")}"{" " if old else ": "}', problems)
    external: dict[str, str] = {}
    for a in entries("externalAgents"):
        lid = str(a.get("logicalId"))
        where = f'External agent "{lid}"'
        for key in a:
            if key not in ("logicalId", "name", "firewall"):
                hint = f" Autessa makes the firewallId. Use {{{{ref:{lid}}}}} where you need it." if key == "firewallId" else ""
                out.append(f'{where} has no "{key}".{hint}')
        name = a.get("name", lid)
        if external_agent_name_is_wrong(name):
            out.append(f"{where}: name must be 1 to {_MAX_NAME} characters.")
        else:
            same = name.strip().lower()
            if same in external:
                out.append(f'External agents "{external[same]}" and "{lid}" are both named "{name}". Give each its own name.')
            if same in names:
                out.append(f'External agent "{lid}" has the same name as the agent "{names[same]}". Give it another name.')
            external[same] = lid
        say(f"{where}, firewall: ", firewall_config_problems(a.get("firewall"), external=True))
    settings = entries("companyFirewallSettings")
    if len(settings) > 1:
        out.append("A project can have one companyFirewallSettings entry: a company has one set of them.")
    for g in settings:
        say(f'Company Firewall Settings "{g.get("logicalId")}": ', company_firewall_problems(g.get("settings")))
    for p in entries("phoneNumbers"):
        ext = _inside(p.get("routing"), "externalAgent")
        where = f'PhoneNumber "{p.get("logicalId")}": routing.externalAgent'
        if _inside(ext, "firewall") is True:
            out.append(
                f"{where}.firewall is gone. Set firewallId instead: the external agent whose firewall config checks the "
                "calls, such as {{ref:VoiceBot}}."
            )
        firewall_id = _inside(ext, "firewallId")
        ref = _REF.search(firewall_id) if isinstance(firewall_id, str) else None
        if ref and kind_of.get(ref.group(1)) != "externalAgents":
            out.append(f"{where}.firewallId names {{{{ref:{ref.group(1)}}}}}, which isn't an external agent in the project.")
    return out
