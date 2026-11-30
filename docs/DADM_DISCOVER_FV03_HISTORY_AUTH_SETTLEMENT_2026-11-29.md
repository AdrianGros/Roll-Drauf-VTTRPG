# DAD-M Discover · FV03 rapid-history login redirect (auth/bootstrap settlement)

Phase: Discover only. Task: FV03, separate rapid-history finding. Source: `010a867ce` (frozen), branch `fix/full-version-continue-20261129`. Read-only: nothing was run (no commands, tests, browser, git, network or live access). The only file written is this report. This is not a reproduction, not a design and not a fix.

Inputs read:
- [handoff](CLAUDE_HANDOFF_FV03_HISTORY_AUTH_DISCOVERY_2026-11-29.md)
- [Firefox source discovery](DADM_DISCOVER_FV03_FIREFOX_NAVIGATION_2026-11-29.md), whose H3 is the precursor of this finding
- [memo-body Apply](DADM_APPLY_FV03_MEMO_RESPONSE_ERRORS_2026-11-29.md)
- the sanitized proofs [rapid-history-before.json](proofs/fv03-navigation-errors-2026-11-29/rapid-history-before.json) and [discovery-review.json](proofs/fv03-navigation-errors-2026-11-29/discovery-review.json)
- AGENTS.md, CLAUDE.md, GAUNTLET.md and the Discover card

## Out of scope

- **Memo await patch.** The `getMemo` await patch (`vtt-main-nav.js:64-81`) is designed separately. It is not touched, duplicated or broadened here. The memo request is used below only as a timing witness.

## Input summary: what the proof shows

[rapid-history-before.json](proofs/fv03-navigation-errors-2026-11-29/rapid-history-before.json): Firefox, 390 px, EN, `status: harness_incomplete`, `page_errors: []`.

| # | Document | Phase | Memo request events (`at` = ms) |
|---|---|---|---|
| 1 | `/dashboard` | initial | start 4325 → headers 7643 (200) → body complete 7659 |
| 2 | `/conversations` | nav | start 2717 → headers 2995 → complete 3065 |
| 3 | `/dashboard` (Back) | back | **start 876, no headers ever logged** |
| 3 | same document | forward | **fetch-rejected 2480: `TypeError: NetworkError when attempting to fetch resource.`** |
| 4 | `/dashboard` (new document) | forward | start 1592 → headers 2081 → complete 2086 |

- Driver: `Page.go_forward: NS_BINDING_ABORTED` while it waited for the `commit` of the Forward navigation.
- Playwright then timed out waiting for `**/conversations*`. Its navigation log reads: `login.html` → `dashboard` → `dashboard`.

Direct facts from the proof:
- **F1.** The Forward navigation never committed to `/conversations`. The incoming route's document never ran, so `private-conversations.js` code cannot have caused the hop.
- **F2.** Back put the browser on a dashboard document (row 3) whose memo request stayed without headers for at least 1.6 s. The two earlier memo requests took 0.3 s (conversations) and 3.3 s (first dashboard) to receive headers, so the local server was slow.
- **F3.** That outgoing dashboard document was still running script when its in-flight `fetch` rejected with a `TypeError` NetworkError. The probe logged the rejection from inside that document, labelled with the Forward phase. So in Firefox, a request belonging to the outgoing document was cancelled while that document could still react to the result.
- **F4.** Row 4 is a new dashboard document, since its clock restarts. Its memo request succeeded, which fits the account still being signed in on return (discovery-review: "Auth remained available on return").
- **Limit.** The `at` values are per-document clocks (`performance.now`-like), so ordering between documents is inferred, not measured.
- **Limit.** Only the memo request was instrumented. The proof has no auth-check, refresh, content or snapshot request events, no console log and no initiator for the `login.html` navigation.
- **Limit.** No session expiry was established.

## Current state: direct facts from source

### Every client path to `/login.html` reachable from a dashboard document

