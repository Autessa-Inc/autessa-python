# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Constructs: the resources of an Autessa project, defined in Python.

Every construct takes the project, a ``logical_id`` and its settings. The
``logical_id`` is the resource's stable name: deploys match on it, so renaming
it means "delete the old one and create a new one".

Example ``autessa.config.py``::

    from autessa.cdk import Agent, Column, Grant, Project, Role, Table, Tool

    project = Project("order-desk")
    model = project.variable("model", default="small")

    orders = Table(project, "Orders", columns=[
        Column("orderId", "SHORT_TEXT", indexed=True),
        Column("status", "SINGLE_SELECT", options=["open", "shipped"]),
        Column("cardLast4", "SHORT_TEXT", masked=True, sensitive=True),
    ])
    lookup = Tool(project, "LookupOrder", source="tools/lookup_order.as",
                  inputs={"type": "object", "properties": {"orderId": {"type": "string"}}})
    agent = Agent(project, "OrderAgent", instructions="Help customers track orders.",
                  model=model, tools=[lookup], table=orders)
    support = Role(project, "Support", permissions=["ORDERS_READ"])
    Grant(project, "SupportUsesAgent", principal=support, resource=agent, level="USE")
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, ClassVar, Literal

__all__ = [
    "Project",
    "Construct",
    "Column",
    "Table",
    "Type",
    "Tool",
    "AuthGate",
    "VerifyField",
    "save_method_link_tool",
    "list_methods_tool",
    "revoke_method_tool",
    "charge_saved_method_tool",
    "Agent",
    "Manager",
    "Trigger",
    "ScheduledEvent",
    "Webhook",
    "McpServer",
    "App",
    "PhoneNumber",
    "AppKey",
    "FirewallPolicy",
    "SecretRef",
    "Role",
    "Grant",
    "RowLevelSecurity",
    "ApiKeyScope",
    "Variable",
    "group",
    "member",
    "ConstructError",
    "LEVELS",
]

LOGICAL_ID = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,127}$")
#: Access levels, narrowest first.
LEVELS = ("VIEW", "USE", "EDIT", "ADMIN")
ColumnType = Literal[
    "SHORT_TEXT",
    "LONG_TEXT",
    "ULTRA_LONG_TEXT",
    "FILE",
    "AUDIO",
    "IMAGE",
    "VIDEO",
    "INTEGER",
    "FLOAT",
    "BOOLEAN",
    "SINGLE_SELECT",
    "MULTI_SELECT",
    "DATETIME",
]
Level = Literal["VIEW", "USE", "EDIT", "ADMIN"]


class ConstructError(ValueError):
    """A construct is set up wrong (bad id, duplicate id, bad reference)."""


def _drop_none(d: Mapping[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in d.items() if v is not None and v != [] and v != {}}


def _ref(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, Construct):
        return value.logical_id
    if isinstance(value, str):
        return value
    raise ConstructError(f"Expected a construct or a logical id, got {value!r}.")


def _refs(values: Sequence[Any] | None) -> list[str] | None:
    if values is None:
        return None
    return [r for r in (_ref(v) for v in values) if r]


@dataclass
class Variable:
    """A value that changes per stage, written as ``{{name}}`` in any setting.

    Values come from the ``variables`` of each stage in ``autessa.stages.yaml``.
    """

    name: str
    description: str | None = None
    required: bool = False
    default: Any = None
    sensitive: bool = False

    def __str__(self) -> str:
        return "{{" + self.name + "}}"

    @property
    def placeholder(self) -> str:
        return str(self)

    def to_manifest(self) -> dict[str, Any]:
        return _drop_none(
            {
                "name": self.name,
                "description": self.description,
                "required": self.required or None,
                "default": self.default,
                "sensitive": self.sensitive or None,
            }
        )


class Project:
    """An Autessa project: the set of resources you deploy together.

    Args:
        name: The project's name.
        description: What it is for (shown in Autessa).
    """

    def __init__(self, name: str, *, description: str | None = None, tags: Sequence[str] | None = None) -> None:
        self.name = name
        self.description = description
        self.tags = list(tags or [])
        self._constructs: dict[str, Construct] = {}
        self._variables: dict[str, Variable] = {}

    def variable(
        self,
        name: str,
        *,
        description: str | None = None,
        required: bool = False,
        default: Any = None,
        sensitive: bool = False,
    ) -> str:
        """Declare a stage variable and return its ``{{name}}`` placeholder."""
        if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", name):
            raise ConstructError(f"Variable names use letters, digits and _ only: {name!r}.")
        var = Variable(name, description, required, default, sensitive)
        self._variables[name] = var
        return var.placeholder

    def _add(self, construct: Construct) -> None:
        lid = construct.logical_id
        if lid in self._constructs:
            raise ConstructError(f"Two resources use the logical id {lid!r}. Each id must be unique in a project.")
        self._constructs[lid] = construct

    @property
    def constructs(self) -> list[Construct]:
        return list(self._constructs.values())

    @property
    def variables(self) -> list[Variable]:
        return list(self._variables.values())

    def get(self, logical_id: str) -> Construct:
        return self._constructs[logical_id]

    def to_fragment(self) -> dict[str, Any]:
        """The project as a manifest fragment (before files are hashed)."""
        frag: dict[str, Any] = {
            "metadata": _drop_none({"name": self.name, "description": self.description, "tags": self.tags}),
            "resources": {},
            "permissions": {},
            "firewallPolicies": [],
            "variables": [v.to_manifest() for v in self.variables],
        }
        for c in self.constructs:
            target = frag["permissions"] if c.section == "permissions" else frag["resources"]
            if c.section == "firewallPolicies":
                frag["firewallPolicies"].append(c.to_manifest())
                continue
            target.setdefault(c.collection, []).append(c.to_manifest())
        return frag


class Construct:
    """Base class for every resource."""

    kind: ClassVar[str] = "Resource"
    collection: ClassVar[str] = ""
    section: ClassVar[str] = "resources"

    def __init__(self, project: Project, logical_id: str) -> None:
        if not isinstance(project, Project):
            raise ConstructError("The first argument must be the Project.")
        if not LOGICAL_ID.match(logical_id or ""):
            raise ConstructError(
                f"Bad logical id {logical_id!r}: start with a letter; use letters, digits, - and _; at most 128 characters."
            )
        self.project = project
        self.logical_id = logical_id
        project._add(self)

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.logical_id!r})"

    @property
    def id_ref(self) -> str:
        """The token for this resource's tenant id in a script or an app file: ``{{ref:<logical id>}}``.

        The deploy fills it in once everything exists, so tools can call each other in a circle.
        """
        return "{{ref:" + self.logical_id + "}}"

    def _body(self) -> dict[str, Any]:
        raise NotImplementedError

    def to_manifest(self) -> dict[str, Any]:
        return {"logicalId": self.logical_id, **_drop_none(self._body())}


