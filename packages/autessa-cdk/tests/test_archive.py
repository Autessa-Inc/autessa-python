"""Archives: a table or a change log copied into an analytics table, kept hot then archived under a lock."""

from __future__ import annotations

from pathlib import Path

import pytest
from autessa.cdk import (
    AnalyticsColumn,
    AnalyticsTable,
    Archive,
    BuildError,
    ChangeLog,
    Column,
    ConstructError,
    Project,
    Table,
    build,
)


def _manifest(project: Project, root: Path) -> dict:
    return build(root, skip_build=True, fragment=project.to_fragment()).manifest


def _project() -> tuple[Project, Table, ChangeLog, AnalyticsTable, AnalyticsTable]:
    p = Project("audit")
    events = Table(p, "Events", columns=[Column("action", "SHORT_TEXT")], append_only=True)
    records = Table(p, "Records", columns=[Column("status", "SHORT_TEXT")])
    history = ChangeLog(p, "History", table=records, columns=["status"])
    events_archive = AnalyticsTable(
        p, "EventsArchive",
        columns=[AnalyticsColumn("id", "LONG"), AnalyticsColumn("created_at", "TIMESTAMP"), AnalyticsColumn("action", "STRING")],
        partition_by=[{"column": "created_at", "transform": "DAY"}],
    )
    history_archive = AnalyticsTable(
        p, "HistoryArchive",
        columns=[AnalyticsColumn("entry_id", "LONG"), AnalyticsColumn("at", "TIMESTAMPTZ"), AnalyticsColumn("after", "JSON")],
        partition_by=[{"column": "at", "transform": "DAY"}],
    )
    return p, events, history, events_archive, history_archive


def test_goes_in_resources_archives_with_its_source_and_analytics_table(tmp_path: Path) -> None:
    p, events, history, events_archive, history_archive = _project()
    Archive(p, "EventsAudit", table=events, analytics_table=events_archive, hot_days=90, archive_years=7)
    Archive(p, "HistoryAudit", change_log=history, analytics_table=history_archive, partition_by="day", hot_days=30,
            archive_years=10, lock="COMPLIANCE")
    r = _manifest(p, tmp_path)["resources"]
    assert r["archives"] == [
        {"logicalId": "EventsAudit", "source": {"table": "Events"}, "analyticsTable": "EventsArchive", "hotDays": 90,
         "archiveYears": 7},
        {"logicalId": "HistoryAudit", "source": {"changeLog": "History"}, "analyticsTable": "HistoryArchive",
         "partitionBy": "day", "hotDays": 30, "archiveYears": 10, "lock": "COMPLIANCE"},
    ]


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({}, "not both"),
        ({"table": "Events", "change_log": "History"}, "not both"),
        ({"table": "Events", "hot_days": 0}, "hot_days"),
        ({"table": "Events", "archive_years": 100}, "archive_years"),
        ({"table": "Events", "partition_by": "month"}, "day"),
        ({"table": "Events", "lock": "LEGAL"}, "lock"),
        ({"table": "Events", "hot_days": 30000, "archive_years": 99}, "36500"),
    ],
)
def test_refuses_what_the_deploy_api_refuses(kwargs: dict, message: str) -> None:
    p, *_ = _project()
    args = {"analytics_table": "EventsArchive", "hot_days": 90, "archive_years": 7, **kwargs}
    with pytest.raises(ConstructError, match=message):
        Archive(p, "Bad", **args)


def test_checks_its_references_and_one_archive_per_analytics_table(tmp_path: Path) -> None:
    p, events, _, events_archive, _ = _project()
    Archive(p, "One", table=events, analytics_table=events_archive, hot_days=90, archive_years=7)
    Archive(p, "Two", change_log="History", analytics_table=events_archive, hot_days=90, archive_years=7)
    Archive(p, "Lost", change_log="Events", analytics_table="History", hot_days=90, archive_years=7)
    with pytest.raises(BuildError) as e:
        _manifest(p, tmp_path)
    text = str(e.value)
    assert "Two archives copy into the table 'EventsArchive'" in text
    assert "Lost.source.changeLog points to 'Events'" in text
    assert "Lost.analyticsTable points to 'History'" in text
