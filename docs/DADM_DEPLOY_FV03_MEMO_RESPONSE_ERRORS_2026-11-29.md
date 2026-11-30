# DAD-M Deploy · FV03 optional-memo response errors (worker implementation)

Phase: Deploy, worker part only. Approved Apply: [DADM_APPLY_FV03_MEMO_RESPONSE_ERRORS_2026-11-29.md](DADM_APPLY_FV03_MEMO_RESPONSE_ERRORS_2026-11-29.md). Handoff: [CLAUDE_HANDOFF_FV03_MEMO_IMPLEMENTATION_2026-11-29.md](CLAUDE_HANDOFF_FV03_MEMO_IMPLEMENTATION_2026-11-29.md). Worker: `/home/admin/projects/roll-drauf-vtt-fv15-quota-20261124`, branch `feat/campaign-quota-fv15-20261124`, base `96f2f510a`, not updated. **Status: implemented, not verified.** Nothing was run, committed, integrated or deployed. FV03 stays open.

## Implementation summary

`vtt/static/js/vtt-main-nav.js` `getMemo`: `return response.ok ? response.json() : null;` became `return response.ok ? await response.json() : null;`, with a one-line FV03 comment. A rejected body read now reaches the existing `catch (_) { return null; }`, so `buildAccount` gets `null` and shows the existing Guest/Sign-in fallback. Before the change, the rejection escaped as an unhandled `buildAccount`/`scan` rejection.

Everything else in `getMemo` is unchanged:
- the memo cache (`memoPromise`)
- the 401 `Auth.refreshAccessToken` retry
- the non-OK result (`null`)
- the shape of a successful response

There is no new catch in `scan`, no global `unhandledrejection` or `AbortError` filter, no timeout change, and no change to labels or the catalog. Apart from these two lines the module is byte-identical to the coordinator's copy (verified by root before the handoff, not re-hashed here).

## Files changed (by this worker)

| File | Change |
|---|---|
| `vtt/static/js/vtt-main-nav.js` | `getMemo` awaits `response.json()` inside its existing try (+1 comment line, 1 line changed) |
| `tests/test_fv03_navigation_response_errors_browser.py` | new browser tests |
| `docs/DADM_DEPLOY_FV03_MEMO_RESPONSE_ERRORS_2026-11-29.md` | this handoff |

These files were already dirty or untracked when I started, and I left them untouched: `vtt/static/i18n/ui.{de,en}.json`, `vtt/static/js/ui-catalog.js`, the other `docs/*` handoffs and `docs/proofs/fv03-navigation-errors-2026-11-29/`. Do not copy them to the coordinator as part of this patch.

## New tests (written, NOT run)

All tests use the existing disposable SQLite `site` fixture (`tests/test_srd_sheet.py`) and a local werkzeug server. There are no live or lane URLs. Each runs in Chromium 390/de/night and Firefox 1440/en/paper with the default approved accent (`"accent": "default"` in the seeded display prefs). This follows the owner palette decision of 27 Nov: paper is purple/parchment/gold, night is dark gray/silver/purple, and there is no green. The earlier `teal` accent was replaced, and no assertion or test invariant changed. Labels come from the existing catalogs (Gast/Guest, Anmelden/Sign in, Konto/Account, `{total} Sessions gespielt`/`sessions played`, Charaktere/Characters, Atlas-Anfrage fehlgeschlagen…/Atlas request failed…) together with stable classes (`.vtt-account-*`, `#reviewOwnProfile`, `#atlasRoot [role=alert]`).

1. `test_rejected_memo_body_settles_to_fallback_without_unhandled_rejection` (on `/atlas` and on the `/conversations` control page)
   - **Fault:** an init script replaces `Response.prototype.json` only for `/api/dashboard/navigation` and rejects with a DOMException `AbortError`. The fetch itself is real and authorized.
   - **Asserts:**
     - the fault was hit exactly once (`jsonCalls == 1`) and the memo HTTP status was 200
     - there is no `unhandledrejection` and no `pageerror`
     - the existing fallback is shown: Guest, Sign in, `data-signed-out`, count and profile hidden
     - the URL is unchanged (no login redirect) and the auth cookie is still present
     - `/api/review-web/profile` returns 200
     - on Atlas, the world list loads and no alert appears
   - **Expected before the fix:** red in both engines (see `body-rejection-before.json`).
