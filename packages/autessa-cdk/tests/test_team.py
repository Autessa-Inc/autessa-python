# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Project teams: ``Team`` writes ``permissions.teams``, ``team(...)`` principals name it by its name, and the build
refuses what the deploy API would. The same cases are in the JavaScript and Java SDKs (team.test.ts / TeamTest)."""

import re
import shutil
from pathlib import Path

import pytest

from autessa.cdk import (
    APP_CAPABILITIES,
    App,
    BuildError,
    Column,
    ConstructError,
    Grant,
    Harness,
    Project,
    Role,
    Table,
    Team,
    WorkQueue,
    build,
    company,
    group,
    team,
)
from autessa.cdk.diff import format_diff


def manifest(p: Project, root) -> dict:
    return build(root, skip_build=True, fragment=p.to_fragment()).manifest


def support() -> tuple[Project, Table, Team, Team]:
    p = Project("support-desk")
    tickets = Table(p, "Tickets", columns=[Column("subject", "SHORT_TEXT")])
    leads = Team(p, "tm_leads", name="Support: Leads", description="Runs the desk", managed_by="tm_leads")
    agents = Team(p, "tm_agents", name="Support: Agents", managed_by=leads)
    return p, tickets, leads, agents


def test_writes_permissions_teams_and_a_team_may_manage_itself(tmp_path):
    p, _, _, _ = support()
    Team(p, "tm_guests", name="Support: Guests", leads=["ada@example.com"])
    assert manifest(p, tmp_path)["permissions"]["teams"] == [
        {"logicalId": "tm_leads", "name": "Support: Leads", "description": "Runs the desk", "managedBy": "tm_leads"},
        {"logicalId": "tm_agents", "name": "Support: Agents", "managedBy": "tm_leads"},
        {"logicalId": "tm_guests", "name": "Support: Guests", "leads": ["ada@example.com"]},
    ]


def test_is_named_by_its_name_in_assignments_and_grants_and_they_depend_on_it(tmp_path):
    p, tickets, _, agents = support()
    role = Role(p, "r_agent", name="Support agent", assignments=[team(agents), team("tm_leads"), group("Company IT")],
                permissions=["Tickets_WRITE"])
    grant = Grant(p, "g_desk", principal=team(agents), resource=tickets, level="VIEW")
    m = manifest(p, tmp_path)
    assert m["permissions"]["roles"][0]["assignments"] == [
        {"type": "TEAM", "name": "Support: Agents"},
        {"type": "TEAM", "name": "Support: Leads"},
        {"type": "TEAM", "name": "Company IT"},
    ]
    assert m["permissions"]["grants"] == [{"resource": "Tickets", "principal": {"type": "TEAM", "name": "Support: Agents"}, "level": "VIEW"}]
    assert role.dependencies() == ["tm_agents", "tm_leads"]
    assert grant.dependencies() == ["Tickets", "tm_agents"]
    assert agents.dependencies() == ["tm_leads"]
    # Teams are applied by the deploy API itself, so they have no resourceDependencies entry.
    assert "tm_agents" not in (m.get("resourceDependencies") or {})


def test_refuses_managed_by_that_is_not_a_project_team(tmp_path):
    p = Project("a")
    Role(p, "r_x", name="X")
    Team(p, "tm_a", name="A", managed_by="r_x")
    with pytest.raises(BuildError, match="managedBy names \"r_x\", which isn't a project team"):
        manifest(p, tmp_path)
    q = Project("b")
    Team(q, "tm_a", name="A", managed_by="tm_missing")
    with pytest.raises(BuildError, match="\"tm_missing\", which isn't a project team"):
        manifest(q, tmp_path)


def test_refuses_two_teams_with_the_same_name(tmp_path):
    p = Project("a")
    Team(p, "tm_a", name="Support: Leads")
    Team(p, "tm_b", name=" support: leads ")
    with pytest.raises(BuildError, match="Teams tm_a and tm_b are both named"):
        manifest(p, tmp_path)


def test_needs_a_name_and_a_team_principal_must_name_a_project_team(tmp_path):
    p = Project("a")
    with pytest.raises(ConstructError, match="needs a name"):
        Team(p, "tm_a", name=" ")
    t = Table(p, "T", columns=[Column("x", "SHORT_TEXT")])
    Role(p, "r_x", name="X", assignments=[team("T")])
    with pytest.raises(ConstructError, match='names "T", which is not a project Team'):
        manifest(p, tmp_path)
    with pytest.raises(ConstructError, match="needs a Team or its logical id"):
        team("")
    with pytest.raises(ConstructError, match="use team"):
        Grant(p, "g", principal=Team(p, "tm_b", name="B", managed_by="tm_b"), resource=t, level="VIEW")
    # A team given by logical id may be declared after the role that names it.
    q = Project("b")
    Role(q, "r_x", name="X", assignments=[team("tm_late")])
    Team(q, "tm_late", name="Late", managed_by="tm_late")
    assert manifest(q, tmp_path)["permissions"]["roles"][0]["assignments"] == [{"type": "TEAM", "name": "Late"}]


def test_is_checked_the_same_way_in_autessa_yaml(tmp_path):
    def frag(teams):
        return {"metadata": {"name": "y"}, "permissions": {"teams": teams}}

    m = build(tmp_path, fragment=frag([{"logicalId": "tm_a", "name": "A", "managedBy": "tm_a"}])).manifest
    assert m["permissions"]["teams"] == [{"logicalId": "tm_a", "name": "A", "managedBy": "tm_a"}]
    with pytest.raises(BuildError, match="isn't a project team"):
        build(tmp_path, fragment=frag([{"logicalId": "tm_a", "name": "A", "managedBy": "tm_b"}]))
    with pytest.raises(BuildError, match='both named "a"'):
        build(tmp_path, fragment=frag([
            {"logicalId": "tm_a", "name": "A", "managedBy": "tm_a"}, {"logicalId": "tm_b", "name": "a", "managedBy": "tm_a"},
        ]))
    with pytest.raises(BuildError, match="'tm_a' is used twice"):
        build(tmp_path, fragment=frag([{"logicalId": "tm_a", "name": "A"}, {"logicalId": "tm_a", "name": "B"}]))


OPS_TEAMS = [
    {"logicalId": "tm_ops", "name": "Operations", "leads": ["ada@example.com"],
     "directory": {"members": {"departments": ["Operations"], "titles": ["Dispatcher"]}}},
    {"logicalId": "tm_field", "name": "Field",
     "directory": {"members": {"departments": ["Field Services"]}, "leads": {"titles": ["Field Supervisor"]}}},
]


def test_writes_leads_and_the_directory_rule(tmp_path):
    p = Project("ops")
    Team(p, "tm_ops", name="Operations", leads=["ada@example.com"],
         directory={"members": {"departments": ["Operations"], "titles": ["Dispatcher"]}})
    Team(p, "tm_field", name="Field",
         directory={"members": {"departments": ["Field Services"]}, "leads": {"titles": ["Field Supervisor"]}})
    assert manifest(p, tmp_path)["permissions"]["teams"] == OPS_TEAMS


def test_refuses_a_team_nobody_would_run(tmp_path):
    p = Project("a")
    Team(p, "tm_a", name="A")
    with pytest.raises(BuildError, match=re.escape(
            "Team tm_a would have nobody to run it: give it leads (company members' emails), a managedBy team, "
            "or a directory rule with a leads side")):
        manifest(p, tmp_path)
    q = Project("b")
    Team(q, "tm_a", name="A", directory={"members": {"departments": ["Sales"]}})
    with pytest.raises(BuildError, match="would have nobody to run it"):
        manifest(q, tmp_path)


def test_refuses_leads_that_are_not_email_addresses(tmp_path):
    p = Project("a")
    Team(p, "tm_a", name="A", leads=["not-an-email"])
    with pytest.raises(BuildError, match='Team tm_a: leads lists "not-an-email", which isn\'t an email address'):
        manifest(p, tmp_path)


@pytest.mark.parametrize(("directory", "message"), [
    ({}, "Team tm_a: a directory rule needs at least one department or title, for members or for leads"),
    ({"leads": {}}, "Team tm_a: directory leads names no department or title"),
    ({"members": {"titles": [" "]}}, "Team tm_a: directory members.titles has an empty value"),
    ({"members": {"departments": ["Ops", "ops"]}}, 'Team tm_a: directory members.departments lists "ops" twice'),
])
def test_refuses_a_directory_rule_that_names_nothing(tmp_path, directory, message):
    p = Project("a")
    Team(p, "tm_a", name="A", managed_by="tm_a", directory=directory)
    with pytest.raises(BuildError, match=re.escape(message)):
        manifest(p, tmp_path)


def test_leads_and_directory_are_checked_the_same_way_in_autessa_yaml(tmp_path):
    def frag(teams):
        return {"metadata": {"name": "y"}, "permissions": {"teams": teams}}

    assert build(tmp_path, fragment=frag(OPS_TEAMS)).manifest["permissions"]["teams"] == OPS_TEAMS
    with pytest.raises(BuildError, match="would have nobody to run it"):
        build(tmp_path, fragment=frag([{"logicalId": "tm_a", "name": "A"}]))
    with pytest.raises(BuildError, match="a directory rule needs at least one department or title"):
        build(tmp_path, fragment=frag([{"logicalId": "tm_a", "name": "A", "managedBy": "tm_a", "directory": {}}]))


WORK_QUEUE_REFUSAL = (
    'A grant names work queue "q_jobs". Work queues have no sharing: anyone in the company may add work to one, and '
    "each item runs as the person who added it, so grant USE on the tools its items run instead."
)


def test_work_queue_grants_are_refused_at_build_and_in_autessa_yaml(tmp_path):
    p = Project("q")
    q = WorkQueue(p, "q_jobs")
    Grant(p, "g_jobs", principal=company(), resource=q, level="USE")
    with pytest.raises(BuildError, match=re.escape(WORK_QUEUE_REFUSAL)):
        manifest(p, tmp_path)
    doc = {
        "metadata": {"name": "y"},
        "resources": {"workQueues": [{"logicalId": "q_jobs", "name": "q_jobs"}]},
        "permissions": {"grants": [{"resource": "q_jobs", "principal": {"type": "COMPANY"}, "level": "USE"}]},
    }
    with pytest.raises(BuildError, match=re.escape(WORK_QUEUE_REFUSAL)):
        build(tmp_path, fragment=doc)


def _app(root: Path, capabilities=None) -> dict:
    (root / "apps" / "portal").mkdir(parents=True, exist_ok=True)
    (root / "apps" / "portal" / "index.html").write_text("<html></html>", encoding="utf-8")
    p = Project("c")
    App(p, "Portal", dir="apps/portal", **({} if capabilities is None else {"capabilities": capabilities}))
    return manifest(p, root)["apps"][0]


def test_app_writes_capabilities_and_leaves_them_out_when_not_given(tmp_path):
    assert _app(tmp_path, ["TEAM_MEMBERS", "SHARING"])["capabilities"] == ["TEAM_MEMBERS", "SHARING"]
    assert "capabilities" not in _app(tmp_path)
    assert APP_CAPABILITIES == ("PERSONAL_CONNECTIONS", "CONNECTORS", "CONTENT", "AUTOMATIONS", "SHARING", "MEMBERS",
                                "TEAM_MEMBERS", "CREDENTIALS", "APPS", "PHONE")


def test_app_refuses_an_unknown_capability_or_one_listed_twice_also_in_autessa_yaml(tmp_path):
    with pytest.raises(BuildError, match='App Portal: "ROOT" is not an app capability'):
        _app(tmp_path, ["ROOT"])
    with pytest.raises(BuildError, match="App Portal: capabilities lists SHARING twice"):
        _app(tmp_path, ["SHARING", "SHARING"])

    def doc(capabilities):
        return {"metadata": {"name": "y"}, "apps": [{"logicalId": "Portal", "name": "Portal", "capabilities": capabilities}]}

    assert build(tmp_path, fragment=doc(["PHONE"])).manifest["apps"][0]["capabilities"] == ["PHONE"]
    with pytest.raises(BuildError, match='"ROOT" is not an app capability'):
        build(tmp_path, fragment=doc(["ROOT"]))


def test_diff_shows_team_creates_updates_and_deletes():
    out = format_diff({
        "changes": [
            {"kind": "Team", "logicalId": "tm_leads", "action": "CREATE"},
            {"kind": "Team", "logicalId": "tm_agents", "action": "UPDATE", "fields": ["managedBy"]},
            {"kind": "Team", "logicalId": "tm_old", "action": "DELETE"},
        ]
    })
    assert "Team" in out and "tm_leads" in out and "tm_agents" in out and "tm_old" in out
    assert "managedBy" in out


@pytest.mark.skipif(shutil.which("node") is None, reason="the harness needs Node")
def test_harness_gives_a_team_member_the_roles_assigned_to_the_team(tmp_path: Path):
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools" / "save.as").write_text(
        "response.setResponse(tools.invokeById('{{ref:Update}}', JSON.stringify("
        "{ rowId: 1, values: { subject: { columnType: 'SHORT_TEXT', textValue: 'hi' } } })));",
        encoding="utf-8",
    )
    (tmp_path / "autessa.config.py").write_text(
        """from autessa.cdk import Column, Project, Role, Table, Team, Tool, team

