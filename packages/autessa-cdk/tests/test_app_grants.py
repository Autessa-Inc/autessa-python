# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""App grants live in the project: apps[].grants by logicalId."""

import pytest

from autessa.cdk import Agent, App, Column, ConstructError, Project, BuildError, Table, Tool, build, validate_manifest

PUBLIC = {"mode": "PUBLIC", "public_slug": "orders"}


@pytest.fixture()
def root(tmp_path):
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools" / "lookup.as").write_text("response.setResponse('{}');\n", encoding="utf-8")
    (tmp_path / "apps" / "portal").mkdir(parents=True)
    (tmp_path / "apps" / "portal" / "index.html").write_text("<p>hi</p>\n", encoding="utf-8")
    return tmp_path


def _project():
    p = Project("grants")
    orders = Table(p, "Orders", columns=[Column("orderId", "SHORT_TEXT")])
    lookup = Tool(p, "Lookup", source="tools/lookup.as")
    agent = Agent(p, "Helper", instructions="Help.")
    return p, orders, lookup, agent


def _app(result, logical_id="Portal"):
    return next(a for a in result.manifest["apps"] if a["logicalId"] == logical_id)


def test_grants_reach_the_manifest_by_logical_id(root):
    p, orders, lookup, agent = _project()
    App(p, "Portal", dir="apps/portal", auth=PUBLIC, tools=[lookup],
        grants={"tools": [lookup], "agents": ["Helper"], "tables": [{"table": orders, "operations": ["read", "WRITE"]}]})
    result = build(root, skip_build=True, fragment=p.to_fragment())
    validate_manifest(result.manifest)
    assert _app(result)["grants"] == {
        "tools": ["Lookup"], "agents": ["Helper"], "tables": [{"table": "Orders", "operations": ["READ", "WRITE"]}],
    }


def test_dependency_props_are_not_grants(root):
    p, orders, lookup, agent = _project()
    App(p, "Portal", dir="apps/portal", auth=PUBLIC, tools=[lookup], agents=[agent], tables=[orders])
    assert "grants" not in _app(build(root, skip_build=True, fragment=p.to_fragment()))


def test_empty_grants_are_kept(root):
    p, *_ = _project()
    App(p, "Portal", dir="apps/portal", auth=PUBLIC, grants={})
    assert _app(build(root, skip_build=True, fragment=p.to_fragment()))["grants"] == {}


def test_unknown_names_are_refused(root):
    p, *_ = _project()
    App(p, "Portal", dir="apps/portal", auth=PUBLIC, grants={"tools": ["Nope"], "managers": ["Helper"]})
    with pytest.raises(BuildError) as exc:
        build(root, skip_build=True, fragment=p.to_fragment())
    assert "'Nope', which is not a tool" in str(exc.value)
    assert "'Helper', which is not a manager" in str(exc.value)


def test_company_members_apps_take_no_grants(root):
    p, _, lookup, _ = _project()
    with pytest.raises(ConstructError, match="COMPANY_MEMBERS"):
        App(p, "Portal", dir="apps/portal", auth={"mode": "COMPANY_MEMBERS"}, grants={"tools": [lookup]})
    frag = {
        "metadata": {"name": "y"},
        "resources": {"tools": [{"logicalId": "Lookup", "source": "tools/lookup.as"}]},
        "apps": [{"logicalId": "Portal", "dir": "apps/portal", "auth": {"mode": "COMPANY_MEMBERS"},
                  "grants": {"tools": ["Lookup"]}}],
    }
    with pytest.raises(BuildError, match="COMPANY_MEMBERS"):
        build(root, skip_build=True, fragment=frag)


def test_bad_grant_shapes():
    p, orders, *_ = _project()
    with pytest.raises(ConstructError, match="unknown kinds"):
        App(p, "A", dir="apps/portal", grants={"secrets": []})
    with pytest.raises(ConstructError, match="operations"):
        App(p, "B", dir="apps/portal", grants={"tables": [{"table": orders, "operations": ["ADMIN"]}]})
    with pytest.raises(ConstructError, match="operations"):
        App(p, "C", dir="apps/portal", grants={"tables": [{"table": orders, "operations": []}]})
    with pytest.raises(ConstructError, match="list"):
        App(p, "D", dir="apps/portal", grants={"tools": "Lookup"})
