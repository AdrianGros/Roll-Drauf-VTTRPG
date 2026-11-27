# Table seat outside the table page: Deploy and Monitor

Status: delivered and live verified on 27 November 2026. Claude found, fixed, tested, deployed and verified this slice during the owner-approved Codex lockout week (25–29 November). It belongs to FV18; the full version remains in progress.

## Problem

Outside `/play`, `auth.js` asks for the Player seat on table reads and the DM seat on table writes. `ensureTableContext` returned any context the tab already held, whatever its seat, so the first table request on a page fixed the seat for every later one:

- **DM, read first:** the campaigns page reads combat state (Player seat), then a DM write such as starting combat runs with that Player seat and gets `403 forbidden`.
- **Player, write first:** "Zuordnen" (assigning one's own character to a session) asks for the DM seat, is refused with `403 context_forbidden`, and the write fails.

The [gauntlet Stage 0 record](DADM_GAUNTLET_STAGE0_2026-11-25.md) found this in the source on 25 November. The call-order dependence predates `78133813e`; that commit kept the existing read/write rule.

## Fix

Commit `4c70a0ee6`, `vtt/static/js/auth.js` only. A write outside the table now replaces a held Player seat with the DM seat where the server grants it. When the server refuses, the page keeps or takes the Player seat and does not ask again for that table, so a Player causes one refused request per page, not one per write. Reads, the table page and explicit seat choices (hub entry, seat switch, the dashboard's DM start) keep their behavior. A tab's own seat still wins over the seat remembered from another tab.

A first version also let the remembered seat override the tab's seat on `/play`. `test_owner_parallel_context_compositions_and_reload` caught that: with a Player tab and a DM tab in one browser, the Player tab came back as DM after a reload. That rule was removed before the commit.

## Verification

- `tests/test_table_seat_outside_play_browser.py`: the DM case (read, DM write, read) and the Player case (write without a prior read, then delete) both failed before the change and pass after it. The second test also checks that the Player gets exactly one Player context.
- 22 browser test files that exercise table seats, the table page and the campaigns page: every failure also fails on the base commit `701d2271d` (27 pre-existing, rechecked side by side under the same load).
- [Test gauntlet](GAUNTLET.md): the full run had only the 55 known unit/PostgreSQL failures plus one lint finding in the new test, which was fixed; quick mode then passed. The gauntlet's browser stage is not set up yet.

## Release

Overlay image `roll-drauf-vtt-app:table-seat-order-20261127-4c70a0ee6` (`sha256:db1e9e59cde5…`) on top of the live FV18 image `sha256:49ea282c3315…`; it carries only `vtt/static/js/auth.js`. The release verified 403 baseline and 403 built source files with no mismatches, needed no schema change and left other VTT services unchanged. The database archive (546,411 bytes) is readable; restore was not exercised. Rollback `/srv/migration/2026-11-27/table-seat-order/4c70a0ee6/rollback.sh` is syntax checked, not executed. Activated 2026-11-27 17:28 UTC with 0 open app connections; health OK, and the live site serves the new `auth.js`. [Release summary](proofs/table-seat-order-2026-11-27/release.json).

## Live acceptance

QA fixture: two `qa_feedback_seat_` users and one QA campaign they own, with a map, an in-progress session with one monster token, a paused session and the Player's character.

[Both live journeys pass](proofs/table-seat-order-2026-11-27/live.json) on the live campaigns page, reached through normal navigation (dashboard → Campaigns). The shipped Auth helper sends the table requests:

- DM, Chromium 1440, DE: read combat state, start combat (DM only), read again, end combat (DM only).
- Player, Firefox 390, EN: assign their own character to the paused session with no prior read, then remove the assignment.

No browser errors. [Stored contexts](proofs/table-seat-order-2026-11-27/live-database.json) confirm the seats: the DM held Player then DM for the table session; the Player held only a Player context.

The first attempt (users 173/174, campaign 112) stopped at combat start with `400 no eligible combat participants found`. That answer is a game rule past the seat check, and the DM was already on the DM seat. The QA table had no token; the fixture now adds one. That attempt's data was removed ([cleanup](proofs/table-seat-order-2026-11-27/qa-cleanup-attempt1.json)).

[Final cleanup passes](proofs/table-seat-order-2026-11-27/qa-cleanup.json): only users 175/176, campaign 113 and rows they own (2 sessions, map, token, character, combat encounter and its 2 events, 3 table contexts, 2 login sessions) were removed. Host and container credentials are deleted; no `qa_feedback_` users or QA campaigns remain.

## Not covered

The journeys drive the shipped Auth helper on the live page rather than clicking the campaigns page's combat panel or "Zuordnen" button. Parallel first requests on one page can still each create a context; that race predates this fix and is unchanged.