@dataclass
class Column:
    """A table column."""

    name: str
    type: ColumnType
    nullable: bool | None = None
    default: Any = None
    indexed: bool | None = None
    masked: bool | None = None
    sensitive: bool | None = None
    options: list[str] | None = None

    def to_manifest(self) -> dict[str, Any]:
        return _drop_none(
            {
                "name": self.name,
                "type": self.type,
                "nullable": self.nullable,
                "default": self.default,
                "indexed": self.indexed,
                "masked": self.masked,
                "sensitive": self.sensitive,
                "options": self.options,
            }
        )


class Table(Construct):
    """An AutessaDB table.

    Args:
        columns: The columns. Mark sensitive ones ``masked=True`` and/or ``sensitive=True``.
        knowledge_base: Make the table searchable as a knowledge base.
        vectorize: Columns to index for meaning-based search.
        row_level_security: Rules for which rows each role can read or change
            (see :class:`RowLevelSecurity`; you can also create those directly).
    """

    kind = "Table"
    collection = "tables"

    def __init__(
        self,
        project: Project,
        logical_id: str,
        *,
        columns: Sequence[Column],
        name: str | None = None,
        indexes: Sequence[Mapping[str, Any]] | None = None,
        knowledge_base: bool | None = None,
        vectorize: Sequence[str] | None = None,
        seed_data: Sequence[Mapping[str, Any]] | None = None,
        row_level_security: Sequence[Mapping[str, Any]] | None = None,
    ) -> None:
        super().__init__(project, logical_id)
        self.name = name or logical_id
        self.columns = list(columns)
        self.indexes = [dict(i) for i in indexes or []]
        self.knowledge_base = knowledge_base
        self.vectorize = list(vectorize or [])
        self.seed_data = [dict(r) for r in seed_data or []]
        names = {c.name for c in self.columns}
        missing = [v for v in self.vectorize if v not in names]
        if missing:
            raise ConstructError(f"Table {logical_id}: vectorize names unknown columns {missing}.")
        for i, rule in enumerate(row_level_security or []):
            RowLevelSecurity(project, f"{logical_id}-rls-{i + 1}", table=self, **dict(rule))

    def _body(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "columns": [c.to_manifest() for c in self.columns],
            "indexes": self.indexes,
            "knowledgeBase": self.knowledge_base,
            "vectorize": self.vectorize,
            "seedData": self.seed_data,
        }


class Type(Construct):
    """A shared AutessaScript type from a ``types/*.as`` file, kept in the tenant's script library.

    Args:
        source: The ``.as`` file, relative to the project folder (build hashes it, like a tool's source).
        script: Inline source instead of ``source``.
        name: The library name (default: the logical id).
    """

    kind = "Type"
    collection = "types"

    def __init__(
        self,
        project: Project,
        logical_id: str,
        *,
        source: str | None = None,
        script: str | None = None,
        name: str | None = None,
        description: str | None = None,
    ) -> None:
        super().__init__(project, logical_id)
        if (source is None) == (script is None):
            raise ConstructError(f"Type {logical_id}: give exactly one of source= or script=.")
        self.source, self.script = source, script
        self.name = name or logical_id
        self.description = description

    def _body(self) -> dict[str, Any]:
        return {"name": self.name, "description": self.description, "source": self.source, "script": self.script}


@dataclass
class VerifyField:
    """One thing a caller keys in for an ``APP_RECORD`` gate."""

    #: The verifier tool's private argument.
    name: str
    #: What the caller is asked.
    prompt: str
    min_digits: int | None = None
    max_digits: int | None = None

    def to_manifest(self) -> dict[str, Any]:
        return _drop_none({"name": self.name, "prompt": self.prompt, "minDigits": self.min_digits, "maxDigits": self.max_digits})


_GATE_METHODS = ("WORD_OF_DAY", "PASSPHRASE", "TOTP", "PUSH_APPROVE", "APP_RECORD")
_FIELD_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,63}$")


@dataclass
class AuthGate:
    """Verify before use: before an agent runs the tool, the person proves who they are, whatever the firewall's mode.

    With ``APP_RECORD``, a caller who isn't a member keys in ``verify_fields``, ``verifier_tool`` checks them against the
    app's own records and answers ``{verified, subject}``, and ``subject`` fills ``subject_arg``, so the tool acts only
    for that person.

    Args:
        methods: Each is asked in turn. Leave out for the company's own methods.
        passphrase_id: Which company passphrase ``PASSPHRASE`` asks for.
        freshness_minutes: A verification older than this is asked again. 1 to 1440.
        verifier_tool: ``APP_RECORD``: the tool that checks what the caller keys in.
        verify_fields: ``APP_RECORD``: what the caller keys in, at most four.
        subject_arg: ``APP_RECORD``: the argument of this tool that the verified person's id always fills.
    """

    methods: Sequence[str] | None = None
    passphrase_id: str | None = None
    freshness_minutes: int | None = None
    verifier_tool: Any = None
    verify_fields: Sequence[VerifyField] = field(default_factory=list)
    subject_arg: str | None = None
    enabled: bool = True

    def check(self, tool: str) -> None:
        def fail(why: str) -> None:
            raise ConstructError(f"Tool {tool}: {why}")

        methods = list(self.methods or [])
        for m in methods:
            if m not in _GATE_METHODS:
                fail(f"auth gate method {m!r} is not one of {', '.join(_GATE_METHODS)}.")
        if self.methods is not None and not methods:
            fail("auth gate methods is empty. Leave it out for the company's own methods.")
        if "PASSPHRASE" in methods and not self.passphrase_id:
            fail("the auth gate needs passphrase_id with PASSPHRASE.")
        if self.freshness_minutes is not None and not 1 <= self.freshness_minutes <= 1440:
            fail("freshness_minutes must be 1 to 1440.")
        if "APP_RECORD" not in methods:
            if self.subject_arg:
                fail("subject_arg works with APP_RECORD.")
            return
        if not self.verifier_tool:
            fail("the auth gate needs verifier_tool with APP_RECORD.")
        if not self.verify_fields:
            fail("the auth gate needs verify_fields with APP_RECORD: what the caller keys in.")
        if len(self.verify_fields) > 4:
            fail("verify_fields can ask for at most 4 things.")
        for f in self.verify_fields:
            if not _FIELD_NAME.match(f.name or "") or not (f.prompt or "").strip():
                fail("each verify field needs a name (letters, digits, _) and a prompt.")
            low = 1 if f.min_digits is None else f.min_digits
            high = 32 if f.max_digits is None else f.max_digits
            if low < 1 or high > 32 or low > high:
                fail(f"verify field {f.name!r} takes between 1 and 32 digits.")

    def to_manifest(self) -> dict[str, Any]:
        return _drop_none(
            {
                "enabled": self.enabled,
                "methods": list(self.methods) if self.methods is not None else None,
                "passphraseId": self.passphrase_id,
                "freshnessMinutes": self.freshness_minutes,
                "verifierToolId": _ref(self.verifier_tool),
                "verifyFields": [f.to_manifest() for f in self.verify_fields],
                "subjectArg": self.subject_arg,
            }
        )


