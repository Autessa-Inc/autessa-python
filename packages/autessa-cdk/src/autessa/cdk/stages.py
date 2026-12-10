# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Read ``autessa.stages.yaml``: the tenants a project deploys to.

Example::

    stages:
      - name: dev
        tenant: <companySqid>
        deployKeyEnv: AUTESSA_DEPLOY_KEY_DEV
        variables: { model: "small", greeting: "Hi from dev" }
      - name: prod
        tenant: <companySqid>
        deployKeyEnv: AUTESSA_DEPLOY_KEY_PROD
        variables: { model: "large" }
        permissions: { drift: report }   # report | reset
        allowPhonePurchase: false        # true lets deploy buy a number (still needs --allow-purchase)
        limits: { maxTools: 300 }        # the company's tool limit, when Autessa has raised it
    fanout:
      - name: customers
        tenants: [<sqid>, <sqid>]
        deployKeyEnv: AUTESSA_DEPLOY_KEY_FANOUT_{TENANT}

The deploy key alone decides which tenant a command reads or changes: Autessa doesn't say which tenant a key
belongs to. So :meth:`Stage.deploy_key` refuses, before anything is sent, a stage with no tenant or a
placeholder tenant, and a key that is also the key in another tenant's variable in the file. A stage that names
its own ``deployKeyEnv`` never falls back to ``AUTESSA_DEPLOY_KEY``.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

import yaml

__all__ = ["Stage", "StagesFile", "StageError", "load_stages", "is_placeholder_tenant", "STAGES_FILE"]

STAGES_FILE = "autessa.stages.yaml"
DEFAULT_KEY_ENV = "AUTESSA_DEPLOY_KEY"
#: Words that only appear in a tenant id left as written in a template or the docs (``YOUR_DEV_COMPANY_ID``).
_PLACEHOLDER_WORDS = frozenset({"your", "example", "placeholder", "changeme", "todo", "tbd", "xxx", "tenant", "company"})
_SHARED_KEY_UNUSED = (
    f" {DEFAULT_KEY_ENV} is set, but it is not used here: the deploy key alone decides which tenant is changed,"
    " so a shared key could change another tenant."
)


def is_placeholder_tenant(tenant: Any) -> bool:
    """True when ``tenant`` is a placeholder rather than a tenant id: empty, in brackets (``<tenant id>``), or
    with a word such as "your", "tenant" or "company" in it (``YOUR_DEV_COMPANY_ID``, ``tn_your_dev_tenant``,
    ``DEV_TENANT_ID``)."""
    t = "" if tenant is None else str(tenant).strip()
    if not t or re.search(r"[<>{}\[\]\s]", t):
        return True
    return any(word in _PLACEHOLDER_WORDS for word in re.split(r"[^a-z0-9]+", t.lower()))


def _key_id(key: str) -> str:
    """The key's id (``autessa_deploy:<id>:<secret>``), so a key whose secret was rotated is still the same key."""
    parts = key.strip().split(":")
    return parts[1] if len(parts) == 3 and parts[0] == "autessa_deploy" else key.strip()


class StageError(ValueError):
    """The stages file is wrong, or a stage or its deploy key is missing."""


@dataclass
class Stage:
    """One deploy target: a tenant, the env var that holds its deploy key, and its variables."""

    name: str
    tenant: str | None = None
    deploy_key_env: str = DEFAULT_KEY_ENV
    variables: dict[str, Any] = field(default_factory=dict)
    drift: Literal["report", "reset"] = "report"
    #: Let a deploy to this stage buy a phone number when no company number meets a
    #: PhoneNumber's requirement. Sent with preview and apply. ``deploy`` still refuses a
    #: purchase unless it is given ``allow_purchase=True`` (``--allow-purchase``).
    allow_phone_purchase: bool = False
    #: The company's tool limit (``limits.maxTools``), when Autessa has raised it, for the offline checks.
    #: The server still enforces the real limit.
    max_tools: int | None = None
    #: The fanout group this stage came from, if any.
    group: str | None = None
    #: The stages file this stage was read from, to compare its key with the other tenants' keys.
    stages_file: StagesFile | None = field(default=None, repr=False, compare=False)

    @property
    def _what(self) -> str:
        return f"fanout group {self.name}" if self.group else f"stage {self.name}"

    def check_tenant(self) -> None:
        """Raises :class:`StageError` when the stages file gives this stage no tenant, or a placeholder."""
        if self.tenant is None:
            if self.stages_file is not None:
                raise StageError(
                    f"Stage {self.name} has no tenant in {STAGES_FILE}. "
                    "Add the id of the tenant it deploys to (Settings in Autessa shows it)."
                )
            return
        if is_placeholder_tenant(self.tenant):
            raise StageError(
                f"{self._what[0].upper()}{self._what[1:]}: tenant \"{self.tenant}\" in {STAGES_FILE} is a placeholder. "
                "Put the id of the tenant it deploys to in its place (Settings in Autessa shows it)."
            )

    def deploy_key(self, environ: Any = None) -> str:
        """The deploy key from the stage's ``deployKeyEnv``. Raises :class:`StageError` if it is not set, if the
        stage's tenant is missing or a placeholder, or if the key is also another tenant's key in the stages file.
        A stage that names its own variable never falls back to ``AUTESSA_DEPLOY_KEY``: the key alone decides which
        tenant is changed."""
        env = os.environ if environ is None else environ
        self.check_tenant()
        key = env.get(self.deploy_key_env)
        if not key:
            unused = _SHARED_KEY_UNUSED if self.deploy_key_env != DEFAULT_KEY_ENV and env.get(DEFAULT_KEY_ENV) else ""
            raise StageError(
                f"No deploy key for stage {self.name}: set the {self.deploy_key_env} environment variable.{unused}"
            )
        if self.stages_file is not None:
            self._refuse_another_tenants_key(key, env)
        return key

    def _refuse_another_tenants_key(self, key: str, env: Any) -> None:
        assert self.stages_file is not None
        others = [*self.stages_file.stages, *(s for group in self.stages_file.fanout.values() for s in group)]
        for other in others:
            if other.tenant is None or str(other.tenant) == str(self.tenant):
                continue
            if other.deploy_key_env in (self.deploy_key_env, DEFAULT_KEY_ENV):
                continue
            theirs = env.get(other.deploy_key_env)
            if theirs and _key_id(theirs) == _key_id(key):
                raise StageError(
                    f"The deploy key for {self._what} (tenant {self.tenant}), from {self.deploy_key_env}, is the same "
                    f"key as {other.deploy_key_env}, the key for {other._what} (tenant {other.tenant}). A deploy key "
                    "belongs to one tenant, so it can't be right for both. Put each tenant's own key in its variable."
                )

    @property
    def label(self) -> str:
        return f"{self.name} ({self.tenant})" if self.tenant and self.group else self.name


