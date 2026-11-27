# DAD-M — Test gauntlet, stage 0–2 (2026-11-25)

Owner decision 2026-11-25: build an automatic test gauntlet before FV18 continues; tools go into
a dedicated test venv; the large refactor comes last, for the stable build. Worker: Claude
(Codex locked until 2026-11-29). Branch `chore/test-gauntlet-20261125`, base `0d4776d8c`.
No application deploy, no lane or live database touched.

## Baseline

`0d4776d8c`, non-browser tests without PostgreSQL, clean snapshot:

| Interpreter | Tests | Red | Time |
|---|---|---|---|
| 3.14 wrapper (`/tmp/vtt-feedback-py`), 1 process | 2003 | 126 | 33 min |
| 3.12 venv (production is 3.12.13), `-n 6` | 2003 | 126 | 8 min |

The two interpreters differ in two tests only:

- `test_auth_lifetime[exp_after_until-overrides8]` is red only on 3.14. It passes on the
  production interpreter.
- `test_review_map_palette` is a browser test misfiled among the unit tests (Chromium libraries).

## Stage 0: what changed in tests

89 of the 126 are green again. Every changed expectation names its cause in the test.

- **Table contexts (~60 tests, 22 files).** These tests predated explicit table entry
  (`ab4e5e074`, 2026-11-11). They now enter as DM or Player through `tests.play_shared.enter_table`
  and the new `table_join` helper. That restores, among others:
  - the Player/DM secret-filtering tests (REST, socket, combat), all green;
  - chat visibility, token realtime, room isolation, rate limiting and kick disconnect.
- **Green for the wrong reason.** These tests passed only because the table boundary answered 403:
  - "muted user cannot chat";
  - "player cannot change session state";
  - "player cannot activate a map";
  - "only owner or DM may edit a token";
  - the non-member refusals.

  They now enter the table and assert the actual refusal reason. The rate-limit tests first
  assert that the socket is seated.
- **Deliberate rule changes reflected:**
  - **Room switch.** A socket that addresses a table other than its bound one is evicted.
    The test now checks the new room first, then the eviction.
  - **Initiative.** It needs a token at the table (`e06693120`), so the logging test uses an
    ability check instead.
  - **Seated rolls.** A seated roll at a not-started table is refused with
    `session_not_live`; a roll from the standalone sheet stays local.
  - **English SRD.** It joined the book list (`b078540e4`).
  - **Add-page controls.** They are now a DM-only fragment
    (`vtt/play/surfaces/dm.json`); the test also asserts they are absent from the public page.
  - **i18n.** Strings wrapped in the translation layer: login, navigation, "Held anlegen",
    "Token platzieren", the clear-conditions confirmation.
- **Seating is opt-in in `test_srd_rolls.table`.** Six other modules reuse that helper for
  campaign-level views that carry no table context.
- **Calendar PostgreSQL guard.** It accepts the gauntlet's throwaway port 55495 besides 5432.
- **Kick/leave tab tests.** `test_campaign_membership_controls` now seats each simulated tab as
  its own tab (`enter_table(..., new_tab=True)`). One client carrying the previous context
  retires that context, exactly like a seat change within one browser tab. The test now also
  checks that a former member can neither obtain a new table context nor reuse an old one.
- **`test_landmass`.** It locates Playwright's bundled Node relative to the installed package
  instead of the test image's absolute path.
- **`tests/conftest.py`** marks every test that drives Playwright (directly or through a fixture)
  as `browser`. Unit runs use `-m "not browser"` per test, not per file: several modules mix both.

## Tests that never ran before

Two groups were silently skipped in every normal run until the gauntlet:

- **PostgreSQL tests.** They are guarded by four different environment variables and pinned
  ports (55432 and 55495).
- **Unit tests inside modules that also hold browser tests.**

First full gauntlet with them: 433 PostgreSQL tests green.

The remaining red tests in these groups are red on the untouched base `0d4776d8c` as well, so the
gauntlet work caused none of them. Their causes:

- **Time zone.** The host runs Europe/Berlin, while production and the old test image run UTC.
  The gauntlet now runs tests with `TZ=UTC`, which turned the calendar reminder worker test green.
- **The G1 Creation Engine contract.** 19 tests, now on the known-failure list:
  - 14 check the old capability contract (`ce_gateway`, `X-CE-View-As` in `Vary`);
  - 5 check legacy transports or race sheets (system id now `dnd5e_2024`).

## Stage 0: application fix

Ten pages lacked the shared browser icon (`server-icon-64.png`):

- atlas, beyond20, conversations, mapmaker, party, regelwerk, regelwerk-compendium,
  regelwerk-en, shared-sheet, srd-creator.

