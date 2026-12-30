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

import copy
import hashlib
import math
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, ClassVar, Literal

from .firewall import (
    FIREWALL_POLICY_GONE,
    external_agent_name_is_wrong,
    firewall_config_problems,
    firewall_references,
    company_firewall_problems,
    old_tool_settings,
    permission_problems,
    tool_setting_problems,
)
from .wire import column_value

__all__ = [
    "Project",
    "Construct",
    "Column",
    "Table",
    "RowShares",
    "ROW_SHARED",
    "AnalyticsColumn",
    "AnalyticsField",
    "AnalyticsTable",
    "AnalyticsType",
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
    "ExternalConnector",
    "App",
    "PhoneNumber",
    "AppKey",
    "WorkQueue",
    "UpgradeStep",
    "LiveCount",
    "ChangeLog",
    "Archive",
    "BucketFeed",
    "Check",
    "UploadTable",
    "UploadKeys",
    "NotifyTarget",
    "Metric",
    "Alarm",
    "Content",
    "ExternalAgent",
    "CompanyFirewallSettings",
    "FirewallPolicy",
    "SecretRef",
    "Role",
    "Team",
    "Grant",
    "RowLevelSecurity",
    "ApiKeyScope",
    "Variable",
    "company_role",
    "group",
    "team",
    "member",
    "company",
    "ConstructError",
    "GRANT_LEVELS",
    "LEVELS",
    "APP_CAPABILITIES",
]

LOGICAL_ID = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,127}$")
#: Access levels, narrowest first.
LEVELS = ("VIEW", "USE", "EDIT", "ADMIN")
#: What a :class:`Grant` may give: :data:`LEVELS`, and ``REVEAL`` on a :class:`SecretRef` (only on a secret marked
#: revealable). A grant on a SecretRef or AppKey is use-only: ``VIEW`` or ``USE`` give Use.
GRANT_LEVELS = (*LEVELS, "REVEAL")

#: Every app capability. PERSONAL_CONNECTIONS: connect the person's own accounts (needs no approval). CONNECTORS:
#: manage connectors. CONTENT: build and publish tools and agents. AUTOMATIONS: set up automations. SHARING: share or
#: transfer ownership. MEMBERS: invite or remove company members. TEAM_MEMBERS: add or remove team members.
#: CREDENTIALS: manage API keys and Secrets. APPS: build and publish apps. PHONE: manage phone numbers.
APP_CAPABILITIES = (
    "PERSONAL_CONNECTIONS", "CONNECTORS", "CONTENT", "AUTOMATIONS", "SHARING", "MEMBERS", "TEAM_MEMBERS",
    "CREDENTIALS", "APPS", "PHONE",
)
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
GrantLevel = Literal["VIEW", "USE", "EDIT", "ADMIN", "REVEAL"]
AnalyticsTypeName = Literal[
    "STRING",
    "LONG",
    "INT",
    "DOUBLE",
    "DECIMAL",
    "BOOLEAN",
    "DATE",
    "TIMESTAMP",
    "TIMESTAMPTZ",
    "STRING_LIST",
    "JSON",
    "STRUCT",
    "ARRAY",
    "MAP",
    "IP",
]
_SQL_NAME = re.compile(r"^[a-z_][a-z0-9_]{0,62}$")
_ANALYTICS_COLUMN_TYPES = {
    "IP": "SHORT_TEXT",
    "LONG": "INTEGER",
    "INT": "INTEGER",
    "DOUBLE": "FLOAT",
    "DECIMAL": "FLOAT",
    "BOOLEAN": "BOOLEAN",
    "DATE": "DATETIME",
    "TIMESTAMP": "DATETIME",
    "TIMESTAMPTZ": "DATETIME",
}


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
            "variables": [v.to_manifest() for v in self.variables],
        }
        for c in self.constructs:
            target = frag["permissions"] if c.section == "permissions" else frag["resources"]
            target.setdefault(c.collection, []).append(c.to_manifest())
            if isinstance(c, Table) and c.role_only:
                frag["permissions"].setdefault("roleOnlyTables", []).append(c.logical_id)
        dependencies = self.resource_dependencies()
        if dependencies:
            frag["resourceDependencies"] = dependencies
        return frag

    def resource_dependencies(self) -> dict[str, list[str]]:
        """What each resource needs deployed first, from what it refers to (``resourceDependencies``).

        Only the kinds the deploy orders that way get an entry; the others it applies in its own order. ``build``
        refuses a reference to something that isn't in the project.
        """
        out: dict[str, list[str]] = {}
        for c in self.constructs:
            needs = list(dict.fromkeys(r for r in c.dependencies() if r and "{{" not in r))
            if needs and isinstance(c, _ORDERED_KINDS):
                out[c.logical_id] = needs
        return out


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

    def dependencies(self) -> list[str]:
        """The logical ids this resource refers to, which a deploy creates first (``resourceDependencies``)."""
        return []

    def _body(self) -> dict[str, Any]:
        raise NotImplementedError

    def to_manifest(self) -> dict[str, Any]:
        return {"logicalId": self.logical_id, **_drop_none(self._body())}


#: The settings that name another resource of the project. A construct given there becomes its logical id.
_REF_SETTINGS = ("toolId", "mcpServerId")


def _settings(where: str, value: Any, name: str = "") -> Any:
    """A copy of firewall settings as the manifest has them. ``where`` starts the message when one can't be written."""
    if isinstance(value, Variable):
        return value.placeholder
    if isinstance(value, Construct):
        if name in _REF_SETTINGS:
            return value.logical_id
        raise ConstructError(f"{where}{name or 'the settings'} can't be {value!r}. Only toolId and mcpServerId take a construct.")
    if isinstance(value, Mapping):
        return {k: _settings(where, v, str(k)) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_settings(where, v, name) for v in value]
    return value


def _refuse(where: str, problems: Sequence[str]) -> None:
    """Refuse settings the deploy API would. ``where`` starts the message."""
    if problems:
        raise ConstructError(f"{where}{' '.join(problems)}")


def _firewall_config(where: str, firewall: Any, *, external: bool) -> dict[str, Any]:
    """An agent's firewall config as the manifest has it, checked."""
    where = f"{where}, firewall: "
    config = _settings(where, firewall)
    # A policy's own settings, written straight on the agent.
    policy = isinstance(config, Mapping) and "mode" in config
    _refuse(where, [FIREWALL_POLICY_GONE] if policy else firewall_config_problems(config, external=external))
    return config


@dataclass
class Column:
    """A table column.

    ``references`` makes it a foreign key: it holds the id of a row of another table of this project (a
    :class:`Table` or its logical id; ``INTEGER`` is usual). It can't be masked; the deploy creates the
    other table first. ``word_search`` (masked ``SHORT_TEXT``/``LONG_TEXT`` only, not indexed): the value is a list of
    words and a ``CONTAINS`` filter finds rows holding a word. It can only be set when the column is created.
    ``integer_bits`` (``INTEGER`` only, and only ``64``): every ``INTEGER`` column a deploy creates is already 64-bit, so
    leave it out; set it to upgrade a column an older install still has as 32-bit (its index is rebuilt in the
    background, no row is rewritten). A 64-bit column never goes back to 32-bit.

    ``masked`` seals the values (people and keys without unmask permission see a redacted token); ``sensitive``
    only marks personal or regulated data. ``default`` is a plain value of the column's type (a number for
    ``INTEGER``, a list for ``MULTI_SELECT``...), or the platform's typed value as a mapping, kept as it is.
    ``comment`` is a note kept with the column, shown in the table editor and to AI assistants.
    """

    name: str
    type: ColumnType
    nullable: bool | None = None
    default: Any = None
    indexed: bool | None = None
    masked: bool | None = None
    sensitive: bool | None = None
    options: list[str] | None = None
    references: Any = None
    word_search: bool | None = None
    integer_bits: int | None = None
    comment: str | None = None

    def check(self, table: str) -> None:
        where = f'Table {table}, column "{self.name}"'
        if self.default is not None:
            try:
                column_value(str(self.type), self.default)
            except ValueError as exc:
                raise ConstructError(f"{where}: {exc}.") from None
        if self.references is not None:
            if self.masked:
                raise ConstructError(f"{where}: a foreign key can't be masked.")
            if _ref(self.references) == table:
                raise ConstructError(f"{where}: a table can't refer to itself.")
        if self.word_search:
            if not self.masked:
                raise ConstructError(f"{where}: word_search needs a masked column.")
            if self.type not in ("SHORT_TEXT", "LONG_TEXT"):
                raise ConstructError(f"{where}: word_search needs SHORT_TEXT or LONG_TEXT.")
            if self.indexed:
                raise ConstructError(f"{where}: a word_search column can't also be indexed.")
        if self.integer_bits is not None:
            if self.integer_bits != 64:
                raise ConstructError(f"{where}: integer_bits can only be 64.")
            if self.type != "INTEGER":
                raise ConstructError(f"{where}: integer_bits is for INTEGER columns.")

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
                "references": _ref(self.references),
                "wordSearch": self.word_search,
                "integerBits": self.integer_bits,
                "comment": self.comment,
            }
        )


_BUILT_IN_COLUMNS = {"id", "created_at", "updated_at"}


_SHARE_GROUP_NAME = re.compile(r"^[a-z0-9][a-z0-9_.:-]{0,99}$")

#: The row predicate for "the rows shared with this person" (the table needs ``row_shares``).
ROW_SHARED: Mapping[str, Any] = {"kind": "ROW_SHARE"}


@dataclass
class RowShares:
    """Row sharing for a table: rows can be shared with people, teams or the whole company
    (``autessa.autessadb.shares``).

    With ``group`` and ``group_column``, the row whose ``group_column`` holds K is in share group (``group``, K):
    sharing the group shares every such row, in every table naming the same group, including rows added later. A new
    row is shared with whoever wrote it (a new group is claimed by its first writer). A role limits the table to the
    rows shared with each person with ``predicate=ROW_SHARED``. Set when the table is created; a deploy can't change it.
    """

    #: The share group, such as ``myapp:request``: 1-100 of a-z, 0-9, ``_``, ``-``, ``.``, ``:``.
    group: str | None = None
    #: The indexed SHORT_TEXT column holding each row's group key (not masked).
    group_column: str | None = None

    def check(self, table: str, columns: Sequence[Column]) -> None:
        if (self.group is None) != (self.group_column is None):
            raise ConstructError(f"Table {table}: row_shares needs both group and group_column, or neither.")
        if self.group is not None and not _SHARE_GROUP_NAME.match(self.group):
            raise ConstructError(
                f'Table {table}: row_shares group "{self.group}" must be 1-100 of a-z, 0-9, \'_\', \'-\', \'.\' or \':\', '
                "starting with a letter or digit."
            )
        if self.group_column is not None:
            col = next((c for c in columns if c.name == self.group_column), None)
            if col is None:
                raise ConstructError(f'Table {table}: row_shares group_column "{self.group_column}" is not a column.')
            if col.type != "SHORT_TEXT":
                raise ConstructError(f'Table {table}: row_shares group_column "{self.group_column}" must be SHORT_TEXT.')
            if col.masked:
                raise ConstructError(
                    f'Table {table}: row_shares group_column "{self.group_column}" can\'t be masked: it holds the group\'s id.'
                )
            # The share check finds a group's rows through this index, so it stays a lookup on a table of any size.
            if not col.indexed:
                raise ConstructError(f'Table {table}: row_shares group_column "{self.group_column}" must be indexed.')

    def to_manifest(self) -> dict[str, Any]:
        return _drop_none({"group": self.group, "groupColumn": self.group_column})