@dataclass
class StagesFile:
    stages: list[Stage]
    fanout: dict[str, list[Stage]]

    def targets(self, name: str) -> list[Stage]:
        """The stage named ``name``, or every tenant of the fanout group ``name``."""
        for stage in self.stages:
            if stage.name == name:
                return [stage]
        if name in self.fanout:
            return self.fanout[name]
        known = [s.name for s in self.stages] + list(self.fanout)
        raise StageError(f"No stage or fanout group named {name!r}. Known: {', '.join(known) or 'none'}.")


def _drift(value: Any) -> Literal["report", "reset"]:
    drift = (value or {}).get("drift", "report") if isinstance(value, dict) else "report"
    if drift not in ("report", "reset"):
        raise StageError(f"permissions.drift must be report or reset, not {drift!r}.")
    return drift


def _allow_purchase(raw: Any, where: str) -> bool:
    value = raw.get("allowPhonePurchase", False)
    if value is None:
        return False
    if not isinstance(value, bool):
        raise StageError(f"{where}: allowPhonePurchase must be true or false, not {value!r}.")
    return value


def _max_tools(raw: Any, where: str) -> int | None:
    value = (raw.get("limits") or {}).get("maxTools")
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise StageError(f"{where}: limits.maxTools must be a whole number above 0, not {value!r}.")
    return value


def load_stages(root: Path | str = ".", *, required: bool = True) -> StagesFile:
    """Load ``autessa.stages.yaml`` from ``root``.

    Without the file, there is one stage, ``default``, keyed by ``AUTESSA_DEPLOY_KEY``
    (or an error when ``required`` is True).
    """
    path = Path(root) / STAGES_FILE
    if not path.exists():
        if required:
            raise StageError(f"{STAGES_FILE} not found in {Path(root).resolve()}.")
        return StagesFile([Stage("default")], {})
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise StageError(f"{STAGES_FILE} must be a mapping.")
    stages: list[Stage] = []
    seen: set[str] = set()
    for raw in data.get("stages") or []:
        name = raw.get("name")
        if not name:
            raise StageError("Every stage needs a name.")
        if name in seen:
            raise StageError(f"Two stages are named {name!r}.")
        seen.add(name)
        stages.append(
            Stage(
                name=name,
                tenant=raw.get("tenant"),
                deploy_key_env=raw.get("deployKeyEnv") or DEFAULT_KEY_ENV,
                variables=dict(raw.get("variables") or {}),
                drift=_drift(raw.get("permissions")),
                allow_phone_purchase=_allow_purchase(raw, f"Stage {name}"),
                max_tools=_max_tools(raw, f"Stage {name}"),
            )
        )
    fanout: dict[str, list[Stage]] = {}
    for raw in data.get("fanout") or []:
        name = raw.get("name")
        if not name or name in seen:
            raise StageError(f"Fanout group needs a unique name (got {name!r}).")
        seen.add(name)
        tenants = raw.get("tenants") or []
        if not tenants:
            raise StageError(f"Fanout group {name} has no tenants.")
        template = raw.get("deployKeyEnv") or DEFAULT_KEY_ENV + "_{TENANT}"
        group: list[Stage] = []
        for tenant in tenants:
            env_name = template.replace("{TENANT}", str(tenant).upper().replace("-", "_"))
            group.append(
                Stage(
                    name=name,
                    tenant=str(tenant),
                    deploy_key_env=env_name,
                    variables=dict(raw.get("variables") or {}),
                    drift=_drift(raw.get("permissions")),
                    allow_phone_purchase=_allow_purchase(raw, f"Fanout group {name}"),
                    max_tools=_max_tools(raw, f"Fanout group {name}"),
                    group=name,
                )
            )
        fanout[name] = group
    loaded = StagesFile(stages, fanout)
    for stage in [*stages, *(s for group in fanout.values() for s in group)]:
        stage.stages_file = loaded
    return loaded