class Tool(Construct):
    """A tool: AutessaScript (``tools/*.as``), or a built-in tool type through ``config``.

    Args:
        source: The ``.as`` file, relative to the project folder. Leave out for a built-in
            tool type, and give ``config={"toolConfig": {"toolType": ..., "config": ...}}``.
        inputs: JSON Schema for the tool's input.
        outputs: JSON Schema for its output.
        connectors: External connectors the tool uses.
        config: Any other tool settings.
        auth_gate: Verify before use. See :class:`AuthGate`.
    """

    kind = "Tool"
    collection = "tools"

    def __init__(
        self,
        project: Project,
        logical_id: str,
        *,
        source: str | None = None,
        name: str | None = None,
        description: str | None = None,
        inputs: Mapping[str, Any] | None = None,
        outputs: Mapping[str, Any] | None = None,
        connectors: Sequence[Any] | None = None,
        config: Mapping[str, Any] | None = None,
        auth_gate: AuthGate | None = None,
    ) -> None:
        if not source and "toolConfig" not in (config or {}):
            raise ConstructError(f"Tool {logical_id}: give source, or a built-in tool type in config['toolConfig'].")
        if auth_gate:
            auth_gate.check(logical_id)
        super().__init__(project, logical_id)
        self.source = source
        self.name = name or logical_id
        self.description = description
        self.inputs = dict(inputs) if inputs else None
        self.outputs = dict(outputs) if outputs else None
        self.connectors = connectors
        self.config = dict(config or {})
        self.auth_gate = auth_gate

    def _body(self) -> dict[str, Any]:
        gate = self.auth_gate.to_manifest() if self.auth_gate else None
        tool = _drop_none({"description": self.description, **self.config, "authGate": gate})
        if self.inputs and "arguments" not in tool:
            # Autessa stores a tool's inputs as arguments; inputSchema alone deploys a tool an agent can't call.
            tool["arguments"] = _arguments(self.inputs)
        return {
            "name": self.name,
            "source": self.source,
            "inputSchema": self.inputs,
            "outputSchema": self.outputs,
            "connectorRefs": _refs(self.connectors),
            "tool": tool,
        }


def _arguments(schema: Mapping[str, Any]) -> dict[str, Any]:
    """A JSON Schema object's properties as Autessa tool arguments: {name: {description, isRequired, argumentSchema}}."""
    required = set(schema.get("required") or [])
    out: dict[str, Any] = {}
    for name, prop in (schema.get("properties") or {}).items():
        prop = dict(prop or {})
        description = prop.pop("description", None) or name
        out[name] = {"description": description, "isRequired": name in required, "argumentSchema": prop or {"type": "string"}}
    return out


_INTEGER_SETTINGS = ("amountCents", "expiresInHours")


def _saved_method_tool(
    tool_type: str,
    required: Sequence[str],
    optional: Sequence[str],
    project: Project,
    logical_id: str,
    name: str | None,
    description: str | None,
    inputs: Sequence[str] | None,
    fixed: Mapping[str, Any] | None,
    config: Mapping[str, Any] | None,
    auth_gate: AuthGate | None,
) -> Tool:
    fixed = dict(fixed or {})
    known = [*required, *optional]
    for k in [*(inputs or []), *fixed]:
        if k not in known:
            raise ConstructError(f"Tool {logical_id}: {k!r} is not a {tool_type} setting. It has {', '.join(known)}.")
    settings: dict[str, Any] = dict(fixed)
    arguments: dict[str, Any] = {}
    for k in known:
        if k in fixed or (k not in required and k not in (inputs or [])):
            continue
        settings[k] = "@@{" + k + "}"
        arguments[k] = {
            "description": k,
            "isRequired": k in required,
            "argumentSchema": {"type": "integer" if k in _INTEGER_SETTINGS else "string"},
        }
    body = {**(config or {}), "toolConfig": {"toolType": tool_type, "config": settings}, "arguments": arguments}
    return Tool(project, logical_id, name=name, description=description, config=body, auth_gate=auth_gate)


def save_method_link_tool(
    project: Project,
    logical_id: str,
    *,
    name: str | None = None,
    description: str | None = None,
    inputs: Sequence[str] | None = None,
    fixed: Mapping[str, Any] | None = None,
    config: Mapping[str, Any] | None = None,
    auth_gate: AuthGate | None = None,
) -> Tool:
    """A hosted link where a customer saves a card or bank account and sets their own maximum.

    Required settings become arguments. ``inputs`` adds optional ones, and ``fixed`` gives a setting one value that
    callers can't change, like ``{"connectorId": "..."}``. Name the customer: put ``customerId`` or ``customerEmail``
    in ``inputs`` or ``fixed``. The other saved-method tools take the same options.
    """
    if not {"customerId", "customerEmail"} & {*(inputs or []), *(fixed or {})}:
        raise ConstructError(f"Tool {logical_id}: name the customer: add customerId or customerEmail to inputs or fixed.")
    return _saved_method_tool(
        "AUTESSA_PAYMENTS_SAVE_METHOD_LINK",
        ["connectorId"],
        ["customerId", "customerEmail", "customerName", "terms", "returnUrl", "expiresInHours"],
        project, logical_id, name, description, inputs, fixed, config, auth_gate,
    )


def list_methods_tool(
    project: Project,
    logical_id: str,
    *,
    name: str | None = None,
    description: str | None = None,
    inputs: Sequence[str] | None = None,
    fixed: Mapping[str, Any] | None = None,
    config: Mapping[str, Any] | None = None,
    auth_gate: AuthGate | None = None,
) -> Tool:
    """A customer's saved payment methods, as a receipt shows them."""
    return _saved_method_tool(
        "AUTESSA_PAYMENTS_LIST_METHODS", ["connectorId", "customerId"], [],
        project, logical_id, name, description, inputs, fixed, config, auth_gate,
    )


