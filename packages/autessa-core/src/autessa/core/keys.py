# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Which key works for which part of the API.

When a call fails with 401 or 403, the error's ``hint`` names the feature, the
key that works for it, and where to get or set that key. Every Autessa library
uses the same table, so the advice reads the same in each language.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

__all__ = [
    "KeyKind",
    "KeyRequirement",
    "KEY_REQUIREMENTS",
    "DEVELOPER_KEY_URL",
    "key_requirement_for",
    "key_hint_for",
]

#: The kinds of key Autessa issues.
KeyKind = Literal["developer", "api", "deploy"]

#: Where the developer key comes from.
DEVELOPER_KEY_URL = "https://builder.autessa.com/get-api-key"


@dataclass(frozen=True)
class KeyRequirement:
    """One row of the table: an API path prefix and what a key needs to reach it."""

    #: The path prefix, for example ``/clients/aaf/``.
    prefix: str
    #: The feature, as the docs name it.
    feature: str
    #: What the failed call was trying to do, completing "This key can't ...".
    action: str
    #: The kind of key that works.
    key: KeyKind
    #: Where to get that key and what it needs.
    need: str
    #: Where to put the key.
    set_in: str


_DEVELOPER_COVERS = (
    "Developer keys (from Get a free API key) cover the firewall, SecurePass, evals, synthetic data, agent tools "
    "(messaging, approvals, MCP tools), RAG (tables and Drive) and agents. Made by a company admin, they also cover "
    "phone and running agents on Autessa's models"
)
_DEVELOPER_NEED = (
    f"{_DEVELOPER_COVERS}. Get one at {DEVELOPER_KEY_URL}, or create a key in Settings > API keys "
    "that is allowed to use this feature"
)
_SET_API_KEY = "Set it as AUTESSA_API_KEY, or pass api_key= to the client."
_SET_DEPLOY_KEY = "Set it in the environment variable the stage's deployKeyEnv names (or AUTESSA_DEPLOY_KEY)."


def _developer(prefix: str, feature: str, action: str) -> KeyRequirement:
    return KeyRequirement(prefix, feature, action, "developer", _DEVELOPER_NEED, _SET_API_KEY)


def _shared(prefix: str, feature: str, action: str, item: str, items: str) -> KeyRequirement:
    """A row for items people share (tables, Drives, agents): the developer key reaches the ones its owner can open."""
    need = (f"Use a developer key from {DEVELOPER_KEY_URL}. It acts as you, so it reaches only the {items} you can "
            f"open: ask whoever owns this {item} to share it with you, or ask a company admin. Older free keys don't "
            f"reach {items}, so create a new one")
    return KeyRequirement(prefix, feature, action, "developer", need, _SET_API_KEY)


def _admin(prefix: str, feature: str, action: str, permission: str, set_in: str = _SET_API_KEY,
           extra: str = "") -> KeyRequirement:
    """A row for an admin-only permission: the developer key has it when a company admin created the key."""
    need = (f"Use a developer key from {DEVELOPER_KEY_URL} made by a company admin (you are one in the company you "
            f"get when you sign up). Otherwise ask a company admin to create the key, or to give it the {permission} "
            f"permission in Settings > API keys{extra}")
    return KeyRequirement(prefix, feature, action, "developer", need, set_in)


#: The table. The longest matching prefix wins.
KEY_REQUIREMENTS: tuple[KeyRequirement, ...] = (
    _developer("/clients/aaf/", "Firewall", "use the firewall"),
    _developer("/clients/call-redaction/", "SecurePass (redact)", "redact calls"),
    _developer("/clients/evaluations/", "Evals", "run evals"),
    _developer("/clients/synthetic-data/", "Synthetic data (synth)", "generate synthetic data"),
    _developer("/clients/agent-tools/", "Agent tools (messaging, approvals, MCP tools)", "run agent tools"),
    _shared("/clients/autessadb/", "RAG (tables)", "search or read this table", "table", "tables"),
    _shared("/clients/autessadb-drive/", "RAG (Drive)", "read this Drive", "Drive", "Drives"),
    _shared("/clients/agents/", "Agents", "talk to this agent", "agent", "agents"),
    _admin("/clients/agents/model-turn", "Autessa CDK (chat and dev on Autessa's models)",
           "run agents on Autessa's models", '"Run agents locally"',
           set_in="Set an API key as AUTESSA_API_KEY, or a deploy key as AUTESSA_DEPLOY_KEY.",
           extra='. A deploy key with "Run agents locally" also works'),
    _admin("/clients/phone/", "Phone", "manage phone numbers", "Phone numbers"),
    KeyRequirement(
        prefix="/clients/webinars/",
        feature="Webinars",
        action="manage webinars",
        key="developer",
        need=f"Use a developer key from {DEVELOPER_KEY_URL}, or a key from Settings > API keys with Webinars turned "
        "on. It acts as you, so you need the Webinars permission in the company: a company admin gives it on the "
        "Team page. Free keys made before Webinars was added don't have it, so create a new one",
        set_in=_SET_API_KEY,
    ),
    KeyRequirement(
        prefix="/clients/cards/",
        feature="Agent Cards",
        action="pay with Agent Cards",
        key="api",
        need='Agent Cards needs an API key a company admin creates in Settings > API keys with "Pay with Agent Cards" '
        "turned on, and a card bound to that key in Agent Cards",
        set_in=_SET_API_KEY,
    ),
    KeyRequirement(
        prefix="/clients/deploy/",
        feature="Autessa CDK",
        action="do this deploy step",
        key="deploy",
        need='The CDK uses deploy keys, which a company admin creates in Settings > Deploy keys. diff needs '
        '"Preview changes", deploy needs "Deploy", and chat --stage needs "Chat with agents from your machine"',
        set_in=_SET_DEPLOY_KEY,
    ),
)