One `<link rel="icon">` line each. This ships with the next app release.

## Known failures (55, `tools/gauntlet/known_failures.txt`)

| Group | Tests | Disposition |
|---|---|---|
| Source-text contracts of redesigned UI (transitions removed by owner 2026-11-08, playtable windows/scenes 11-16/11-23, dashboard copy) | 19 | replace with behavioural checks or retire |
| Retired Creation Engine G1 (`homebrew_origin` import refused with 409) | 11 | 7 retire; 4 keep their invariant (rollback, view-as, suspension, export) with a non-G1 fixture |
| Creation Engine boundary: engine modules import Flask/SQLAlchemy/`vtt.models` | 6 | architecture debt, refactor stage |
| G1-era capability contract (never ran before) | 14 | retire with G1, or adopt for the current capability |
| G1 legacy transports / race sheets (never ran before, PostgreSQL) | 5 | retire with G1 |
| (browser test misfiled among unit tests: now selected by the automatic `browser` marker) | 0 | resolved |

## Stages 1–2 delivered

- **`tools/gauntlet.py`** checks four things:
  - a lint ratchet (ruff `E9,F,B,C901`, no new findings in changed files);
  - parallel unit tests with database variables scrubbed;
  - PostgreSQL tests in a throwaway `postgres:16-alpine` on 127.0.0.1:55495 and :55432, using tmpfs,
    removed afterwards, running alongside the unit stage;
  - the known-failure ratchet.

  Exit codes are 0, 1 or 2.
- **Venv** `/home/admin/.venvs/vtt-gauntlet` (Python 3.12) holds `requirements.txt`,
  `pytest-xdist`, `coverage`, `diff-cover` and `ruff`.
- **Stop hooks:**
  - `.claude/settings.json` for Claude Code;
  - `.codex/hooks.json` for Codex. Its format comes from a summary of the official page;
    confirm it with `/hooks` on the first Codex run.
- **Rules** are in `docs/GAUNTLET.md` and `AGENTS.md` (Verification Rules, Done When).

## Findings outside the test suite (not fixed)

1. **The table seat outside `/play` depends on the call order (since `78133813e`, 2026-11-15).**
   - Outside `/play`, `auth.js` asks for the DM seat on writes and the Player seat on reads.
   - `ensureTableContext` returns any context already stored for that session, whatever its mode.
   - **Player, no stored context:** the DM request is refused and there is no fallback, so
     "Zuordnen" for one's own character fails.
   - **DM, after a read on the campaign page:** a DM write such as setting the session map may
     run with the stored Player context and be refused.
   - Status (2026-11-27): reproduced in a browser, fixed in `4c70a0ee6` and live verified; see
     [the Monitor](DADM_DEPLOY_MONITOR_TABLE_SEAT_ORDER_2026-11-27.md). The call-order dependence
     predates `78133813e`, which kept the existing read/write rule.
2. **The calendar PostgreSQL test was written against the host instance on 127.0.0.1:5432.**
   That instance also serves other services' data. The gauntlet no longer uses it.
3. **Admin cannot run git in the VTT repository.** `/home/admin/projects/roll-drauf-vtt/.git`
   holds about 3,200 root-owned entries, `packed-refs` among them with mode 0600. Git therefore
   runs as root, as Codex does.
4. **Browser tests depend on `/tmp/vtt-feedback-browser-deps-20261123`.** It holds Chromium's
   system libraries, outside any package manager, and is lost on reboot.
5. **`.github/workflows/ci.yml` does not gate the real work.**
   - It runs only on `main` and `master`, not the integration branches.
   - It calls a missing `ops/monitor/browser_smoke.py`.
6. **ruff B023 (13 hits) are false positives.** Each closure is used within its own loop
   iteration.
7. **In view-as mode the dashboard shows the Creation Engine entry.** The old contract hid it.
   The authoring endpoints recheck authority, so this is a display question for the owner.

## Runtime

A full gauntlet takes about 30 minutes, dominated by the serial PostgreSQL stage. The unit stage
takes 7–14 minutes, depending on load. `--quick` runs only the related tests.

## Open stages

- **3 — quality on changed code.** CRAP and complexity limit on changed files
  (`unclebob/crapper --changed`), coverage on changed lines (`diff-cover`), mutation testing
  of changed files before a release (`unclebob/mutator`, or mutmut).
- **4 — browser stage.** Packaged Chromium dependencies, plus 20–30 curated, protected
  DM/Player journeys that run locally before every deploy.
- **Known-failure burn-down.** Rewrite the 4 G1 invariant tests; replace the 19 source-text
  checks with behaviour.
