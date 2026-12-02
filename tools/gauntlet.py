"""The test gauntlet: one deterministic verdict on whether a change may count as done.

    python tools/gauntlet.py              # full: lint ratchet, all unit tests, disposable PostgreSQL tests
    python tools/gauntlet.py --quick      # lint ratchet and the tests related to the changed files
    python tools/gauntlet.py --prototype  # v1 gate: related tests plus critical smoke checks
    python tools/gauntlet.py hook-stop    # agent Stop hook: current prototype/quick policy

Exit codes: 0 green for the named scope, 1 red (failed checks),
2 the environment cannot run the gauntlet (nothing was judged).

Rules the verdict enforces (docs/GAUNTLET.md):
- A failing test is red unless it is listed in tools/gauntlet/known_failures.txt with a reason.
  Critical prototype checks must pass. Healed known entries remain visible; only the full/quick
  historical modes block on their cleanup. Full testing is deferred during the v1 prototype.
- Lint findings may not increase in a changed Python file (ratchet against the base commit).
- Tests never see a lane or live database: DATABASE_URL and friends are removed from the
  environment, and PostgreSQL tests get their own throwaway container on 127.0.0.1.
"""

import argparse
import hashlib
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "tools" / "gauntlet"
KNOWN_FAILURES = CONFIG / "known_failures.txt"
BASE_REF_FILE = CONFIG / "base_ref.txt"
PROTOTYPE_FILE = CONFIG / "prototype.json"
STATE = ROOT / ".gauntlet"
RELEVANT = ("vtt/", "tests/", "tools/", "app.py", "config.py", "pytest.ini", "requirements.txt")
SCRUBBED_ENV = ("DATABASE_URL", "SQLALCHEMY_DATABASE_URI", "REDIS_URL", "CE_TEST_DATABASE_URL",
                "VTT_FV15_PG_URL", "VTT_FV15_PG_TEST_CONFIRM", "CALENDAR_REVIEW_TEST_DB",
                "MAPMAKER_TEST_DATABASE_URL")
PG_ENV_MARKERS = ("pytest.mark.postgres", "CE_TEST_DATABASE_URL", "VTT_FV15_PG_URL",
                  "CALENDAR_REVIEW_TEST_DB", "MAPMAKER_TEST_DATABASE_URL")
PG_PORTS = (55495, 55432)  # pinned by tests/test_campaign_quota.py and the Creation Engine/calendar fixtures
PG_IMAGE = "postgres:16-alpine"
LINT_RULES = "E9,F,B,C901"
TEST_LINT_RULES = "E9,F"