2. `test_successful_memo_and_own_profile_are_unchanged`
   - **Asserts:**
     - the username and "0 sessions played" are shown, and the profile button is visible
     - every memo response is 200
     - the profile dialog shows the username as title, the Characters label and three `0` counts
     - there are no errors
3. `test_active_atlas_failure_and_unrelated_errors_stay_visible`
   - **Setup:** the memo body fault is active, and a local route returns 500 `{}` for `/api/atlas/worlds`.
   - **Asserts:**
     - Atlas still shows the localized `role=alert` failure while the memo settles to Guest
     - an intentional `setTimeout` throw and an unhandled `Promise.reject` (both non-memo) appear as `pageerror`, and the rejection appears in `unhandledrejection`
   - **Teardown logic:** only those two named control messages are excluded. Any other error, including the memo fault, fails the test, so an intentional control error is not confused with an unexpected one.
4. `test_leaving_pending_memo_body_and_back_forward_have_no_uncaught_rejection`
   - **Setup:**
     - the `HoldNextMemoBody` WSGI wrapper lets the application build the real authorized memo
     - it then sends the headers and one whitespace chunk without `Content-Length`, and holds the original JSON until the test releases it
     - it is armed for the first memo after the dashboard has loaded
   - **Steps and asserts:**
     - Dashboard is clicked to Atlas; the body is held (status 200 seen, provisional Account text)
     - a real pointer click goes to conversations, which must load with a signed-in memo
     - then release and assert no `pageerror`
     - then go through compendium with Back, Back, Forward, Forward, Back, Back across conversations, Atlas and compendium; before each next step the URL, page landmark, visible ribbon and signed-in memo must be in place
     - finally no errors and the auth cookie is still present
   - **Expected:** Firefox is the deterministic regression for the `streamed-body-before.json` reproduction (red before the fix). Chromium is the control (expected green before and after).

Existing tests are not modified, skipped or weakened. `tests/test_feedback_navigation_browser.py` keeps all its assertions.

## Verification run

**None by this worker.** This worker can only read and write files: no commands, pytest, gauntlet, ruff, browser, git or network. Others have since reported two results: all 10 new browser cases passed on this worker, and the coordinator quick gauntlet was RED on `F811` 0→4 (see "Lint correction" above). I did not see either result myself. Nothing has been rerun since the lint correction. Codex must run:
- the quick gauntlet
- these tests with `--browser` in both engines, ideally several times, and once against the unpatched nav to confirm they are red before the fix
- the existing navigation browser tests
- the fresh full gauntlet on the final fingerprint before integration

## Lint correction (29 Nov, after coordinator quick gauntlet)

**What the coordinator saw (reported to this worker, not seen by it):** the quick gauntlet on the current coordinator ran correctly but came back RED. The cause was `F811` going from 0 to 4. `from tests.test_srd_sheet import site  # noqa: F401` imported the fixture without using it, and four test functions take a parameter named `site` that shadows that import. The `noqa: F401` only silenced the unused-import warning, not the redefinition warning. It was reported that all 10 new browser cases passed on this worker.

**Fix (test module only):**
- `from tests import test_srd_sheet as srd_sheet`
- a one-line comment saying the fixture is reused
- `site = srd_sheet.site`, a module-level binding that registers the existing fixture under its own name

The import is now used and the `noqa` is gone, with no new suppression. Pytest fixture lookup by name stays the same: the same `site` fixture function, scope and setup. Test names, parameters, fixtures, helpers and assertions are otherwise byte-identical. `vtt-main-nav.js` was not touched in this step.

**Not rerun:** after this correction I did not run ruff, pytest, the quick gauntlet or the browser cases, and I could not have (Read/Edit only). Pyflakes should not flag a parameter that shadows a plain module-level assignment, but this is my reading and has not been observed. Codex must rerun the quick gauntlet (expect `F811` back at 0) and the 10 browser cases on the coordinator before integration.

## Limitations and assumptions

