# FV03 book pages on phone screens: Deploy and Monitor

Status: first FV03 slice delivered and live verified on 27 November 2026 (Claude, owner-approved Codex lockout week). FV03 stays open; see "Remaining FV03 work".

## Reproduction

A probe opened the character archive, conversations, Atlas, campaigns and compendium in four browser/width/language/palette combinations. Each page was opened directly, under a 1.2 s API delay, through the navigation and via Back/Forward. It recorded the visible headers during loading, the document width and screenshots.

- **Header shown twice while loading (N20): not reproduced.** No page or path ever showed more than one header, including under the slow network.
- **Horizontal scrolling on phones: reproduced.** Before the fix:

| Width | Character archive | Login | Register | Signup |
| --- | --- | --- | --- | --- |
| Chromium 320, DE | 420 | 448 | 354 | 383 |
| Firefox 360, DE | 422 | 447 | 362 | 381 |
| Chromium 390, DE | 422 | 448 | fits | 392 |
| Firefox 390, EN | fits | 424 | fits | fits |

Cause: grid and flex frames kept the default `min-width: auto` and grew to their widest unbreakable content. On book pages this was `.book-dashboard-page`/`.book-spread-shell` (German navigation labels). On the login it was `.login-book-spread` inside the narrow `#login-content` grid, the welcome page's implicit grid column, and the footer row. The campaigns page alone carried a local fix in its template.

## Fix

Commit `4736d3399`:

- `book-scene.css`: the book frame rule (`min-width: 0; max-width: 100%` on the dashboard page, spread shell, spread page and page body) moves from `campaigns.html` to the shared stylesheet, so every book page gets it.
- Login: the spread may shrink, the welcome page's grid column is `minmax(0, 1fr)`, and below 480 px the footer notes wrap. (Wrapping above that width would have put the desktop footer on three rows.)
- `login.html` below 480 px: sign-in spans the row above register and forgot password. With three columns, "Registrieren" broke mid-word once the page fit.

## Verification

- `tests/test_book_routes_narrow_width_browser.py`: dashboard, character archive, campaigns, character sheet, login, register and signup at Chromium 320 DE, Firefox 360 DE and Chromium 390 EN. All three cases fail before and pass after.
- Before/after screenshots of these seven pages, 2 browsers, 10 width/language/palette combinations. At 560, 768, 1024 and 1440 px every screenshot is pixel-identical. Only the pages that overflowed changed, plus Chromium 390 register (content had overflowed its frame) and the 480 px login (new button row). One 560 px campaigns difference was a load-timing sample; four repeated runs give identical results for both versions.
- 30 browser test files that open the login, dashboard, characters, campaigns, signup or register pages: 53 of 229 fail on both versions. The 4 that failed only with the fix pass on recheck (the base failed one of them again).
- [Test gauntlet](GAUNTLET.md) quick mode: green, only the 24 listed known failures.

## Release

Overlay image `roll-drauf-vtt-app:fv03-book-width-20261127-4736d3399` (`sha256:d83512dbb390…`) on top of the live seat-order image `sha256:db1e9e59cde5…`. It carries `vtt/static/css/book-scene.css`, `vtt/templates/campaigns.html` and `vtt/templates/login.html`. The release verified 403 baseline and 403 built source files with no mismatches, needed no schema change and left other VTT services unchanged. The database archive (546,410 bytes) is readable; restore was not exercised. Rollback `/srv/migration/2026-11-27/fv03-book-width/4736d3399/rollback.sh` is syntax checked, not executed. Activated 2026-11-27 18:36 UTC with 0 open app connections; health OK, and the live site serves the new stylesheet. [Release summary](proofs/fv03-book-width-2026-11-27/release.json).

## Live acceptance

[All six live combinations pass](proofs/fv03-book-width-2026-11-27/live.json): Chromium 320 DE paper, Firefox 360 DE night, Chromium 390 EN night, Firefox 390 DE paper, Chromium 1440 DE paper and Firefox 1440 EN night. A QA Player with one long-named character opened the dashboard, character archive and campaigns; a signed-out visitor opened login, register and signup. Every document is exactly as wide as the screen; no browser errors. All checks use the default accent. Screenshots of the archive and the login at 320–390 px are in the proof folder.

[Cleanup passes](proofs/fv03-book-width-2026-11-27/qa-cleanup.json): only the `qa_feedback_fv03_` user, its character and login session were removed; no QA users remain.

## Remaining FV03 work

- N10: long place/text dropdowns in the map editor (Brave), separating native popup width from page reflow.
- N19: conversations and Atlas "look broken"; layout and typography consistency still to compare.
- The header's navigation strip shows about one entry at 390 px next to the account box and settings button.
- Firefox Back/Forward from Atlas and the compendium reports an uncaught "The operation was aborted." error.
- Night palette, owner requirement of 27 November: night colors must also reach the book itself (frame, parchment edges, page strips) and the background image, not just menus and cards. In the 390 px night screenshots the parchment-colored book frame is still visible. Low-contrast text on the night login (Discord intro, footer notes, heading on the light card) belongs to the same pass.