def revoke_method_tool(
    project: Project,
    logical_id: str,
    *,
    name: str | None = None,
    description: str | None = None,
    inputs: Sequence[str] | None = None,
    fixed: Mapping[str, Any] | None = None,
    config: Mapping[str, Any] | None = None,
    auth_gate: AuthGate | None = None,
) -> Tool:
    """Removes a saved payment method. It stops being chargeable at once."""
    return _saved_method_tool(
        "AUTESSA_PAYMENTS_REVOKE_METHOD", ["connectorId", "customerId", "methodId"], [],
        project, logical_id, name, description, inputs, fixed, config, auth_gate,
    )


def charge_saved_method_tool(
    project: Project,
    logical_id: str,
    *,
    name: str | None = None,
    description: str | None = None,
    inputs: Sequence[str] | None = None,
    fixed: Mapping[str, Any] | None = None,
    config: Mapping[str, Any] | None = None,
    auth_gate: AuthGate | None = None,
) -> Tool:
    """Charges a variable amount to a saved method, up to the customer's maximum. ``idempotencyKey`` is one per bill."""
    return _saved_method_tool(
        "AUTESSA_PAYMENTS_CHARGE_SAVED_METHOD",
        ["connectorId", "customerId", "methodId", "amountCents", "idempotencyKey"],
        ["description"],
        project, logical_id, name, description, inputs, fixed, config, auth_gate,
    )


#: The settings Autessa accepts in a firewall policy. Anything else is refused at deploy, so ``build`` refuses it first.
FIREWALL_POLICY_SETTINGS: tuple[str, ...] = (
    "agentSetting", "anomaly", "callerId", "challenge", "checkToolResults", "disclosure", "egressAllowlist", "failMode",
    "injectionThreshold", "judgeEnabled", "maxRowsReadPerRun", "mode", "profile", "rules", "safeReply",
    "scanEveryToolCall", "sensitiveDataOut", "session", "socialEngineering", "toolAllowlist", "toolDefinitions",
    "toolResults", "voiceAuthenticity", "watermark", "wordOfDay",
)


class FirewallPolicy(Construct):
    """A named firewall policy (its sections and rules); see :data:`FIREWALL_POLICY_SETTINGS` for the names."""

    kind = "FirewallPolicy"
    collection = "firewallPolicies"
    section = "firewallPolicies"

    def __init__(self, project: Project, logical_id: str, *, policy: Mapping[str, Any], name: str | None = None) -> None:
        super().__init__(project, logical_id)
        unknown = [k for k in policy if k not in FIREWALL_POLICY_SETTINGS]
        if unknown:
            quoted = ", ".join(f'"{k}"' for k in unknown)
            raise ConstructError(
                f"FirewallPolicy {logical_id}: {quoted} isn't a firewall setting. "
                f"Use: {', '.join(FIREWALL_POLICY_SETTINGS)}. "
                "To block prompt injection, set injectionThreshold and add a BLOCK rule on injection.score."
            )
        self.name = name or logical_id
        self.policy = dict(policy)

    def _body(self) -> dict[str, Any]:
        return {"name": self.name, "policy": self.policy}


class McpServer(Construct):
    """An MCP server your agents can use."""

    kind = "McpServer"
    collection = "mcpServers"

    def __init__(
        self,
        project: Project,
        logical_id: str,
        *,
        url: str,
        name: str | None = None,
        description: str | None = None,
        auth_type: Literal["NONE", "API_KEY", "BEARER_TOKEN", "BASIC_AUTH", "CUSTOM_HEADERS"] = "NONE",
        transport_type: Literal["HTTP_SSE", "STDIO"] = "HTTP_SSE",
        auth_secret: Any = None,
    ) -> None:
        super().__init__(project, logical_id)
        self.url, self.name, self.description = url, name or logical_id, description
        self.auth_type, self.transport_type, self.auth_secret = auth_type, transport_type, auth_secret

    def _body(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "mcpServerUrl": self.url,
            "authType": self.auth_type,
            "transportType": self.transport_type,
            "authSecretRef": _ref(self.auth_secret),
        }


#: The platform's names for the two built-in model sizes.
AGENT_MODEL_SIZES: Mapping[str, str] = {"small": "SMALL_INSTRUCTION_FOLLOWING", "large": "BIG_INSTRUCTION_FOLLOWING"}

# Keys that name the same setting: one set in the passthrough replaces the short form's.
_AGENT_ALIASES = (("agentInstructions", "instructions"), ("model", "customModel"))


def _model_settings(model: str | None) -> dict[str, Any]:
    """``small`` / ``large``, a platform model name, a ``{{variable}}`` (resolved per stage), or a catalog slug."""
    if model is None:
        return {}
    model = model.strip()
    if model in AGENT_MODEL_SIZES:
        return {"model": AGENT_MODEL_SIZES[model]}
    if re.match(r"^[A-Z][A-Z0-9_]+$", model) or "{{" in model:
        return {"model": model}
    return {"customModel": {"modelId": model}}


