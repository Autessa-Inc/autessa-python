# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Row sharing: ``Table(row_shares=...)`` writes ``schema.rowShares``, ``ROW_SHARED`` limits a role to the rows shared
with each person, and the build warns about masked columns a role writes but reads masked. The same cases are in the
JavaScript and Java SDKs (row-shares.test.ts / RowSharesTest)."""

import shutil
from pathlib import Path

import pytest

from autessa.cdk import ROW_SHARED, Column, ConstructError, Harness, Project, Role, RowLevelSecurity, RowShares, Table, build


def manifest(p: Project, root) -> dict:
    return build(root, skip_build=True, fragment=p.to_fragment()).manifest


def warnings_of(p: Project, root) -> list[str]:
    return [w for w in build(root, skip_build=True, fragment=p.to_fragment()).warnings if "masked column" in w]


def test_writes_row_shares_and_the_row_share_predicate(tmp_path):
    p = Project("rs")
    staff = Role(p, "Staff", name="Staff")
    t = Table(
        p,
        "Requests",
        columns=[Column("request_id", "SHORT_TEXT", indexed=True), Column("title", "SHORT_TEXT")],
        row_shares=RowShares(group="app:request", group_column="request_id"),
    )
    RowLevelSecurity(p, "shared", table=t, operations=["READ", "WRITE"], predicate=ROW_SHARED, roles=[staff])
    m = manifest(p, tmp_path)
    assert m["resources"]["tables"][0]["schema"]["rowShares"] == {"group": "app:request", "groupColumn": "request_id"}
    assert m["permissions"]["rowLevelSecurity"][0]["rowPredicate"] == {"kind": "ROW_SHARE"}


@pytest.mark.parametrize(
    "settings, message",
    [
        (RowShares(group="g"), "both group and group_column"),
        (RowShares(group="Bad Name", group_column="k"), "must be 1-100"),
        (RowShares(group="g", group_column="nope"), "is not a column"),
        (RowShares(group="g", group_column="n"), "must be SHORT_TEXT"),
        (RowShares(group="g", group_column="long"), "must be SHORT_TEXT"),
        (RowShares(group="g", group_column="k"), "must be indexed"),
        (RowShares(group="g", group_column="secret"), "can't be masked"),
    ],
)
def test_refuses_a_bad_setting(settings, message):
    cols = [Column("k", "SHORT_TEXT"), Column("secret", "SHORT_TEXT", masked=True), Column("n", "FLOAT"), Column("long", "LONG_TEXT")]
    with pytest.raises(ConstructError, match=message):
        Table(Project("x"), "T", columns=cols, row_shares=settings)


def test_row_shared_needs_row_shares_on_the_table():
    p = Project("y")
    r = Role(p, "R", name="R")
    t = Table(p, "T", columns=[Column("k", "SHORT_TEXT")])
    with pytest.raises(ConstructError, match="needs row_shares"):
        RowLevelSecurity(p, "s", table=t, predicate=ROW_SHARED, roles=[r])


def masked_project(column_rules=None, permissions=None) -> Project:
    p = Project("m")
    r = Role(p, "Reviewer", name="Reviewer", **({"permissions": permissions} if permissions else {}))
    t = Table(p, "Docs", columns=[Column("body", "LONG_TEXT", masked=True), Column("name", "SHORT_TEXT")])
    if column_rules is not None:
        RowLevelSecurity(p, "all", table=t, operations=["READ", "WRITE"], predicate={"column": "name", "operator": "IS_NOT_NULL"},
                         column_rules=column_rules, roles=[r])
    return p


def test_warns_when_a_role_writes_a_masked_column_it_reads_masked(tmp_path):
    w = warnings_of(masked_project(column_rules={}), tmp_path)
    assert len(w) == 1 and 'Role Reviewer: ' in w[0] and '"body" of table "Docs"' in w[0]
    assert len(warnings_of(masked_project(permissions=["DOCS_WRITE"]), tmp_path)) == 1


def test_quiet_once_each_masked_column_is_visible_or_not_writable(tmp_path):
    assert warnings_of(masked_project(column_rules={"body": {"visibility": "VISIBLE"}}), tmp_path) == []
    assert warnings_of(masked_project(column_rules={"body": {"writable": False}}), tmp_path) == []
    assert warnings_of(masked_project(permissions=["DOCS_READ"]), tmp_path) == []


@pytest.mark.skipif(shutil.which("node") is None, reason="the harness needs Node")
def test_the_local_runner_shares_rows_as_the_platform_does(tmp_path):
    project = tmp_path / "p"
    shutil.copytree(Path(__file__).parent / "fixtures" / "row-shares", project)
    ana = {"role": "Staff", "user": {"id": "ana"}}
    ben = {"role": "Staff", "user": {"id": "ben"}, "teams": ["Legal"]}
    officer = {"role": "Officer", "user": {"id": "olu"}}
    with Harness.load(project) as h:
        assert h.run("Add", {"key": "R1"}, as_=ana).json["ok"] is True
        assert h.run("Mine", as_=ana).json["n"] == 1
        assert h.run("Mine", as_=ben).json["n"] == 0
        # Ben can't see it, so to him it doesn't exist.
        assert h.run("Share", {"key": "R1", "role": "VIEWER", "team": "Legal"}, as_=ben).json["status"] == 404
        assert h.run("Share", {"key": "R1", "role": "VIEWER", "team": "Legal"}, as_=ana).json["ok"] is True
        assert h.run("Mine", as_=ben).json["n"] == 1
        assert h.run("Share", {"key": "R1", "role": "EDITOR", "team": "Legal"}, as_=ben).json["status"] == 403
        assert h.run("Share", {"key": "R1", "role": "EDITOR", "team": "Legal"}, as_=officer).json["ok"] is True
        # The first share listed is Ana's; Legal is also an editor now, so it can go.
        assert h.run("Unshare", {"key": "R1"}, as_=ana).json["ok"] is True
        assert h.run("Mine", as_=ana).json["n"] == 0
        assert h.run("Unshare", {"key": "R1"}, as_=officer).json["status"] == 409