def git(*args, check=True):
    result = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    if check and result.returncode != 0:
        raise GauntletUnavailable(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout


class GauntletUnavailable(Exception):
    """The gauntlet could not judge the change (exit 2)."""


def say(message=""):
    print(message, flush=True)


# ----- what changed -------------------------------------------------------------------------

def base_commit(explicit=None):
    ref = explicit or os.environ.get("GAUNTLET_BASE") or BASE_REF_FILE.read_text().strip()
    return git("merge-base", "HEAD", ref).strip()


def changed_files(base):
    """Files that differ between the base commit and the working tree, including untracked ones."""
    names = set(git("diff", "--name-only", base).split())
    names |= set(git("ls-files", "--others", "--exclude-standard").split())
    return sorted(name for name in names if (ROOT / name).exists())


def fingerprint():
    """Identity of the relevant file contents, so committing an already judged state keeps it."""
    digest = hashlib.sha256()
    names = git("ls-files", "--cached", "--others", "--exclude-standard", "--", *RELEVANT).split()
    for name in sorted(set(names)):
        path = ROOT / name
        if path.is_file():
            digest.update(name.encode() + b"\0" + hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


# ----- lint ratchet -------------------------------------------------------------------------

def ruff_counts(paths, cwd, source_rules=None):
    counts = Counter()
    for rules, group in (("tests", [p for p in paths if p.startswith("tests/")]),
                         ("source", [p for p in paths if not p.startswith("tests/")])):
        if not group:
            continue
        select = TEST_LINT_RULES if rules == "tests" else (source_rules or LINT_RULES)
        result = subprocess.run([sys.executable, "-m", "ruff", "check", "--no-cache", "--isolated",
                                 "--select", select, "--output-format", "json", *group],
                                cwd=cwd, capture_output=True, text=True)
        if result.returncode not in (0, 1):
            raise GauntletUnavailable(f"ruff failed: {result.stderr.strip()}")
        for finding in json.loads(result.stdout or "[]"):
            name = Path(finding["filename"]).resolve().relative_to(Path(cwd).resolve()).as_posix()
            counts[(name, finding["code"])] += 1
    return counts


def lint_ratchet(base, changed, *, prototype=False):
    python = [name for name in changed if name.endswith(".py")]
    if not python:
        say("lint     no changed Python files")
        return True
    rules = "E9,F,B" if prototype else LINT_RULES
    now = ruff_counts(python, ROOT, rules)
    with tempfile.TemporaryDirectory(prefix="gauntlet-base-") as tmp:
        existing = []
        for name in python:
            content = subprocess.run(["git", "show", f"{base}:{name}"], cwd=ROOT, capture_output=True)
            if content.returncode == 0:
                target = Path(tmp) / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content.stdout)
                existing.append(name)
        before = ruff_counts(existing, tmp, rules) if existing else Counter()
    worse = {key: (before[key], count) for key, count in now.items() if count > before[key]}
    if not worse:
        say(f"lint     green: no new findings in {len(python)} changed Python files")
        return True
    say(f"lint     RED: new findings in changed files (rules {rules}; tests {TEST_LINT_RULES})")
    for (name, code), (old, new) in sorted(worse.items()):
        say(f"         {name}: {code} {old} -> {new}")
    say(f"         details: {sys.executable} -m ruff check --select {rules} <file>")
    return False


# ----- test selection -----------------------------------------------------------------------

def test_files():
    return sorted(path.relative_to(ROOT).as_posix() for path in (ROOT / "tests").rglob("test_*.py"))


def classify(files):
    """Split test files into PostgreSQL files (they need the disposable database) and the rest.

    Real-browser tests are selected per test by the ``browser`` marker (tests/conftest.py),
    because several modules mix unit and browser tests.
    """
    postgres = [name for name in files
                if any(marker in (ROOT / name).read_text(encoding="utf-8") for marker in PG_ENV_MARKERS)]
    return [name for name in files if name not in postgres], postgres


def related_tests(changed, candidates):
    """Test files changed themselves, or naming a changed module, template, script or stylesheet."""
    direct = {name for name in changed if name in candidates}
    needles = set()
    for name in changed:
        path = Path(name)
        if name.startswith("vtt/") and path.suffix == ".py":
            module = ".".join(path.with_suffix("").parts)
            needles.add(module[:-len(".__init__")] if module.endswith(".__init__") else module)
        elif name.startswith("vtt/") and path.suffix in {".js", ".html", ".css", ".json"}:
            needles.add(path.name)
    related = set(direct)
    for candidate in candidates:
        body = (ROOT / candidate).read_text(encoding="utf-8")
        if any(needle in body for needle in needles):
            related.add(candidate)
    return sorted(related)


def prototype_active():
    return PROTOTYPE_FILE.exists() and load_prototype()["active"]


def validate_selectors(selectors):
    for selector in selectors:
        if not isinstance(selector, str):
            raise GauntletUnavailable("Prototype test selectors must be strings")
        path = Path(selector.split("::", 1)[0])
        if (not selector.startswith("tests/") or ".." in path.parts or path.suffix != ".py"
                or not (ROOT / path).is_file()):
            raise GauntletUnavailable(f"Invalid or missing prototype test: {selector}")
    return selectors


def load_prototype():
    try:
        profile = json.loads(PROTOTYPE_FILE.read_text())
    except (OSError, ValueError) as error:
        raise GauntletUnavailable(f"Cannot read prototype profile: {error}") from error
    if not isinstance(profile, dict) or profile.get("schema") != 1 or type(profile.get("active")) is not bool:
        raise GauntletUnavailable("Invalid prototype profile schema/active flag")
    base = profile.get("base", "")
    if not isinstance(base, str) or len(base) != 40 or set(base) - set("0123456789abcdef"):
        raise GauntletUnavailable("Prototype base must be the full last-delivered source commit")
    if not isinstance(profile.get("critical"), list) or not profile["critical"]:
        raise GauntletUnavailable("Prototype profile must retain critical checks")
    validate_selectors(profile["critical"])
    rules = profile.get("rules", [])
    if not isinstance(rules, list):
        raise GauntletUnavailable("Prototype rules must be a list")
    for rule in rules:
        if (not isinstance(rule, dict) or not isinstance(rule.get("prefixes"), list)
                or not rule["prefixes"] or not all(isinstance(p, str) and p for p in rule["prefixes"])
                or not isinstance(rule.get("tests"), list)):
            raise GauntletUnavailable("Invalid prototype test-selection rule")
        validate_selectors(rule["tests"])
    return profile


def prototype_selection(args, changed, files, profile):
    wanted = related_tests(changed, files) + profile["critical"] + args.test
    for rule in profile.get("rules", []):
        if any(name.startswith(tuple(rule["prefixes"])) for name in changed):
            wanted += rule["tests"]
    validate_selectors(wanted)
    validate_selectors(args.browser_test)
    whole_files = {node for node in wanted if "::" not in node}
    wanted = sorted({node for node in wanted if node in whole_files or node.split("::", 1)[0] not in whole_files})
    _, pg_files = classify(sorted({node.split("::", 1)[0] for node in wanted}))
    postgres = [node for node in wanted if node.split("::", 1)[0] in pg_files]
    return [node for node in wanted if node not in postgres], postgres, sorted(set(args.browser_test))


def required_failures(selectors, outcomes):
    """Required smoke/explicit checks must actually run and pass, including every parameter."""
    failed = []
    for selector in selectors:
        prefix = selector + ("[" if "::" in selector else "::")
        hits = [value for node, value in outcomes.items() if node == selector or node.startswith(prefix)]
        if not hits or any(value != "passed" for value in hits):
            failed.append(selector)
    return sorted(set(failed))


def release_verdict():
    """Validate the release gate without relabeling historical full/quick results."""
    active = prototype_active()
    current = fingerprint()
    for mode in (["prototype", "full"] if active else ["full"]):
        path = STATE / f"last-{mode}.json"
        if not path.exists():
            continue
        verdict = json.loads(path.read_text())
        if not verdict.get("green") or verdict.get("mode") != mode or verdict.get("fingerprint") != current:
            continue
        base = base_commit(load_prototype()["base"] if mode == "prototype" else None)
        if (verdict.get("base") == base and verdict.get("postgres_enabled", True)
                and not verdict.get("critical_failures")):
            return verdict
    raise GauntletUnavailable("No green release verdict for the current source and approved scope")


# ----- running tests ------------------------------------------------------------------------

def clean_env(extra=None):
    env = {key: value for key, value in os.environ.items() if key not in SCRUBBED_ENV}
    # Production containers run in UTC; this host does not (Europe/Berlin).
    env.update(PYTHONDONTWRITEBYTECODE="1", FLASK_ENV="testing", TZ="UTC")
    env.update(extra or {})
    return env


def run_pytest(files, junit, workers, env, marker=None):
    if not files:
        return None
    command = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--junitxml", str(junit)]
    if marker:
        command += ["-m", marker]
    if workers > 1 and len(files) > 1:
        command += ["-n", str(workers)]
    command += files
    started = time.monotonic()
    result = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True)
    summary = next((line for line in reversed(result.stdout.splitlines()) if " in " in line and "=" not in line[:1]), "")
    if result.returncode not in (0, 1) and not junit.exists():
        raise GauntletUnavailable(f"pytest could not run (exit {result.returncode}):\n{result.stdout[-3000:]}{result.stderr[-2000:]}")
    return {"seconds": round(time.monotonic() - started), "summary": summary.strip(), "junit": junit}


