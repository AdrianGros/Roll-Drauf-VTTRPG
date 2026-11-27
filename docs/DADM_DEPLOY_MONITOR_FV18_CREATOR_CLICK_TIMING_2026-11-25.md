# FV18 creator click timing: Deploy and Monitor

Status: delivered and live verified. Claude implemented, tested, deployed and verified this slice during the owner-approved Codex lockout week (25–29 November). The full version remains in progress.

## Problem and fix

Live on 24 November (Firefox, 390 px), a species card pressed during rapid changes stayed unselected, and "Spezies-Text lesen" opened nothing. The autosave response rebuilt the whole step body synchronously, so the control under the pressed pointer was replaced before pointerup, and the browser never delivered the click to it. The [timing discovery](DADM_DISCOVER_FV18_INTERACTION_TIMING_2026-11-24.md) named this rebuild as a candidate cause.

Commit `78f565bc1`: the post-save render, and the chrome render after the extras load, now wait while a pointer is pressed. Each queued render runs once the press and its click are done, and decides what to rebuild from the state at that moment. Only `vtt/static/js/srd-creator.js` changed in the app.

## Verification

`tests/test_fv18_creator_click_timing_browser.py` holds the autosave PUT and releases it between a real pointerdown and pointerup. All 4 cases (card and rule text; Chromium 1440, Firefox 390) failed before the change and pass after it.

The [test gauntlet](GAUNTLET.md) passed in quick mode after the full run's only new finding (a ruff B023 in the proof script) was fixed. The full run had 43 unit and 12 PostgreSQL failures, all 55 on the known-failures list. The browser stage of the gauntlet is not set up yet.

## Release

Overlay image `roll-drauf-vtt-app:fv18-creator-click-timing-20261125-78f565bc1` (`sha256:49ea282c3315…`) on top of the live FV15 image `sha256:287563aeb13e…`. It also carries `e3f40542a` (shared browser icon on 10 pages). The release verified 403 baseline and 403 built source files with no mismatches, needed no schema change and left other VTT services unchanged. The database archive (545,774 bytes) is readable; restore was not exercised. Rollback `/srv/migration/2026-11-25/fv18-creator-click-timing/78f565bc1/rollback.sh` is syntax checked, not executed. Activated 2026-11-25 14:27 UTC with 0 open app connections; health OK. [Release summary](proofs/fv18-creator-click-timing-2026-11-25/release.json).

## Live acceptance

The 25 November session hit its usage limit right after activation, so the live journey ran on 27 November. Its first QA users (169, 170) had expired tokens and were removed unused ([stale cleanup](proofs/fv18-creator-click-timing-2026-11-25/qa-cleanup-stale.json)).

[Both live journeys pass](proofs/fv18-creator-click-timing-2026-11-25/live.json) with fresh QA users 171/172, through normal navigation (dashboard → Characters → Create character):

- DM, Chromium 1440, DE site, DE rules
- Player, Firefox 390, EN site, DE rules

In each, the browser held the autosave PUT and released it between a real pointerdown and pointerup. "Spezies-Text lesen" opened the Goliath dialog, the Drachenblütiger card became selected, and the selection survived a reload. No browser errors. Screenshots: [DM 1440](proofs/fv18-creator-click-timing-2026-11-25/creator-chromium-1440.png), [Player 390](proofs/fv18-creator-click-timing-2026-11-25/creator-firefox-390.png).

[Cleanup passes](proofs/fv18-creator-click-timing-2026-11-25/qa-cleanup.json): only the two `qa_feedback_fv18_` users, their 2 sessions and 2 creator drafts were removed. Host and container credentials are deleted.

## Remaining FV18 timing work

This closes the creator autosave click loss. Still open: the creator DE-site/EN-rules startup test that once exceeded 5 s, and the quota profile-entry click that detached during dashboard/nav composition. Both passed unchanged on retry, and neither is claimed fixed here.
