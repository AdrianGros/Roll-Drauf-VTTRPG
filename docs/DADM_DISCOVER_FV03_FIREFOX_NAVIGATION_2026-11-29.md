# DAD-M Discover · FV03 Firefox Back/Forward "The operation was aborted."

Phase: Discover only. Task: FV03, remaining Firefox navigation error. Source: `010a867ce` (application source `641ff6419`), branch `fix/full-version-continue-20261129`. Read-only: nothing was run (no commands, tests or browser), and no code, test, catalog, git, schema, live or network access. This is not a reproduction and not a fix.

## Input summary

- Observation ([FV03 book-width Monitor](DADM_DEPLOY_MONITOR_FV03_BOOK_WIDTH_2026-11-27.md):51): Firefox Back/Forward from Atlas and the compendium reports an uncaught "The operation was aborted." No stack, URL or causal trace is committed.
- Earlier sightings of the same symptom:
  - [DADM_DEPLOY_CODEX_TAKEOVER_2026-11-12.md](DADM_DEPLOY_CODEX_TAKEOVER_2026-11-12.md):74 says "operation was aborted" pageerror without a stack, Low, Firefox. It was not reproduced at :85, and was rechecked live without pageerrors in [DADM_DISCOVER_CODEX_C10_LOCALIZATION_2026-11-12.md](DADM_DISCOVER_CODEX_C10_LOCALIZATION_2026-11-12.md):5.
  - [feedback-harness verification.json](proofs/feedback-harness-2026-11-23/verification.json):40-53,88: `tests/test_feedback_navigation_browser.py::test_closed_navigation_group_and_direct_pages[firefox-1440-en-paper]` failed once, with one Firefox navigation AbortError, then passed on a targeted rerun. The logs are `/tmp/vtt-feedback-nav-fixed-20261123.log` (failed) and `…-nav-firefox-…` (passed). They are outside the repository and were not read.
- The Back/Forward probe script described in the FV03 Monitor is not committed. `docs/proofs/fv03-book-width-2026-11-27/live-journey.py` only uses `goto` and has no Back/Forward.

## Current state: direct facts from source

### Page-level code (Atlas, compendium): every path found has a handler

| Path | Source | Abort/rejection handling |
|---|---|---|
| Atlas boot | `vtt/static/js/atlas.js:4-27,29` | `boot().catch` ignores only `AbortError` and shows other errors as `role=alert` |
| Atlas pagehide/pageshow | `atlas.js:28` | pagehide: `controller.abort()`, `cleanup?.()`, clear root. pageshow with `persisted`: reload |
| Campaign options | `atlas.js:19` / `review-domain.js:186-189` | `.catch` disables the select. No signal is passed |
| List paging | `atlas.js:26` | `.catch` shows the error message. `AbortError` is not filtered (possible text on an unloading page, never uncaught) |
| Create/import | `atlas.js:21,23` | try/catch |
| Reader | `atlas-reader.js:34-48` | own controller, `AbortError` ignored at :42, pagehide `leave` at :46 |
| Author | `atlas-author.js:9-11,35-37,87-89` | `run()` and `mountWorldLinks(...).catch` ignore `AbortError`. `destroy()` aborts on pagehide |
| World links | `review-domain.js:147-184` | awaited inside `boot()` (Reader) or `.catch` (Author). `signal.aborted` guards at :153,:172 |
| `review-domain` request | `review-domain.js:9-19` | body read uses `response.json().catch(() => ({}))` (:14), so a body abort there is swallowed, not uncaught |
| Compendium init/type/load/detail/popstate | `regelwerk-compendium.js:403,521,551-556,571-597,607-629,661,667,670-675` | every entry has `.catch(showError)` or try/catch. Fetches carry **no** AbortSignal |
| Catalog action | `compendium-character.js:45-70,100-101` | try/catch, pagehide `hide` |

The handoff's starting probes are confirmed: neither page's top-level path is missing a catch.

### Shared scripts loaded by both pages

Both pages load `auth.js`, `creation-engine-nav.js`, `regelwerk-navigation.js`, `vtt-main-nav.js`, `document-book-frame.js`, `ui-catalog.js` and `display-preferences.js` (`vtt/templates/atlas.html:3,13`, `regelwerk-compendium.html:5-6,101-106`).

