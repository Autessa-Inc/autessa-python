# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Grants on every kind the deploy API shares: types, secretRefs (USE or REVEAL), appKeys (use-only), phoneNumbers and
workQueues, each with the resource in deploy order, and the levels the deploy API refuses. The same cases are in the
JavaScript and Java SDKs (grants.test.ts / GrantsTest)."""

import json
import re
import shutil
from pathlib import Path

import pytest

from autessa.cdk import (
    AppKey,
    BuildError,
    Column,
    Grant,
    Harness,
    PhoneNumber,
    Project,
    SecretRef,
    Table,
    Team,
    Tool,
    Type,
    WorkQueue,
    before_deploy,
    build,
    team,
)
from autessa.cdk.diff import widens

REVIEWERS = {"type": "TEAM", "name": "Reviewers"}
EXPECTED_GRANTS = [
    {"resource": "library", "principal": REVIEWERS, "level": "USE"},
    {"resource": "vendor", "principal": REVIEWERS, "level": "REVEAL"},
    {"resource": "siteKey", "principal": REVIEWERS, "level": "USE"},
    {"resource": "line", "principal": REVIEWERS, "level": "VIEW"},
    {"resource": "intake", "principal": REVIEWERS, "level": "USE"},
]
SECRET_LEVELS = (
    'Grant on "vendor": Secrets are shared for use: give USE, or REVEAL on a secret marked revealable. '
    "Manage a secret in Autessa."
)
APP_KEY_LEVELS = 'Grant on "siteKey": App keys are use-only: give USE. Nobody can view, rotate or widen a key through a grant.'
REVEAL_ONLY = 'Grant on "intake": REVEAL is only for secretRefs.'
NO_SHARING = (
    'A grant names "done" (metrics), which has no sharing. Grants can name types, secretRefs, appKeys, phoneNumbers '
    "and workQueues among the project's other resources."
)


def share(**levels: str) -> tuple[Project, list[Grant]]:
    p = Project("share")
    reviewers = Team(p, "tm_reviewers", name="Reviewers", leads=["ada@example.com"])
    visits = Table(p, "Visits", columns=[Column("page", "SHORT_TEXT")])
    track = Tool(p, "Track", config={"toolConfig": {"toolType": "API_CALL", "config": {}}})
    kinds = {
        "library": Type(p, "library", script="class Order {}"),
        "vendor": SecretRef(p, "vendor", name="VENDOR_KEY"),
        "siteKey": AppKey(p, "siteKey", secret_name="SITE_KEY", allowed_hosts=["example.com"], bound_tools=[track],
                          scopes=[{"ref": visits, "operations": ["WRITE"]}]),
        "line": PhoneNumber(p, "line", number="+12065550100", external_agent={"url": "wss://agent.example.com/calls", "mode": "TEXT"}),
        "intake": WorkQueue(p, "intake"),
    }
    want = {"library": "USE", "vendor": "REVEAL", "siteKey": "USE", "line": "VIEW", "intake": "USE", **levels}
    grants = [Grant(p, f"g_{k}", principal=team(reviewers), resource=r, level=want[k]) for k, r in kinds.items()]
    return p, grants


def doc(resource: str, level: str) -> dict:
    """The same project as autessa.yaml, with one grant."""
    return {
        "metadata": {"name": "share"},
        "resources": {
            "tables": [{"logicalId": "Visits", "schema": {"tableName": "Visits", "columnDefinitions": [{"columnName": "page", "columnType": "SHORT_TEXT"}]}}],
            "tools": [{"logicalId": "Track", "tool": {"name": "Track", "toolConfig": {"toolType": "API_CALL", "config": {}}}}],
            "secretRefs": [{"logicalId": "vendor", "name": "VENDOR_KEY"}],
            "appKeys": [{"logicalId": "siteKey", "secretName": "SITE_KEY", "allowedHosts": ["example.com"], "boundTools": ["Track"], "scopes": [{"ref": "Visits", "operations": ["WRITE"]}]}],
            "workQueues": [{"logicalId": "intake", "name": "intake"}],
            "metrics": [{"logicalId": "done", "name": "Done"}],
        },
        "permissions": {"grants": [{"resource": resource, "principal": {"type": "COMPANY"}, "level": level}]},
    }


def manifest(p: Project, root: Path) -> dict:
    return build(root, skip_build=True, fragment=p.to_fragment()).manifest


def yaml_build(root: Path, resource: str, level: str) -> dict:
    (root / "autessa.yaml").write_text(json.dumps(doc(resource, level)), encoding="utf-8")
    return build(root, skip_build=True).manifest


needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="the harness needs Node")


def checked(resource: str, level: str) -> list[str]:
    """What the shared local checks say about the project, with no .env.test."""
    m = {"schemaVersion": 2, **doc(resource, level)}
    with Harness({"manifest": m, "sources": {}, "variables": {}}) as h:
        r = h._call("check", {"manifest": m, "sources": {}, "localSecrets": None})
    return [e["message"] for e in r["errors"]]


def test_grants_build_for_every_shared_kind_each_after_its_resource(tmp_path):
    p, grants = share()
    assert manifest(p, tmp_path)["permissions"]["grants"] == EXPECTED_GRANTS
    assert [g.dependencies() for g in grants] == [[g["resource"], "tm_reviewers"] for g in EXPECTED_GRANTS]


def test_a_work_queue_grant_builds_in_autessa_yaml_too(tmp_path):
    assert yaml_build(tmp_path, "intake", "USE")["permissions"]["grants"] == [
        {"resource": "intake", "principal": {"type": "COMPANY"}, "level": "USE"}
    ]


@needs_node
def test_the_local_checks_take_a_work_queue_grant_and_reveal_on_a_secret():
    assert checked("intake", "USE") == []
    assert checked("vendor", "REVEAL") == []


@pytest.mark.parametrize(
    ("levels", "refusal"),
    [
        ({"vendor": "ADMIN"}, SECRET_LEVELS),
        ({"vendor": "EDIT"}, SECRET_LEVELS),
        ({"siteKey": "EDIT"}, APP_KEY_LEVELS),
        ({"siteKey": "REVEAL"}, APP_KEY_LEVELS),
        ({"intake": "REVEAL"}, REVEAL_ONLY),
    ],
)
def test_the_build_refuses_levels_a_kind_does_not_offer(tmp_path, levels, refusal):
    p, _ = share(**levels)
    with pytest.raises(BuildError, match=re.escape(refusal)):
        manifest(p, tmp_path)


CASES = [
    ("vendor", "ADMIN", SECRET_LEVELS),
    ("siteKey", "EDIT", APP_KEY_LEVELS),
    ("siteKey", "REVEAL", APP_KEY_LEVELS),
    ("intake", "REVEAL", REVEAL_ONLY),
    ("done", "VIEW", NO_SHARING),
]


@pytest.mark.parametrize(("resource", "level", "refusal"), CASES)
def test_autessa_yaml_refuses_them_too(tmp_path, resource, level, refusal):
    with pytest.raises(BuildError, match=re.escape(refusal)):
        yaml_build(tmp_path, resource, level)


@needs_node
@pytest.mark.parametrize(("resource", "level", "refusal"), CASES)
def test_the_local_checks_refuse_them_too(resource, level, refusal):
    assert refusal in checked(resource, level)


@needs_node
@pytest.mark.parametrize("level", ["REVEAL", "EDIT"])
def test_reveal_on_a_sealed_secret_and_edit_on_an_app_key_are_refused_before_deploy(tmp_path, level):
    # An app key's Secret is sealed: nobody can ever see its value.
    (tmp_path / "autessa.yaml").write_text(json.dumps(doc("siteKey", level)), encoding="utf-8")
    with pytest.raises(BuildError, match=re.escape(APP_KEY_LEVELS)):
        before_deploy(tmp_path)


def test_use_to_reveal_widens():
    assert widens({"permission": {"before": {"level": "USE"}, "after": {"level": "REVEAL"}, "widens": None}})
    assert not widens({"permission": {"before": {"level": "REVEAL"}, "after": {"level": "USE"}, "widens": None}})