class Agent(Construct):
    """An Autessa agent.

    The short form needs only ``instructions`` and ``model``::

        Agent(project, "Support", instructions="Help customers track orders.", model="small",
              tools=[lookup], firewall={"policy": {"mode": "ENFORCE"}})

    Args:
        instructions: What the agent does and how (its prompt).
        model: ``small``, ``large`` or a model catalog slug (often a stage variable).
        tools: Tools it can call.
        firewall: The firewall policy that guards it: a :class:`FirewallPolicy`, its logical id, or
            its settings (``{"policy": {...}, "name": ...}``, or the policy itself), which make a
            policy named ``<logical id>Firewall``.
        memory: Conversation memory settings (``True``, or a mapping), sent as the agent's ``memory``.
        table: A table it works with.
        mcp_server: An MCP server it can use.
        agent: Any other agent settings, passed through as they are. A key here wins over the
            short form (``agent={"model": "large"}`` beats ``model=``).
    """

    kind = "Agent"
    collection = "agents"

    def __init__(
        self,
        project: Project,
        logical_id: str,
        *,
        instructions: str | None = None,
        model: str | None = None,
        name: str | None = None,
        tools: Sequence[Any] | None = None,
        firewall: Any = None,
        memory: bool | Mapping[str, Any] | None = None,
        table: Any = None,
        mcp_server: Any = None,
        agent: Mapping[str, Any] | None = None,
    ) -> None:
        if model is not None and (not isinstance(model, str) or not model.strip()):
            raise ConstructError(f"Agent {logical_id}: model must be small, large or a model catalog slug.")
        if memory is not None and not isinstance(memory, (bool, Mapping)):
            raise ConstructError(f"Agent {logical_id}: memory must be True, False or a mapping of settings.")
        if tools is not None and (isinstance(tools, (str, Mapping)) or not isinstance(tools, Sequence)):
            raise ConstructError(f"Agent {logical_id}: tools must be a list of tools or logical ids.")
        super().__init__(project, logical_id)
        self.name = name or logical_id
        self.instructions, self.model = instructions, model
        self.memory = dict(memory) if isinstance(memory, Mapping) else memory
        self.tools, self.table, self.mcp_server = tools, table, mcp_server
        self._firewall_ref = self._firewall(project, firewall) if firewall is not None else None
        self.config = dict(agent or {})

    def _firewall(self, project: Project, firewall: Any) -> Any:
        if isinstance(firewall, (Construct, str)):
            return firewall
        if not isinstance(firewall, Mapping):
            raise ConstructError(
                f"Agent {self.logical_id}: firewall must be a FirewallPolicy, its logical id, or its settings."
            )
        props = dict(firewall)
        if isinstance(props.get("policy"), Mapping):
            policy, policy_name = props["policy"], props.get("name")
        else:
            policy, policy_name = props, None
        return FirewallPolicy(project, f"{self.logical_id}Firewall", policy=policy, name=policy_name)

    @property
    def firewall(self) -> Any:
        """The firewall policy that guards this agent (a construct or a logical id), or None."""
        return self._firewall_ref

    def settings(self) -> dict[str, Any]:
        """The agent's settings as deployed, in the platform's field names: the short form, then ``agent`` on top.

        ``instructions`` is written as ``agentInstructions``; ``small`` / ``large`` as the platform's model names;
        a catalog slug as ``customModel``. A passthrough ``instructions`` or ``model`` still wins over the short form.
        """
        short: dict[str, Any] = {"agentInstructions": self.instructions, **_model_settings(self.model), "memory": self.memory}
        short = _drop_none(short)
        if short and self.table is None and self.mcp_server is None:
            # The platform picks MCP or SEARCH itself for an agent bound to a server or a table.
            short["agentType"] = "SIMPLE"
        for keys in _AGENT_ALIASES:
            if any(k in self.config for k in keys):
                for k in keys:
                    short.pop(k, None)
        return _drop_none({**short, **self.config})

    def _body(self) -> dict[str, Any]:
        tool_refs = _refs(self.tools)
        agent = self.settings()
        if tool_refs:
            # The deploy wires an agent's tools from agent.tools (each toolId becomes the tool's id in the tenant);
            # toolRefs only orders the deploy. Without this the agent is created with no tools.
            agent = {**agent, "tools": [{"toolId": ref} for ref in tool_refs]}
        return {
            "name": self.name,
            "agent": agent,
            "toolRefs": tool_refs,
            "autessaDbTableRef": _ref(self.table),
            "mcpServerRef": _ref(self.mcp_server),
            "firewallPolicyRef": _ref(self._firewall_ref),
        }


class Manager(Construct):
    """A manager that routes work between agents."""

    kind = "Manager"
    collection = "managers"

    def __init__(
        self,
        project: Project,
        logical_id: str,
        *,
        agents: Sequence[Any],
        name: str | None = None,
        instructions: str | None = None,
        config: Mapping[str, Any] | None = None,
    ) -> None:
        super().__init__(project, logical_id)
        self.name, self.agents, self.instructions = name or logical_id, agents, instructions
        self.config = dict(config or {})

    def _body(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "manager": _drop_none({"instructions": self.instructions, **self.config}),
            "agentRefs": _refs(self.agents),
        }


class Trigger(Construct):
    """Run a tool, agent or manager (or update the table) when table rows change."""

    kind = "Trigger"
    collection = "triggers"

    def __init__(
        self,
        project: Project,
        logical_id: str,
        *,
        table: Any,
        trigger_type: str,
        condition: Mapping[str, Any] | None = None,
        invoke_tool: Any = None,
        invoke_agent: Any = None,
        invoke_manager: Any = None,
        update_db: Mapping[str, Any] | None = None,
        name: str | None = None,
        description: str | None = None,
        enabled: bool = True,
        priority: int | None = None,
    ) -> None:
        super().__init__(project, logical_id)
        self.table, self.trigger_type, self.condition = table, trigger_type, condition
        self.invoke_tool, self.invoke_agent, self.invoke_manager = invoke_tool, invoke_agent, invoke_manager
        self.update_db, self.name, self.description = update_db, name or logical_id, description
        self.enabled, self.priority = enabled, priority
        if sum(x is not None for x in (invoke_tool, invoke_agent, invoke_manager, update_db)) != 1:
            raise ConstructError(f"Trigger {logical_id}: give exactly one action.")

    def _body(self) -> dict[str, Any]:
        def action(target: Any) -> dict[str, Any] | None:
            return {"targetRef": _ref(target)} if target is not None else None

        return {
            "triggerName": self.name,
            "description": self.description,
            "tableRef": _ref(self.table),
            "triggerType": self.trigger_type,
            "condition": dict(self.condition) if self.condition else None,
            "enabled": self.enabled,
            "priority": self.priority,
            "invokeToolActionConfig": action(self.invoke_tool),
            "invokeAgentActionConfig": action(self.invoke_agent),
            "invokeManagerActionConfig": action(self.invoke_manager),
            "updateDbActionConfig": dict(self.update_db) if self.update_db else None,
        }


class ScheduledEvent(Construct):
    """Run a tool, agent or manager on a schedule (for example ``{"cron": "0 9 * * MON"}``)."""

    kind = "ScheduledEvent"
    collection = "scheduledEvents"

    def __init__(self, project: Project, logical_id: str, *, target: Any, config: Mapping[str, Any]) -> None:
        super().__init__(project, logical_id)
        self.target, self.config = target, dict(config)

    def _body(self) -> dict[str, Any]:
        return {"targetRef": _ref(self.target), "config": self.config}


class Webhook(Construct):
    """An incoming webhook that runs a tool, agent or manager."""

    kind = "Webhook"
    collection = "webhooks"

    def __init__(self, project: Project, logical_id: str, *, target: Any, config: Mapping[str, Any] | None = None) -> None:
        super().__init__(project, logical_id)
        self.target, self.config = target, dict(config or {})

    def _body(self) -> dict[str, Any]:
        return {"targetRef": _ref(self.target), "config": self.config or None}