def junit_outcomes(junit):
    outcomes = {}
    for case in ET.parse(junit).getroot().iter("testcase"):
        classname, name = case.get("classname", ""), case.get("name", "")
        node = nodeid(classname, name)
        if case.find("failure") is not None or case.find("error") is not None:
            outcomes[node] = "failed"
        elif case.find("skipped") is not None:
            outcomes.setdefault(node, "skipped")
        else:
            outcomes.setdefault(node, "passed")
    return outcomes


def nodeid(classname, name):
    parts = classname.split(".")
    for index, part in enumerate(parts):
        if part.startswith("test_"):
            path = "/".join(parts[:index + 1]) + ".py"
            return "::".join([path, *parts[index + 1:], name])
    return f"{classname}::{name}"


def load_known():
    known = {}
    for line in KNOWN_FAILURES.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        node, _, reason = line.partition("  # ")
        if not reason.strip():
            raise GauntletUnavailable(f"known_failures.txt: every entry needs '  # <reason>': {line}")
        known[node.strip()] = reason.strip()
    return known


def judge(outcomes, known):
    failed = {node for node, outcome in outcomes.items() if outcome == "failed"}
    new = sorted(failed - set(known))
    healed = sorted(node for node in known if outcomes.get(node) == "passed")
    still = sorted(failed & set(known))
    return new, healed, still