class Table(Construct):
    """An AutessaDB table.

    Args:
        columns: The columns. Mark sensitive ones ``masked=True`` and/or ``sensitive=True``.
        knowledge_base: Make the table a knowledge base agents can search.
        vectorize: Columns to embed for meaning-based search.
        tags: Tags shown with the table in Autessa.
        append_only: Rows can be added but never changed or deleted.
        row_level_security: Rules for which rows each role can read or change
            (see :class:`RowLevelSecurity`; you can also create those directly).
        role_only: Only someone with a role on it, or its admins, may use this table. Without it, anyone the table
            is shared with who has no role sees every row. A deploy turns this on, never off.
        row_shares: Row sharing (see :class:`RowShares`).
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
        role_only: bool = False,
        tags: Sequence[str] | None = None,
        append_only: bool | None = None,
        row_shares: RowShares | None = None,
    ) -> None:
        seen: set[str] = set()
        for c in columns:
            if c.name in seen:
                raise ConstructError(f'Table {logical_id} has two columns named "{c.name}".')
            seen.add(c.name)
        super().__init__(project, logical_id)
        self.role_only = role_only
        self.tags = list(tags or [])
        self.append_only = append_only
        self.row_shares = row_shares
        if row_shares is not None:
            row_shares.check(logical_id, columns)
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
        for c in self.columns:
            c.check(logical_id)
        for ix in self.indexes:
            cols = list(ix.get("columns") or [])
            unknown = [n for n in cols if n not in names and n not in _BUILT_IN_COLUMNS]
            if unknown:
                raise ConstructError(f"Table {logical_id}: index names unknown columns {unknown}.")
            if cols and all(n in _BUILT_IN_COLUMNS and n not in names for n in cols):
                raise ConstructError(f"Table {logical_id}: an index of only built-in columns {cols} is already there.")
        for i, rule in enumerate(row_level_security or []):
            RowLevelSecurity(project, f"{logical_id}-rls-{i + 1}", table=self, **dict(rule))

    def dependencies(self) -> list[str]:
        """The roles of its row-level security, then the tables its foreign keys name."""
        roles = [
            r
            for rls in self.project.constructs
            if isinstance(rls, RowLevelSecurity) and _ref(rls.table) == self.logical_id
            for r in _refs(rls.roles) or []
        ]
        return roles + [str(_ref(c.references)) for c in self.columns if c.references is not None]

    def _body(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "columns": [c.to_manifest() for c in self.columns],
            "indexes": self.indexes,
            "knowledgeBase": self.knowledge_base,
            "vectorize": self.vectorize,
            "tags": self.tags,
            "appendOnly": self.append_only,
            "rowShares": self.row_shares.to_manifest() if self.row_shares is not None else None,
            "seedData": self.seed_data,
        }


@dataclass
class AnalyticsType:
    """A type and what it needs: ``precision`` and ``scale`` for DECIMAL, ``fields`` for STRUCT,
    ``element_type`` for ARRAY, ``value_type`` for MAP (keys are always text)."""

    type: AnalyticsTypeName
    precision: int | None = None
    scale: int | None = None
    fields: Sequence[AnalyticsField] | None = None
    element_type: AnalyticsType | AnalyticsTypeName | None = None
    value_type: AnalyticsType | AnalyticsTypeName | None = None
    #: TIMESTAMP and TIMESTAMPTZ: how a load reads a number. Without it, numbers are refused.
    source_format: Literal["EPOCH_SECONDS", "EPOCH_MILLIS", "EPOCH_MICROS"] | None = None

    def to_manifest(self) -> dict[str, Any]:
        return _drop_none(
            {
                "type": self.type,
                "precision": self.precision,
                "scale": self.scale,
                "fields": [f.to_manifest() for f in self.fields] if self.fields else None,
                "elementType": _analytics_type(self.element_type).to_manifest() if self.element_type else None,
                "valueType": _analytics_type(self.value_type).to_manifest() if self.value_type else None,
                "sourceFormat": self.source_format,
            }
        )


def _analytics_type(value: AnalyticsType | AnalyticsTypeName) -> AnalyticsType:
    return value if isinstance(value, AnalyticsType) else AnalyticsType(value)


@dataclass
class AnalyticsField:
    """One named field of a STRUCT."""

    name: str
    type: AnalyticsType | AnalyticsTypeName
    source_name: str | None = None

    def to_manifest(self) -> dict[str, Any]:
        return _drop_none(
            {"name": self.name, "analytics": _analytics_type(self.type).to_manifest(), "sourceName": self.source_name}
        )


@dataclass
class AnalyticsColumn:
    """An analytics table column. ``type`` is a name such as ``"LONG"``, or an :class:`AnalyticsType` when it needs settings."""

    #: Lowercase letters, digits and underscores: this is the name SQL uses.
    name: str
    type: AnalyticsType | AnalyticsTypeName
    nullable: bool | None = None
    #: Encrypted, and hidden from people and keys without unmask permission. STRING only.
    masked: bool | None = None
    comment: str | None = None
    #: The key a load reads this column from, when it isn't the column name.
    source_name: str | None = None
    #: Other names agents may use for this column.
    synonyms: Sequence[str] | None = None
    #: Holds personal data.
    pii: bool | None = None
    #: Unit of measure, such as ``USD`` or ``ms``.
    unit: str | None = None

    def to_manifest(self) -> dict[str, Any]:
        shape = _analytics_type(self.type)
        return _drop_none(
            {
                "columnName": self.name,
                "columnType": _ANALYTICS_COLUMN_TYPES.get(shape.type, "LONG_TEXT"),
                "columnComment": self.comment,
                "required": True if self.nullable is False else None,
                "masked": self.masked,
                "analytics": _drop_none(
                    {
                        **shape.to_manifest(),
                        "synonyms": list(self.synonyms or []),
                        "pii": self.pii,
                        "unit": self.unit,
                        "sourceName": self.source_name,
                    }
                ),
            }
        )


class AnalyticsTable(Construct):
    """A columnar table for large volumes of events or records, queried with SQL. Use :class:`Table` for rows people edit.

    Args:
        columns: The columns.
        sql_name: The name SQL queries use. Defaults to the table name in snake_case.
        partition_by: How rows are split into files, at most two:
            ``[{"column": "seen_at", "transform": "DAY"}]``. ``transform`` is ``IDENTITY``, ``YEAR``, ``MONTH``,
            ``DAY``, ``HOUR``, ``BUCKET`` or ``TRUNCATE``; the last two also take ``width``.
        sort_by: The order rows are kept in inside each file: ``[{"column": "seen_at", "direction": "DESC"}]``,
            with ``nullOrder`` ``NULLS_FIRST`` or ``NULLS_LAST`` if you need it.
        row_level_security: Rules for which rows each role can read (see :class:`RowLevelSecurity`).
    """

    kind = "AnalyticsTable"
    collection = "tables"

    def __init__(
        self,
        project: Project,
        logical_id: str,
        *,
        columns: Sequence[AnalyticsColumn],
        name: str | None = None,
        sql_name: str | None = None,
        partition_by: Sequence[Mapping[str, Any]] | None = None,
        sort_by: Sequence[Mapping[str, Any]] | None = None,
        row_level_security: Sequence[Mapping[str, Any]] | None = None,
    ) -> None:
        def fail(why: str) -> None:
            raise ConstructError(f"AnalyticsTable {logical_id}: {why}")

        if not columns:
            fail("needs at least one column.")
        if sql_name is not None and not _SQL_NAME.match(sql_name):
            fail(f'sql_name "{sql_name}" must use lowercase letters, digits and underscores.')
        by_name: dict[str, AnalyticsColumn] = {}
        for c in columns:
            if not _SQL_NAME.match(c.name):
                fail(f'column "{c.name}" must use lowercase letters, digits and underscores.')
            if c.name in by_name:
                fail(f'has two columns named "{c.name}".')
            if c.masked and _analytics_type(c.type).type != "STRING":
                fail(f'column "{c.name}" can\'t be masked: only STRING columns can.')
            by_name[c.name] = c
        if len(partition_by or []) > 2:
            fail("can be partitioned by at most two columns.")
        for p in partition_by or []:
            if p.get("transform") in ("BUCKET", "TRUNCATE") and (p.get("width") or 0) <= 0:
                fail(f'partition_by "{p.get("column")}" with {p["transform"]} needs a width above 0.')
        for setting, entries in (("partition_by", partition_by), ("sort_by", sort_by)):
            for entry in entries or []:
                column = by_name.get(str(entry.get("column")))
                if column is None:
                    fail(f'{setting} column "{entry.get("column")}" is not a column.')
                elif column.masked:
                    fail(f'{setting} can\'t use the masked column "{column.name}".')
        super().__init__(project, logical_id)
        self.name = name or logical_id
        self.sql_name = sql_name
        self.columns = list(columns)
        self.partition_by = [{"transform": "IDENTITY", **p} for p in partition_by or []]
        self.sort_by = [{"direction": "ASC", **s} for s in sort_by or []]
        for i, rule in enumerate(row_level_security or []):
            RowLevelSecurity(project, f"{logical_id}-rls-{i + 1}", table=self, **dict(rule))

    def _body(self) -> dict[str, Any]:
        return {
            "schema": _drop_none(
                {
                    "tableName": self.name,
                    "dbType": "ANALYTICS",
                    "columnDefinitions": [c.to_manifest() for c in self.columns],
                    "analytics": _drop_none(
                        {"sqlName": self.sql_name, "partitionSpec": self.partition_by, "sortOrder": self.sort_by}
                    ),
                }
            )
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


_FIELD_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,63}$")
#: What these were called, with their names in a manifest: a Tool refuses them and says what they are now.
_OLD_GATE_SETTINGS = {"enabled": "enabled", "freshness_minutes": "freshnessMinutes", "passphrase_id": "passphraseId"}


@dataclass(init=False)
class AuthGate:
    """Verify before use: before any agent runs the tool, the person proves who they are, also when the agent's firewall
    is off.

    With ``APP_RECORD``, a caller who isn't a member keys in ``verify_fields``, ``verifier_tool`` checks them against the
    app's own records and answers ``{verified, subject}``, and ``subject`` fills ``subject_arg``, so the tool acts only
    for that person.

    Args:
        methods: ``AUTHENTICATOR_CODE``, ``APPROVE_ON_PHONE``, ``WORD_OF_THE_DAY``, ``PASSPHRASE`` or ``APP_RECORD``. The
            person must pass all of them. Leave out for the company's, from Company Firewall Settings; one is enough
            then.
        passphrase: With ``PASSPHRASE``: the passphrase's name in the company. Never the phrase itself.
        verified_for_minutes: How long verifying lasts for this tool, 1 to 1440. Leave out for as long as Company
            Firewall Settings say.
        verifier_tool: ``APP_RECORD``: the tool that checks what the caller keys in.
        verify_fields: ``APP_RECORD``: what the caller keys in, at most four.
        subject_arg: ``APP_RECORD``: the argument of this tool that the verified person's id always fills.
        status: ``ON`` (the default here, since you wrote a gate) or ``OFF``.
    """

    methods: Sequence[str] | None
    passphrase: str | None
    verified_for_minutes: int | str | None
    verifier_tool: Any
    verify_fields: Sequence[VerifyField]
    subject_arg: str | None
    status: str

    def __init__(
        self,
        methods: Sequence[str] | None = None,
        passphrase: str | None = None,
        verified_for_minutes: int | str | None = None,
        verifier_tool: Any = None,
        verify_fields: Sequence[VerifyField] = (),
        subject_arg: str | None = None,
        status: str = "ON",
        **old: Any,
    ) -> None:
        for name in old:
            if name not in _OLD_GATE_SETTINGS:
                raise TypeError(f"AuthGate got an unexpected keyword argument {name!r}")
        self.methods, self.passphrase, self.verified_for_minutes = methods, passphrase, verified_for_minutes
        self.verifier_tool, self.verify_fields, self.subject_arg = verifier_tool, list(verify_fields), subject_arg
        self.status = status
        self._old = {_OLD_GATE_SETTINGS[name]: value for name, value in old.items()}

    def check(self, tool: str) -> None:
        """The rules between a gate's settings. A :class:`Tool` checks each setting on its own first."""

        def fail(why: str) -> None:
            raise ConstructError(f"Tool {tool}: {why}")

        methods = list(self.methods or [])
        if self.methods is not None and not methods:
            fail("auth gate methods is empty. Leave it out for the usual methods.")
        if "PASSPHRASE" in methods and not self.passphrase:
            fail("the auth gate needs passphrase with PASSPHRASE: its name, never the phrase itself.")
        if "APP_RECORD" not in methods:
            if self.subject_arg:
                fail("subject_arg works with APP_RECORD.")
            return
        if not self.verifier_tool:
            fail("the auth gate needs verifier_tool with APP_RECORD.")
        if not self.verify_fields:
            fail("the auth gate needs verify_fields with APP_RECORD: what the caller keys in.")
        for f in self.verify_fields:
            if not _FIELD_NAME.match(f.name or "") or not (f.prompt or "").strip():
                fail("each verify field needs a name (letters, digits, _) and a prompt.")
            low = 1 if f.min_digits is None else f.min_digits
            high = 32 if f.max_digits is None else f.max_digits
            # A {{variable}} is filled in at deploy, so it can't be compared here.
            if not isinstance(low, str) and not isinstance(high, str) and low > high:
                fail(f"verify field {f.name!r} takes between 1 and 32 digits, and min_digits can't be above max_digits.")

    def to_manifest(self) -> dict[str, Any]:
        return _drop_none(
            {
                "status": self.status,
                "methods": list(self.methods) if isinstance(self.methods, tuple) else self.methods,
                "passphrase": self.passphrase,
                "verifiedForMinutes": self.verified_for_minutes,
                "verifierToolId": _ref(self.verifier_tool),
                "verifyFields": [f.to_manifest() for f in self.verify_fields],
                "subjectArg": self.subject_arg,
                **self._old,
            }
        )


