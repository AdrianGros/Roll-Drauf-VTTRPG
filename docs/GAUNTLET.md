# Test gauntlet

One deterministic verdict on whether a change may count as done, for people, Claude and Codex
alike. The agent that wrote the code does not decide that its work passes; `tools/gauntlet.py`
does, by exit code. Background: the owner's request of 2026-11-25 after Robert C. Martin's
"run the gauntlet" practice (deterministic checks judge agent-written code).

## Run it

```sh
GAUNTLET_PY=/home/admin/.venvs/vtt-gauntlet/bin/python   # Python 3.12, as in production
$GAUNTLET_PY tools/gauntlet.py            # full: before a commit is integrated, pushed or deployed
$GAUNTLET_PY tools/gauntlet.py --quick    # the changed files' related tests, while working
$GAUNTLET_PY tools/gauntlet.py --browser  # full plus the Playwright browser tests
```

The venv holds `requirements.txt` plus `pytest-xdist`, `coverage`, `diff-cover` and `ruff`.
Rebuild it with `python3.12 -m venv … && pip install -r requirements.txt pytest-xdist coverage diff-cover ruff`.

| Exit | Meaning |
|---|---|
| 0 | green |
| 1 | red: a new test failure, a new lint finding in a changed file, or a known failure that passes again |
| 2 | unavailable: the gauntlet could not judge (missing docker, git error, pytest could not start) |

## What it checks

1. **Lint ratchet.** `ruff` with `E9,F,B,C901` (tests: `E9,F`) on every changed Python file,
   compared with the same file at the base commit. Old findings are tolerated; a file may not
   get worse. The base is the merge base with `tools/gauntlet/base_ref.txt` (or `$GAUNTLET_BASE`).
2. **Unit tests** in parallel (`-n 6`, `-m "not postgres and not browser"`), in `TZ=UTC` like
   production, with `DATABASE_URL`, `REDIS_URL` and every test database variable removed.
3. **PostgreSQL tests** (serial, alongside the unit stage, ~30 min) against a throwaway `postgres:16-alpine` container on `127.0.0.1:55495` and `:55432`
   with its data on tmpfs, removed afterwards. It never uses the host instance on 5432.
4. **Browser tests** (marked automatically by `tests/conftest.py`) only with `--browser`. They need Chromium's system libraries; until the
   browser stage is set up they report as unavailable rather than red.

The verdict is written to `.gauntlet/last-{full,quick}.json` (untracked).

## Known failures

`tools/gauntlet/known_failures.txt` lists the tests that were red on the baseline, each with
its reason. They keep running. The gauntlet is red when

- any test fails that is **not** on the list, or
- a listed test **passes** again; then delete its line (the list only shrinks).

Adding a line needs the owner's approval. It is never a way to make a change green.

## Rules for agents

- Do not report work as done, integrated or deployable while the full gauntlet is red.
  Say what is red instead.
- Never weaken, skip, delete or rewrite a test only to get green. When a test contradicts a
  deliberate behaviour change, update it and name the commit or owner decision in a comment,
  and keep the original invariant (for example, which actor is refused and why).
- Prefer behavioural assertions over source-text matching (`'... ' in script`); several known
  failures are exactly such checks that broke on a redesign.
- A test that is green for the wrong reason is a defect too: assert the refusal's reason, not
  only its status code (`table_context_required` versus the rule the test is about).
- The Stop hooks (`.claude/settings.json` for Claude Code, `.codex/hooks.json` for Codex) run
  `tools/gauntlet.py hook-stop`: when relevant files changed and the quick gauntlet is red, the
  agent is sent back to work. If nothing changed since the last block it may stop, but it must
  report the red state. Codex runs repository hooks only after they are trusted once with
  `/hooks`. Hooks can be bypassed, so the full gauntlet before integration stays the authority.