# ----- disposable PostgreSQL ----------------------------------------------------------------

class DisposablePostgres:
    """A throwaway PostgreSQL 16 on 127.0.0.1:55495/55432 that never shares an instance with lane data."""

    def __init__(self):
        self.name = f"vtt-gauntlet-pg-{secrets.token_hex(4)}"
        self.password = secrets.token_urlsafe(18)

    def __enter__(self):
        if not shutil.which("docker"):
            raise GauntletUnavailable("docker is required for the PostgreSQL stage (or pass --no-postgres)")
        started = subprocess.run(["docker", "run", "-d", "--rm", "--name", self.name,
                                  "-e", f"POSTGRES_PASSWORD={self.password}", "-e", "POSTGRES_DB=gauntlet",
                                  *[arg for port in PG_PORTS for arg in ("-p", f"127.0.0.1:{port}:5432")],
                                  "--tmpfs", "/var/lib/postgresql/data",
                                  PG_IMAGE], capture_output=True, text=True)
        if started.returncode != 0:
            raise GauntletUnavailable(f"disposable PostgreSQL did not start: {started.stderr.strip()}")
        deadline = time.monotonic() + 90
        while self.sql("SELECT 1", check=False).returncode != 0:
            if time.monotonic() > deadline:
                self.__exit__()
                raise GauntletUnavailable("disposable PostgreSQL did not become ready within 90 s")
            time.sleep(0.5)
        statements = [
            "CREATE DATABASE ce_test", "CREATE DATABASE fv15_test_gauntlet",
            "CREATE DATABASE mapmaker_library_test",
            f"CREATE USER calendar_review_test PASSWORD '{self.password}'",
            "CREATE DATABASE calendar_review_test OWNER calendar_review_test",
        ]
        for statement in statements:
            self.sql(statement)
        return self

    def sql(self, statement, check=True):
        result = subprocess.run(["docker", "exec", self.name, "psql", "-U", "postgres", "-h", "127.0.0.1",
                                 "-d", "gauntlet", "-v", "ON_ERROR_STOP=1", "-c", statement],
                                capture_output=True, text=True)
        if check and result.returncode != 0:
            raise GauntletUnavailable(f"disposable PostgreSQL setup failed: {result.stderr.strip()}")
        return result

    def env(self):
        base, ce = (f"127.0.0.1:{port}" for port in PG_PORTS)
        return {
            "CE_TEST_DATABASE_URL": f"postgresql://postgres:{self.password}@{ce}/ce_test",
            "VTT_FV15_PG_URL": f"postgresql+psycopg2://postgres:{self.password}@{base}/fv15_test_gauntlet",
            "VTT_FV15_PG_TEST_CONFIRM": "isolated-fv15-only",
            "MAPMAKER_TEST_DATABASE_URL": f"postgresql://postgres:{self.password}@{base}/mapmaker_library_test",
            "CALENDAR_REVIEW_TEST_DB": f"postgresql://calendar_review_test:{self.password}@{base}/calendar_review_test",
        }

    def __exit__(self, *exc):
        subprocess.run(["docker", "rm", "-f", self.name], capture_output=True)