def key_requirement_for(path: str | None) -> KeyRequirement | None:
    """The row for ``path`` (the longest matching prefix), or None when no row covers it."""
    if not path:
        return None
    p = path.split("?", 1)[0]
    best: KeyRequirement | None = None
    for r in KEY_REQUIREMENTS:
        hit = p.startswith(r.prefix) or p == r.prefix.rstrip("/")
        if hit and (best is None or len(r.prefix) > len(best.prefix)):
            best = r
    return best


_DENIED_ITEM = re.compile(r"\b(?:this|that) (tool|table|drive|agent|file|folder|row|app)\b", re.IGNORECASE)


def denied_item(server_message: str | None) -> str | None:
    """The item a 403 names when the key may use the feature but not that one resource ("this tool", "this Drive")."""
    m = _DENIED_ITEM.search(server_message or "")
    if not m:
        return None
    item = m.group(1).lower()
    return "Drive" if item == "drive" else item


#: The rows for items people share: the developer key reaches the ones its owner can open.
_SHARED = frozenset({"/clients/autessadb/", "/clients/autessadb-drive/", "/clients/agents/"})
#: The message names the permission that is missing, or says that the key is turned off.
_SAYS_WHY = re.compile(r"\b[A-Z]+(?:_[A-Z]+)+\b|\bdisabled\b")
#: The answer to a key that doesn't exist, or that isn't the whole key.
_WRONG_KEY = re.compile(r"\binvalid (?:api key|or expired credential)\b", re.IGNORECASE)


def key_hint_for(
    path: str | None, reason: Literal["reach", "missing"] = "reach", server_message: str | None = None,
    status: int | None = None,
) -> str | None:
    """The plain-language hint for a key problem on ``path``: which feature, which key works, and where to set it.

    ``reason`` is ``"missing"`` when no key was given, else ``"reach"`` (the key was refused for this
    call: it is wrong, expired, or can't use this feature). None when no row covers the path, and when the
    ``server_message`` already says what is wrong: then another key is not the answer. With a 403's
    ``server_message`` that names one tool, table, Drive or agent, the hint says the key is the right kind
    but isn't allowed to use that item. With ``status`` 401 the key itself was refused, so no item counts.
    """
    r = key_requirement_for(path)
    if r is None:
        return None
    if reason == "reach" and _SAYS_WHY.search(server_message or ""):
        return None
    if reason == "reach" and _WRONG_KEY.search(server_message or "") and r.prefix not in _SHARED:
        whole = "" if r.key == "deploy" else ", <keyId>:<secret>"
        return f"The key is wrong, or it was deleted. Use the whole key{whole}. {r.set_in}"
    item = denied_item(server_message) if reason == "reach" and status != 401 else None
    if item:
        return (f"This key can reach {r.feature}, but isn't allowed to use this {item}. Ask whoever owns it to "
                "share it with you, or ask a company admin to give the key access in Settings > API keys.")
    lead = f"{r.feature} needs a key." if reason == "missing" else f"This key can't {r.action} ({r.feature})."
    return f"{lead} {r.need}. {r.set_in}"


#: A path each feature client calls, used to word the hint when no key was given at all.
FEATURE_KEY_PATHS: dict[str, str] = {
    "firewall": "/clients/aaf/",
    "redact": "/clients/call-redaction/",
    "evals": "/clients/evaluations/",
    "synth": "/clients/synthetic-data/",
    "agent-tools": "/clients/agent-tools/",
    "messaging": "/clients/agent-tools/",
    "approvals": "/clients/agent-tools/",
    "rag": "/clients/autessadb/",
    "agents": "/clients/agents/",
    "phone": "/clients/phone/",
    "webinars": "/clients/webinars/",
    "cards": "/clients/cards/",
    "deploy": "/clients/deploy/",
    "harness-chat": "/clients/deploy/",
}