APP_AUTH_MODES = ("COMPANY_MEMBERS", "PUBLIC", "CUSTOM_AUTH", "TOKEN")
APP_AUTH_PROVIDERS = ("PASSWORD", "GOOGLE", "MICROSOFT")
_APP_AUTH_KEYS = {
    "mode": "mode",
    "public_slug": "publicSlug",
    "publicSlug": "publicSlug",
    "auth_table_name": "authTableName",
    "authTableName": "authTableName",
    "require_email_verification": "requireEmailVerification",
    "requireEmailVerification": "requireEmailVerification",
    "enabled_providers": "enabledProviders",
    "enabledProviders": "enabledProviders",
    "session_duration_hours": "sessionDurationHours",
    "sessionDurationHours": "sessionDurationHours",
}


def _app_auth(logical_id: str, cfg: Mapping[str, Any]) -> dict[str, Any]:
    """An app's ``auth`` as the deploy API takes it, refused here if a deploy couldn't apply it."""
    unknown = sorted(str(k) for k in cfg if k not in _APP_AUTH_KEYS)
    if unknown:
        raise ConstructError(f"App {logical_id}: auth has unknown settings {unknown}.")
    out = {_APP_AUTH_KEYS[k]: v for k, v in cfg.items() if v is not None}
    mode = str(out.get("mode") or "").strip().upper()
    if mode == "AUTH_CODE":
        raise ConstructError(
            f"App {logical_id}: a deploy can't turn on AUTH_CODE, because the access code would be in the project. "
            "Turn it on in the app's settings and leave auth out of this app."
        )
    if mode not in APP_AUTH_MODES:
        raise ConstructError(f"App {logical_id}: auth mode must be one of {', '.join(APP_AUTH_MODES)}.")
    out["mode"] = mode
    if mode != "COMPANY_MEMBERS" and not out.get("publicSlug"):
        raise ConstructError(f"App {logical_id}: auth public_slug is required for {mode}.")
    if "enabledProviders" in out:
        providers = [str(p).strip().upper() for p in out["enabledProviders"]]
        if any(p not in APP_AUTH_PROVIDERS for p in providers):
            raise ConstructError(f"App {logical_id}: auth enabled_providers can name {', '.join(APP_AUTH_PROVIDERS)}.")
        out["enabledProviders"] = providers
    return out


GRANT_OPERATIONS = ("READ", "WRITE", "DELETE")
_GRANT_KINDS = ("tools", "agents", "managers", "tables")


def _app_grants(logical_id: str, grants: Mapping[str, Any]) -> dict[str, Any]:
    """An app's grants as the manifest takes them: logicalIds, and each table's operations."""
    if not isinstance(grants, Mapping):
        raise ConstructError(f"App {logical_id}: grants must be a mapping of tools, agents, managers and tables.")
    unknown = sorted(str(k) for k in grants if k not in _GRANT_KINDS)
    if unknown:
        raise ConstructError(f"App {logical_id}: grants has unknown kinds {unknown}; use {', '.join(_GRANT_KINDS)}.")
    out: dict[str, Any] = {}
    for kind in ("tools", "agents", "managers"):
        if grants.get(kind) is not None:
            if isinstance(grants[kind], (str, Mapping)):
                raise ConstructError(f"App {logical_id}: grants {kind} must be a list.")
            out[kind] = _refs(grants[kind])
    if grants.get("tables") is not None:
        tables = []
        for entry in grants["tables"]:
            if not isinstance(entry, Mapping) or entry.get("table") is None:
                raise ConstructError(
                    f"App {logical_id}: each grants table is {{'table': <table>, 'operations': ['READ', ...]}}."
                )
            ops = [str(o).strip().upper() for o in entry.get("operations") or []]
            if not ops or any(o not in GRANT_OPERATIONS for o in ops):
                raise ConstructError(
                    f"App {logical_id}: grants table operations must be some of {', '.join(GRANT_OPERATIONS)}."
                )
            tables.append({"table": _ref(entry["table"]), "operations": list(dict.fromkeys(ops))})
        out["tables"] = tables
    return out


class App(Construct):
    """A React app from ``apps/<name>/``.

    Args:
        dir: The app folder, relative to the project.
        entry: The file served as the app's page, one of its files (default ``index.html``).
        custom_domain: The company's own address for the app. Needs an ``auth`` mode other
            than ``COMPANY_MEMBERS`` (here, or set in the app's settings).
        build_command: Run this in ``dir`` before bundling (for example ``npm run build``).
        out_dir: The build output folder inside ``dir`` (for example ``dist``).
            Without it the whole folder is bundled.
        auth: Who can open the app, for example ``{"mode": "PUBLIC", "public_slug": "orders"}``.
            ``mode`` is ``COMPANY_MEMBERS``, ``PUBLIC``, ``CUSTOM_AUTH`` or ``TOKEN``; every mode but
            ``COMPANY_MEMBERS`` needs ``public_slug``. ``CUSTOM_AUTH`` also takes ``auth_table_name``,
            ``require_email_verification`` and ``enabled_providers``. ``session_duration_hours`` sets how long
            visitors stay signed in. Leave ``auth`` out to keep the app's settings as they are. ``AUTH_CODE`` is
            refused: the code would be in the project, so turn it on in the app's settings.
        agents, tools, tables: Resources the app's code uses (for ordering and references only;
            they give visitors no access).
        grants: What the app's visitors may reach, applied on every deploy:
            ``{"tools": [...], "agents": [...], "managers": [...], "tables": [{"table": t, "operations": ["READ"]}]}``.
            Leave it out to keep the app's grants as they are. Not for a ``COMPANY_MEMBERS`` app, which acts as each
            viewer.
    """

    kind = "App"
    collection = "customApps"

    def __init__(
        self,
        project: Project,
        logical_id: str,
        *,
        dir: str,
        entry: str = "index.html",
        name: str | None = None,
        custom_domain: str | None = None,
        auth: Mapping[str, Any] | None = None,
        build_command: str | None = None,
        out_dir: str | None = None,
        agents: Sequence[Any] | None = None,
        tools: Sequence[Any] | None = None,
        tables: Sequence[Any] | None = None,
        grants: Mapping[str, Any] | None = None,
    ) -> None:
        super().__init__(project, logical_id)
        self.dir, self.entry, self.name = dir, entry, name or logical_id
        self.grants = _app_grants(logical_id, grants) if grants is not None else None
        self.auth = _app_auth(logical_id, auth) if auth else None
        if custom_domain and self.auth and self.auth["mode"] == "COMPANY_MEMBERS":
            raise ConstructError(f"App {logical_id}: a custom domain needs an auth mode other than COMPANY_MEMBERS.")
        if self.grants is not None and self.auth and self.auth["mode"] == "COMPANY_MEMBERS":
            raise ConstructError(
                f"App {logical_id}: grants don't apply to a COMPANY_MEMBERS app, which acts as each viewer. "
                "Use another auth mode, or leave grants out."
            )
        self.custom_domain = custom_domain
        self.build_command, self.out_dir = build_command, out_dir
        self.agents, self.tools, self.tables = agents, tools, tables

    def _body(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "dir": self.dir,
            "entry": self.entry,
            "customDomain": self.custom_domain,
            "auth": self.auth,
            "agentRefs": _refs(self.agents),
            "toolRefs": _refs(self.tools),
            "tableRefs": _refs(self.tables),
            # Used by build to make the bundle; not sent to Autessa.
            "buildCommand": self.build_command,
            "outDir": self.out_dir,
        }

    def to_manifest(self) -> dict[str, Any]:
        out = super().to_manifest()
        if self.grants is not None:  # {} is meaningful: the app's visitors may reach nothing
            out["grants"] = self.grants
        return out