project = Project("teams")
tickets = Table(project, "Tickets", columns=[Column("subject", "SHORT_TEXT")])
leads = Team(project, "tm_leads", name="Support: Leads", managed_by="tm_leads")
agents = Team(project, "tm_agents", name="Support: Agents", managed_by=leads)
Role(project, "r_reader", name="Reader", assignments=[team(agents)], permissions=["Tickets_READ"])
Tool(project, "Update", config={"toolConfig": {"toolType": "AUTESSADB_UPDATE", "config": {
    "tableId": tickets.id_ref, "rowId": "@@{rowId}", "values": "@@{values}"}}})
Tool(project, "Save", source="tools/save.as")
""",
        encoding="utf-8",
    )
    with Harness.load(tmp_path) as h:
        h.table("Tickets").seed({"subject": "first"})
        assert "read-only" in (h.run("Save", as_={"teams": ["Support: Agents"]}).response or "")
        assert "read-only" in (h.run("Save", as_={"teams": ["tm_agents"]}).response or "")
        assert "read-only" not in (h.run("Save", as_={"teams": ["Support: Leads"]}).response or "")



@pytest.mark.skipif(shutil.which("node") is None, reason="the harness needs Node")
def test_harness_puts_a_person_on_a_team_or_makes_them_a_lead_by_directory_department_or_title(tmp_path: Path):
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools" / "save.as").write_text(
        "response.setResponse(tools.invokeById('{{ref:Update}}', JSON.stringify("
        "{ rowId: 1, values: { subject: { columnType: 'SHORT_TEXT', textValue: 'hi' } } })));",
        encoding="utf-8",
    )
    (tmp_path / "autessa.config.py").write_text(
        """from autessa.cdk import Column, Project, Role, Table, Team, Tool, team