class Tool(Construct):
    """A tool: AutessaScript (``tools/*.as``), or a built-in tool type through ``config``.

    Args:
        source: The ``.as`` file, relative to the project folder. Leave out for a built-in
            tool type, and give ``config={"toolConfig": {"toolType": ..., "config": ...}}``.
        inputs: JSON Schema for the tool's input.
        outputs: JSON Schema for its output.
        connectors: The company's connections the tool uses: :class:`ExternalConnector` constructs or their logical ids.
        secrets: The :class:`SecretRef` secrets the tool's script reads. The deploy checks they exist first.
        config: Any other tool settings.
        auth_gate: Verify before use. See :class:`AuthGate`.
        disclosure: Sensitive records: whether the tool returns sensitive data (``{"returnsSensitiveData": "YES"}``), and
            how its records are counted (``countBy``, ``recordPath``, ``label``).
        tool_call_checks: What is looked for in the tool's calls and results: ``promptInjectionInResults``,
            ``secretsInToolCalls`` and ``sensitiveDataInToolCalls``.

    ``auth_gate``, ``disclosure`` and ``tool_call_checks`` count as soon as they are deployed, for every agent that uses
    the tool. Left out, what is set in the tenant stays; taken out of a project that had it, it goes back to its default.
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
        secrets: Sequence[Any] | None = None,
        disclosure: Mapping[str, Any] | None = None,
        tool_call_checks: Mapping[str, Any] | None = None,
    ) -> None:
        if not source and "toolConfig" not in (config or {}):
            raise ConstructError(f"Tool {logical_id}: give source, or a built-in tool type in config['toolConfig'].")
        blocks = {
            "authGate": auth_gate.to_manifest() if auth_gate else None,
            "disclosure": _settings(f"Tool {logical_id}: disclosure.", disclosure),
            "toolCallChecks": _settings(f"Tool {logical_id}: toolCallChecks.", tool_call_checks),
        }
        _refuse(f"Tool {logical_id}{' ' if old_tool_settings(blocks) else ': '}", tool_setting_problems(blocks))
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
        self.disclosure, self.tool_call_checks = blocks["disclosure"], blocks["toolCallChecks"]
        self.secrets = list(secrets or [])

    def dependencies(self) -> list[str]:
        verifier = _ref(self.auth_gate.verifier_tool) if self.auth_gate else None
        return (_refs(self.secrets) or []) + ([verifier] if verifier else [])

    def _body(self) -> dict[str, Any]:
        tool = _drop_none({"description": self.description, **self.config})
        blocks = {
            "authGate": self.auth_gate.to_manifest() if self.auth_gate else None,
            "disclosure": self.disclosure,
            "toolCallChecks": self.tool_call_checks,
        }
        # {} is a setting too: every default.
        tool.update({name: block for name, block in blocks.items() if block is not None})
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
    disclosure: Mapping[str, Any] | None,
    tool_call_checks: Mapping[str, Any] | None,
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
    return Tool(
        project, logical_id, name=name, description=description, config=body, auth_gate=auth_gate, disclosure=disclosure,
        tool_call_checks=tool_call_checks,
    )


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
    disclosure: Mapping[str, Any] | None = None,
    tool_call_checks: Mapping[str, Any] | None = None,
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
        project, logical_id, name, description, inputs, fixed, config, auth_gate, disclosure,
        tool_call_checks,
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
    disclosure: Mapping[str, Any] | None = None,
    tool_call_checks: Mapping[str, Any] | None = None,
) -> Tool:
    """A customer's saved payment methods, as a receipt shows them."""
    return _saved_method_tool(
        "AUTESSA_PAYMENTS_LIST_METHODS", ["connectorId", "customerId"], [],
        project, logical_id, name, description, inputs, fixed, config, auth_gate, disclosure,
        tool_call_checks,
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
    disclosure: Mapping[str, Any] | None = None,
    tool_call_checks: Mapping[str, Any] | None = None,
) -> Tool:
    """Removes a saved payment method. It stops being chargeable at once."""
    return _saved_method_tool(
        "AUTESSA_PAYMENTS_REVOKE_METHOD", ["connectorId", "customerId", "methodId"], [],
        project, logical_id, name, description, inputs, fixed, config, auth_gate, disclosure,
        tool_call_checks,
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
    disclosure: Mapping[str, Any] | None = None,
    tool_call_checks: Mapping[str, Any] | None = None,
) -> Tool:
    """Charges a variable amount to a saved method, up to the customer's maximum. ``idempotencyKey`` is one per bill."""
    return _saved_method_tool(
        "AUTESSA_PAYMENTS_CHARGE_SAVED_METHOD",
        ["connectorId", "customerId", "methodId", "amountCents", "idempotencyKey"],
        ["description"],
        project, logical_id, name, description, inputs, fixed, config, auth_gate, disclosure,
        tool_call_checks,
    )


MCP_AUTH_TYPES = ("NONE", "API_KEY", "BEARER_TOKEN", "BASIC_AUTH", "CUSTOM_HEADERS")
MCP_TRANSPORTS = ("HTTP_SSE", "STDIO")


class McpServer(Construct):
    """An MCP server agents can use, named with ``Agent(mcp_server=...)``.

    Args:
        url: The server's address (``https://`` or ``http://``).
        auth_type: How Autessa signs in to the server: ``NONE``, ``API_KEY``, ``BEARER_TOKEN``, ``BASIC_AUTH`` or
            ``CUSTOM_HEADERS``. Left out, the platform's default.
        transport_type: How Autessa talks to the server: ``HTTP_SSE`` or ``STDIO``. Left out, the platform's default.
        auth_secret: The :class:`SecretRef` Autessa signs in with.
    """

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
        auth_type: Literal["NONE", "API_KEY", "BEARER_TOKEN", "BASIC_AUTH", "CUSTOM_HEADERS"] | None = None,
        transport_type: Literal["HTTP_SSE", "STDIO"] | None = None,
        auth_secret: Any = None,
    ) -> None:
        where = f"McpServer {logical_id}"
        if not url or not isinstance(url, str):
            raise ConstructError(f"{where} needs a url.")
        url = url.strip()
        if not url.lower().startswith(("https://", "http://")) and not url.startswith("{{"):
            raise ConstructError(f"{where}: url must start with https:// or http://. Got: {url}")
        auth_type = auth_type.strip().upper() if isinstance(auth_type, str) else auth_type  # type: ignore[assignment]
        if auth_type is not None and auth_type not in MCP_AUTH_TYPES:
            raise ConstructError(f"{where}: auth_type is one of {', '.join(MCP_AUTH_TYPES)}.")
        transport_type = transport_type.strip().upper() if isinstance(transport_type, str) else transport_type  # type: ignore[assignment]
        if transport_type is not None and transport_type not in MCP_TRANSPORTS:
            raise ConstructError(f"{where}: transport_type is one of {', '.join(MCP_TRANSPORTS)}.")
        super().__init__(project, logical_id)
        self.url, self.name, self.description = url, name or logical_id, description
        self.auth_type, self.transport_type, self.auth_secret = auth_type, transport_type, auth_secret

    def dependencies(self) -> list[str]:
        ref = _ref(self.auth_secret)
        return [ref] if ref else []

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


def _agent_tool(where: str, entry: Any) -> tuple[str, Any]:
    """An entry in an agent's ``tools``: ``(the tool's logical id, what this agent may do with it)``."""
    if not isinstance(entry, Mapping):
        return str(_ref(entry)), None
    unknown = [k for k in entry if k not in ("tool", "permission")]
    if unknown or not entry.get("tool"):
        why = f"has no {unknown[0]!r}" if unknown else "needs the tool"
        raise ConstructError(f'{where} {why}. Write {{"tool": the tool, "permission": what this agent may do with it}}.')
    return str(_ref(entry["tool"])), _settings(f"{where}.", entry.get("permission"), "permission")


class Agent(Construct):
    """An Autessa agent.

    The short form needs only ``instructions`` and ``model``::

        Agent(project, "Support", instructions="Help customers track orders.", model="small",
              tools=[lookup, {"tool": refund, "permission": "WAIT_FOR_APPROVAL"}],
              firewall={"userInputs": {"promptInjection": "BLOCK"}})

    Args:
        instructions: What the agent does and how (its prompt).
        model: ``small``, ``large`` or a model catalog slug (often a stage variable).
        tools: Tools it can call, each a tool or ``{"tool": ..., "permission": ...}``. ``permission`` is what this agent
            may do with the tool: ``ALLOWED`` (the default), ``VERIFY_FIRST``, ``WAIT_FOR_APPROVAL`` (a company admin
            approves the call first) or ``BLOCKED``. It counts as soon as it is deployed, also when the agent's firewall
            is off. Left out, what is set in the tenant stays; taken out of a project that had it, the tool is allowed.
        firewall: The agent's whole firewall config, in the manifest's own names: everything it checks, limits and asks
            for. ``toolId`` and ``mcpServerId`` take a construct or a logical id. A setting that isn't here has its
            default, so taking one out puts it back; ``{}`` is a firewall with every default, which only records. Left
            out, the project doesn't manage it, and what is set in the tenant stays. Taken out of a project that had it,
            it is deleted, and nothing is checked for this agent.
        memory: Conversation memory settings (``True``, or a mapping), sent as the agent's ``memory``.
        greeting: The first thing the agent says (voice and chat).
        voice: The voice it speaks with on calls.
        max_iterations: The most model turns in one reply (tool calls included), at least 1.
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
        firewall: Mapping[str, Any] | None = None,
        memory: bool | Mapping[str, Any] | None = None,
        table: Any = None,
        mcp_server: Any = None,
        agent: Mapping[str, Any] | None = None,
        greeting: str | None = None,
        voice: str | None = None,
        max_iterations: int | None = None,
    ) -> None:
        if max_iterations is not None and (
            not isinstance(max_iterations, int) or isinstance(max_iterations, bool) or max_iterations < 1
        ):
            raise ConstructError(f"Agent {logical_id}: max_iterations must be a whole number, at least 1.")
        if model is not None and (not isinstance(model, str) or not model.strip()):
            raise ConstructError(f"Agent {logical_id}: model must be small, large or a model catalog slug.")
        if memory is not None and not isinstance(memory, (bool, Mapping)):
            raise ConstructError(f"Agent {logical_id}: memory must be True, False or a mapping of settings.")
        if tools is not None and (isinstance(tools, (str, Mapping)) or not isinstance(tools, Sequence)):
            raise ConstructError(f"Agent {logical_id}: tools must be a list of tools or logical ids.")
        may = [_agent_tool(f"Agent {logical_id}: tools[{i}]", t)[1] if t else None for i, t in enumerate(tools or [])]
        _refuse(f"Agent {logical_id}: ", permission_problems([{"permission": p} for p in may]))
        #: The firewall config as the manifest has it; None when the project doesn't manage it.
        self.firewall = None if firewall is None else _firewall_config(f"Agent {logical_id}", firewall, external=False)
        super().__init__(project, logical_id)
        self.name = name or logical_id
        self.instructions, self.model = instructions, model
        self.memory = dict(memory) if isinstance(memory, Mapping) else memory
        self.greeting, self.voice, self.max_iterations = greeting, voice, max_iterations
        self.tools, self.table, self.mcp_server = tools, table, mcp_server
        self.config = dict(agent or {})

    def settings(self) -> dict[str, Any]:
        """The agent's settings as deployed, in the platform's field names: the short form, then ``agent`` on top.

        ``instructions`` is written as ``agentInstructions``; ``small`` / ``large`` as the platform's model names;
        a catalog slug as ``customModel``. A passthrough ``instructions`` or ``model`` still wins over the short form.
        """
        short: dict[str, Any] = {
            "agentInstructions": self.instructions,
            **_model_settings(self.model),
            "memory": self.memory,
            "greeting": self.greeting,
            "voice": self.voice,
            "maxIterations": self.max_iterations,
        }
        short = _drop_none(short)
        if short and self.table is None and self.mcp_server is None:
            # The platform picks MCP or SEARCH itself for an agent bound to a server or a table.
            short["agentType"] = "SIMPLE"
        for keys in _AGENT_ALIASES:
            if any(k in self.config for k in keys):
                for k in keys:
                    short.pop(k, None)
        return _drop_none({**short, **self.config})

    def dependencies(self) -> list[str]:
        tools, servers = firewall_references(self.firewall)
        others = (_ref(self.mcp_server), _ref(self.table), *tools, *servers)
        return [ref for ref, _ in self._tool_entries()] + [r for r in others if r]

    def _tool_entries(self) -> list[tuple[str, Any]]:
        """Each of the agent's tools by logical id, with what this agent may do with it."""
        return [_agent_tool(f"Agent {self.logical_id}: tools[{i}]", t) for i, t in enumerate(self.tools or []) if t]

    def to_manifest(self) -> dict[str, Any]:
        out = super().to_manifest()
        if self.firewall is not None:  # {} is meaningful: a firewall with every default
            out["firewall"] = copy.deepcopy(self.firewall)
        return out

    def _body(self) -> dict[str, Any]:
        entries = self._tool_entries()
        tool_refs = [ref for ref, _ in entries]
        # The deploy reads the agent's name in its settings; a passthrough name still wins.
        agent = {"name": self.name, **self.settings()}
        if tool_refs:
            # The deploy wires an agent's tools from agent.tools (each toolId becomes the tool's id in the tenant);
            # toolRefs only orders the deploy. Without this the agent is created with no tools.
            tools = [{"toolId": ref} if may is None else {"toolId": ref, "permission": may} for ref, may in entries]
            agent = {**agent, "tools": tools}
        return {
            "agent": agent,
            "toolRefs": tool_refs,
            "autessaDbTableRef": _ref(self.table),
            "mcpServerRef": _ref(self.mcp_server),
        }