# ----- the run ------------------------------------------------------------------------------

def select_tests(args, changed, profile=None):
    files = test_files()
    unit, postgres = classify(files)
    if profile is not None:
        return prototype_selection(args, changed, files, profile)
    browser = files if args.browser else []
    if args.no_postgres:
        # Their non-PostgreSQL tests still run; the guarded PostgreSQL ones skip themselves.
        unit, postgres = files, []
    if args.quick:
        unit, postgres, browser = (related_tests(changed, group) for group in (unit, postgres, browser))
    return unit, postgres, browser


def postgres_stage(files, junit):
    with DisposablePostgres() as pg:
        return run_pytest(files, junit, 1, clean_env(pg.env()), "not browser")


def run_stages(args, unit, postgres, browser):
    """Run each test stage; return the merged outcomes and one (label, files, result) per stage.

    The PostgreSQL stage is serial (its fixtures share databases), so it runs alongside the
    parallel unit stage instead of after it. The browser stage follows, on its own.
    """
    outcomes, runs = {}, []
    with tempfile.TemporaryDirectory(prefix="gauntlet-junit-") as tmp, ThreadPoolExecutor(max_workers=2) as pool:
        pending = {}
        if postgres:
            pending["postgres"] = (len(postgres), pool.submit(postgres_stage, postgres, Path(tmp) / "postgres.xml"))
        if unit:
            pending["unit"] = (len(unit), pool.submit(run_pytest, unit, Path(tmp) / "unit.xml", args.workers,
                                                     clean_env(), "not postgres and not browser"))
        for label in ("unit", "postgres"):
            if label in pending:
                count, future = pending[label]
                runs.append((label, count, future.result()))
        if browser:
            runs.append(("browser", len(browser),
                         run_pytest(browser, Path(tmp) / "browser.xml",
                                    1 if getattr(args, "prototype", False) else min(args.workers, 3),
                                    clean_env(), "browser")))
        for _, _, result in runs:
            outcomes.update(junit_outcomes(result["junit"]))
    return outcomes, runs


def run(args):
    STATE.mkdir(exist_ok=True)
    profile = load_prototype() if args.prototype else None
    if profile is not None and (not profile["active"] or args.no_postgres or args.browser):
        raise GauntletUnavailable("Use the active prototype profile; select focused --browser-test checks, keep required database tests")
    base = base_commit(args.base or (profile["base"] if profile else None))
    changed = changed_files(base)
    mode = "prototype" if profile else "quick" if args.quick else "full"
    say(f"gauntlet {mode} | base {base[:9]} | {len(changed)} changed files | python {sys.version.split()[0]}")
    known = load_known()
    lint_green = lint_ratchet(base, changed, prototype=True) if profile else lint_ratchet(base, changed)

    unit, postgres, browser = select_tests(args, changed, profile)
    outcomes, runs = run_stages(args, unit, postgres, browser)
    for label, count, result in runs:
        say(f"{label:<8} {count} files, {result['seconds']} s: {result['summary']}")
    if not runs:
        say("tests    no related test files for this change")
    if not args.browser:
        say("browser  not run (tests marked 'browser'; pass --browser)")

    new, healed, still = judge(outcomes, known)
    for node in new:
        say(f"NEW FAILURE  {node}")
    for node in healed:
        say(f"NOW PASSING  {node}  -> remove it from tools/gauntlet/known_failures.txt")
    if still:
        say(f"known    {len(still)} listed failures still red (tools/gauntlet/known_failures.txt)")
    required = profile["critical"] + args.test + args.browser_test if profile else []
    critical_failures = required_failures(required, outcomes)
    for selector in critical_failures:
        say(f"CRITICAL CHECK NOT PASSED  {selector}")
    green = lint_green and not new and (profile is not None or not healed) and not critical_failures
    verdict = {"mode": mode, "green": green, "fingerprint": fingerprint(), "base": base,
               "new_failures": new, "now_passing": healed, "known_red": len(still),
               "lint_green": lint_green, "at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
               "postgres_enabled": not args.no_postgres, "critical_failures": critical_failures,
               "selection": {"unit": unit, "postgres": postgres, "browser": browser}}
    if profile:
        verdict["full_suite_deferred"] = "Owner prototype-first decision 2026-12-02; prior full failures remain recorded"
    (STATE / f"last-{mode}.json").write_text(json.dumps(verdict, indent=2) + "\n")
    say(("PROTOTYPE GATE" if profile else "GAUNTLET") + (" GREEN" if green else " RED"))
    return 0 if green else 1