project = Project("ops")
jobs = Table(project, "Jobs", columns=[Column("subject", "SHORT_TEXT")])
Team(project, "tm_ops", name="Operations", leads=["ada@example.com"],
     directory={"members": {"departments": ["Operations"], "titles": ["Dispatcher"]}})
Team(project, "tm_field", name="Field",
     directory={"members": {"departments": ["Field Services"]}, "leads": {"titles": ["Field Supervisor"]}})
Role(project, "r_ops", name="Ops", assignments=[team("tm_ops")], permissions=["Jobs_READ"])
Role(project, "r_field", name="Field", assignments=[team("tm_field")], permissions=["Jobs_READ"])
Tool(project, "Update", config={"toolConfig": {"toolType": "AUTESSADB_UPDATE", "config": {
    "tableId": jobs.id_ref, "rowId": "@@{rowId}", "values": "@@{values}"}}})
Tool(project, "Save", source="tools/save.as")
""",
        encoding="utf-8",
    )
    with Harness.load(tmp_path) as h:
        h.table("Jobs").seed({"subject": "first"})

        def save(**user):
            return str(h.run("Save", as_={"user": user}).response)

        assert "read-only" in save(department=" operations ")
        assert "read-only" in save(title="DISPATCHER")
        assert "read-only" in save(department="Field Services")
        assert "read-only" in save(title="Field Supervisor")
        assert "read-only" not in save(department="Sales", title="Rep")