- **Streaming assumption:** test 4 assumes the werkzeug threaded server (HTTP/1.1) streams a WSGI generator without `Content-Length` chunk by chunk. If it buffers instead, the test fails visibly ("memo body was not held" or the 200 wait); it does not pass falsely. I could not confirm this from the werkzeug source (outside the worktree).
- **Swapping `app.wsgi_app` on a live server:** the swap relies on `Flask.__call__` dispatching through `self.wsgi_app` on every request. It is restored in `finally`.
- **Release timeout:** a held memo stream releases after at most 30 s even if the test aborts.
- **Firefox before-red is not deterministic:** whether test 4 is red before the fix depends on Firefox rejecting the outgoing pending body, as shown in the proof. Chromium is not expected to reproduce it.
- **Driver navigation errors:** a Playwright driver error during `go_back`/`go_forward` (for example `NS_BINDING_ABORTED`) surfaces as a test exception, not as an application `pageerror`. Waiting for full loads should avoid it, and it must not be reclassified as an app rejection.
- **No explicit browser marker:** the file has no explicit `browser` marker. It relies on the coordinator's `tests/conftest.py` marking browser tests automatically (this older worker base has no `conftest.py`). Root should confirm that the file is selected only by `--browser`.
- **Rapid-history redirect is out of scope:** the separate redirect through `login.html` to the dashboard is not addressed and not claimed. If it occurs, test 4 should fail on the URL or memo check, and that finding stays open.
- **Historical sightings:** individual old FV03 sightings without stacks remain unattributed.

## Boundary compliance

- **Writes:** only the three allowed files. No changes to auth, book-scene, Atlas, compendium, creator, catalog, schema, dependencies, permissions or artwork.
- **Not done:** no source-text tests, no global error suppression, no timeout increases, no nested agents, no API or provider fallback.
- **Integration:** nothing copied to the coordinator, which stays frozen. Root integrates only the named nav line and the new test file after the baseline gauntlet ends.

## Acceptance checklist

- [x] `getMemo` awaits the JSON read inside its existing try/catch. Success, non-OK, 401 refresh, cache and null behavior are unchanged.
- [x] Browser tests written for:
  - [x] body rejection after a real authorized fetch
  - [x] fallback with authentication preserved
  - [x] successful memo and profile
  - [x] the Atlas error still visible
  - [x] non-memo errors not suppressed
  - [x] pending streamed body during pointer navigation
  - [x] Back/Forward
- [ ] The tests were executed (not run by this worker)
- [ ] Quick and full gauntlet green on the final fingerprint
- [ ] Root integration into the coordinator source, then commit, push, deploy and live acceptance (Codex)


## Coordinator verification · 30 November 2026

The worker account above is historical. The reviewed one-line await and new browser file
are now on the current coordinator based on010a867ce, preserving the later creator click,
seat order, phone width and night palette deliveries. The focused quick gauntlet passed
59 auth cases and10 memo browser cases on final fingerprint506877f3fac1d91072250ac84dd336e473d4900a422223700449995b180c8574;
the existing3 navigation cases also passed alongside the new10 in earlier current-source
verification. Four controlled body-rejection cases were red before. See
[release gates](proofs/fv03-navigation-errors-2026-11-29/release-gates.json).

The default-base full gauntlet completed green at30Nov05:28:47UTC on that exact frozen
fingerprint:1915 unit passed/43 approved known failed/3 skipped;435 PostgreSQL passed/12
approved known failed; lint ratchet green on53 changed Python files. All55 approved known
failures executed and the known list is unchanged. This is not a full browser-suite claim.
The earlier T25 concurrency failure passed unchanged in isolation and in this full run;
its historical cause remains unconfirmed and no correction is claimed. The source-only
queue investigation remains an FV18 follow-up.

The auth-test clock correction is test-only, with all13 original malformed cases preserved
and exact refusal reasons added; production auth is unchanged. Commit, push, guarded
nav-only image overlay, readable database archive and normal live acceptance follow this
verified state. At this paragraph's writing, live still641ff6419/image29a5a17fd569 and no
new synthetic accounts have been created. The whole FV03/FV18 packets remain open.