- `regelwerk-navigation.js:10-12` and `display-preferences.js:116-125,238` use `.then(r => r.json()).catch(...)`, so body rejections are caught.
- `creation-engine-nav.js:11-18,20-31`: `fetchCapabilities` returns `response.json()` without a try, but the caller `await`s it inside `try` (:24), so it is caught.
- `auth.js:42-55,85-97`: `getCurrentUser` and `refreshAccessToken` catch everything and return `null`/`false`.
- **`vtt-main-nav.js:64-81` (`getMemo`)** looks like the one gap:

  ```js
  memoPromise = (async () => { try { …; return response.ok ? response.json() : null; } catch (_) { return null; } })();
  ```

  `return promise` inside `try` without `await` does not route that promise's rejection to the `catch` (standard async-function semantics). If the body read of `/api/dashboard/navigation` rejects, `memoPromise` rejects.
- The consumer `buildAccount` awaits it at `vtt-main-nav.js:304`, and `scan()` calls `buildAccount(nav)` at :328 without `.catch`. That rejection would surface as an **unhandled promise rejection** on every page with a `.book-dashboard-ribbon` / `.vtt-map-nav`. Twelve templates load `vtt-main-nav.js`, including atlas, compendium, characters, campaigns, conversations and dashboard.
- `getMemo` is the only `return response.ok ? response.json()` inside a `try` with no outer awaited `try` (grep over `vtt/static/js`: only `creation-engine-nav.js:17`, which is safe as shown above, and `vtt-main-nav.js:74`).

### Navigation and bfcache lifecycle inventory

- pagehide: `atlas.js:28`, `atlas-reader.js:46`, `atlas-author.js:89`, `review-domain.js:200,251`, `compendium-character.js:101`.
- pageshow: `atlas.js:28` (reload if persisted), `document-book-frame.js:232` (re-render).
- popstate: `regelwerk-compendium.js:551`, `vtt-main-nav.js:350`.
- beforeunload: only `atlas-author.js:89`, and only while there are unsaved edits.
- `vtt-main-nav.js`, `creation-engine-nav.js`, `regelwerk-navigation.js`, `auth.js` and `compendium-character.js` have no pagehide/abort handling and pass no AbortSignal.

## Hypotheses (not proven)

- **H1 (primary, Medium confidence).** Firefox's AbortError message is "The operation was aborted." Leaving the document while the body of `/api/dashboard/navigation` is still being read rejects `response.json()` → `memoPromise` rejects → `buildAccount` (`vtt-main-nav.js:304,328`) is an unhandled rejection → Playwright `pageerror`.
  - This would explain why there is no stack and why it is intermittent: it needs headers received but body pending at the moment of navigation.
  - It would explain why Chromium is clean, assuming Chromium does not settle fetches of a discarded document.
  - It is independent of `atlas.js`'s own controller.
  - Assumption not verified here (network was not allowed): Firefox rejects in-flight fetch/body reads of a document being unloaded with that message, and Chromium does not.
- **Why only Atlas and compendium?** The source does not answer this. H1 predicts the same symptom on any page with the shared ribbon. A test-timing explanation is plausible: `test_feedback_navigation_browser.py:52-58` calls `go_back()` as soon as the URL and ribbon count match, without waiting for network idle, so the account memo can still be loading. Conversations is in the same loop, and no conversations sighting is recorded. This is open.
- **H2 (Low).** An unidentified source outside the inventoried paths, for example the browser's own rejection of a module `import()` (`atlas.js:10-11`) during unload. `boot().catch` would catch that, so it is unlikely. Not excluded without a stack.
- **H3 (Low, separate from the error, not observed).** `auth.js:57-69`: if both auth fetches are aborted by unload in Firefox, `requireAuth` treats it as signed out and sets `location.href='/login.html'` on the unloading Atlas page. There is no evidence that this has an effect. It is recorded because it is the same class of "abort read as a real result".

## Existing test coverage

- `tests/test_feedback_navigation_browser.py:11-61`: Firefox 1440 EN paper and Chromium 390 DE night. Dashboard → conversations/atlas/compendium → `go_back()`, `assert not errors` with message, stack and **URL** captured (:29-31). Back only, no Forward. It is the right detector, but intermittent.
- `:64-95`: Contents links with Back, Chromium only, no pageerror capture.
- `tests/test_catalog_actions_browser.py:54`: Back then compendium, not error-focused.
- No test covers `getMemo`/`buildAccount` rejection, an aborted body read, or Forward navigation. There is no static or unit check for the `return`-without-`await` pattern.
- `tests/conftest.py:3-46` marks these tests `browser`, and [GAUNTLET.md](GAUNTLET.md) §4 runs them only with `--browser`. **The concurrent full gauntlet does not exercise this symptom.** A green full run says nothing about FV03 Firefox.
- None of these tests are in `tools/gauntlet/known_failures.txt` (grep found no match).

