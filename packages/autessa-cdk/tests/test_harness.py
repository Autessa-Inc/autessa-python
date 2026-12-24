# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
import shutil
from pathlib import Path

import pytest

from autessa.cdk import Harness, HarnessError, before_deploy, run_tests
from autessa.cdk.cli import run as cli_run
from autessa.cdk.harness import RUNNER, read_env_test

FIXTURE = Path(__file__).parent / "fixtures" / "harness-conformance"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="the harness needs Node")


@pytest.fixture()
def project(tmp_path: Path) -> Path:
    dest = tmp_path / "p"
    shutil.copytree(FIXTURE, dest)
    return dest


def seeded(h: Harness) -> None:
    h.table("Orders").seed(
        {"orderId": "A1", "ownerEmail": "ana@example.test", "total": 12.5, "cardToken": "tok-4111", "state": "OPEN"},
        {"orderId": "B2", "ownerEmail": "ben@example.test", "total": 30, "cardToken": "tok-5555", "state": "OPEN"},
    )
    h.snapshot()


def test_runner_is_bundled() -> None:
    assert RUNNER.exists()


def test_conformance_file_passes(project: Path) -> None:
    run = run_tests(project)
    assert run.passed, run.report
    assert "0 failed" in run.report


def test_row_security_and_masking(project: Path) -> None:
    with Harness.load(project) as h:
        seeded(h)
        ana = {"role": "Customer", "user": {"email": "ana@example.test"}}
        mine = h.run("GetOrder", {"orderId": "A1"}, as_=ana)
        assert "masked" in mine.json["cells"]["cardToken"]["textValue"]
        assert h.run("GetOrder", {"orderId": "B2"}, as_=ana).json["found"] is False


def test_python_function_answers_a_stub_during_a_run(project: Path) -> None:
    with Harness.load(project) as h:
        h.llm(lambda r: "heard " + r["user"]).agent("fine")
        r = h.run("Ask", {"question": "ping"})
        assert r.json["llm"] == "heard ping"
        assert h.calls("llm")[0]["by"] == "Ask"


def test_clock_and_changes(project: Path) -> None:
    with Harness.load(project) as h:
        seeded(h)
        h.clock.set("2030-01-01T00:00:00Z")
        h.clock.advance("1d")
        assert h.run("Clock").json["before"] == "2030-01-02T00:00"
        h.run("SaveNote", {"rowId": 1, "note": "x"})
        assert h.changes()["Orders"]["updated"][0]["after"]["note"] == "x"


def test_bad_names_raise(project: Path) -> None:
    with Harness.load(project) as h:
        with pytest.raises(HarnessError, match="Tables: Orders"):
            h.table("Nope")
        with pytest.raises(HarnessError, match="Roles: Customer, Viewer"):
            h.run("GetOrder", {}, as_="Ghost")


def test_time_limit(project: Path) -> None:
    (project / "tools" / "throws.as").write_text("while (true) {}")
    with Harness.load(project, time_limit_seconds=1) as h:
        assert h.run("Throws").error_category == "SCRIPT_TIMEOUT"


def test_env_test_parsing(tmp_path: Path) -> None:
    assert read_env_test(tmp_path) is None
    (tmp_path / ".env.test").write_text('# note\nmy-key="a b"\nexport OTHER=1\n')
    assert read_env_test(tmp_path) == {"my-key": "a b", "OTHER": "1"}


def test_before_deploy_finds_problems_offline(project: Path) -> None:
    assert before_deploy(project).errors == []
    (project / "tools" / "throws.as").write_text("tools.invoke('x');")
    r = before_deploy(project)
    assert [e["code"] for e in r.errors] == ["UNKNOWN_HELPER"]


def test_cli_exit_codes(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert cli_run(["test", "--dir", str(project)]) == 0
    assert "0 failed" in capsys.readouterr().out
    (project / "tests" / "no.test.yaml").write_text("cases:\n  - name: wrong\n    run: Clock\n    expect: { response: { year: 1999 } }\n")
    assert cli_run(["test", "--dir", str(project)]) == 1
    (project / "tools" / "throws.as").write_text("tools.invoke('x');")
    assert cli_run(["test", "--before-deploy", "--dir", str(project)]) == 7


def test_deploy_stops_at_the_checks(project: Path) -> None:
    (project / "tools" / "throws.as").write_text("tools.invoke('x');")
    (project / "autessa.stages.yaml").write_text("stages:\n  - { name: dev, tenant: t, deployKeyEnv: K }\n")

    def never(stage: object) -> None:
        raise AssertionError("deploy reached the client")

    assert cli_run(["deploy", "--stage", "dev", "--yes", "--dir", str(project)], client_factory=never) == 7


def test_vendored_runner_matches_its_provenance():
    import hashlib
    import json

    folder = RUNNER.parent
    provenance = json.loads((folder / "PROVENANCE.json").read_text(encoding="utf-8"))
    assert provenance["source"] == "https://github.com/Autessa-Inc/autessa-js" and len(provenance["commit"]) == 40
    for name, entry in provenance["files"].items():
        # Hashed with LF line ends, as autessa-js's vendor script records it: a Windows checkout (CRLF) matches too.
        lf = (folder / name).read_bytes().replace(b"\r\n", b"\n")
        assert hashlib.sha256(lf).hexdigest() == entry["sha256"], (
            f"{name} changed since it was vendored: re-run node scripts/vendor-harness.mjs in autessa-js")
    assert "## yaml" in (folder / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("config", ["autessa.config.py", "autessa.yaml"])
def test_dev_serves_the_projects_apps(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, config: str) -> None:
    import json

    from autessa.cdk import harness

    (tmp_path / "web").mkdir()
    (tmp_path / "web" / "index.html").write_text("<h1>hi</h1>", encoding="utf-8")
    (tmp_path / config).write_text(
        "from autessa.cdk import App, Project\nproject = Project('desk')\nApp(project, 'Web', dir='web', out_dir='dist')\n"
        if config.endswith(".py")
        else "metadata: { name: desk }\napps:\n  - { logicalId: Web, dir: web, outDir: dist }\n",
        encoding="utf-8",
    )
    specs = []

    def runner(argv, env):
        specs.append(json.loads(Path(argv[-1]).read_text(encoding="utf-8")))
        return 0

    monkeypatch.setattr(harness.subprocess, "call", runner)
    assert harness.dev(tmp_path, models="stub") == 0
    assert specs[0]["apps"] == [{"logicalId": "Web", "dir": "web", "outDir": "dist"}]