class Manager(Construct):
    """A manager: one entry point that hands each request to the right one of its agents.

    Args:
        agents: The agents it hands requests to (at least one).
        instructions: How the manager picks an agent.
        config: Other manager settings, passed through as they are.
    """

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
        if not agents or isinstance(agents, (str, Mapping)):
            raise ConstructError(f"Manager {logical_id} needs at least one agent.")
        super().__init__(project, logical_id)
        self.name, self.agents, self.instructions = name or logical_id, list(agents), instructions
        self.config = dict(config or {})

    def dependencies(self) -> list[str]:
        return _refs(self.agents) or []

    def _body(self) -> dict[str, Any]:
        refs = _refs(self.agents)
        manager: dict[str, Any] = {"name": self.name, "managerType": "SIMPLE"}
        manager.update(_drop_none({"instructions": self.instructions, **self.config}))
        if "agents" not in manager:
            # The manager's own agents list is what attaches them (each agentId becomes the real id at deploy);
            # agentRefs only orders the deploy.
            manager["agents"] = [{"agentId": ref} for ref in refs or []]
        return {"manager": manager, "agentRefs": refs}


#: The platform's events for the row changes a trigger can name.
TRIGGER_EVENTS: Mapping[str, str] = {"ROW_INSERTED": "INSERT", "ROW_UPDATED": "UPDATE", "ROW_DELETED": "DELETE", "ROW_CHANGED": "ANY"}


def trigger_id(logical_id: str) -> str:
    """The trigger's id: the same on every deploy (and in every Autessa SDK), so later deploys update it in place."""
    h = hashlib.sha256(f"autessa.trigger:{logical_id}".encode()).hexdigest()
    return f"{h[0:8]}-{h[8:12]}-5{h[13:16]}-a{h[17:20]}-{h[20:32]}"


class Trigger(Construct):
    """Runs a tool, an agent or a manager, or changes rows, when a table's rows change. It deploys with its table.

    Args:
        table: The table whose rows it watches.
        trigger_type: When it fires: ``ROW_INSERTED``, ``ROW_UPDATED``, ``ROW_DELETED`` or ``ROW_CHANGED``.
        condition: The platform's condition for firing, instead of the plain event ``trigger_type`` names.
        invoke_tool, invoke_agent, invoke_manager: What it runs, or
        update_db: the rows it changes, in the platform's ``updateDbActionConfig`` shape. Give exactly one.
        action_config: Other settings of the run (its ``toolExecutionRequest``, ``agentExecutionRequest`` or
            ``managerExecutionRequest`` among them).
        enabled: ``False`` leaves it in place without firing.
    """

    kind = "Trigger"
    collection = "triggers"

    def __init__(
        self,
        project: Project,
        logical_id: str,
        *,
        table: Any,
        trigger_type: str | None = None,
        condition: Mapping[str, Any] | None = None,
        invoke_tool: Any = None,
        invoke_agent: Any = None,
        invoke_manager: Any = None,
        update_db: Mapping[str, Any] | None = None,
        action_config: Mapping[str, Any] | None = None,
        name: str | None = None,
        description: str | None = None,
        enabled: bool = True,
        priority: int | None = None,
    ) -> None:
        where = f"Trigger {logical_id}"
        if table is None:
            raise ConstructError(f"{where} needs a table.")
        if trigger_type is None and condition is None:
            raise ConstructError(f'{where} needs trigger_type, for example trigger_type="ROW_INSERTED".')
        if sum(x is not None for x in (invoke_tool, invoke_agent, invoke_manager, update_db)) != 1:
            raise ConstructError(f"{where}: give exactly one action: invoke_tool, invoke_agent, invoke_manager or update_db.")
        if action_config is not None and update_db is not None:
            raise ConstructError(f"{where}: action_config goes with invoke_tool, invoke_agent or invoke_manager.")
        super().__init__(project, logical_id)
        self.table, self.condition = table, None if condition is None else dict(condition)
        self.trigger_type = None if trigger_type is None else trigger_type.strip().upper()
        self.invoke_tool, self.invoke_agent, self.invoke_manager = invoke_tool, invoke_agent, invoke_manager
        self.update_db, self.action_config = update_db, dict(action_config or {})
        self.name, self.description = name or logical_id, description
        self.enabled, self.priority = enabled, priority

    @property
    def trigger_id(self) -> str:
        return trigger_id(self.logical_id)

    def _target(self) -> Any:
        return next((t for t in (self.invoke_tool, self.invoke_agent, self.invoke_manager) if t is not None), None)

    def dependencies(self) -> list[str]:
        target = self._target()
        return [r for r in (_ref(self.table), _ref(target)) if r]

    def _run(self, request: str, id_field: str, target: Any) -> dict[str, Any]:
        """The target's logical id in its execution request, swapped for the real id at deploy."""
        config = dict(self.action_config)
        config[request] = {**dict(config.get(request) or {}), id_field: _ref(target)}
        return config

    def to_manifest(self) -> dict[str, Any]:
        """The trigger as its table's schema stores it (``dbTriggers``), with ``tableRef`` naming that table."""
        if self.invoke_tool is not None:
            action_type, key = "INVOKE_TOOL", "invokeToolActionConfig"
            action = self._run("toolExecutionRequest", "toolId", self.invoke_tool)
        elif self.invoke_agent is not None:
            action_type, key = "INVOKE_AGENT", "invokeAgentActionConfig"
            action = self._run("agentExecutionRequest", "agentId", self.invoke_agent)
        elif self.invoke_manager is not None:
            action_type, key = "INVOKE_MANAGER", "invokeManagerActionConfig"
            action = self._run("managerExecutionRequest", "managerId", self.invoke_manager)
        else:
            action_type, key, action = "UPDATE_AUTESSADB", "updateDbActionConfig", dict(self.update_db or {})
        condition = self.condition
        if condition is None:
            condition = {"event": TRIGGER_EVENTS.get(str(self.trigger_type), self.trigger_type)}
        out: dict[str, Any] = {
            "logicalId": self.logical_id,
            "tableRef": _ref(self.table),
            "triggerId": self.trigger_id,
            "triggerName": self.name,
        }
        if self.description is not None:
            out["description"] = self.description
        out.update(triggerType=action_type, condition=condition, enabled=self.enabled)
        if self.priority is not None:
            out["priority"] = self.priority
        out[key] = action
        return out


class ScheduledEvent(Construct):
    """Run a tool, agent or manager on a schedule (for example ``{"cron": "0 9 * * MON", "timeZone": "UTC"}``)."""

    kind = "ScheduledEvent"
    collection = "scheduledEvents"

    def __init__(self, project: Project, logical_id: str, *, target: Any, config: Mapping[str, Any]) -> None:
        if target is None:
            raise ConstructError(f"ScheduledEvent {logical_id} needs a target: a tool, agent or manager.")
        if not config:
            raise ConstructError(f'ScheduledEvent {logical_id} needs a schedule, for example config={{"cron": "0 9 * * MON"}}.')
        super().__init__(project, logical_id)
        self.target, self.config = target, dict(config)

    def dependencies(self) -> list[str]:
        return [str(_ref(self.target))]

    def to_manifest(self) -> dict[str, Any]:
        return {"logicalId": self.logical_id, "config": self.config, "targetRef": _ref(self.target)}


class Webhook(Construct):
    """An incoming webhook that runs a tool, agent or manager, or adds a table row."""

    kind = "Webhook"
    collection = "webhooks"

    def __init__(self, project: Project, logical_id: str, *, target: Any, config: Mapping[str, Any] | None = None) -> None:
        if target is None:
            raise ConstructError(f"Webhook {logical_id} needs a target: a tool, agent, manager or table.")
        super().__init__(project, logical_id)
        self.target, self.config = target, dict(config or {})

    def dependencies(self) -> list[str]:
        return [str(_ref(self.target))]

    def to_manifest(self) -> dict[str, Any]:
        # The config is written even when empty, as the other SDKs do.
        return {"logicalId": self.logical_id, "config": self.config, "targetRef": _ref(self.target)}


_CONNECTOR_TYPE = re.compile(r"^[A-Z][A-Z0-9_]*$")


class ExternalConnector(Construct):
    """A connection the company already has, such as a mailbox or a CRM, for tools to use with ``Tool(connectors=...)``.

    A deploy never creates one or touches its sign-in: it links to the tenant's connection of this type (and name,
    when you give one)::

        inbox = ExternalConnector(project, "Inbox", connector_type="GMAIL", connector_name="Support inbox")
        Tool(project, "ReadMail", source="tools/read_mail.as", connectors=[inbox])

    Args:
        connector_type: The kind of connection, for example ``GMAIL``, ``OUTLOOK``, ``SLACK`` or ``HUBSPOT``.
        connector_name: The connection's name in the tenant, when the company has more than one of this type.
    """

    kind = "ExternalConnector"
    collection = "externalConnectors"

    def __init__(
        self, project: Project, logical_id: str, *, connector_type: str, connector_name: str | None = None
    ) -> None:
        kind = str(connector_type or "").strip().upper()
        if not kind:
            raise ConstructError(f"ExternalConnector {logical_id} needs a connector_type, such as GMAIL.")
        if not _CONNECTOR_TYPE.match(kind):
            raise ConstructError(
                f'ExternalConnector {logical_id}: "{connector_type}" is not a connector type, such as GMAIL or SLACK.'
            )
        super().__init__(project, logical_id)
        self.connector_type, self.connector_name = kind, connector_name

    def _body(self) -> dict[str, Any]:
        return {"connectorName": self.connector_name, "connectorType": self.connector_type}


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
        publish: Publish the pushed files, so visitors get them (the default), or ``False`` to only push them and
            publish from Autessa later.
        delete_missing_files: ``False`` keeps the app's files that are no longer in its folder. The platform deletes
            them otherwise.
        capabilities: What the app's code does for the people using it (see :data:`APP_CAPABILITIES`), declared on
            every deploy as the app's settings do. A company Admin still approves each one there; a deploy never does.
            Dropping one withdraws the declaration. Leave it out to keep the app's declarations as they are.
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
        description: str | None = None,
        publish: bool = True,
        delete_missing_files: bool | None = None,
        capabilities: Sequence[str] | None = None,
    ) -> None:
        super().__init__(project, logical_id)
        self.capabilities = None if capabilities is None else list(capabilities)
        self.dir, self.entry, self.name = dir, entry, name or logical_id
        self.description, self.publish, self.delete_missing_files = description, publish, delete_missing_files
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

    def dependencies(self) -> list[str]:
        """The app's agents, tools and tables, then what its grants name."""
        out = [*(_refs(self.agents) or []), *(_refs(self.tools) or []), *(_refs(self.tables) or [])]
        g = self.grants or {}
        out += [*(g.get("tools") or []), *(g.get("agents") or []), *(g.get("managers") or [])]
        return out + [t["table"] for t in g.get("tables") or []]

    def _body(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "dir": self.dir,
            "publish": self.publish,
            "deleteMissingFiles": self.delete_missing_files,
            "entry": self.entry,
            "customDomain": self.custom_domain,
            "auth": self.auth,
            "capabilities": self.capabilities,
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
    "firewall_id": "firewallId",
}


