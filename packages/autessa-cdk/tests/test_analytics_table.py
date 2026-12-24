"""Analytics tables: what they put in the manifest, and the definitions they refuse."""

from __future__ import annotations

from pathlib import Path

import pytest
from autessa.cdk import (
    AnalyticsColumn,
    AnalyticsField,
    AnalyticsTable,
    AnalyticsType,
    ConstructError,
    Grant,
    Project,
    Role,
    build,
    company_role,
)


def _manifest(project: Project, root: Path) -> dict:
    return build(root, skip_build=True, fragment=project.to_fragment()).manifest


def test_manifest_has_an_analytics_table_with_its_layout_and_nested_columns(tmp_path: Path) -> None:
    p = Project("guard")
    AnalyticsTable(
        p,
        "WebEvents",
        name="web_events",
        sql_name="web_events",
        columns=[
            AnalyticsColumn("seen_at", AnalyticsType("TIMESTAMPTZ", source_format="EPOCH_MILLIS"), nullable=False),
            AnalyticsColumn("visitor", "STRING", masked=True, pii=True, comment="Who asked"),
            AnalyticsColumn("bytes", "LONG", unit="bytes", synonyms=["size"]),
            AnalyticsColumn("cost", AnalyticsType("DECIMAL", precision=12, scale=0)),
            AnalyticsColumn(
                "client",
                AnalyticsType(
                    "STRUCT",
                    fields=[
                        AnalyticsField("ip", "IP", source_name="clientIp"),
                        AnalyticsField("tags", AnalyticsType("ARRAY", element_type="STRING")),
                    ],
                ),
            ),
            AnalyticsColumn("headers", AnalyticsType("MAP", value_type="STRING"), source_name="requestHeaders"),
        ],
        partition_by=[{"column": "seen_at", "transform": "DAY"}, {"column": "bytes", "transform": "BUCKET", "width": 8}],
        sort_by=[{"column": "seen_at", "direction": "DESC"}],
    )
    assert _manifest(p, tmp_path)["resources"]["tables"] == [
        {
            "logicalId": "WebEvents",
            "schema": {
                "tableName": "web_events",
                "dbType": "ANALYTICS",
                "columnDefinitions": [
                    {"columnName": "seen_at", "columnType": "DATETIME", "required": True, "analytics": {"type": "TIMESTAMPTZ", "sourceFormat": "EPOCH_MILLIS"}},
                    {"columnName": "visitor", "columnType": "LONG_TEXT", "columnComment": "Who asked", "masked": True, "analytics": {"type": "STRING", "pii": True}},
                    {"columnName": "bytes", "columnType": "INTEGER", "analytics": {"type": "LONG", "unit": "bytes", "synonyms": ["size"]}},
                    {"columnName": "cost", "columnType": "FLOAT", "analytics": {"type": "DECIMAL", "precision": 12, "scale": 0}},
                    {
                        "columnName": "client",
                        "columnType": "LONG_TEXT",
                        "analytics": {
                            "type": "STRUCT",
                            "fields": [
                                {"name": "ip", "analytics": {"type": "IP"}, "sourceName": "clientIp"},
                                {"name": "tags", "analytics": {"type": "ARRAY", "elementType": {"type": "STRING"}}},
                            ],
                        },
                    },
                    {"columnName": "headers", "columnType": "LONG_TEXT", "analytics": {"type": "MAP", "valueType": {"type": "STRING"}, "sourceName": "requestHeaders"}},
                ],
                "analytics": {
                    "sqlName": "web_events",
                    "partitionSpec": [{"column": "seen_at", "transform": "DAY"}, {"column": "bytes", "transform": "BUCKET", "width": 8}],
                    "sortOrder": [{"column": "seen_at", "direction": "DESC"}],
                },
            },
        }
    ]


def test_grants_and_row_level_security_take_an_analytics_table(tmp_path: Path) -> None:
    p = Project("guard")
    analyst = Role(p, "Analyst")
    t = AnalyticsTable(
        p, "Events", columns=[AnalyticsColumn("team", "STRING")], row_level_security=[{"predicate": {"column": "team"}, "roles": [analyst]}]
    )
    Grant(p, "Admins", principal=company_role("Admin"), resource=t, level="ADMIN")
    perms = _manifest(p, tmp_path)["permissions"]
    assert perms["rowLevelSecurity"][0]["table"] == "Events"
    assert perms["grants"][0]["resource"] == "Events"


_TEXT = AnalyticsColumn("a", "STRING")


@pytest.mark.parametrize(
    ("message", "props"),
    [
        ("at least one column", {"columns": []}),
        ('column "firstPacket" must use lowercase', {"columns": [AnalyticsColumn("firstPacket", "STRING")]}),
        ('sql_name "Web-Events"', {"columns": [_TEXT], "sql_name": "Web-Events"}),
        ('two columns named "a"', {"columns": [_TEXT, _TEXT]}),
        ("only STRING columns can", {"columns": [AnalyticsColumn("n", "INT", masked=True)]}),
        ("at most two columns", {"columns": [_TEXT], "partition_by": [{"column": "a"}] * 3}),
        ("needs a width", {"columns": [_TEXT], "partition_by": [{"column": "a", "transform": "BUCKET"}]}),
        ('sort_by column "b" is not a column', {"columns": [_TEXT], "sort_by": [{"column": "b"}]}),
        ("partition_by can't use the masked column", {"columns": [AnalyticsColumn("a", "STRING", masked=True)], "partition_by": [{"column": "a"}]}),
    ],
)
def test_bad_definitions_are_refused(message: str, props: dict) -> None:
    with pytest.raises(ConstructError, match=message):
        AnalyticsTable(Project("x"), "T", **props)