| Path | Source | Trigger | Abort/cancel aware? |
|---|---|---|---|
| P1 `requireAuth` | `auth.js:57-69` | `getCurrentUser()` null → `refreshAccessToken()` false → `location.href = redirectTo` | No |
| P1a `getCurrentUser` | `auth.js:42-55` | returns `null` for non-OK **and** any thrown error (fetch rejection, body rejection). Logs `console.error('Failed to check auth state:', …)` | No (folds cancellation into "signed out") |
| P1b `refreshAccessToken` | `auth.js:85-97` | returns `false` for non-OK **and** any thrown error. Logs `console.error('Failed to refresh token:', …)` | No |
| P2 bootstrap catch | `book-scene.js:2696-2698` | any throw inside the `try` (:2670-2695) → `console.error('Failed to bootstrap dashboard scene:', …)` → `location.href = loginPath` | No (every error becomes a login redirect) |
| P3 `makeAuthRequest` 401 | `auth.js:164-170` | **genuine** 401 response, then refresh false (P1b, including a cancelled refresh) → `location.href = '/login.html'` | No |
| P4 missing BookScene | `dashboard.html:62-63` | `book-scene.js` failed to define `BookScene` | n/a (load failure only) |
| (excluded) | `vtt-main-nav.js:294` | click on signed-out account button only | n/a |
| (excluded) | `book-scene.js:1991`, `auth.js:116` | logout click only | n/a |

None of `auth.js`, `book-scene.js`'s bootstrap or `dashboard.html` registers a `pagehide` or unload flag, passes an `AbortSignal`, or checks whether the document is still active before navigating. The only lifecycle hook in `book-scene.js` is `pageshow` with `persisted` → `reload` (`:2902-2904`).

### What `bootstrapProtectedRoute` awaits (dashboard)

`dashboard.html:61-76` → `BookScene.bootstrapProtectedRoute({routeKey:'dashboard', snapshotLoader: loadDashboardSnapshot})`, started on `DOMContentLoaded`. The memo request starts at the same time from `vtt-main-nav.js:348`.

1. `Promise.all([auth.requireAuth(loginPath), this.loadPageContent(routeKey)])` (`book-scene.js:2679-2682`).
   - `loadPageContent` (`:2007-2024`) uses `Promise.allSettled`. `_fetchContentMap` (`:2026-2038`) catches everything, returns `{}` and logs `console.warn('Failed to load page content …')`. It can neither reject nor redirect.
   - `requireAuth` can redirect (P1) and returns `null`. The bootstrap then returns `false` (`:2683-2685`), so this path **does not** go through the P2 catch.
2. `loadDashboardSnapshot(user)` (`:2453-2468`).
   - It wraps `makeAuthRequest('/api/dashboard/home')` in try/catch and logs `console.warn('Failed to load dashboard home snapshot …')`. On failure it falls back to `loadSceneSnapshot` (`:2407-2451`), which uses `Promise.allSettled` over five `makeAuthRequest` calls.
   - A cancelled `fetch` here therefore yields empty data, not a redirect.
   - Exception: P3 applies if any of these requests receives a real 401.
   - `makeAuthRequest` returns `response.json()` un-awaited at `auth.js:196`. Every caller here awaits it inside a try/allSettled, so no escape.
3. `bootstrapRoute(routeKey, user)` renders synchronously and calls `history.replaceState` (`:2600`). A throw here or in `consumeBookEntryBoundary` (`:2706-2718`) reaches P2.

So on a cancelled outgoing dashboard request:
- **only P1** (auth check pending at cancellation) is a direct, error-free path to `/login.html`
- **P2** needs an unexpected throw
- **P3** needs a genuine 401

### `login.html` returns an authenticated user to the dashboard

`login.html:704-711`: `Auth.getCurrentUser()` → if a user is returned, `window.location.replace(loginReturnPath())`. Without `?next=`, that is `/dashboard` (`:671-686`). `replace` overwrites the `login.html` history entry.