def hook_stop(args):
    """Claude Code / Codex Stop hook: block "done" while the quick gauntlet is red."""
    try:
        payload = json.load(sys.stdin)
    except (ValueError, OSError):
        payload = {}
    STATE.mkdir(exist_ok=True)
    current = fingerprint()
    prototype = prototype_active()
    for mode in (("prototype", "full") if prototype else ("full", "quick")):
        last = STATE / f"last-{mode}.json"
        if last.exists():
            verdict = json.loads(last.read_text())
            if verdict.get("fingerprint") == current and verdict.get("green"):
                return 0
    base = base_commit(args.base)
    if not any(name.startswith(RELEVANT) for name in changed_files(base)):
        return 0
    failed_marker = STATE / "stop-hook-red.txt"
    if payload.get("stop_hook_active") and failed_marker.exists() and failed_marker.read_text() == current:
        # Nothing changed since the last block: let the agent stop, but it must report the red gauntlet.
        print("The gauntlet is still RED for this working state. Report that the work is not verified; "
              "do not describe it as done.", file=sys.stderr)
        return 0
    output = subprocess.run([sys.executable, str(Path(__file__)), "--prototype" if prototype else "--quick",
                             "--workers", str(args.workers)],
                            cwd=ROOT, capture_output=True, text=True)
    if output.returncode == 0:
        failed_marker.unlink(missing_ok=True)
        return 0
    failed_marker.write_text(current)
    print("The active test gate is red, so this work is not done yet. Fix the cause (never weaken, skip "
          "or delete a test to get green; known_failures.txt changes need the owner's approval):\n"
          + output.stdout[-6000:] + output.stderr[-2000:], file=sys.stderr)
    return 2


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", nargs="?", default="run", choices=["run", "hook-stop"])
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--quick", action="store_true", help="only tests related to the changed files")
    scope.add_argument("--prototype", action="store_true", help="v1 prototype: related tests plus critical smoke checks")
    parser.add_argument("--test", action="append", default=[], help="additional required prototype test file/node")
    parser.add_argument("--browser-test", action="append", default=[], help="focused required prototype browser file/node")
    parser.add_argument("--base", help="base ref (default: tools/gauntlet/base_ref.txt or $GAUNTLET_BASE)")
    parser.add_argument("--workers", type=int, default=int(os.environ.get("GAUNTLET_WORKERS", "6")))
    parser.add_argument("--no-postgres", action="store_true", help="skip the disposable PostgreSQL stage")
    parser.add_argument("--browser", action="store_true", help="also run the Playwright browser tests")
    args = parser.parse_args()
    if (args.test or args.browser_test) and not args.prototype:
        parser.error("--test/--browser-test require --prototype")
    try:
        return hook_stop(args) if args.command == "hook-stop" else run(args)
    except GauntletUnavailable as error:
        say(f"GAUNTLET UNAVAILABLE: {error}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