E164 = re.compile(r"^\+[1-9][0-9]{1,14}$")
_EXTERNAL_AGENT_KEYS = {
    "auth_secret_name": "authSecretName",
    "auth_secret_ref": "authSecretRef",
    "auth_secret": "authSecretRef",
    "authSecret": "authSecretRef",
    "redact_after_call": "redactAfterCall",
}


def _external_agent(logical_id: str, cfg: Mapping[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in cfg.items():
        key = _EXTERNAL_AGENT_KEYS.get(key, key)
        if key == "authSecretRef" or isinstance(value, Construct):
            value = _ref(value)
        out[key] = value
    if not out.get("url"):
        raise ConstructError(f"PhoneNumber {logical_id}: external_agent needs a url (wss://...).")
    if out.get("mode") is not None and str(out["mode"]).upper() not in ("AUDIO", "TEXT"):
        raise ConstructError(f"PhoneNumber {logical_id}: external_agent mode must be AUDIO or TEXT.")
    if out.get("authSecretName") and out.get("authSecretRef"):
        raise ConstructError(f"PhoneNumber {logical_id}: give auth_secret_name or auth_secret, not both.")
    return _drop_none(out)


class PhoneNumber(Construct):
    """A company phone number, routed to an agent or to your own agent's websocket.

    Deploy binds an existing number: ``number`` (E.164), or else an unrouted
    company number that meets the requirement (``country``, ``area_code``,
    ``capabilities``). It buys a number only when the stage sets
    ``allowPhonePurchase: true`` and the deploy is given ``--allow-purchase``;
    the diff marks that change ``WILL PURCHASE``. It never releases a number.

    Args:
        number: An existing company number, for example ``"+12065550100"``.
        country, area_code, capabilities: The requirement, when there is no ``number``.
        agent: Route calls to this agent, or
        external_agent: to your own agent, for example ``{"url": "wss://...",
            "mode": "AUDIO", "auth_secret": secret_ref, "firewall": True,
            "redact_after_call": True}``.
        voice, greeting: How the number answers.
    """

    kind = "PhoneNumber"
    collection = "phoneNumbers"

    def __init__(
        self,
        project: Project,
        logical_id: str,
        *,
        number: Any = None,
        country: str = "US",
        area_code: str | None = None,
        capabilities: Sequence[Literal["VOICE", "SMS"]] = ("VOICE",),
        agent: Any = None,
        external_agent: Mapping[str, Any] | None = None,
        voice: Any = None,
        greeting: Any = None,
    ) -> None:
        super().__init__(project, logical_id)
        if (agent is None) == (external_agent is None):
            raise ConstructError(f"PhoneNumber {logical_id}: give exactly one of agent= or external_agent=.")
        if number is not None:
            if area_code is not None:
                raise ConstructError(f"PhoneNumber {logical_id}: give number= or area_code=, not both.")
            text = str(number)
            if not (isinstance(number, Variable) or "{{" in text or E164.match(text)):
                raise ConstructError(f"PhoneNumber {logical_id}: number must be E.164, like +12065550100 (got {text!r}).")
        bad = [c for c in capabilities if c not in ("VOICE", "SMS")]
        if bad:
            raise ConstructError(f"PhoneNumber {logical_id}: capabilities are VOICE and SMS (got {bad}).")
        self.number = None if number is None else str(number)
        self.country, self.area_code, self.capabilities = country, area_code, list(capabilities)
        self.agent = agent
        self.external_agent = _external_agent(logical_id, external_agent) if external_agent is not None else None
        self.voice = None if voice is None else str(voice)
        self.greeting = None if greeting is None else str(greeting)

    def _body(self) -> dict[str, Any]:
        routing = {"agentRef": _ref(self.agent)} if self.agent is not None else {"externalAgent": self.external_agent}
        requirement = None
        if self.number is None:
            requirement = _drop_none({"country": self.country, "areaCode": self.area_code, "capabilities": self.capabilities})
        return {
            "number": self.number,
            "requirement": requirement,
            "routing": routing,
            "voice": self.voice,
            "greeting": self.greeting,
        }


class AppKey(Construct):
    """A scoped app or site key. A deploy makes it as the admin deploying and seals it in a Secret; nobody sees the value.

    Args:
        secret_name: The SEALED Secret the deploy puts the key in.
        allowed_hosts: The hosts the sealed key may be sent to.
        bound_tools: The tools that may use the sealed key.
        scopes: What the key may reach and nothing else: ``[{"ref": table, "operations": ["READ"]}]``.
        rotation: Any label. Change it to make a new key.
    """

    kind = "AppKey"
    collection = "appKeys"

    def __init__(
        self,
        project: Project,
        logical_id: str,
        *,
        secret_name: str,
        allowed_hosts: Sequence[str],
        bound_tools: Sequence[Any],
        scopes: Sequence[Mapping[str, Any]],
        name: str | None = None,
        rate_limit_per_minute: int | None = None,
        rate_limit_per_day: int | None = None,
        rotation: str | None = None,
    ) -> None:
        if not secret_name:
            raise ConstructError(f"AppKey {logical_id} needs a secret_name.")
        if not allowed_hosts:
            raise ConstructError(f"AppKey {logical_id} needs allowed_hosts.")
        if not bound_tools:
            raise ConstructError(f"AppKey {logical_id} needs bound_tools.")
        if not scopes:
            raise ConstructError(f"AppKey {logical_id} needs scopes.")
        super().__init__(project, logical_id)
        self.name = name
        self.secret_name = secret_name
        self.allowed_hosts = list(allowed_hosts)
        self.bound_tools = bound_tools
        self.scopes = scopes
        self.rate_limit_per_minute = rate_limit_per_minute
        self.rate_limit_per_day = rate_limit_per_day
        self.rotation = rotation

    def _body(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "secretName": self.secret_name,
            "allowedHosts": self.allowed_hosts,
            "boundTools": _refs(self.bound_tools),
            "scopes": [_drop_none({"ref": _ref(s.get("ref")), "operations": s.get("operations")}) for s in self.scopes],
            "rateLimitPerMinute": self.rate_limit_per_minute,
            "rateLimitPerDay": self.rate_limit_per_day,
            "rotation": self.rotation,
        }


class SecretRef(Construct):
    """An Autessa Secret that already exists in the tenant, by name.

    Only the name goes in the project; the value never does. Deploy checks
    that the secret exists and binds it; it never creates one or reads its value.
    Pass it where a setting takes a secret (for example ``McpServer(auth_secret=...)``
    or a phone number's ``external_agent={"auth_secret": ...}``).
    """

    kind = "SecretRef"
    collection = "secretRefs"

    def __init__(self, project: Project, logical_id: str, *, name: str, description: str | None = None) -> None:
        super().__init__(project, logical_id)
        if not name:
            raise ConstructError(f"SecretRef {logical_id}: name is required.")
        self.name = name
        self.description = description

    def _body(self) -> dict[str, Any]:
        return {"name": self.name, "description": self.description}


class Role(Construct):
    """An AutessaDB role: which table rows and columns people see.

    ``permissions`` is shorthand for table policies: ``<table>_READ`` (every row, read-only) or
    ``<table>_WRITE`` (every row, writable), where ``<table>`` is a table in this project, or ``TABLE``
    for all of them. Anything else is refused at build. For finer access use :class:`RowLevelSecurity`.
    """

    kind = "Role"
    collection = "roles"
    section = "permissions"

    def __init__(
        self, project: Project, logical_id: str, *, permissions: Sequence[str] = (), name: str | None = None
    ) -> None:
        super().__init__(project, logical_id)
        self.name, self.permissions = name or logical_id, list(permissions)

    def _body(self) -> dict[str, Any]:
        return {"name": self.name, "permissions": self.permissions}


@dataclass(frozen=True)
class _Principal:
    kind: Literal["ROLE", "GROUP", "MEMBER"]
    ref: str


def company_role(name: str) -> _Principal:
    """An existing company role, by name (for example ``Developer``), as a :class:`Grant` principal.

    Different from :class:`Role`, which controls which rows people can see in tables.
    """
    return _Principal("ROLE", name)


def group(name: str) -> _Principal:
    """A group of people, by group name, as a :class:`Grant` principal."""
    return _Principal("GROUP", name)


def member(email_placeholder: str) -> _Principal:
    """One person, as a :class:`Grant` principal. Use a stage variable, like
    ``member(project.variable("ownerEmail"))``, so emails stay out of code."""
    return _Principal("MEMBER", email_placeholder)


class Grant(Construct):
    """Give a company role, group or person access to one resource.

    Args:
        principal: ``company_role("name")``, ``group("name")`` or ``member("{{ownerEmail}}")``.
        resource: The resource (a construct or its logical id).
        level: ``VIEW``, ``USE``, ``EDIT`` or ``ADMIN`` (narrowest to widest).
    """

    kind = "Grant"
    collection = "grants"
    section = "permissions"

    def __init__(self, project: Project, logical_id: str, *, principal: Any, resource: Any, level: Level) -> None:
        if isinstance(principal, Role):
            raise ConstructError(
                f"Grant {logical_id}: a Role controls which table rows people see, so it can't be given access to "
                f'a resource. Use company_role("{principal.logical_id}") for a company role with that name, or group(...).'
            )
        if not isinstance(principal, _Principal):
            raise ConstructError(f"Grant {logical_id}: principal must be company_role(...), group(...) or member(...).")
        if level not in LEVELS:
            raise ConstructError(f"Grant {logical_id}: level must be one of {', '.join(LEVELS)}.")
        super().__init__(project, logical_id)
        self.principal = principal
        self.resource, self.level = resource, level

    def _body(self) -> dict[str, Any]:
        return {
            "principal": {"kind": self.principal.kind, "ref": self.principal.ref},
            "resource": _ref(self.resource),
            "level": self.level,
        }


class RowLevelSecurity(Construct):
    """Which rows of a table a role may read, write or delete.

    Args:
        table: The table.
        operations: ``READ``, ``WRITE`` and/or ``DELETE``.
        predicate: The row condition, for example ``{"column": "ownerId", "equals": "{{user.id}}"}``.
        roles: The roles this rule applies to.
    """

    kind = "RowLevelSecurity"
    collection = "rowLevelSecurity"
    section = "permissions"

    def __init__(
        self,
        project: Project,
        logical_id: str,
        *,
        table: Any,
        operations: Sequence[Literal["READ", "WRITE", "DELETE"]] = ("READ",),
        predicate: Mapping[str, Any] | None = None,
        roles: Sequence[Any] | None = None,
        name: str | None = None,
    ) -> None:
        super().__init__(project, logical_id)
        self.table, self.operations = table, list(operations)
        self.predicate, self.roles, self.name = dict(predicate) if predicate else None, roles, name or logical_id

    def _body(self) -> dict[str, Any]:
        return {
            "tableRef": _ref(self.table),
            "name": self.name,
            "operations": self.operations,
            "predicate": self.predicate,
            "roles": _refs(self.roles),
        }


class ApiKeyScope(Construct):
    """What API keys with this scope may reach: ``grants=[{"resource": agent, "level": "USE"}]``."""

    kind = "ApiKeyScope"
    collection = "apiKeyScopes"
    section = "permissions"

    def __init__(self, project: Project, logical_id: str, *, grants: Sequence[Mapping[str, Any]], name: str | None = None) -> None:
        super().__init__(project, logical_id)
        self.name = name or logical_id
        self.grants = []
        for g in grants:
            level = g.get("level", "USE")
            if level not in LEVELS:
                raise ConstructError(f"ApiKeyScope {logical_id}: level must be one of {', '.join(LEVELS)}.")
            self.grants.append({"resource": _ref(g["resource"]), "level": level})

    def _body(self) -> dict[str, Any]:
        return {"name": self.name, "grants": self.grants}