This matches the proof's `login.html → dashboard`. The second `dashboard` log line fits the same-document `history.replaceState` at `book-scene.js:2600`, which Playwright reports as a navigation. That is inferred, not proven.

### Incoming conversations route boot (for completeness)

- `conversations.html:24-27` loads `auth.js`, nav scripts and the module `private-conversations.js`.
- Its boot (`private-conversations.js:206-222`) calls `requireAuth('/login.html')` unguarded, the same P1 class.
- Its own requests use `AbortController`s, version counters and an `AbortError` skip (`:56-61,81-88,149-153,187-196`).
- Not involved in this trace (F1). It is the same exposure if a conversations document is the outgoing one.

### Server side

- `/conversations` and `/dashboard` are served as templates by `serve_static` (`vtt/__init__.py:346-374`).
- Unknown paths are served `login.html` **content** under the original URL, not redirected.
- Only `/` issues a redirect to `/login.html` (`:329-332`).
- A URL change to `/login.html` therefore needs a client navigation. The server cannot produce the observed `login.html` URL from a `/conversations` request.

### Same unguarded `requireAuth` → `/login.html` pattern elsewhere (exposure inventory, not this trace)

- `atlas.js:5`
- `compendium-character.js:72`
- `private-conversations.js:208`
- `play-ui.js:147`
- `srd-creator.js:827`
- `srd-party-ui.js:424`
- `character-sheet.html:2259`
- `research-survey.html:87`
- `mapmaker/js/atlas-bridge.js:9`
- `bootstrapProtectedRoute` callers in `campaigns.html:1453`, `characters.html:658` and `character-sheet.html:1301`, plus their own fallbacks at `campaigns.html:1449,3991`, `characters.html:632,654,673` and `character-sheet.html:1250,1290,1638`

## Hypotheses (not proven)

- **H1 (primary, Medium).** The outgoing dashboard document redirected itself through P1, which overrode the pending Forward traversal.
  1. Back created dashboard document 3, which started `requireAuth` and the memo on DOMContentLoaded. The server was slow, so the `/api/auth/check` request was plausibly still pending, like the memo (F2).
  2. Forward began. Firefox cancelled document 3's in-flight requests while document 3 still ran script (F3, shown for the memo).
  3. `getCurrentUser` caught the TypeError and returned `null`.
  4. `refreshAccessToken` then failed: either its fetch was also cancelled or rejected, or it got a non-OK response. Note that `tests/test_feedback_navigation_browser.py:23-24` sets only `access_token_cookie` and no refresh cookie. If the probe uses the same setup, a refresh can never succeed. Not verified for the probe.
  5. `requireAuth` set `location.href = '/login.html'` (`auth.js:66`). This new navigation from the still-active document replaced the in-progress history traversal, so `go_forward` reported `NS_BINDING_ABORTED`.
  6. `login.html` found the still-valid session and `replace`d itself with `/dashboard`.

  This is a stale outgoing result being treated as a genuine unauthorized result. It explains the missing pageerror, since every step is caught, and why authentication survived.

  Unverified assumptions:
  - The auth check was pending at Forward. It was not instrumented.
  - Firefox cancels a document's requests when a traversal starts but before unload, and lets that document's own `location.href` win over the traversal.
  - Chromium behaves differently. No Chromium rapid-history run is in the proof.
- **H2 (Low).** P2: an unexpected throw after `requireAuth` resolved, for example during render on a document being left. This would show `Failed to bootstrap dashboard scene:` in the console. No source path is known to throw on cancellation, because content and snapshot loaders swallow request failures.
- **H3 (Low).** P3: a genuine 401 from `/api/dashboard/home` or a scene request, then a cancelled or failed refresh. This needs the access cookie to be rejected while F4 shows the session working shortly after. No expiry is established, so this is unlikely but not excluded.
- **H4 (Low).** The proof's order is misread. Clocks are per-document, so the `login.html` hop might have started from something other than Forward, for example a late redirect from an earlier document. The trace cannot exclude this.
- **Not supported:** the incoming conversations route (F1), a server redirect, or a real session expiry.