def _external_agent(logical_id: str, cfg: Mapping[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in cfg.items():
        key = _EXTERNAL_AGENT_KEYS.get(key, key)
        if key == "firewallId" and isinstance(value, Construct):
            if not isinstance(value, ExternalAgent):
                raise ConstructError(
                    f"PhoneNumber {logical_id}: firewallId can't be {value!r}. Give an ExternalAgent of this project, or the "
                    "firewallId of another one in the company."
                )
            value = value.firewall_id
        elif key == "authSecretRef" or isinstance(value, Construct):
            value = _ref(value)
        out[key] = value
    if not out.get("url"):
        raise ConstructError(f"PhoneNumber {logical_id}: external_agent needs a url (wss://...).")
    if out.get("mode") is not None and str(out["mode"]).upper() not in ("AUDIO", "TEXT"):
        raise ConstructError(f"PhoneNumber {logical_id}: external_agent mode must be AUDIO or TEXT.")
    if out.get("authSecretName") and out.get("authSecretRef"):
        raise ConstructError(f"PhoneNumber {logical_id}: give auth_secret_name or auth_secret, not both.")
    if out.get("firewall"):
        raise ConstructError(
            f"PhoneNumber {logical_id}: firewall is gone. Set firewallId instead: the ExternalAgent whose firewall config "
            "checks the calls."
        )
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
            "mode": "AUDIO", "auth_secret": secret_ref, "firewallId": voice_bot,
            "redact_after_call": True}``. ``firewallId`` is whose firewall config
            checks the calls: an :class:`ExternalAgent` of this project, or the
            ``firewallId`` of another one in the company as text.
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
        # The project's own external agent, when one is given: a deploy makes it first.
        given = external_agent or {}
        firewall_agent = given.get("firewallId") or given.get("firewall_id")
        self._firewall_agent = firewall_agent.logical_id if isinstance(firewall_agent, ExternalAgent) else None
        self.voice = None if voice is None else str(voice)
        self.greeting = None if greeting is None else str(greeting)

    def dependencies(self) -> list[str]:
        if self.agent is not None:
            return [str(_ref(self.agent))]
        secret = (self.external_agent or {}).get("authSecretRef")
        return [ref for ref in (secret, self._firewall_agent) if ref]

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

    def dependencies(self) -> list[str]:
        return (_refs(self.bound_tools) or []) + [str(_ref(s.get("ref"))) for s in self.scopes]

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


class WorkQueue(Construct):
    """A work queue. Tools and apps name it with ``queue.id_ref``.

    Args:
        runtime: ``WORKER`` (default) for long work, ``LAMBDA`` for short work. It can't change once the queue exists.
        max_concurrency: Items at once to start with; left out means no limit. Once someone changes it in the
            tenant, their value stays.
        timeout_seconds: Time limit for each try of an item.
        stages: Stage names. An earlier stage's items run first.
        pause_for_upgrades: Hold the queue while a deploy changes the project, and until its upgrade steps are done.
        workers: Which workers take its items. ``INTAKE`` only takes new files in, ``MODEL_CALLS`` is for items that
            are one AI model call each, ``STANDARD`` is everything else. The first two need bulk processing, which
            Autessa turns on for a company.
        stale_after_upgrade: An item queued before a deploy that changed an agent or tool it names (or before a
            release that breaks queued work) completes without running, with the result
            ``{"skipped": "STALE_AFTER_UPGRADE"}``. The project queues it again.
        refuse_while_update_required: While the project has a required update or upgrade step to finish, new work
            is refused (HTTP 409, code ``APP_UPDATE_REQUIRED``). Work that running items queue still goes on.
            Default ``True``; pass ``False`` to keep taking work.
    """

    kind = "WorkQueue"
    collection = "workQueues"

    def __init__(
        self,
        project: Project,
        logical_id: str,
        *,
        name: str | None = None,
        description: str | None = None,
        runtime: Literal["WORKER", "LAMBDA"] | None = None,
        max_concurrency: int | None = None,
        max_attempts: int | None = None,
        timeout_seconds: int | None = None,
        stages: Sequence[str] | None = None,
        pause_for_upgrades: bool = False,
        workers: Literal["STANDARD", "INTAKE", "MODEL_CALLS"] | None = None,
        stale_after_upgrade: bool = False,
        refuse_while_update_required: bool = True,
    ) -> None:
        limits = {"max_concurrency": max_concurrency, "max_attempts": max_attempts, "timeout_seconds": timeout_seconds}
        for field_name, value in limits.items():
            if value is not None and (not isinstance(value, int) or isinstance(value, bool) or value < 1):
                raise ConstructError(f"WorkQueue {logical_id}: {field_name} must be a whole number, 1 or more.")
        super().__init__(project, logical_id)
        self.name = name or logical_id
        self.description = description
        self.runtime = runtime
        self.max_concurrency = max_concurrency
        self.max_attempts = max_attempts
        self.timeout_seconds = timeout_seconds
        self.stages = list(stages or [])
        self.pause_for_upgrades = pause_for_upgrades
        self.workers = workers
        self.stale_after_upgrade = stale_after_upgrade
        self.refuse_while_update_required = refuse_while_update_required

    def _body(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "runtime": self.runtime,
            "maxConcurrency": self.max_concurrency,
            "maxAttempts": self.max_attempts,
            "timeoutSeconds": self.timeout_seconds,
            "stages": self.stages,
            "pauseForUpgrades": self.pause_for_upgrades or None,
            "workers": self.workers,
            "staleAfterUpgrade": self.stale_after_upgrade or None,
            # Only the change from the platform's default is written.
            "refuseWhileUpdateRequired": None if self.refuse_while_update_required else False,
        }


class UpgradeStep(Construct):
    """A change to a tenant's existing data that a release needs once, such as filling a new column.

    Steps run after the deploy, in the order you declare them, once per tenant. The tool gets ``stepId`` and
    ``cursor`` (``""`` at first) and does one page. It returns ``{"done": True}`` when nothing is left, otherwise
    the ``cursor`` to continue from; ``processed`` and ``total`` show progress. A page can run twice, so make it
    safe to repeat. A step that ran never runs again: give the next change a new logical id.

    Args:
        tool: The tool that does the work.
        background: Let queues marked ``pause_for_upgrades`` run while this step does.
        new_tenants: Also run where the project is deployed for the first time.
        required: The project's queues take no new work until this step is done. A step that fails shows in the
            app's update status, and a company admin's Update tries it again.
    """

    kind = "UpgradeStep"
    collection = "upgradeSteps"

    def __init__(
        self,
        project: Project,
        logical_id: str,
        *,
        tool: Any,
        description: str | None = None,
        background: bool = False,
        new_tenants: bool = False,
        required: bool = False,
    ) -> None:
        if not tool:
            raise ConstructError(f"UpgradeStep {logical_id} needs a tool.")
        super().__init__(project, logical_id)
        self.tool, self.description = tool, description
        self.background, self.new_tenants, self.required = background, new_tenants, required

    def dependencies(self) -> list[str]:
        return [str(_ref(self.tool))]

    def _body(self) -> dict[str, Any]:
        return {
            "description": self.description,
            "tool": _ref(self.tool),
            "background": self.background or None,
            "newTenants": self.new_tenants or None,
            "required": self.required or None,
        }


def _whole(where: str, field_name: str, value: Any, least: int, most: int) -> None:
    if value is not None and (not isinstance(value, int) or isinstance(value, bool) or not least <= value <= most):
        raise ConstructError(f"{where}: {field_name} must be a whole number from {least} to {most}.")


class LiveCount(Construct):
    """Counts of a table's rows, kept current as rows change, so counting millions of rows is quick.

    At most 10 per table.

    Args:
        columns: Up to 12 columns to count by, first the one most questions name one value of. For a column with a
            different value on every row, pass ``{"column": name, "only": [values]}``: it tells apart just not set,
            empty and those values.
    """

    kind = "LiveCount"
    collection = "liveCounts"

    def __init__(
        self, project: Project, logical_id: str, *, table: Any, columns: Sequence[str | Mapping[str, Any]]
    ) -> None:
        if not table:
            raise ConstructError(f"LiveCount {logical_id} needs a table.")
        if not 1 <= len(columns) <= 12:
            raise ConstructError(f"LiveCount {logical_id} needs 1 to 12 columns.")
        super().__init__(project, logical_id)
        self.table, self.columns = table, [c if isinstance(c, str) else dict(c) for c in columns]

    def dependencies(self) -> list[str]:
        return [str(_ref(self.table))]

    def _body(self) -> dict[str, Any]:
        return {"table": _ref(self.table), "columns": self.columns}


class ChangeLog(Construct):
    """Keeps every change to some columns of a table: the old and new value, who and when.

    Entries can't be edited or deleted. One per table. A masked column's changes are kept without its value.
    """

    kind = "ChangeLog"
    collection = "changeLogs"

    def __init__(self, project: Project, logical_id: str, *, table: Any, columns: Sequence[str]) -> None:
        if not table:
            raise ConstructError(f"ChangeLog {logical_id} needs a table.")
        if not columns:
            raise ConstructError(f"ChangeLog {logical_id} needs columns.")
        super().__init__(project, logical_id)
        self.table, self.columns = table, list(columns)

    def dependencies(self) -> list[str]:
        return [str(_ref(self.table))]

    def _body(self) -> dict[str, Any]:
        return {"table": _ref(self.table), "columns": self.columns}


class Archive(Construct):
    """Copies a table (append-only) or a change log into an analytics table as rows are added, once each.

    The analytics table keeps ``hot_days`` days queryable and archives each older day for ``archive_years`` years under
    ``lock``. A masked column is never copied. One per analytics table.

    Args:
        table: The append-only table to copy. Give this or ``change_log``.
        change_log: The change log to copy.
        analytics_table: Partitioned by DAY of ``created_at`` (a table: with ``id``, ``created_at`` and some of the table's
            columns) or of ``at`` (a change log: with ``entry_id``, ``at`` and any of ``tx``, ``row_id``, ``op``,
            ``before``, ``after``, ``actor``).
        hot_days: Days kept queryable in the analytics table.
        archive_years: Years each older day is kept in the archive, 1 to 99.
        lock: ``GOVERNANCE`` (the default), ``COMPLIANCE`` (nobody can delete early, or weaken it) or ``NONE``.
        partition_by: Only ``day``.
    """

    kind = "Archive"
    collection = "archives"

    def __init__(
        self,
        project: Project,
        logical_id: str,
        *,
        analytics_table: Any,
        hot_days: int,
        archive_years: int,
        table: Any = None,
        change_log: Any = None,
        lock: str | None = None,
        partition_by: str | None = None,
    ) -> None:
        def fail(why: str) -> ConstructError:
            return ConstructError(f"Archive {logical_id} {why}")

        if (table is None) == (change_log is None):
            raise fail("needs a source: a table or a change_log, not both.")
        if not analytics_table:
            raise fail("needs an analytics_table.")
        if partition_by is not None and partition_by != "day":
            raise fail("is partitioned by day.")
        if not isinstance(hot_days, int) or isinstance(hot_days, bool) or hot_days < 1:
            raise fail("needs hot_days, a whole number of 1 or more.")
        if not isinstance(archive_years, int) or isinstance(archive_years, bool) or not 1 <= archive_years <= 99:
            raise fail("needs archive_years, from 1 to 99.")
        if hot_days + math.ceil(365.25 * archive_years) > 36500:
            raise fail("keeps at most 36500 days in all.")
        if lock is not None and lock not in ("GOVERNANCE", "COMPLIANCE", "NONE"):
            raise fail("has lock GOVERNANCE, COMPLIANCE or NONE.")
        super().__init__(project, logical_id)
        self.table, self.change_log, self.analytics_table = table, change_log, analytics_table
        self.hot_days, self.archive_years, self.lock, self.partition_by = hot_days, archive_years, lock, partition_by

    def dependencies(self) -> list[str]:
        return [str(_ref(self.table if self.table is not None else self.change_log)), str(_ref(self.analytics_table))]

    def _body(self) -> dict[str, Any]:
        source = {"table": _ref(self.table)} if self.table is not None else {"changeLog": _ref(self.change_log)}
        return {
            "source": source,
            "analyticsTable": _ref(self.analytics_table),
            "partitionBy": self.partition_by,
            "hotDays": self.hot_days,
            "archiveYears": self.archive_years,
            "lock": self.lock,
        }


class BucketFeed(Construct):
    """What to do with files that arrive in a bucket the company connects.

    The company adds its buckets in the tenant, through one of ``connection_tools``; a deploy never changes them.

    Args:
        queue: Each new file is put here once.
        tool: Handles one file.
        stage: The queue stage its items get.
        file_tools: Tools whose scripts may read, tag and write files. The handling tool always may.
        connection_tools: Tools whose scripts may add, change, test and stop bucket connections.
        check_every_minutes: How often a watched bucket is checked. Default 5.
        full_check_every_hours: How often all of a watched bucket is read again. Default 24.
    """

    kind = "BucketFeed"
    collection = "bucketFeeds"

    def __init__(
        self,
        project: Project,
        logical_id: str,
        *,
        queue: Any,
        tool: Any,
        stage: str | None = None,
        file_tools: Sequence[Any] | None = None,
        connection_tools: Sequence[Any] | None = None,
        check_every_minutes: int | None = None,
        full_check_every_hours: int | None = None,
        max_attempts: int | None = None,
        timeout_seconds: int | None = None,
    ) -> None:
        where = f"BucketFeed {logical_id}"
        if not queue or not tool:
            raise ConstructError(f"{where} needs a queue and a tool.")
        _whole(where, "check_every_minutes", check_every_minutes, 1, 1440)
        _whole(where, "full_check_every_hours", full_check_every_hours, 1, 720)
        _whole(where, "max_attempts", max_attempts, 1, 100)
        _whole(where, "timeout_seconds", timeout_seconds, 1, 43200)
        super().__init__(project, logical_id)
        self.queue, self.tool, self.stage = queue, tool, stage
        self.file_tools, self.connection_tools = file_tools, connection_tools
        self.check_every_minutes, self.full_check_every_hours = check_every_minutes, full_check_every_hours
        self.max_attempts, self.timeout_seconds = max_attempts, timeout_seconds

    def dependencies(self) -> list[str]:
        return [str(_ref(self.queue)), str(_ref(self.tool)), *(_refs(self.file_tools) or []), *(_refs(self.connection_tools) or [])]

    def _body(self) -> dict[str, Any]:
        return {
            "queue": _ref(self.queue),
            "tool": _ref(self.tool),
            "stage": self.stage,
            "fileTools": _refs(self.file_tools),
            "connectionTools": _refs(self.connection_tools),
            "checkEveryMinutes": self.check_every_minutes,
            "fullCheckEveryHours": self.full_check_every_hours,
            "maxAttempts": self.max_attempts,
            "timeoutSeconds": self.timeout_seconds,
        }


class Check(Construct):
    """A tool the platform runs again and again, to find and fix what got stuck.

    Never two runs at once. After failures it runs less often, until one works.

    Args:
        queue: Best a queue of its own, so other work can't hold it up.
        tool: Gets ``event`` (``CHECK``) and ``check``, the logical id.
        every_seconds: 15 seconds to a day.
    """

    kind = "Check"
    collection = "checks"

    def __init__(
        self,
        project: Project,
        logical_id: str,
        *,
        queue: Any,
        tool: Any,
        every_seconds: int,
        timeout_seconds: int | None = None,
    ) -> None:
        if not queue or not tool:
            raise ConstructError(f"Check {logical_id} needs a queue and a tool.")
        _whole(f"Check {logical_id}", "every_seconds", every_seconds, 15, 86400)
        _whole(f"Check {logical_id}", "timeout_seconds", timeout_seconds, 1, 43200)
        super().__init__(project, logical_id)
        self.queue, self.tool = queue, tool
        self.every_seconds, self.timeout_seconds = every_seconds, timeout_seconds

    def dependencies(self) -> list[str]:
        return [str(_ref(self.queue)), str(_ref(self.tool))]

    def _body(self) -> dict[str, Any]:
        return {
            "queue": _ref(self.queue),
            "tool": _ref(self.tool),
            "everySeconds": self.every_seconds,
            "timeoutSeconds": self.timeout_seconds,
        }


@dataclass(frozen=True)
class UploadKeys:
    """Who may make an :class:`UploadTable`'s upload keys, and the role the keys act under.

    Args:
        managed_by: The project :class:`Role` whose people make, rotate and revoke the keys from the project's apps.
        acts_as: The project :class:`Role` the keys act under. It must be another role, held by nobody, whose only
            access is writing this table: ``permissions=["<table>_WRITE"]`` or one table policy on this table.
    """

    managed_by: Any
    acts_as: Any

    @classmethod
    def of(cls, where: str, value: UploadKeys | Mapping[str, Any] | None) -> UploadKeys | None:
        if value is None or isinstance(value, UploadKeys):
            keys = value
        elif isinstance(value, Mapping):
            unknown = set(value) - {"managed_by", "acts_as", "managedBy", "actsAs"}
            if unknown:
                raise ConstructError(f"{where}: upload_keys takes managed_by and acts_as only, not {sorted(unknown)}.")
            keys = cls(value.get("managed_by", value.get("managedBy")), value.get("acts_as", value.get("actsAs")))
        else:
            raise ConstructError(f"{where}: upload_keys is UploadKeys(managed_by=..., acts_as=...).")
        if keys is None:
            return None
        if not keys.managed_by or not keys.acts_as:
            raise ConstructError(
                f"{where}: upload_keys needs managed_by (the project role whose people make the keys) "
                "and acts_as (the project role the keys act under)."
            )
        if _ref(keys.managed_by) == _ref(keys.acts_as):
            raise ConstructError(
                f"{where}: upload_keys needs two roles: the keys can't act under the role of the people who make them."
            )
        return keys

    def to_manifest(self) -> dict[str, Any]:
        return {"managedBy": _ref(self.managed_by), "actsAs": _ref(self.acts_as)}


class UploadTable(Construct):
    """A table files are uploaded into. Rows that an app or tool adds start the table's triggers as usual.

    Args:
        queue: With ``tool``: the rows an upload adds go on this queue in the same transaction, so none is ever missed.
        tool: Gets ``event`` (``UPLOADED``), ``uploadTable`` and ``rowIds``. It can run twice for a row.
        upload_keys_only: A key for this table alone may upload files and do nothing else to it.
        upload_keys: Let the company make its own keys for sending files into this table alone, from the project's
            apps: ``UploadKeys(managed_by=role, acts_as=role)``. Needs ``upload_keys_only``. Rows a key sends have
            ``uploaded_by`` set to ``upload-key:<key id>``.
        own_events: Keep its events apart from other tables' events. Needs bulk processing, which Autessa turns on
            for a company.
    """

    kind = "UploadTable"
    collection = "uploadTables"

    def __init__(
        self,
        project: Project,
        logical_id: str,
        *,
        table: Any,
        queue: Any = None,
        tool: Any = None,
        priority: int | None = None,
        max_attempts: int | None = None,
        timeout_seconds: int | None = None,
        upload_keys_only: bool = False,
        own_events: bool = False,
        upload_keys: UploadKeys | Mapping[str, Any] | None = None,
    ) -> None:
        where = f"UploadTable {logical_id}"
        if not table:
            raise ConstructError(f"{where} needs a table.")
        if bool(queue) != bool(tool):
            raise ConstructError(f"{where} needs both queue and tool, or neither.")
        if not queue and not upload_keys_only and not own_events:
            raise ConstructError(f"{where} sets nothing: give it queue and tool, upload_keys_only or own_events.")
        _whole(where, "priority", priority, 0, 1000)
        _whole(where, "max_attempts", max_attempts, 1, 100)
        _whole(where, "timeout_seconds", timeout_seconds, 1, 43200)
        keys = UploadKeys.of(where, upload_keys)
        if keys is not None and not upload_keys_only:
            raise ConstructError(f"{where}: upload_keys needs upload_keys_only=True, so its keys can only send files.")
        super().__init__(project, logical_id)
        self.upload_keys = keys
        self.table, self.queue, self.tool = table, queue, tool
        self.priority, self.max_attempts, self.timeout_seconds = priority, max_attempts, timeout_seconds
        self.upload_keys_only, self.own_events = upload_keys_only, own_events

    def dependencies(self) -> list[str]:
        keys = self.upload_keys
        refs = (self.table, self.queue, self.tool, keys.managed_by if keys else None, keys.acts_as if keys else None)
        return [r for r in (_ref(x) for x in refs) if r]

    def _body(self) -> dict[str, Any]:
        return {
            "table": _ref(self.table),
            "queue": _ref(self.queue),
            "tool": _ref(self.tool),
            "priority": self.priority,
            "maxAttempts": self.max_attempts,
            "timeoutSeconds": self.timeout_seconds,
            "uploadKeysOnly": self.upload_keys_only or None,
            "ownEvents": self.own_events or None,
            "uploadKeys": None if self.upload_keys is None else self.upload_keys.to_manifest(),
        }


class NotifyTarget(Construct):
    """A named place the project's scripts send notices to: an outbound webhook, signed and retried.

    The company sets its https address in the tenant, through a script of one of ``admin_tools``
    (``notify.setUrl``); a deploy never sets or reads it. Scripts send with ``notify.send``. Each delivery is signed
    like every Autessa webhook: check it with :func:`autessa.core.verify_webhook`, and use the
    ``X-Autessa-Delivery`` header, the same on every try, to drop repeats.

    Args:
        sender_tools: Tools whose scripts may send to it.
        admin_tools: Tools whose scripts may set, clear and re-key its address. They may send too.
        description: What it is for, shown to whoever sets the address (at most 500 characters).
    """

    kind = "NotifyTarget"
    collection = "notifyTargets"

    def __init__(
        self,
        project: Project,
        logical_id: str,
        *,
        sender_tools: Sequence[Any] | None = None,
        admin_tools: Sequence[Any] | None = None,
        description: str | None = None,
    ) -> None:
        where = f"NotifyTarget {logical_id}"
        if description is not None and len(description) > 500:
            raise ConstructError(f"{where}: description is at most 500 characters.")
        senders, admins = _refs(sender_tools) or [], _refs(admin_tools) or []
        for field_name, refs in (("sender_tools", senders), ("admin_tools", admins)):
            if len(set(refs)) != len(refs) or len(refs) > 50:
                raise ConstructError(f"{where}: {field_name} is a list of up to 50 project tools, each once.")
        if not senders and not admins:
            raise ConstructError(
                f"{where} needs sender_tools, the project tools that send to it, and admin_tools, the ones that set its address."
            )
        super().__init__(project, logical_id)
        self.sender_tools, self.admin_tools, self.description = senders, admins, description

    def dependencies(self) -> list[str]:
        return list(dict.fromkeys([*self.sender_tools, *self.admin_tools]))

    def _body(self) -> dict[str, Any]:
        return {"description": self.description, "senderTools": self.sender_tools, "adminTools": self.admin_tools}


_METRIC_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,63}$")
_DIMENSION_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,31}$")
_DIMENSION_VALUE = re.compile(r"^[A-Za-z0-9_.:/-]{1,64}$")
#: Dimensions the platform adds to every project metric itself.
_RESERVED_DIMENSIONS = ("stage", "project", "company", "pool")
_METRIC_UNITS = ("COUNT", "SECONDS", "MILLISECONDS", "BYTES", "PERCENT", "NONE")
_COMPARISONS = {">": "GT", ">=": "GTE", "<": "LT", "<=": "LTE"}


