"""The gauntlet's own verdict logic (tools/gauntlet.py) is tested like any other code."""

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("gauntlet", ROOT / "tools" / "gauntlet.py")
gauntlet = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gauntlet)


def test_junit_names_map_back_to_pytest_node_ids():
    assert gauntlet.nodeid("tests.test_chat_api.TestChatApi", "test_x") == "tests/test_chat_api.py::TestChatApi::test_x"
    assert gauntlet.nodeid("tests.creation_engine.test_ce_boundaries", "test_y[models.py]") == \
        "tests/creation_engine/test_ce_boundaries.py::test_y[models.py]"
    assert gauntlet.nodeid("tests.test_login_form_contract", "test_z") == "tests/test_login_form_contract.py::test_z"


def test_only_unlisted_failures_are_new_and_healed_entries_are_reported():
    known = {"a::known_red": "reason", "a::healed": "reason", "a::not_run": "reason"}
    outcomes = {"a::known_red": "failed", "a::healed": "passed", "a::new": "failed", "a::fine": "passed"}
    new, healed, still = gauntlet.judge(outcomes, known)
    assert new == ["a::new"]
    assert healed == ["a::healed"]
    assert still == ["a::known_red"]


def test_a_known_failure_without_reason_makes_the_gauntlet_unavailable(tmp_path, monkeypatch):
    listing = tmp_path / "known.txt"
    listing.write_text("# comment\ntests/test_a.py::test_b  # stale string contract\ntests/test_a.py::test_c\n")
    monkeypatch.setattr(gauntlet, "KNOWN_FAILURES", listing)
    with pytest.raises(gauntlet.GauntletUnavailable, match="needs '  # <reason>'"):
        gauntlet.load_known()


def test_the_checked_in_known_failures_all_have_reasons():
    known = gauntlet.load_known()
    assert known and all(reason for reason in known.values())


def test_related_tests_follow_changed_modules_and_assets(tmp_path, monkeypatch):
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "test_contexts.py").write_text("from vtt.play.contexts import resolve\n")
    (tests / "test_page.py").write_text("PAGE = 'vtt/templates/atlas.html'\n")
    (tests / "test_other.py").write_text("import json\n")
    monkeypatch.setattr(gauntlet, "ROOT", tmp_path)
    candidates = ["tests/test_contexts.py", "tests/test_page.py", "tests/test_other.py"]
    assert gauntlet.related_tests(["vtt/play/contexts.py"], candidates) == ["tests/test_contexts.py"]
    assert gauntlet.related_tests(["vtt/templates/atlas.html"], candidates) == ["tests/test_page.py"]
    assert gauntlet.related_tests(["tests/test_other.py"], candidates) == ["tests/test_other.py"]
    assert gauntlet.related_tests(["docs/notes.md"], candidates) == []


def test_postgres_files_are_split_off_for_the_disposable_database(tmp_path, monkeypatch):
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "test_pg.py").write_text("pytestmark = pytest.mark.postgres\n")
    (tests / "test_quota.py").write_text("PG_URL = os.environ.get('VTT_FV15_PG_URL')\n")
    (tests / "test_unit.py").write_text("def test_x():\n    pass\n")
    monkeypatch.setattr(gauntlet, "ROOT", tmp_path)
    files = sorted(f"tests/{p.name}" for p in tests.iterdir())
    unit, postgres = gauntlet.classify(files)
    assert postgres == ["tests/test_pg.py", "tests/test_quota.py"]
    assert unit == ["tests/test_unit.py"]


def test_the_environment_never_reaches_a_lane_database(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://lane/prod")
    monkeypatch.setenv("CE_TEST_DATABASE_URL", "postgresql://anything")
    env = gauntlet.clean_env({"CE_TEST_DATABASE_URL": "postgresql://127.0.0.1:55495/ce_test"})
    assert "DATABASE_URL" not in env
    assert env["CE_TEST_DATABASE_URL"] == "postgresql://127.0.0.1:55495/ce_test"
    assert env["FLASK_ENV"] == "testing"
    assert env["TZ"] == "UTC"


def _ruff_available():
    return subprocess.run([sys.executable, "-m", "ruff", "--version"], capture_output=True).returncode == 0


@pytest.mark.skipif(not _ruff_available(), reason="ruff is installed in the gauntlet venv")
def test_lint_ratchet_tolerates_old_findings_and_refuses_new_ones(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    (repo / "vtt").mkdir(parents=True)
    module = repo / "vtt" / "mod.py"
    module.write_text("import os\n")  # one F401 on the base commit
    def run(*args):
        subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)

    run("init", "-q")
    run("add", "-A")
    run("-c", "user.email=g@t", "-c", "user.name=g", "commit", "-qm", "base")
    base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True).stdout.strip()
    monkeypatch.setattr(gauntlet, "ROOT", repo)

    module.write_text("import os\nx = 1\n")  # same finding count
    assert gauntlet.lint_ratchet(base, ["vtt/mod.py"]) is True
    module.write_text("import os\nimport sys\n")  # a second unused import
    assert gauntlet.lint_ratchet(base, ["vtt/mod.py"]) is False


def test_the_fingerprint_follows_content_not_commits(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    (repo / "vtt").mkdir(parents=True)
    (repo / "vtt" / "a.py").write_text("x = 1\n")

    def run(*args):
        subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)

    run("init", "-q")
    monkeypatch.setattr(gauntlet, "ROOT", repo)
    untracked = gauntlet.fingerprint()
    run("add", "-A")
    run("-c", "user.email=g@t", "-c", "user.name=g", "commit", "-qm", "judged state")
    assert gauntlet.fingerprint() == untracked
    (repo / "vtt" / "a.py").write_text("x = 2\n")
    assert gauntlet.fingerprint() != untracked
    (repo / "docs.md").write_text("notes do not change the verdict\n")
    (repo / "vtt" / "a.py").write_text("x = 1\n")
    assert gauntlet.fingerprint() == untracked