## Active-page genuine failure vs stale outgoing result (current source)

| Outcome | `getCurrentUser` | `refreshAccessToken` | Result in `requireAuth` |
|---|---|---|---|
| 401 or non-OK from `/api/auth/check` (genuinely signed out) | `null` | non-OK → `false` | redirect (correct on active page) |
| Network error on an **active** page (offline, server down) | `null` (thrown) | `false` (thrown) | redirect (existing policy: looks like being signed out) |
| Request cancelled because **this document is being left** | `null` (thrown) | `false` (thrown or not started meaningfully) | redirect (stale; can override the user's navigation) |
| OK, no `user` in body | `null` | depends | redirect |

The source cannot tell rows 2 and 3 apart today. There is no document-lifecycle signal, and `TypeError` NetworkError is the same error class for offline and cancelled. Firefox does not raise `AbortError` for this cancellation; the proof shows a `TypeError`. **A name-based `AbortError` filter would not even catch this case**, and a `TypeError` filter would hide genuine offline failures.

## Existing tests

- `tests/test_feedback_navigation_browser.py:11-61`: Dashboard → conversations/atlas/compendium → `go_back()`. Back only, no Forward and no rapid sequence. It waits for URL and ribbon, not for auth settlement. Access cookie only, no refresh cookie. It asserts no pageerror and records URLs, so it would not notice a login hop that ends on the expected URL.
- `tests/test_auth_lifetime_browser.py`: real login, cookie paths, CSRF refresh, password change. No navigation or cancellation.
- `tests/test_core_book_runtime_routes.py:43,67,78`: static assertions that templates call `BookScene.bootstrapProtectedRoute({` and that `/login.html` is served.
- `tests/test_public_surface_and_playtable_contract.py:38,45`: server redirect of `/` and the `login.html` fallback.
- `tests/test_login_invite_return.py`: `login.html` `?next=` handling, which covers the return leg of H1.
- **Not covered by any test:**
  - `requireAuth` or `bootstrapProtectedRoute` with a rejected or cancelled request
  - Forward navigation
  - a pending auth check while leaving
  - an assertion that no `login.html` navigation happens during authenticated history traversal
- Browser tests run only with `--browser` (GAUNTLET.md §4). The running full baseline gauntlet does not exercise this.

## Risks (severity)

- **Medium, user impact.** With a slow server and a quick Back/Forward, a signed-in user's Forward can land on the dashboard via the login page instead of the requested route. No data loss and no logout: the session survives. The visible symptom is "wrong page, login flash". This assumes H1 holds in normal Firefox use and not only under Playwright.
- **Medium, false-fix risk.**
  - The memo await patch will not affect this, because `getMemo` already catches `TypeError`.
  - Suppressing `AbortError` would not match the Firefox `TypeError`.
  - Timeouts or delays would only move the race.
  - A fix in `private-conversations.js` targets a document that never ran.
- **Medium, security and authority.** A genuine 401 or signed-out state on an active page must still reach `/login.html`. The existing redirect on active-page network failure (row 2) is a product policy, and changing it is a design decision. Any guard must not let a protected page render as authenticated without a confirmed user. Auth stays server-enforced: `requireAuth` only decides navigation, and data endpoints still return 401 or 403.
- **Medium, blast radius.** `requireAuth` and `bootstrapProtectedRoute` are shared by around 15 entry points, including `play-ui.js:147` (table). A change there must preserve:
  - explicit Player/DM server contexts (`ensureTableContext`, `makeAuthRequest` context headers, `auth.js:119-275`)
  - no client role fallback
- **Low, diagnosis.** H1 rests on one incomplete run. The memo shows a cancellation window, not that the auth check was in it.
- **Low.** P3 (`makeAuthRequest` 401 → refresh cancelled → login) has the same stale-refresh conflation even after a real 401.

## Constraints for a later Apply

- Distinguish "this document is being left or was left" from a genuine failure on the active page. Do not use error names or blanket suppression, no global `unhandledrejection` or `error` handler, no generic delays or timeout increases.
- Keep these behaviours unchanged:
  - genuine 401 or signed-out on an active page redirects to `/login.html`
  - `login.html`'s authenticated return and the `?next=` validation (`login.html:671-711`)
  - logout (`auth.js:99-117`)
- Do not change:
  - the `getMemo` await patch scope
  - the seat or table-context logic (`auth.js:199-275`), the creator click timing, the table seat order, the phone-width and night-book fixes, or the palettes
- Auth remains server-authoritative, with no client role or authentication fallback.

## Smallest factual boundary for Apply

- **Primary:**
  - `vtt/static/js/auth.js` `requireAuth` / `getCurrentUser` / `refreshAccessToken` (`:42-97`) as the P1 decision point
  - `vtt/static/js/book-scene.js` `bootstrapProtectedRoute` catch (`:2696-2699`) as P2
- **Secondary, only if the evidence below implicates it:** `auth.js:164-170` (P3).
- **Excluded on current evidence:**
  - `private-conversations.js`
  - `vtt-main-nav.js` (separate patch)
  - `login.html`
  - server routes
  - per-template fallbacks
- Whether the guard sits in the shared helper or at callers, and whether the other `requireAuth` callers adopt it, is an Apply decision. It must account for the inventory above.
- **Tests:** a new focused Firefox and Chromium browser test (rapid Back→Forward with a pending auth check). Existing tests stay unweakened, per GAUNTLET rules.

## Evidence needed to confirm or refute H1 (for root/Codex; read/execute, no code change)

1. **Instrument every request the outgoing dashboard makes**, not just the memo:
   - Requests: `/api/auth/check`, `/api/auth/refresh`, `/api/content/*`, `/api/dashboard/home`
   - For each: document URL, start, headers or status, and rejection name and message
   - Use **one shared clock**, for example `Date.now()` or test-side monotonic time, across all documents and driver events
2. **Console capture** with that document URL. The three P1/P2 console strings separate H1 from H2:
   - `Failed to check auth state:`
   - `Failed to refresh token:`
   - `Failed to bootstrap dashboard scene:`
3. **Initiator of the `/login.html` request**: Playwright `request` with `frame`, `is_navigation_request()` and `Referer` header, or a server access log line. A `Referer: …/dashboard` with an aborted Forward supports H1.
4. **The probe's cookie setup**: was a refresh cookie present? If not, refresh can never succeed, and that is a harness factor to state.
5. **Deterministic discrimination.** Hold only `/api/auth/check` pending; a whole-response delay is enough here, because the P1 path is triggered by a fetch rejection. Then Back→Forward. Run the control with the auth check completed before Forward.
   - H1 predicts a login hop only in the pending case.
   - Repeat in Chromium.
   - Repeat with the memo request held instead of auth: H1 predicts no hop.
6. **Exact time of Forward relative to document 3's auth settlement**, to rule out H4.

## Open questions

1. Does Firefox cancel the outgoing document's fetches at traversal start and let that document's `location.href` supersede the traversal? Official or upstream confirmation needs network access, which this phase did not have.
2. Does this occur for ordinary users, or only under Playwright's tight Back/Forward timing on a slow local server?
3. Owner/product: on an *active* page, should a network failure (not a 401) keep redirecting to login? This is the existing behaviour and must be decided explicitly in Apply, not changed silently.

## Next step

Collect the evidence in §Evidence (items 1–5) on the frozen source. If H1 is confirmed, open a bounded Apply for the primary boundary above. Until then, the rapid-history login hop stays an open FV03 finding, separate from the memo body patch.