class Metric(Construct):
    """A number the project's scripts send: ``metrics.count(name, dims?, n?)`` or ``metrics.gauge(name, value)``.

    It is charted per company and project, and :class:`Alarm` watches it. Only declared names are kept: a script
    that sends another name gets ``false`` and a note in its log. At most 50 per project.

    Args:
        name: What scripts call it (letters, digits and ``_``, at most 64). Default: the logical id.
        unit: ``COUNT`` (default), ``SECONDS``, ``MILLISECONDS``, ``BYTES``, ``PERCENT`` or ``NONE``.
        kind: ``COUNT`` (default) is added up; ``GAUGE`` is set to a value.
        dimensions: Up to 3 names a script may split it by, such as ``["Lane"]``. Values are short codes.
            Stage, Project, Company and Pool are added by the platform.
    """

    kind = "Metric"
    collection = "metrics"

    def __init__(
        self,
        project: Project,
        logical_id: str,
        *,
        name: str | None = None,
        unit: Literal["COUNT", "SECONDS", "MILLISECONDS", "BYTES", "PERCENT", "NONE"] | None = None,
        kind: Literal["COUNT", "GAUGE"] | None = None,
        dimensions: Sequence[str] | None = None,
        description: str | None = None,
    ) -> None:
        where = f"Metric {logical_id}"
        metric_name = name or logical_id
        if not _METRIC_NAME.match(metric_name):
            raise ConstructError(
                f'{where}: the name "{metric_name}" must start with a letter and have only letters, digits and _ (at most 64).'
            )
        unit = unit.upper() if isinstance(unit, str) else unit  # type: ignore[assignment]
        if unit is not None and unit not in _METRIC_UNITS:
            raise ConstructError(f"{where}: unit is one of {', '.join(sorted(_METRIC_UNITS))}.")
        kind = kind.upper() if isinstance(kind, str) else kind  # type: ignore[assignment]
        if kind is not None and kind not in ("COUNT", "GAUGE"):
            raise ConstructError(f"{where}: kind is COUNT (added up) or GAUGE (set to a value).")
        dims = list(dimensions or [])
        seen: set[str] = set()
        for dim in dims:
            if not isinstance(dim, str) or not _DIMENSION_NAME.match(dim):
                raise ConstructError(
                    f'{where}: the dimension "{dim}" must start with a letter and have only letters, digits and _ (at most 32).'
                )
            if dim.lower() in _RESERVED_DIMENSIONS:
                raise ConstructError(f'{where}: the platform adds the dimension "{dim}" itself.')
            if dim.lower() in seen:
                raise ConstructError(f'{where} lists the dimension "{dim}" twice.')
            seen.add(dim.lower())
        if len(dims) > 3:
            raise ConstructError(f"{where} has {len(dims)} dimensions; at most 3.")
        super().__init__(project, logical_id)
        self.name, self.unit, self.metric_kind = metric_name, unit, kind
        self.dimensions, self.description = dims, description

    def _body(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "unit": self.unit,
            "kind": self.metric_kind,
            "dimensions": self.dimensions,
            "description": self.description,
        }