## Risks (severity)

- **Low, user impact:** console and pageerror noise on a page that is already leaving. No data, permission or rendering effect has been shown. The memo is display only (name, avatar, session count).
- **Medium, verification reliability:** intermittent red in Firefox browser runs and live probes (three sightings since 12 Nov). It can mask or be confused with real failures.
- **Medium, false-fix risk:** a fix inside `atlas.js` or the compendium would not touch H1 and could look "fixed" by chance, since the symptom is intermittent. A blanket `AbortError`/`unhandledrejection` suppression would also hide real active-page failures. Both the handoff and the 12 Nov notes reject that approach.
- **Low, existing behaviour to keep in mind:** `getMemo` maps any fetch failure to `null`, and `buildAccount` (:306-311) then shows "Gast"/"Anmelden". On an *active* page a network error already looks like being signed out. A later Apply should not extend this to hide an abort on a live page, and should decide explicitly how an abort differs from a real failure.

## Constraints a later Apply must keep

- A legitimate failure on a page that is still active must stay visible:
  - Atlas `role=alert` (`atlas.js:29`)
  - Reader "Verbindung unterbrochen" and denied state (`atlas-reader.js:37,42`)
  - Author status (`atlas-author.js:11`)
  - compendium `showError` (`regelwerk-compendium.js:678-684`)
- Ignore an abort only where the code itself started it (own controller or unloading document), not by error name across the board.
- Role and data boundaries are unaffected and must stay server-enforced:
  - Atlas Reader/Author selection comes from the server `context.role` (`atlas.js:8-11`), and the Reader imports no author code (`atlas-reader.js:1`).
  - The memo carries no authority.
  - Changes in this area must not add client-side role fallbacks.
- Do not repeat or undo the creator click timing, table seat, phone-width or night-book deliveries. Do not change the paper/night palettes.

## Smallest factual boundary for Apply

- **Primary:** `vtt/static/js/vtt-main-nav.js` `getMemo` (:64-81) and its floating consumer `buildAccount`/`scan` (:276-322, :328).
- **Secondary, only if the evidence below points there:** `atlas.js:26` (the paging message does not filter `AbortError`) and `auth.js:57-69` (H3).
- `regelwerk-compendium.js` and the Atlas modules show no uncaught path and need no change on current evidence.
- Test boundary: `tests/test_feedback_navigation_browser.py` (add Forward and deterministic timing). Test changes follow GAUNTLET rules: no weakening.

## Open questions and blockers

1. What is the exact `url` and `stack` of the 23 Nov failure? The test records both. The log `/tmp/vtt-feedback-nav-fixed-20261123.log` is outside the repository and this phase may not read it.
2. Where is the FV03 Back/Forward probe and its output? It is not committed. Did its error occur after Back or after Forward, and on which outgoing page URL?
3. Does the error also occur when leaving conversations, characters or campaigns under the same timing? H1 predicts yes.
4. Firefox and Chromium fetch-abort-on-unload behaviour needs confirming from official sources (needs network, not allowed here).

## Next evidence step (for Codex, read/execute, no code change)

1. Read the 23 Nov failed log for the recorded `url`/`stack`, and locate the FV03 probe output.
2. Run `test_feedback_navigation_browser.py` repeatedly in Firefox with an init script that records `unhandledrejection` events (`reason.name`, `reason.message`, `location.href`, timestamp) and the outgoing page's in-flight requests.
3. Discriminate H1 deterministically: make `/api/dashboard/navigation` send its headers but hold the body (for example a slow-body test server; a Playwright `route` delay holds the whole response and would only exercise the already-caught `fetch()` rejection), then go Back/Forward from Atlas, the compendium **and** a control page (conversations). If H1 holds, the rejection appears on every page that loads the ribbon and comes from the memo request, and none appears with the memo request completed first.
4. Then open a bounded Apply for the primary boundary above. Until then FV03 Firefox stays open.