class Alarm(Construct):
    """When one of the project's metrics needs a person.

    The platform looks every minute, for each company the project is deployed to. The alarm is in ALARM while each
    of the last ``periods`` whole periods breaches, OK otherwise; company admins see it on the Deployments page.
    At most 50 per project.

    Args:
        metric: The :class:`Metric` it watches (or its name).
        comparison: ``GT``, ``GTE``, ``LT`` or ``LTE`` (or ``>``, ``>=``, ``<``, ``<=``): how a period's value
            compares with ``threshold`` when it breaches.
        threshold: A number.
        dimensions: Only these values, such as ``{"Lane": "long"}``; left out means all of them together.
        statistic: ``SUM`` (default; a period with no data is 0) or ``MAX`` (no data never breaches).
        periods: How many periods in a row must breach, 1 to 60. Default 1.
        period_seconds: How long a period is, in whole minutes. Default 300. ``periods * period_seconds`` is at
            most one day.
    """

    kind = "Alarm"
    collection = "alarms"

    def __init__(
        self,
        project: Project,
        logical_id: str,
        *,
        metric: Metric | str,
        comparison: str,
        threshold: float,
        dimensions: Mapping[str, str] | None = None,
        statistic: Literal["SUM", "MAX"] | None = None,
        periods: int | None = None,
        period_seconds: int | None = None,
        description: str | None = None,
    ) -> None:
        where = f"Alarm {logical_id}"
        if not metric:
            raise ConstructError(f"{where} needs metric, the project metric it watches.")
        if not isinstance(metric, (Metric, str)):
            raise ConstructError(f"{where}: metric is a Metric or its name.")
        cmp = _COMPARISONS.get(str(comparison).strip(), str(comparison).strip().upper())
        if cmp not in ("GT", "GTE", "LT", "LTE"):
            raise ConstructError(f"{where}: comparison is GT, GTE, LT or LTE.")
        if isinstance(threshold, bool) or not isinstance(threshold, (int, float)) or threshold != threshold \
                or threshold in (float("inf"), float("-inf")):
            raise ConstructError(f"{where} needs threshold, a number.")
        stat = statistic.upper() if isinstance(statistic, str) else statistic
        if stat is not None and stat not in ("SUM", "MAX"):
            raise ConstructError(f"{where}: statistic is SUM or MAX.")
        dims = dict(dimensions or {})
        for dim, value in dims.items():
            if not isinstance(value, str) or not _DIMENSION_VALUE.match(value.strip()):
                raise ConstructError(
                    f"{where}: the value of {dim} must be a short code (letters, digits, _ - . : /, at most 64)."
                )
        if isinstance(metric, Metric):
            for dim in dims:
                if dim not in metric.dimensions:
                    raise ConstructError(f'{where}: the metric "{metric.name}" has no dimension "{dim}".')
        _whole(where, "periods", periods, 1, 60)
        _whole(where, "period_seconds", period_seconds, 60, 86400)
        if period_seconds is not None and period_seconds % 60:
            raise ConstructError(f"{where}: period_seconds is whole minutes (a multiple of 60).")
        window = (periods or 1) * (period_seconds or 300)
        if window > 86400:
            raise ConstructError(f"{where} looks {window} seconds back; at most 86400 (one day).")
        super().__init__(project, logical_id)
        self.metric, self.comparison, self.threshold = metric, cmp, threshold
        self.dimensions, self.statistic = {k: v.strip() for k, v in dims.items()}, stat
        self.periods, self.period_seconds, self.description = periods, period_seconds, description

    def dependencies(self) -> list[str]:
        return [self.metric.logical_id] if isinstance(self.metric, Metric) else []

    def _body(self) -> dict[str, Any]:
        return {
            "metric": self.metric.name if isinstance(self.metric, Metric) else self.metric,
            "dimensions": self.dimensions,
            "statistic": self.statistic,
            "threshold": self.threshold,
            "comparison": self.comparison,
            "periods": self.periods,
            "periodSeconds": self.period_seconds,
            "description": self.description,
        }


#: What a deploy does to a column of a content row that is already there.
ContentPolicy = Literal["OFFER", "UPDATE_UNLESS_EDITED", "REPLACE", "ADD"]
_CONTENT_POLICIES = ("OFFER", "UPDATE_UNLESS_EDITED", "REPLACE", "ADD")


class Content(Construct):
    """Rows the project ships into one of its tables, such as prompts or rules the tenant may edit.

    A deploy adds a row once, never deletes one, and never brings back one the tenant deleted.

    Args:
        key: The ``SHORT_TEXT`` column that names each row for good, like a prompt's key.
        source: A JSON file with the list of rows, relative to the project folder. Use it for text that
            contains ``{{...}}``.
        rows: The rows, instead of ``source``.
        policy: For every column without its own policy. ``OFFER`` (default): the tenant accepts, declines or
            merges each new version. ``UPDATE_UNLESS_EDITED``: follows the project until the tenant edits it.
            ``REPLACE``: always the project's value. ``ADD``: set when the row is added, then never touched.
        columns: A column's own policy, where it differs.
        when_added_later: Values written instead of the shipped ones when a deploy adds a row to a tenant that
            already has this content, such as ``{"enabled": False, "review_state": "NEW"}`` so a new rule arrives
            switched off. A first deploy writes the shipped values. A column the rows also have takes policy ``ADD``;
            one only named here needs no policy. Written as ``whenAddedLater``.
    """

    kind = "Content"
    collection = "content"

    def __init__(
        self,
        project: Project,
        logical_id: str,
        *,
        table: Any,
        key: str,
        source: str | None = None,
        rows: Sequence[Mapping[str, Any]] | None = None,
        policy: ContentPolicy | None = None,
        columns: Mapping[str, ContentPolicy] | None = None,
        when_added_later: Mapping[str, Any] | None = None,
    ) -> None:
        if not table:
            raise ConstructError(f"Content {logical_id} needs a table.")
        if not key:
            raise ConstructError(f"Content {logical_id} needs key, the column that names each row.")
        if (source is None) == (rows is None):
            raise ConstructError(f"Content {logical_id}: give exactly one of source= or rows=.")
        for p in (policy, *(columns or {}).values()):
            if p is not None and p not in _CONTENT_POLICIES:
                raise ConstructError(f"Content {logical_id}: {p!r} is not a policy. Use {', '.join(_CONTENT_POLICIES)}.")
        if key in (columns or {}):
            raise ConstructError(f"Content {logical_id}: the key column {key!r} never changes, so it takes no policy.")
        if when_added_later is not None:
            _content_when_added_later(f"Content {logical_id}", key, rows, policy, columns, when_added_later)
        super().__init__(project, logical_id)
        self.table, self.key = table, key
        self.source, self.rows = source, None if rows is None else [dict(r) for r in rows]
        self.policy, self.columns = policy, dict(columns or {})
        self.when_added_later = None if when_added_later is None else dict(when_added_later)

    def dependencies(self) -> list[str]:
        return [str(_ref(self.table))]

    def _body(self) -> dict[str, Any]:
        return {
            "table": _ref(self.table),
            "key": self.key,
            "policy": self.policy,
            "columns": self.columns,
            "source": self.source,
            "rows": self.rows,
            "whenAddedLater": self.when_added_later,
        }


def _content_when_added_later(
    where: str,
    key: str,
    rows: Sequence[Mapping[str, Any]] | None,
    policy: str | None,
    columns: Mapping[str, str] | None,
    later: Any,
) -> None:
    """The checks a deploy makes on ``whenAddedLater``: an object, not the key, and every column the rows also have
    takes policy ADD. Rows in a ``source`` file aren't read here; the deploy preview checks those."""
    if not isinstance(later, Mapping):
        raise ConstructError(f"{where}: whenAddedLater is an object, column to value.")
    shipped = {c for r in (rows or []) for c in r}
    for column in later:
        if column == key:
            raise ConstructError(f'{where}: whenAddedLater can\'t set the key column "{key}"; it never changes.')
        p = (columns or {}).get(column) or policy or "OFFER"
        if column in shipped and p != "ADD":
            raise ConstructError(
                f'{where}: whenAddedLater sets "{column}", whose policy is {p}. A column the rows also have takes policy ADD.'
            )


class ExternalAgent(Construct):
    """An agent that runs in your own app, with its firewall config.

    Autessa makes its ``firewallId`` the first time it is deployed, and it stays the same after that, also when you rename
    the agent here. Your app sends it with every check::

        voice_bot = ExternalAgent(project, "VoiceBot", name="Voice bot",
                                  firewall={"userInputs": {"promptInjection": "BLOCK"}})
        PhoneNumber(project, "MainLine", number="+12065550100",
                    external_agent={"url": url, "mode": "AUDIO", "firewallId": voice_bot})

    In a tool or an app's files, write ``{{ref:VoiceBot}}`` where you need the ``firewallId``. Taken out of the project, a
    deploy with prune deletes it: checks with its ``firewallId`` are refused, and calls to phone numbers connected to it
    come through unchecked.

    Args:
        name: Its name in Autessa (default: the logical id). An Autessa agent of the company can't have the same one.
        firewall: Its firewall config, written as an :class:`Agent`'s. Left out, every setting has its default: it only
            records.
    """

    kind = "ExternalAgent"
    collection = "externalAgents"

    def __init__(
        self, project: Project, logical_id: str, *, name: str | None = None, firewall: Mapping[str, Any] | None = None
    ) -> None:
        where = f"ExternalAgent {logical_id}"
        if name is not None and external_agent_name_is_wrong(name):
            raise ConstructError(f"{where}: name must be 1 to 120 characters.")
        #: The firewall config as the manifest has it.
        self.firewall = _firewall_config(where, {} if firewall is None else firewall, external=True)
        super().__init__(project, logical_id)
        self.name = logical_id if name is None else name

    @property
    def firewall_id(self) -> str:
        """What the deploy fills in with the agent's ``firewallId``: ``{{ref:<logical id>}}``."""
        return self.id_ref

    def to_manifest(self) -> dict[str, Any]:
        return {"logicalId": self.logical_id, "name": self.name, "firewall": copy.deepcopy(self.firewall)}


class CompanyFirewallSettings(Construct):
    """The Company Firewall Settings: how people verify who they are, for every agent in the company.

    One per project, and only a company admin can deploy them. A setting that isn't here has its default. A passphrase
    itself is never here: add it in Autessa, and give its name in ``passphrase``. An agent leaves out a way that doesn't
    fit it with ``verification.skipMethods`` in its ``firewall``::

        CompanyFirewallSettings(project, "Security", {
            "wordOfTheDay": {"status": "ON", "timeZone": "America/New_York"},
            "methods": ["AUTHENTICATOR_CODE", "WORD_OF_THE_DAY"],
        })

    Taken out of the project, a deploy with prune puts every setting back to its default, unless the company had them
    before the project.

    Args:
        settings: ``wordOfTheDay``, ``methods``, ``passphrase``, ``verifiedForMinutes``, ``maxAttempts``,
            ``lockoutMinutes`` and ``lockoutEnds``. The people in ``duressWord.alsoAlert`` are named by email.
    """

    kind = "CompanyFirewallSettings"
    collection = "companyFirewallSettings"

    def __init__(self, project: Project, logical_id: str, settings: Mapping[str, Any]) -> None:
        where = f"CompanyFirewallSettings {logical_id}: "
        self.settings = _settings(where, settings)
        if self.settings is None:
            raise ConstructError(f"{where}The settings must be an object.")
        _refuse(where, company_firewall_problems(self.settings))
        super().__init__(project, logical_id)
        other = next((c for c in project.constructs if isinstance(c, CompanyFirewallSettings) and c is not self), None)
        if other:
            raise ConstructError(
                f"{where}the project has them already, as {other.logical_id}. A company has one set of them."
            )

    def to_manifest(self) -> dict[str, Any]:
        return {"logicalId": self.logical_id, "settings": copy.deepcopy(self.settings)}


class FirewallPolicy:
    """Gone: each agent has its own firewall config, ``firewall`` on the :class:`Agent`. Making one raises."""

    def __init__(self, *_args: Any, **_kwargs: Any) -> None:
        raise ConstructError(FIREWALL_POLICY_GONE)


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

    ``members`` gives the role to the people in a project table, such as a team list:
    ``{"table": team, "emailColumn": "email", "where": [{"column": "role", "equals": "reviewer"}]}``. Every condition
    must hold; ``contains`` looks in text that holds a JSON list. Give that table ``role_only=True``.

    ``assignments`` gives the role to ``company_role("name")``, ``team(t)`` (everyone on a project :class:`Team`),
    ``group("name")`` (a company team), ``member("{{ownerEmail}}")`` or ``company()`` (everyone in the company).
    """

    kind = "Role"
    collection = "roles"
    section = "permissions"

    def __init__(
        self,
        project: Project,
        logical_id: str,
        *,
        permissions: Sequence[str] = (),
        name: str | None = None,
        members: Mapping[str, Any] | None = None,
        description: str | None = None,
        assignments: Sequence[_Principal] | None = None,
    ) -> None:
        if members is not None and not (members.get("table") and members.get("emailColumn") and members.get("where")):
            raise ConstructError(f"Role {logical_id}: members need table, emailColumn and where.")
        for a in assignments or []:
            if not isinstance(a, _Principal):
                raise ConstructError(
                    f"Role {logical_id}: each assignment is company_role(...), team(...), group(...), member(...) or company()."
                )
        super().__init__(project, logical_id)
        self.name, self.permissions = name or logical_id, list(permissions)
        self.description = description
        self.assignments = list(assignments or [])
        self.members = None if members is None else dict(members)

    def dependencies(self) -> list[str]:
        return [a.ref for a in self.assignments if a.kind == "TEAM" and a.ref]

    def _body(self) -> dict[str, Any]:
        members = None if self.members is None else {**self.members, "table": _ref(self.members["table"])}
        return {
            "name": self.name,
            "description": self.description,
            "assignments": [_resolve_team(self.project, a).to_manifest() for a in self.assignments],
            "permissions": self.permissions,
            "members": members,
        }


class Team(Construct):
    """An Autessa team the project owns. Use it as a principal: ``team(t)`` in a :class:`Role`'s ``assignments`` gives
    the role to everyone on the team, and ``Grant(principal=team(t))`` shares a resource with them::

        leads = Team(project, "tm_leads", name="Support: Leads", managed_by="tm_leads")
        agents = Team(project, "tm_agents", name="Support: Agents", managed_by=leads)
        Role(project, "r_agent", name="Support agent", assignments=[team(agents)], permissions=["Tickets_WRITE"])

    Args:
        name: The team's name in the company. Roles and grants name the team by it, so it must be unique in the project.
        description: What the team is for.
        managed_by: The project team whose members also run this one: they add and remove its members and leads. It
            may be the team itself. A :class:`Team` or its logical id. Without it the team is run by its leads.
        leads: Emails of company members who become the first leads when the deploy creates the team. Used only then:
            later deploys never change leads, which the team's leads run in the app. Use variables, so emails stay out
            of code.
        directory: Puts people on the team, or makes them its leads, by their directory department or job title:
            ``{"members": {"departments": [...], "titles": [...]}, "leads": {...}}``. A person matches a side when their
            department is one of its ``departments`` OR their job title is one of its ``titles`` (exact, ignoring case
            and surrounding spaces), as their own organization's directory reported it at their latest sign-in; they
            leave when they stop matching. Each side is optional, but the rule must name at least one value.

    A deploy creates the team, renames it, sets who manages it and keeps its directory rule; it never adds or removes
    members or leads by hand. ``leads`` seeds the first leads of a team the deploy creates. The build refuses a team
    with none of ``leads``, ``managed_by`` or a directory rule with a ``leads`` side, since nobody would run it::

        Team(project, "tm_ops", name="Operations", leads=["{{opsLeadEmail}}"],
             directory={"members": {"departments": ["Operations"]}})
    """

    kind = "Team"
    collection = "teams"
    section = "permissions"

    def __init__(
        self,
        project: Project,
        logical_id: str,
        *,
        name: str,
        description: str | None = None,
        managed_by: Team | str | None = None,
        leads: Sequence[str] | None = None,
        directory: Mapping[str, Any] | None = None,
    ) -> None:
        if not isinstance(name, str) or not name.strip():
            raise ConstructError(f"Team {logical_id} needs a name.")
        super().__init__(project, logical_id)
        self.name = name
        self.description = description
        self.managed_by = managed_by
        self.leads = None if leads is None else list(leads)
        self.directory = None if directory is None else copy.deepcopy(dict(directory))

    def dependencies(self) -> list[str]:
        ref = _ref(self.managed_by)
        return [ref] if ref and ref != self.logical_id else []

    def _body(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "managedBy": _ref(self.managed_by),
            "leads": self.leads,
        }

    def to_manifest(self) -> dict[str, Any]:
        out = super().to_manifest()
        if self.directory is not None:  # kept even when empty, so the build refuses a rule that names nothing
            out["directory"] = self.directory
        return out


#: How each kind of principal is named, as the deploy API takes it. A project team is written by its name.
_PRINCIPAL_SHAPES = {
    "ROLE": ("ROLE", "name"), "TEAM": ("TEAM", "name"), "GROUP": ("TEAM", "name"), "MEMBER": ("USER", "email"),
    "COMPANY": ("COMPANY", None),
}


@dataclass(frozen=True)
class _Principal:
    #: ``TEAM`` is a project :class:`Team` by logical id (named by its name at build); ``GROUP`` a company team by name.
    kind: Literal["ROLE", "TEAM", "GROUP", "MEMBER", "COMPANY"]
    ref: str | None

    def to_manifest(self) -> dict[str, Any]:
        """The principal as the deploy API takes it: ``{type, name | email}``."""
        ptype, key = _PRINCIPAL_SHAPES[self.kind]
        return {"type": ptype} if key is None else {"type": ptype, key: self.ref}


def company_role(name: str) -> _Principal:
    """An existing company role, by name (for example ``Developer``), as a :class:`Grant` principal.

    Different from :class:`Role`, which controls which rows people can see in tables.
    """
    return _Principal("ROLE", name)


def group(name: str) -> _Principal:
    """A group of people, by group name, as a :class:`Grant` principal."""
    return _Principal("GROUP", name)


def team(t: Team | str) -> _Principal:
    """A project :class:`Team` (or its logical id), as a :class:`Grant` principal or a :class:`Role` assignment:
    everyone on the team. It is written by the team's name."""
    ref = _ref(t)
    if not ref:
        raise ConstructError("team(...) needs a Team or its logical id.")
    return _Principal("TEAM", ref)


def _resolve_team(project: Project, p: _Principal) -> _Principal:
    """A ``team(...)`` principal with the team's name in place of its logical id."""
    if p.kind != "TEAM":
        return p
    found = project._constructs.get(str(p.ref))
    if not isinstance(found, Team):
        raise ConstructError(f'A team principal names "{p.ref}", which is not a project Team.')
    return _Principal("GROUP", found.name)


def member(email_placeholder: str) -> _Principal:
    """One person, as a :class:`Grant` principal. Use a stage variable, like
    ``member(project.variable("ownerEmail"))``, so emails stay out of code."""
    return _Principal("MEMBER", email_placeholder)


def company() -> _Principal:
    """Everyone in the company, as a :class:`Grant` principal or a :class:`Role` assignment."""
    return _Principal("COMPANY", None)


class Grant(Construct):
    """Give a company role, team or person access to one resource.

    Args:
        principal: ``company_role("name")``, ``team(t)`` (a project :class:`Team`), ``group("name")`` (a company team),
            ``member("{{ownerEmail}}")`` or ``company()``.
        resource: The resource (a construct or its logical id).
        level: ``VIEW``, ``USE``, ``EDIT`` or ``ADMIN`` (narrowest to widest). A grant on a :class:`SecretRef` or
            :class:`AppKey` is use-only: ``VIEW`` or ``USE`` give Use; a SecretRef may also be given ``REVEAL`` (only on
            a secret marked revealable). ``REVEAL`` is refused on every other kind.

    A grant may name a type, SecretRef, AppKey, PhoneNumber or WorkQueue as well as tables, tools, agents, managers,
    MCP servers, webhooks and apps. It is applied after its resource, and the project team it names, exist.
    """

    kind = "Grant"
    collection = "grants"
    section = "permissions"

    def __init__(self, project: Project, logical_id: str, *, principal: Any, resource: Any, level: GrantLevel) -> None:
        if isinstance(principal, Role):
            raise ConstructError(
                f"Grant {logical_id}: a Role controls which table rows people see, so it can't be given access to "
                f'a resource. Use company_role("{principal.logical_id}") for a company role with that name, or group(...).'
            )
        if isinstance(principal, Team):
            raise ConstructError(f'Grant {logical_id}: use team({principal.logical_id!r}) as the principal for a Team.')
        if not isinstance(principal, _Principal):
            raise ConstructError(
                f"Grant {logical_id}: principal must be company_role(...), team(...), group(...), member(...) or company()."
            )
        if level not in GRANT_LEVELS:
            raise ConstructError(f"Grant {logical_id}: level must be one of {', '.join(GRANT_LEVELS)}.")
        super().__init__(project, logical_id)
        self.principal = principal
        self.resource, self.level = resource, level

    def dependencies(self) -> list[str]:
        teams = [self.principal.ref] if self.principal.kind == "TEAM" and self.principal.ref else []
        return [str(_ref(self.resource)), *teams]

    def _body(self) -> dict[str, Any]:
        principal = _resolve_team(self.project, self.principal)
        return {
            "principal": _drop_none({"kind": principal.kind, "ref": principal.ref}),
            "resource": _ref(self.resource),
            "level": self.level,
        }


_VISIBILITIES = ("VISIBLE", "MASKED", "HIDDEN")
_MASK_STRATEGIES = ("REDACT", "LAST_FOUR", "HASH")
_COLUMN_RULE_KEYS = {"visibility": "visibility", "mask_strategy": "maskStrategy", "maskStrategy": "maskStrategy",
                     "writable": "writable"}


class RowLevelSecurity(Construct):
    """Which rows of a table a role may read, write or delete, and how it sees their columns.

    Args:
        table: The table.
        operations: ``READ``, ``WRITE`` and/or ``DELETE``.
        predicate: The row condition, for example ``{"column": "ownerId", "equals": "{{user.id}}"}``.
        roles: The roles this rule applies to (at least one). A role has one rule per table.
        hide: Columns the roles don't see.
        mask: Columns the roles see masked, with how: ``{"ssn": "LAST_FOUR"}`` (``REDACT``, ``LAST_FOUR`` or ``HASH``).
        read_only: Columns the roles see but may not change.
        column_rules: Any column's rule in full: ``{"salary": {"visibility": "VISIBLE", "writable": True}}``
            (``visibility`` is ``VISIBLE``, ``MASKED`` or ``HIDDEN``; ``mask_strategy`` and ``writable`` too).
        write_predicate: Writes are held to rows that match this, instead of ``predicate`` (``writeCheck: CUSTOM``).
            Needs ``WRITE`` or ``DELETE``.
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
        hide: Sequence[str] | None = None,
        mask: Mapping[str, str] | None = None,
        read_only: Sequence[str] | None = None,
        column_rules: Mapping[str, Mapping[str, Any]] | None = None,
        write_predicate: Mapping[str, Any] | None = None,
    ) -> None:
        table_ref = _ref(table)
        where = f'Table {table_ref}: row-level security "{logical_id}"'
        role_refs = _refs(roles) or []
        if not role_refs:
            raise ConstructError(f"{where} needs at least one role.")
        ops = [str(o).strip().upper() for o in operations]
        if write_predicate is not None and not {"WRITE", "DELETE"} & set(ops):
            raise ConstructError(f"{where} has a write_predicate, so it needs WRITE or DELETE.")
        for other in project.constructs:
            if isinstance(other, RowLevelSecurity) and _ref(other.table) == table_ref:
                twice = [r for r in role_refs if r in (_refs(other.roles) or [])]
                if twice:
                    raise ConstructError(
                        f'Table {table_ref}: role "{twice[0]}" has two row-level security policies. Combine them into one.'
                    )
        rules: dict[str, dict[str, Any]] = {}

        def rule(column: str, **settings: Any) -> None:
            entry = rules.setdefault(column, {"columnName": column})
            entry.update({k: v for k, v in settings.items() if v is not None})

        for column in hide or []:
            rule(column, visibility="HIDDEN")
        for column, strategy in (mask or {}).items():
            rule(column, visibility="MASKED", maskStrategy=str(strategy).strip().upper())
        for column in read_only or []:
            rule(column, writable=False)
        for column, settings in (column_rules or {}).items():
            unknown = sorted(str(k) for k in settings if k not in _COLUMN_RULE_KEYS)
            if unknown:
                raise ConstructError(f"{where}: column rule {column!r} has unknown settings {unknown}.")
            given = {_COLUMN_RULE_KEYS[k]: v for k, v in settings.items()}
            for key in ("visibility", "maskStrategy"):
                if given.get(key) is not None:
                    given[key] = str(given[key]).strip().upper()
            rule(column, **given)
        for column, entry in rules.items():
            if entry.get("visibility") not in (None, *_VISIBILITIES):
                raise ConstructError(f"{where}: column {column!r} visibility is one of {', '.join(_VISIBILITIES)}.")
            if entry.get("maskStrategy") not in (None, *_MASK_STRATEGIES):
                raise ConstructError(f"{where}: column {column!r} is masked with {', '.join(_MASK_STRATEGIES)}.")
        super().__init__(project, logical_id)
        self.table, self.operations = table, ops
        self.predicate = None if predicate is None else dict(predicate)
        self.roles, self.name = roles, name or logical_id
        self.column_rules = list(rules.values())
        self.write_predicate = None if write_predicate is None else dict(write_predicate)
        if isinstance(table, Table):
            self._check_columns(table)

    def _check_columns(self, table: Table) -> None:
        if (self.predicate or {}).get("kind") == "ROW_SHARE" and table.row_shares is None:
            raise ConstructError(
                f'Table {table.logical_id}: row-level security "{self.logical_id}" uses ROW_SHARED, so the table needs row_shares.'
            )
        names = {c.name for c in table.columns} | _BUILT_IN_COLUMNS
        for entry in self.column_rules:
            if entry["columnName"] not in names:
                raise ConstructError(
                    f'Table {table.logical_id}: a row-level security column rule names "{entry["columnName"]}", '
                    "which is not a column."
                )

    def dependencies(self) -> list[str]:
        return [r for r in (_ref(self.table), *(_refs(self.roles) or [])) if r]

    def to_manifest(self) -> dict[str, Any]:
        table = self.project._constructs.get(str(_ref(self.table)))
        if isinstance(table, Table):
            self._check_columns(table)
        out = {
            "logicalId": self.logical_id,
            **_drop_none(
                {
                    "tableRef": _ref(self.table),
                    "name": self.name,
                    "operations": self.operations,
                    "roles": _refs(self.roles),
                    "columnRules": self.column_rules,
                }
            ),
        }
        # An empty filter is a setting too (every row), so these two are kept as given.
        if self.predicate is not None:
            out["predicate"] = self.predicate
        if self.write_predicate is not None:
            out["writePredicate"] = self.write_predicate
        return out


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

    def dependencies(self) -> list[str]:
        return [g["resource"] for g in self.grants]

    def _body(self) -> dict[str, Any]:
        return {"name": self.name, "grants": self.grants}


#: The kinds the deploy orders by ``resourceDependencies``; it applies the others itself, in its own order.
_ORDERED_KINDS: tuple[type[Construct], ...] = (
    Table, Type, Tool, Agent, Manager, ScheduledEvent, Webhook, McpServer, ExternalConnector, App, PhoneNumber,
    WorkQueue, SecretRef,
)
