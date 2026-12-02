# Apply FV11 (revised): honest catalog filters, personal sets and hidden assets

Phase: **Apply, revised design for Codex review**. Task: FV11. Date: 2026-12-02. Profile: `fast`
runtime cards plus the Apply card.

Status: **not approved**. This document is the design proposal of record for FV11. It replaces the
draft's design where they differ. Inputs stay unchanged and are not overwritten:
- `docs/DADM_APPLY_FV11_CATALOG_SETS_DRAFT_2026-12-02.md` (the draft);
- `docs/DADM_APPLY_FV11_CATALOG_SETS_COORDINATOR_REVIEW_2026-12-02.md` (the review, findings 1–5).

**Scope of this pass**
- This file is the only write. No runtime source, test, catalog, config, migration, register or
  existing document was changed.
- No command, test, git, browser, network, database, production or agent use took place.
- No image, art or raster file was opened. The evidence is source, metadata and docs, read with
  file tools.
- Codex owns approval, implementation, all testing, the full gauntlet, integration and live
  delivery. The existing subscription only.

**Evidence base**
- Worktree `fix/fv09-optional-undo-20261130`, HEAD `446f81909`, with uncommitted FV09/FV12/FV01
  edits in shared Mapmaker files (`ui.js`, `index.html`, `app.js` and others).
- Line numbers refer to this working copy. Re-anchor them by symbol on the integration base.
- The FV16 own-image fields (`origin`, `rightsConfirmed`) are not in this worktree's
  `document.js`. The FV16 declaration candidate was not available to read.

---

## 0. Review findings and how they are resolved

| # | Sev. | Finding | Resolution | Where |
| --- | --- | --- | --- | --- |
| 1 | Medium | The Atlas exclusion was justified by the world ID. | **Resolved.** The Atlas editor mounts the personal layer. Its scope is a separate user preference scope, built from the `Auth.requireAuth` user that `AtlasLibrary.initialize` already confirms (`atlas-bridge.js:9`). It is never `AtlasLibrary.accountId` (the world, `:16`). No drafts, no permission inference. Atlas acceptance B15a–B15f is added. | D6, §6.3, §11 |
| 2 | Medium | Own-image absence changes saved meaning. | **Not accepted as drafted. Slice C is retained and blocked.** The revised proposal is an R0 capability token with an explicit marker value. Absence and `null` keep today's meaning. §7 gives the full old/new matrix for reads and writes, the R0/FV10/FV16 interactions, and gates. Existing tests stay authoritative and unchanged until Codex approves. | D8, §7 |
| 3 | Medium | Persistence budgets used inconsistent units and too weak read bounds. | **Resolved.** One unit is used everywhere: UTF-16 code units (JS `string.length`). The bound is 131,072, and the computed worst-case valid record is 121,816. The raw length is checked before `JSON.parse`, and traversal is bounded. Unknown, newer, corrupt and oversized records are protected. An over-limit write makes no `setItem` call. The explicit reset names its scope and refuses when the record changed after it was shown. | D10, §6.4 |
| 4 | Medium | The account lifecycle must also cover local-only actions. | **Resolved within existing auth seams.** Identity sources, confirmation at action time with a freshness rule, invalidation epochs, a synchronous cookie pre-check, rules for late responses, fail-closed mutations, no guest fallback and a request budget are all defined. There is no new endpoint and no change to `auth.js` or the server. | D9, §6.2 |
| 5 | Low | Concurrent edits are last-writer-wins. | **Stated as actual behavior.** There is no compare-and-set. A deterministic two-tab case and a storage-event refresh are specified. New-ID eligibility is separated from retention of stored IDs, and unrelated mutations keep unavailable IDs. | D11, §6.5, §6.6 |

The positive A/B invariants that the review supports are kept unchanged:
- the authored-metadata audit and honest unknowns;
- unchanged resolvers, validation and credits;
- per-account browser-local preferences.

---

## 1. Input summary (facts carried over)

- **Packet** (`docs/plans/VTT_NEXT_FULL_VERSION_2026-11-23.json:385-405`, `.md:232-248`). It
  requires:
  - an audit before any trait is assigned, keeping the delivered unknown bucket, counts and reset;
  - personal hides and named sets with a defined scope and persistence;
  - stable project asset IDs;
  - art only for demonstrated gaps;
  - a check of the clipped tree against its exact source and crop.

  It also names one input: "choose account or local persistence".
- **Catalog facts** (coordinator, metadata-only parse):
  - 31 packs, 91,060 rows and 91,060 distinct IDs;
  - 83,424 rows have `pixelArt:true`, and 6 built-ins exist;
  - no per-entry `style`, `perspective`, `category`, `tags`, `intendedUse` or `resolution` key;
  - `group` is the authored category, and `pixelArt` is a render hint;
  - `false` or absent does not mean painted;
  - dimensions and grid are source metadata, not a resolution class.
- **Resolution and listing:**
  - The first registration wins (`stamps.js:194-197`).
  - Manifest-hidden entries stay resolvable but unlisted (`stamps.js:234,245`).
  - Built-ins other than compass and pin are registered but not listed when the Kenney pack loads
    (`stamps.js:281`).
  - A pack that fails to load registers nothing (`stamps.js:259-261`).
  - The server knows every metadata ID (`mapmaker_document.py:80-92`).
- **Binding constraints:**
  - no generated or derived art and no Ducky generative use;
  - no invented tags, style, perspective, rights or translations;
  - the clipped-tree ID is unknown;
  - the FV17 0 % report stays closed;
  - unavailable rules content is owner-deferred.

## 2. Design decisions

| # | Decision | Change vs draft |
| --- | --- | --- |
| D1 | **No new catalog claims.** Category is the authored `group`. Style is `pixel` only for `pixelArt === true`, otherwise `null` ("Ohne Angabe"). Perspective is `null` for all catalog and built-in entries. No intended-use or resolution trait is added. | unchanged |
| D2 | **The tile palette gets trait-filter parity** (slice A): style, perspective, "Ohne Angabe", the undeclared count and reset. A shared pure `filterEntries` helper serves both palettes. | unchanged |
| D3 | **Personal hides and named sets are browser-local** in `localStorage`, scoped to a confirmed account (`user:<id>`) or to `guest`. No DB, API or server change. | unchanged; the record contract is revised in D10 |
| D4 | **The personal layer is a read-only render overlay.** It never mutates `palette.*`. It never touches documents, Undo, autosave, validation, credits, Atlas save, table snapshots or exports. | unchanged |
| D5 | **Eligibility to enter storage:** listed catalog or listed `builtin:` IDs of the acting panel, and loaded non-custom packs. **Retention of stored entries:** grammar, counts and uniqueness only; availability does not matter. `custom:` IDs never enter storage. | split into eligibility and retention (finding 5) |
| D6 | **The Atlas editor mounts the personal layer.** Its scope is `user:<id>`, taken from the `Auth.requireAuth` user (`atlas-bridge.js:9`). It never uses `AtlasLibrary.accountId` or world/map IDs. It never initializes drafts. Membership never implies permission. | **reversed** (finding 1) |
| D7 | **World map vs battlemap stays explicitly absent from the catalog.** Users build their own named sets for that, and the UI says the catalog makes no such claim. | unchanged |
| D8 | **Own-image "Ohne Angabe"** (slice C) is retained but **blocked**. It is proposed as an R0 capability token with the explicit value `"unspecified"`. It is not approved, and the format semantics are a shared map-format decision. | **revised** (finding 2) |
| D9 | **Identity confirmation is fail-closed.** Adopting a scope allows reading only. Every mutation needs a fresh confirmation through the existing `/api/auth/check`, or for a guest a synchronous cookie check. Evidence of a different identity makes the layer stale (sticky) and clears the personal state from memory. | **new** (finding 4) |
| D10 | **The record is bounded in UTF-16 code units** and checked before parsing. Unknown, newer, corrupt or oversized records are protected and never replaced automatically or incidentally. The explicit reset is scoped and guarded. | **new** (finding 3) |
| D11 | **Last-writer-wins per operation is stated.** Each write is one synchronous re-read-modify-write. Storage events refresh other tabs. There is no merge and no CAS. | **made explicit** (finding 5) |

## 3. Solution boundary and retained-scope ledger

**In scope**
- Slice A: tile trait parity.
- Slice B: personal hides, hidden packs and named sets in the stamp and tile panels, in both the
  normal Mapmaker and the Atlas editor.
- Slice C: own-image unspecified traits, blocked (§7).
- The clipped-tree check procedure, without executing it.
- Acceptance, rollout and handoff.

**Out of scope**
- New art, Ducky use, and any image reading or derivation.
- Retagging, pack-level "isometric" claims, resolution classes and an intended-use field.
- A server preference store, cross-device sync and set import/export.
- Migrating guest choices into an account.
- The personal layer on table or Player surfaces.
- Translating catalog labels, pack names or set names.
- Unavailable rules content, the FV17 report and the FV16 publication policy.
- Any change to authentication architecture: no new endpoint, cookie, token or `auth.js` change.

**Retained-scope ledger.** Nothing in the packet is silently dropped:

| Packet item | Handled by | State after A+B ship |
| --- | --- | --- |
| Audit before traits; keep the unknown bucket, counts and reset | D1, A | Met for both palettes |
| "Complete catalog classification" (perspective, intended use, resolution) | D1 assigns only authored values | **Retained open.** It needs an authored, reviewed per-entry source. None exists in the repo, so none is invented. |
| World-map/battlemap discovery | D7 plus B (own sets) | Personal discovery delivered. Catalog-level classification stays open with the row above. |
| Personal hides and sets with defined scope and persistence | B, D3, D6, D9, D10 | Met in the normal Mapmaker and Atlas |
| Stable project asset IDs | D4, §6.10 | Met |
| Own-image declared vs default values | C | **Blocked** (§7.8). The Medium residual stays in Monitor. |
| Art for demonstrated gaps (N08) | §9 | Open. No gap is demonstrated; the FV16 route applies. |
| Clipped tree | §8 | Open until an asset ID or map context is supplied |
| "Choose account or local persistence" | D3 | Chosen: local per confirmed account, or guest. Server sync is not required by the acceptance; it is a possible later packet. |

## 4. Slices, order and proposed file ownership

The coordinator assigns the exact base and ownership. Proposed:

| Slice | Files | Depends on |
| --- | --- | --- |
| A tile parity | `ui.js` (`bindTile*`, `buildTilePalette`, `renderTilePalette`, `filterEntries`); `index.html` (tile panel); `mapmaker.css` if needed; `vtt/static/i18n/ui.de.json` and `ui.en.json` plus the generator the UI-catalog check requires; new `tests/test_fv11_catalog_browser.py` | integrated FV09/FV12/FV03 state of `ui.js` and `index.html` |
| B personal layer | new `vtt/static/mapmaker/js/catalog-personal.js`; `ui.js` (construction, render integration, controls); `library.js` (three evidence calls, §6.2.6); `atlas-bridge.js` (**one** adoption call, §6.3); `index.html` (controls and `#catalogPersonalDialog`); `mapmaker.css`; UI catalog files; new `tests/test_fv11_catalog_personal_browser.py` and `tests/test_fv11_catalog_personal_atlas_browser.py` | A |
| C own-image unspecified | `document.js`, `mapmaker_document.py`, `asset-dialogs.js`, R0 registry and scanner tables, parity fixtures; tests per §7.7 | **Blocked.** Gates G-C1 to G-C6 (§7.8). |

Notes on B's ownership:
- B adds no edit to `app.js`, `auth.js`, `storage.js`, the server or any existing test file.
- Its `atlas-bridge.js` hunk does not touch save, lease or document handling.

## 5. Slice A: classification contract (unchanged from the draft)

**Traits**
- `assetTraits(stamp)` (`ui.js:127-130`) stays the single source:
  - catalog and built-in entries: `{style: pixelArt ? "pixel" : null, perspective: null}`;
  - own images: their stored values.
- `null` means no claim. Only `unknown` ("Ohne Angabe") matches it. It is never read as painted,
  ink or top view.

**Tile panel**
- New controls:
  - `tileStyle` and `tilePerspective` selects with the `STYLE_FILTERS` and `PERSPECTIVE_FILTERS`
    option sets (`ui.js:120-123`);
  - a `tileFilterReset` button;
  - a `tileTraitHint` text: "Stil und Perspektive geben nur eigene Kacheln an; Katalogpakete
    kennen nur „Pixelgrafik“."
- `TILE_FILTER_IDS = [tileSearch, tilePack, tileStyle, tilePerspective]`. B adds `tileView`.
- Counts mirror `renderPalette` (`ui.js:1009-1029`):
  - "{p0} Kacheln · Seite {p1} von {p2}", plus " · {count} weitere ohne Stil-/Perspektivangabe
    ausgeblendet";
  - empty: "Keine Kacheln mit dieser Angabe. {count} passende Kacheln haben keine
    Stil-/Perspektivangabe – „Ohne Angabe“ zeigt sie."

**Shared helper**
- `filterEntries(ids, stamps, filters, personal) → {ids, undeclared, personalHidden}`.
- It is pure: one pass over the listed IDs with `Set` lookups.
- `personal` is `null` in A, and whenever the layer is not in a readable state (§6.2.2).

**Unchanged**
- The stamp panel contract and its strings.
- `test_c27_mapmaker_browser.py:234-279` and `test_mapmaker_browser.py:1405,1515`.
- Page size 64 and lazy thumbnails.

## 6. Slice B: personal hides and sets

### 6.1 Persistence choice

- **Storage:** `localStorage`, one key per scope.
- **Why this is enough:**
  - The acceptance needs a defined scope and persistence, not sync.
  - A scope per confirmed account prevents mixing accounts.
- **Precedents:**
  - per-account IndexedDB drafts (`storage.js:18-22`, `library.js:66-67,142`);
  - browser-local recent colors (`ui.js:48,557-568`) and landmass presets
    (`landmass-dialog.js:49,164`).
- **Disclosed in the dialog:**
  - choices stay in this browser;
  - they are lost when browser data is cleared;
  - they remain after logout until the user deletes them.
- **Server store:** a later server store could import the same record, because the IDs are
  identical. That is a possible packet, not a promise.

### 6.2 Identity, scope and freshness (finding 4)

#### 6.2.1 Identity sources

All are existing seams.

| Source | Evidence | Gives | Used for |
| --- | --- | --- | --- |
| Library list response `storage.accountId` | `library.js:138-143`; server-derived from the JWT (`endpoints/mapmaker.py:29-32,71`) | user ID | Initial scope in the normal Mapmaker, at the same moment the DraftStore becomes `user:<id>` |
| `Auth.requireAuth` result | `atlas-bridge.js:9` → `auth.js:57-70` → `/api/auth/check`; `{id, username}` (`models/user.py:136-142`) | user object | Initial scope in the Atlas editor |
| CSRF cookies `csrf_access_token` and `csrf_refresh_token` via `Auth.getCookie` | `auth.js:14-18`; already read in `library.js:63,83,130` | Presence and value, read synchronously from the shared cookie jar | Guest decision, cheap pre-checks, invalidation when the value changes |
| Direct `GET /api/auth/check` | `vtt/auth/routes.py:640-652` | 200 `{user:{id,…}}` or 200 `{user:null}`; other statuses on failure | Mutation-time confirmation and the explicit "Konto prüfen" |
| `Auth.refreshAccessToken()` | `auth.js:85-97`; limited to 10 per minute (`routes.py:657`) | A new access token | At most once per confirmation, only with `csrf_refresh_token` present (the same pattern as `library.js:83-84`) |

**Why the layer does not use `Auth.getCurrentUser()`:**
- It returns `null` for a network failure or a non-OK status as well as for "signed out"
  (`auth.js:42-54`).
- A failure could then look like a signed-out state and invite a guest fallback.

**The layer's own check**
- It calls the same endpoint directly: `fetch("/api/auth/check", {credentials: "include",
  cache: "no-store", signal})`, with an 8 s timeout.
- It classifies the result into exactly three outcomes:
  - `confirmed(id, name)`: HTTP 200 and `user.id` is a positive safe integer;
  - `signedOut`: HTTP 200 and `user === null`;
  - `unknown`: everything else (network error, timeout, any non-200 status including 401 after
    the refresh attempt, 429 and 5xx, or malformed JSON).
- If the first result is not `confirmed` and `csrf_refresh_token` exists, the layer makes one
  `refreshAccessToken()` call and one re-check, and the second result is final.
- Maximum per confirmation: 2 checks and 1 refresh.

#### 6.2.2 Scope states

| State | Entry | Palette | Storage |
| --- | --- | --- | --- |
| `pending` | From `ui.buildPalette()` (`app.js:120`) until a surface starts the layer | No personal filtering. Controls disabled. | not read |
| `guest` | Normal Mapmaker start with **neither** `csrf_access_token` **nor** `csrf_refresh_token`. This is stricter than `library.js:63`: a refresh cookie alone is a session that may still resolve. | filtered | key `…:guest` |
| `user:<id>` | Adopted from the library response, from the Atlas `requireAuth` user, or from a successful explicit "Konto prüfen" | filtered | key `…:user:<id>` |
| `unresolved` | Normal Mapmaker with an auth cookie but no identity yet (list offline or failed) | No personal filtering. Controls disabled. A **"Konto prüfen"** button is shown. | none; the guest key is **never** read |
| `stale` | Evidence of a different identity (§6.2.5, §6.2.6). Sticky until reload. | No personal filtering. Personal state is cleared from memory. | none; storage events are ignored |
| `unavailable` | `localStorage` is missing or throws on read | No personal filtering | none |

In `unresolved`, the explicit "Konto prüfen" runs one confirmation:
- `confirmed` adopts `user:<id>`;
- `signedOut` keeps the state and shows "Bitte erneut anmelden.";
- `unknown` keeps the state and shows "Konto konnte nicht geprüft werden."

**Adoption is a read scope only.** It reads the record (§6.4) and renders. Freshness starts
invalid, so the first mutation in each page session always confirms. This covers a library list
request that was sent as account A but answered after a switch.

#### 6.2.3 Mutation authorization (fail-closed)

Every personal mutation runs the steps below. This covers hide and unhide, pack hide and unhide,
set create, rename, delete, add and remove, cleanup, and reset.
1. **State gate:** only `guest` or `user:<id>`, with a writable record (`empty` or `valid`, §6.4).
2. **Synchronous cookie pre-check** (no network):
   - guest scope and either auth CSRF cookie is now present → `stale` ("Anmeldung erkannt"). Stop.
   - user scope and `csrf_access_token` is absent → `stale`. Logout unsets the cookies
     (`routes.py:623-624`). Stop.
3. **Guest:** proceed to the write (§6.4) without network. A guest has no account to confirm; the
   shared cookie jar is the evidence.
4. **User:** if a fresh confirmation exists (§6.2.4), proceed. Otherwise:
   - issue one confirmation;
   - the personal controls show "Konto wird geprüft …" and are disabled while it is in flight;
   - at most one confirmation is in flight per tab.
5. **On arrival,** apply §6.2.5. If authorized, the re-read-modify-write (§6.4) runs in the same
   task, with **no `await`** between arrival handling, `getItem` and `setItem`.

#### 6.2.4 Freshness

A confirmation authorizes mutations only while all of these hold:
- the outcome was `confirmed` with an ID equal to the scope ID;
- it was issued in the **current identity epoch** and is the latest confirmation issued;
- the `csrf_access_token` value now equals the value read when the request was sent;
- it is younger than 5 minutes (`FRESH_MS = 300000`);
- the state is not `stale`.

**The epoch increments** (invalidation) on:
- window `blur`;
- `visibilitychange` in either direction;
- `pagehide` and `pageshow`;
- any library identity evidence (§6.2.6);
- an observed change of the `csrf_access_token` value.

A changed value forces a re-confirmation, because a token refresh in any tab also changes it. An
unchanged value is **never** proof on its own.

On `focus`, on becoming visible and on `pageshow`, the layer also runs **only** the synchronous
cookie pre-check from §6.2.3 step 2, with no network. A logout, or a sign-in seen in a guest tab,
therefore shows the stale note without waiting for an action.

#### 6.2.5 Late and out-of-order responses

| Arrival | Effect |
| --- | --- |
| `confirmed`, same ID, but superseded, epoch changed, or cookie value changed since send | **Not authorizing.** The action is refused: "Konto wird erneut geprüft – bitte die Aktion wiederholen." Nothing is written and the state is unchanged. |
| `confirmed` with a different ID, or `signedOut` | `stale` immediately, regardless of sequence or epoch. A later matching response never clears `stale`. |
| `unknown` | The action is refused: "Konto konnte nicht geprüft werden – nichts geändert." The state is unchanged and there is no automatic retry. |

**Delayed A response after a switch to B.** An A response that arrives after B's sign-in is
refused if the `csrf_access_token` value or the epoch changed in the meantime:
- In a real browser, switching to another tab or window fires `visibilitychange` or `blur`.
- The B login also sets a new cookie.

**Residual (Low).** If neither changed, which is possible in a headless test harness, a matching
A response could authorize one write to `user:A`. That write lands in A's own record, from a tab
that was already showing A's state. It never reaches B's or the guest's scope, and it reveals
nothing new. B25 checks that a login as B changes `csrf_access_token` in this stack, and Codex
records the result (gate G-B4).

#### 6.2.6 Library evidence (normal Mapmaker only)

`library.js` reports to the layer through `ui.personal?.observeLibrary({status, code, accountId})`
at three existing points:

| Library event | Layer effect |
| --- | --- |
| Final 401, after the library's own refresh attempt (`library.js:83-93`) | `stale` if the scope is `user` |
| 409 `account_changed` (`endpoints/mapmaker.py:33-36`) | `stale` |
| `accountId` resolved (`library.js:140-143`) | `pending`/`unresolved` → adopt `user:<id>`. Same ID → epoch++ only. Different ID, or a guest scope → `stale`. |
| Offline, 5xx or other errors | no identity meaning |

The Atlas editor has no library. Its lease and save errors (`atlas-bridge.js:41`: 401, 403, 404,
409) describe world and lease states and are **not** used as identity evidence. Atlas relies on
§6.2.3–6.2.5 alone.

#### 6.2.7 Stale behavior

- Personal state is cleared from memory:
  - views return to `""` and set options are removed;
  - the palette shows the catalog without personal filtering;
  - every personal control is disabled;
  - storage events are ignored, and nothing is read or written until reload.
- Note: "Konto geändert oder abgemeldet – persönliche Auswahl nach dem Neuladen wieder verfügbar."
- **Why clear it:** the next person at this browser should not keep seeing the previous account's
  set names. The open map itself follows the existing library and Atlas behavior, unchanged.

#### 6.2.8 Detection points (no promise of instant notice)

A logout or account change in another tab or window becomes visible here only at one of these
points:
- the next personal action;
- the next cookie pre-check on focus, visibility or `pageshow` (logout and guest sign-in only);
- a library response in the normal Mapmaker.

There is no cookie-change notification. The CookieStore API, BroadcastChannel, polling and timers
are not used.

#### 6.2.9 Request budget

- `/api/auth/check` has no explicit limit, so the limiter defaults apply: "200 per day, 50 per
  hour" per client address unless `RATELIMIT_DEFAULT_LIMITS` is set (`extensions.py:31-37`).
- The live value is not in the repository, and the env examples do not set it.
- Tests run with limiting disabled (`config.py:255`), so they cannot reveal this.
- The layer therefore:
  - adds **zero** requests at startup, because the initial scope comes from requests the page
    already makes;
  - makes no check on render, search, paging, filter change, focus, visibility, storage event or
    timer;
  - makes at most one confirmation per epoch when the user acts, with at most one in flight and no
    automatic retry;
  - makes at most one refresh per confirmation.
- A 429 is `unknown`: the action is refused and nothing is written (gate G-B3).

### 6.3 Atlas editor (`?atlas_world=…`, `app.js:101`) (finding 1)

**Mounted.** The controls and the record are the same as in the normal Mapmaker.

**Identity**
- `AtlasLibrary.initialize` already confirms the user through `Auth.requireAuth` before the lease
  (`atlas-bridge.js:9`).
- Proposed single hunk, immediately after that check:
  `this.ed.ui.personal?.adoptIdentity({id: user.id, name: user.username}, "atlas")`.
- No user property is added to `AtlasLibrary`.
- If `requireAuth` fails, the page redirects (`auth.js:65-67`) and the layer stays `pending`.

**Separation from the world save**
- `AtlasLibrary.accountId` is the world ID (`atlas-bridge.js:16`) and belongs to the save adapter.
  The layer never reads it, nor `world`, `map` or the URL.
- The key is `…:user:<id>`. No world or map ID ever appears in a key or a value.
- The same user has the same record in the normal Mapmaker and in Atlas.
- Different people in one world (owner vs world Editor, `test_atlas_browser.py:38-49`) have
  separate records. Nothing is shared through a world.

**Atlas invariants kept**
- `ed.drafts` stays `null` (`atlas-bridge.js:9`). There is no DraftStore, no IndexedDB access, no
  Library and no autosave.
- The layer uses `localStorage` only. It stores catalog IDs, pack IDs and set names, never
  document, map, world or image content.
- The statement at `atlas-bridge.js:1`, "personal library/draft storage is never initialized",
  stays true. Codex may append "catalog preferences use the confirmed user scope (FV11)".
- `needsLeaveWarning` (`app.js:1998`) and the Atlas reload-warning test
  (`test_atlas_browser.py:52-61`) are unchanged.
- The save body, lease, revision checks and server `known_assets` validation are unchanged.

**No permission inference**
- Hiding or set membership never grants or denies an asset, a world or map action, a lease, a save
  or a publication.
- It is never sent to any server.
- The editor stays reachable only through existing Atlas authorization.

**Lifecycle**
- The freshness and stale rules are identical to the normal Mapmaker.
- The layer is disposed on `pagehide`: listeners are removed and nothing is written afterwards.
  `leave()` (`atlas-bridge.js:47-53`) is unchanged.

### 6.4 Storage record contract (finding 3)

**Key and value**
- **Key:** `rd.mapmaker.catalogPersonal.v1:<scope>`, where `<scope>` is `guest` or `user:<id>`.
  `<id>` is a positive safe integer of at most 16 digits, so the key has at most 52 code units.
- **Value:** the exact string `serializeRecord(record)`. It is `JSON.stringify` with the fixed key
  order `schema`, `hidden`, `hiddenPacks`, `sets` and no whitespace:

```json
{"schema":1,"hidden":["kenney:forest"],"hiddenPacks":["kma-muller"],"sets":[{"id":"k3f9a2q1","name":"Battlemap Wald","ids":["color:2dpixx-forest_tree_2","builtin:pin"]}]}
```

**Units and limits.** There is one unit: UTF-16 code units, as JS `string.length`. No KiB figure
is used anywhere.

| Limit | Value |
| --- | --- |
| `MAX_RECORD_UNITS` (value string, read and write) | **131,072** |
| `hidden` | ≤ 500 IDs |
| `hiddenPacks` | ≤ 64 |
| `sets` | ≤ 12 |
| `ids` per set | ≤ 150 |
| name | ≤ 40 code units, after `cleanText(name, 40)` (`document.js:117-119`, which slices code units) |

**Worst case of a valid record** (every member at its maximum length, worst JSON escaping):
- The longest ID is 47 units (`kenney:` + 40), or 49 with quotes. The longest pack ID is 51
  (`stamps.js:12`), or 53 with quotes.
- A name of 40 units escapes to at most 240, because `JSON.stringify` writes a lone surrogate or
  control character as 6 units.
- Skeleton `{"schema":1,"hidden":[],"hiddenPacks":[],"sets":[]}` = 51.
- `hidden`: 500 × 49 + 499 = 24,999.
- `hiddenPacks`: 64 × 53 + 63 = 3,455.
- One set: the fixed part `{"id":"xxxxxxxx","name":"","ids":[]}` is 36 (it includes the name's
  quotes). Add the escaped name, at most 240, for 276. Add the ids, 150 × 49 + 149 = 7,499, for
  **7,775**.
  - 12 sets: 93,300 + 11 = 93,311.
- **Total: 121,816 ≤ 131,072.**

A record that meets the count limits therefore always fits. The count limits are what binds on
write. The unit limit is the pre-parse read bound and a defensive write check.

**Read pipeline.** It never throws, never writes, and is used on adoption, before every write and
for storage events:
1. `getItem(key)` inside `try`. If it throws → the layer becomes `unavailable`.
2. `null` → **`empty`** (writable).
3. `typeof raw !== "string"` or `raw.length > 131072` → **`protected:oversized`**.
   `JSON.parse` is not called.
4. `JSON.parse` inside `try`. On any error, including a `RangeError` from deep nesting →
   **`protected:unparsable`**.
5. The result is not a plain object (`null`, an array, a primitive) → **`protected:invalid`**.
6. `schema` is an integer greater than 1 → **`protected:newer`**. Any other value that is not
   exactly `1` → **`protected:unknown`**.
7. Own keys are not exactly `{schema, hidden, hiddenPacks, sets}`, checked with `Object.keys`
   length and `Object.hasOwn` before any iteration → **`protected:unknown`**. This keeps possible
   future additive fields, and an own `__proto__` key also fails here.
8. `hidden`: an array whose `length ≤ 500` is checked before iteration. Each element is a string
   of length ≤ 47, checked before the regex, that matches the storable grammar (§6.5), with no
   duplicates.
9. `hiddenPacks`: an array whose `length ≤ 64` is checked first. Each element is a string of
   length ≤ 51 that matches `^[a-z0-9][a-z0-9-]{0,50}$` and is not the `CUSTOM_PACK` value, with
   no duplicates.
10. `sets`: an array whose `length ≤ 12` is checked first. Each set:
    - is a plain object with own keys exactly `{id, name, ids}`;
    - has an `id` matching `^[a-z0-9]{8}$`, unique across sets;
    - has a `name` that is a string of length ≤ 40, equals `cleanText(name, 40)` and is
      non-empty, unique case-insensitively (`toLocaleLowerCase("de")`);
    - has `ids` as an array with `length ≤ 150` checked first, each element valid as in step 8
      and unique within the set.
11. Any failure in steps 8–10 → **`protected:invalid`**. Otherwise → **`valid`**.

**Bounded work.** At most 4 + 500 + 64 + 12 × (3 + 150) = 2,404 element checks after parsing.
There is no recursion into unknown values and no regex on overlong strings.

**Protected records** (`oversized`, `unparsable`, `invalid`, `unknown`, `newer`):
- The stored content is not interpreted, and the palette is not filtered by it.
- Every mutation is disabled except the explicit reset below.
- The record is **never** written automatically or by an incidental mutation.
- A storage event re-runs the pipeline. Another tab, for example one running a newer version, may
  replace the record legitimately.
- Note: "Die gespeicherte persönliche Auswahl stammt aus einer neueren oder unbekannten Version
  oder ist beschädigt. Sie bleibt unverändert und wird hier nicht angewendet."

**Write pipeline** (one mutation, after §6.2.3 authorizes it, synchronous):
1. Re-run the read pipeline on the current raw value.
   - `unavailable` → refuse.
   - `protected` → refuse, switch the layer to protected, write nothing.
   - `empty` or `valid` → that record is the **base**.
2. Apply the single operation to a copy of the base. Eligibility for new entries follows §6.5.
3. Validate the result with the same rules.
   - If any count, name or uniqueness rule fails → refuse with a specific message. **No `setItem`
     call is made**, so the stored raw string is unchanged. In-memory state is set to the base
     just read, so the view matches storage.
4. Serialize the result.
   - If its length exceeds 131,072 → refuse. This is defensive and unreachable for valid records.
   - If it equals `raw` (a no-op, for example "already a member") → write nothing and show the
     matching toast.
5. Call `setItem(key, serialized)` inside `try`.
   - If it throws (quota or security) → in-memory state stays the base. The toast reads
     "Persönliche Auswahl konnte nicht gespeichert werden." Under the Web Storage contract a
     failed `setItem` leaves the previous value; B16 asserts the raw string is unchanged.
6. On success, in-memory state becomes the new record and both panels re-render.

Removing the last entry writes an empty record. `removeItem` is used only by the reset.

**Explicit reset** ("Persönliche Auswahl in diesem Browser löschen …", in the dialog):
1. Run the mutation authorization (§6.2.3) first. For `user`, this yields the confirmed `name`.
2. Capture the current raw value, then open a confirmation dialog that **names the scope**:
   - user: "Persönliche Auswahl des Kontos „{name}“ in diesem Browser löschen?";
   - guest: "Ohne Anmeldung gespeicherte persönliche Auswahl in diesem Browser löschen?".
   When the record is protected, add: "Die gespeicherten Daten stammen aus einer neueren oder
   unbekannten Version oder sind beschädigt und werden dabei entfernt."
   `{name}` is set with `textContent`.
3. On confirm:
   - freshness must still hold; otherwise re-confirm or refuse;
   - the raw value must still equal the captured one. If another tab changed it, delete nothing,
     re-render and show "Die Auswahl wurde inzwischen in einem anderen Tab geändert – bitte
     erneut prüfen.";
   - then `removeItem(exact key)`.
4. The reset never touches another scope's key, recent colors, landmass presets, drafts or any
   other key. There is no "clear all scopes" action.

### 6.5 ID eligibility vs retention (finding 5)

**Storable grammar** (used for retention and as a precondition for eligibility):
- `^(kenney|kma|color):[a-z0-9_-]{1,40}$` (`stamps.js:11`);
- `^builtin:(compass|pin|mountain|tree|house|castle)$` (`stamps.js:109-114`,
  `mapmaker_document.py:82`).

| Rule | Applies to | Requirement |
| --- | --- | --- |
| **Eligibility** (new entry into storage) | hide, add to set | Grammar, **and** currently listed in the acting panel's non-custom groups: `palette.groups` for the stamp panel, `palette.tileGroups` for the tile panel. The listed `Set`s are computed once per palette build. |
| Eligibility (new hidden pack) | pack hide | Present in `palette.packs` (`stamps.js:258,283`) and not the custom pack |
| **Retention** (stored entries) | read, and every unrelated write | Grammar, counts and uniqueness only. Being listed or loaded does **not** matter. |
| Removal | unhide, remove from set, unhide pack | Any stored value. No listing needed. |
| **Never stored** | — | `custom:` IDs (own images are per document, `app.js:1219-1222`); IDs never listed this session (manifest-hidden, unlisted built-ins); tile-as-symbol IDs in the stamp panel |

**Unavailable stored entries.** Examples: a pack failed to load, an entry was later
manifest-hidden, or a built-in is unlisted because Kenney loaded.
- They are kept in their stored order and count toward the limits.
- Rendering never shows them, because iteration runs over listed IDs only.
- The set view reports "{count} Einträge dieses Sets sind derzeit nicht verfügbar."
- Explicit cleanup removes exactly the stored entries that are not currently listed:
  - "Nicht verfügbare Einträge entfernen" (per set);
  - "Nicht verfügbare Ausblendungen entfernen".
- Cleanup is **disabled while any pack failed to load this session** (`palette.packError`), with
  the hint "Einige Pakete wurden nicht geladen – Bereinigen erst nach erfolgreichem Laden." A
  temporary failure must never cause a permanent removal.

**Hidden packs** match on `stamp.pack` of the registered entry. IDs are globally unique, so each ID
has one pack. The custom pack and the "Eigene Bilder" group are never hideable.

### 6.6 Concurrency between tabs (finding 5)

**What is guaranteed**
- `localStorage` offers no cross-tab compare-and-set, and this design adds none.
- Each mutation is one synchronous re-read-modify-write in a single task. Identity confirmation
  finishes **before** the read, never between the read and the write.
- Sequential operations across tabs never lose data, because every write starts from a fresh
  read. An entry stored as hidden in tab 1 is in the base that tab 2 reads.

**What is not guaranteed**
- When two operations really interleave (tab 2 reads before tab 1's `setItem` lands and writes
  after it), **the last writer wins**. Tab 1's operation is lost at the storage level, without
  merge, retry or CAS.
- Tab 1 then gets a `storage` event carrying tab 2's value and re-renders to the stored state. The
  loss becomes **visible** (for example, the entry reappears) but is not prevented.
- Severity Low: personal preferences only, never document or map data.
- This is separate from R0's transactional draft protection (IndexedDB held slot, R0 acceptance
  §1–2). Nothing here reuses or weakens that.

**Storage events**
- Only events for the scope's own key on `localStorage` are handled.
- The read pipeline runs on the new value: `null` (reset elsewhere) → `empty`; protected →
  protected.
- Events are ignored in `pending`, `unresolved`, `stale` and `unavailable`.
- By the Web Storage specification, the writing tab does not receive its own event.

**Deterministic tests** (B20, B22):
- (a) Sequential: tab 1 hides X, then tab 2 hides Y. Storage holds X and Y, and both tabs show
  both as hidden.
- (b) Forced interleaving: the test installs a one-shot override in tab 2 only, through
  `page.evaluate` on `Storage.prototype.getItem`. It returns the raw value captured before tab 1's
  write. Tab 1 hides X, then tab 2 hides Y. Storage holds Y only, and after the event tab 1 shows
  X un-hidden.

  There is no production hook.

### 6.7 View, filter order, counts and reset (unchanged from the draft)

**View select.** `stampView` and `tileView`, labelled "Auswahl", with these options:
- `""` "Alle außer Ausgeblendeten" (the default);
- `set:<id>` "Set: {name}";
- `hidden` "Ausgeblendete".

The view lasts for the page only and is never stored.

**Order per listed entry,** in one pass:
1. **View membership:**
   - `""`: skip entries hidden by entry or by pack. If such an entry would pass steps 2–3,
     `personalHidden += 1`.
   - `set:<id>`: the entry must be a member. Membership overrides hiding inside the set view.
   - `hidden`: the entry must be hidden by entry or by pack.
2. **Search, pack and category:** unchanged.
3. **Traits:** unchanged. The `undeclared` count only includes entries that passed step 1.

**Display order:** catalog order, so group headings stay contiguous.

**Counts**
- The suffix " · {count} von dir ausgeblendet" is added when `personalHidden > 0`.
- Empty with personal hides: "Keine Symbole gefunden. {count} passende Symbole hast du
  ausgeblendet – „Ausgeblendete“ zeigt sie." The tile versions say "Kacheln".
- When both counts are non-zero, the personal clause comes first.

**Reset**
- `stampView` and `tileView` join the filter ID lists, and reset sets them to `""`.
- Reset never changes stored hides or sets.

### 6.8 Normal UI entry and controls

**Entry:** Kartenwerkstatt → tool "Symbol" or "Kachel" → options panel. The same applies in the
Atlas editor, reached from Atlas → map → edit. There is no URL or hidden route.

**Roles:**
- Mapmaker users, as guest or signed in.
- Atlas world owners and Editors, each with their own scope.
- Player and table surfaces do not mount the layer.

**Per panel** (stamp IDs shown; the tile panel uses `tile*`):
- **`stampView`**, placed after Kategorie. In the tile panel, `tileView` follows Asset-Paket.
- **`stampHideToggle`**: "Ausblenden" or "Wieder einblenden". It acts on the selected asset; a crop
  acts on its asset ID. It is disabled with a `title` in two cases:
  - the ID is not eligible (§6.5);
  - the entry is hidden only through its pack: "Über Paket „{pack}“ ausgeblendet – unter „Sets
    verwalten …“ einblenden."
- **`stampAddToSet`**: a select with "Zu Set hinzufügen …".
  - Toasts: "„{label}“ zu „{name}“ hinzugefügt." or "… ist bereits in „{name}“."
- **`stampRemoveFromSet`**: shown in a set view.
- **`stampManageSets`**: "Sets verwalten …".

**Dialog `#catalogPersonalDialog`** ("Meine Sets und Ausblendungen"): a native `<dialog>` with
focus return.
- **Scope note `catalogPersonalScope`:**
  - "Nur in diesem Browser für dein Konto gespeichert." or "Nur in diesem Browser gespeichert
    (ohne Anmeldung).";
  - otherwise the `unresolved` text with the **"Konto prüfen"** button
    (`catalogPersonalCheck`), or the stale, protected or unavailable text.
- **Honesty note:** "Der Katalog gibt nicht an, ob ein Motiv für Weltkarten oder Battlemaps
  gedacht ist. Eigene Sets sammeln deine Auswahl dafür."
- **Sets:** create, rename, delete (with an in-page confirmation, not `window.confirm`), cleanup,
  and "{count} Einträge".
- **Hidden packs:** a pack select, "Paket ausblenden", and a list with "Einblenden". Pack names
  come from `palette.packs` and are not translated.
- **The scoped reset** (§6.4).

**During a confirmation,** the personal controls show "Konto wird geprüft …" and are disabled.

**After a hide,** the selection stays, so "Wieder einblenden" is the immediate way back. The toast
reads "„{label}“ ausgeblendet."

**No document side effects:** personal actions never call `commitEdit`, history, the generation
counter or autosave.

### 6.9 Lifecycle summary

| Situation | Behavior |
| --- | --- |
| Guest page | `guest`. Usable offline, with no network checks. Never shown to, merged into or overwritten by an account scope. |
| Signed in, library resolves | `user:<id>` is adopted for reading. The first mutation confirms. |
| Signed in, list offline or failing | `unresolved`. The guest key is not read. A later library resolution or "Konto prüfen" adopts the scope. |
| Logout in another tab, no library action here | Detected at the next focus or visibility pre-check, or at the next action, through the missing cookie → `stale`. Nothing is written. |
| Switch to account B in another tab, no library action here | Detected at the next action: the confirmation returns B → `stale`. Nothing is written to A, B or guest. |
| Library 401 (final) or 409 `account_changed` | `stale` |
| Atlas editor | `user:<id>` from `requireAuth` (§6.3) |
| `localStorage` missing or throwing | `unavailable`. The palette works as today. |
| Protected record | Not applied. Read-only except the scoped reset. |
| Two tabs, same scope | Storage events refresh. Near-simultaneous writes are last-writer-wins (§6.6). |
| Logout | The record stays in this browser (disclosed), like the per-account drafts |

### 6.10 Explicit non-effects (must hold)

- **Palette and validation:**
  - `palette.stamps`, `groups`, `tileGroups` and `packs` are never mutated.
  - Validation is unchanged on every path: restore (`app.js:161`), import, library open
    (`library.js:245`), Atlas open (`atlas-bridge.js:15`), snapshot, and server `known_assets`.
- **Saved documents** that use hidden or set entries load, render, select, export, save and
  re-save with identical normalized JSON, apart from normal timestamps. This holds in the normal
  Mapmaker and in Atlas.
- **Credits** come only from referenced IDs.
- **Pickers:**
  - "Aktuelle Symbolpalette" follows the current page.
  - Recent stamps and the current `selSymbol` value stay, even when hidden.
- **Fixed IDs are unaffected:**
  - the initial `kenney:forest` (`ui.js:995`) and the sanitize fallback;
  - landmass decorations;
  - starter templates, tile variants, the image brush and `tileAsSymbol`.
- **Own images:** the listing, the budgets and the FV10 page-cache boundary are unchanged. No
  `custom:` ID or image byte reaches storage.
- **Network:** no request is made except §6.2's confirmations, and no personal data is sent.

### 6.11 User labels and localization (unchanged)

- **Set names are user content.** They are rendered only through `textContent` or `option.text`,
  only as `VTTUi` **parameters**, never as source strings, and never sent anywhere. The account
  `name` in the reset dialog is handled the same way.
- **New fixed strings** use German source and the existing UI-catalog process. English entries are
  UI microcopy, not content translation.
- **Catalog labels, groups and pack names** stay as authored.

### 6.12 Module interface (`catalog-personal.js`, new)

```text
export const RECORD_PREFIX = "rd.mapmaker.catalogPersonal.v1:";
export const LIMITS = { units: 131072, hidden: 500, hiddenPacks: 64, sets: 12, setIds: 150, name: 40 };
export function readRecord(raw)                    // §6.4 → {kind: "empty"|"valid"|"protected", record?, reason?}
export function serializeRecord(record)            // fixed key order, no whitespace
export function applyOperation(base, op, eligible) // pure → {record} | {refused: reason}
export class CatalogPersonal {
  constructor(ui, { storage, fetch, now, auth })   // injectable for tests; defaults are the globals
  startMapmaker()                                  // cookie rule → guest | unresolved
  adoptIdentity({ id, name }, source)              // "library" | "atlas" | "check"; a different id → stale
  observeLibrary({ status, code, accountId })      // §6.2.6
  confirmAccount()                                 // explicit "Konto prüfen"
  async mutate(op)                                 // §6.2.3 + §6.4 → {ok} | {refused, reason}
  snapshot()                                       // read-only {state, hiddenIds, hiddenPacks, sets, unavailable}
  dispose()
}
```

- `UI` constructs `this.personal` in `buildPalette()`.
- `Library.initialize` calls `startMapmaker()`. `library.js` and `atlas-bridge.js` call only
  `adoptIdentity` and `observeLibrary`.
- `filterEntries` receives `snapshot()`, or `null` outside the readable states.

---

## 7. Slice C: own-image "Ohne Angabe" — retained, **blocked** (finding 2)

### 7.1 Status

- C stays in FV11 scope. It is **not approved**, and nothing here changes code or tests.
- The own-image format meaning is a **shared map-format decision** for the R0/format owner and
  Codex. FV11 only proposes it.
- The draft's "absent = unspecified in v1" is **withdrawn**.
- A and B are independent of C and can be approved and shipped on their own.

### 7.2 Problem (source facts)

- Both validators map an absent or `null` trait to `other`/`top`:
  - client: `document.js:340-344,395-396`;
  - server: `mapmaker_document.py:95-99,140-141`.
- The serializer always writes explicit values (`document.js:677-678`).
- The dialogs preselect `painted` for upload and `top` for both (`asset-dialogs.js:110,182`).
- So a declared value and a default value cannot be told apart.
- Any representation that an older reader accepts and re-fills would erase "unspecified" when that
  reader re-saves. That reader can be an open tab, a rollback image or a cached page. This is the
  optional-v1-field failure the shared format draft names (§4.5 of
  `DADM_APPLY_MAP_FORMAT_FV05_FV09_FV10_DRAFT_2026-11-30.md`).

### 7.3 Proposed representation (for the format owner; not approved)

**Token.** An R0 capability token, working name **`asset-trait-unset`**. It uses the shared token
grammar `^[a-z][a-z0-9-]{0,31}$`.

**Marker.** The explicit string **`"unspecified"`** at `assets[i].style` and/or
`assets[i].perspective`. It is neither `null` nor absence.
- Absence and `null` already have a legal v1 meaning: the legacy `other`/`top` fill on both sides.
  Reusing them would change what existing inputs mean, or need an exception to R0's "gated value
  in v1 → refuse" rule (R0 acceptance §3).
- `"unspecified"` is rejected today by every reader (`choice` rejects unknown strings:
  `document.js:342`, `mapmaker_document.py:98`). No existing reader can silently convert it.
- It is **not a classification.** `assetTraits` maps it to `null` ("Ohne Angabe"), never to a
  style or perspective. It is not shown as a filter value of its own.

**Reader rules**, identical on client and server. They extend R0's bounded field scanner by exactly
two paths and one value:

| Case | Rule |
| --- | --- |
| v1 with any `"unspecified"` | `capability_inconsistent` (refused) |
| v2 with the token declared | Values are an enum value or `"unspecified"`. Absent or `null` keep today's meaning, `other`/`top` (shared draft §4.3: "Absent always means today's behaviour"). An invalid string is refused. |
| v2 with `"unspecified"` but the token not declared | `capability_inconsistent` |
| Token declared but unused | Accepted. The token is dropped on re-emission, which may produce v1 (shared §4.2). |
| Reader without this token | `capability_unsupported`, naming the token, before any decode (R0) |

**Writer rule.**
- It writes `"unspecified"` only for traits the user left unset.
- It computes `requires` from the emitted values, and writes v2 only if some asset uses the value.
- Otherwise it writes v1, as today.

**Rendering:** `pixelArt: style === "pixel"` (`stamps.js:171`). An unspecified style therefore gets
smoothing, as `other` does today.

### 7.4 Old/new comparison: read, normalize, serialize, write

Columns:
- **pre-R0** = the current code;
- **≥R0 w/o token** = R0 or a later image without this token;
- **C** = an image with the token.

The rules are the same on client and server.

| # | Input asset traits | pre-R0 read/normalize | ≥R0 w/o token | C | C serializer output |
| --- | --- | --- | --- | --- | --- |
| I1 | v1, explicit enum value | kept | kept | kept | v1, same values |
| I2 | v1, key absent | `other`/`top` | same | same. **C does not reinterpret legacy absence.** | v1 with explicit `other`/`top`, as today |
| I3 | v1, explicit `null` | `other`/`top` | same | same | as I2 |
| I4 | v1, invalid string (`""`, `"foo"`) | refused ("unbekannter Wert" / "Ungültige Bildangabe.") | refused | refused | — |
| I5 | v1, `"unspecified"` | refused (unknown value) | refused (unknown value) | refused, `capability_inconsistent` | — |
| I6 | v2 + token, `"unspecified"` | refused: version (`mapmaker_document.py:147-150`; shared §4.4) | refused, `capability_unsupported` naming the token. A draft goes to the R0 held slot; library and Atlas bytes are untouched because GET does not normalize. | kept as no claim | v2 + token, value kept |
| I7 | v2 + token, all explicit enum values | refused: version | refused: unsupported | accepted, token unused | **v1** (token dropped) |
| I8 | v2 + token, some traits absent or `null`, no `"unspecified"` | refused | refused | `other`/`top` | v1 |
| I9 | v2 without the token, but `"unspecified"` | refused | refused (unknown value) | refused, `capability_inconsistent` | — |

**Write and storage paths**

| Path | Behavior | Silent loss? |
| --- | --- | --- |
| Pre-C writer | Never emits `"unspecified"`: the dialogs offer only enum values (`asset-dialogs.js:104-106`). It cannot open C v2 documents (I6), so it cannot strip them. | No |
| C tab → server without the token (rollback to an image ≥R0) | Library or Atlas PUT gets an explicit 400 naming the token. The map stays open and file save works. | No (explicit) |
| C library document, server rolled back (≥R0) | Bytes are untouched and GET returns them raw. The client refuses explicitly. Redeploying restores access. | No |
| Atlas backup/restore, table snapshot, publication | As shared §4.4. PNG-only outputs are unaffected. | No |
| Pre-R0 tab (cached) restoring a C draft | Refused, then an empty map. A later autosave may overwrite **that draft**. | **Yes, draft only.** R0 acceptance §5 assigns this to the first token slice's cache/IDB fence → gate G-C2. |
| Rollback below R0 after C data exists | Forbidden by the shared rollback floor (shared §4.4, D4) | — |

**Absent vs null vs explicit, in one line each:**
- explicit enum value: a user declaration, in every version;
- absent or `null`: today's `other`/`top` fill, in every version;
- `"unspecified"`: "no claim", only under the token.

Legacy documents keep their filled values. That residual is Low and documented.

### 7.5 Interaction with R0, FV10 and FV16

**R0**
- C requires R0 to be integrated and live: the header gate, held slot, typed reasons and registry.
- C adds one registry token and scanner entries on both sides, plus parity fixtures.
  `tests/fixtures/map_format/capabilities.json` changes only in C's slice.
- R0's production-empty registry and its tests stay unchanged until then.

**FV16**
- The declaration fields (`origin`, `rightsConfirmed`; working token `asset-declaration`, shared
  §4.1 and Q9) live in the same `validateAssets`, `custom_assets`, serializer and metadata dialog.
- The tokens are independent and may appear together in `requires`.
- C rebases after FV16 is integrated. It must not change FV16's dialog fields or the pixel
  editor's "Eigene Arbeit" prefill (FV16-D C3).

**FV10**
- The `.rdtiles.json` package carries `style`/`perspective` "with the same bounds as own images"
  (shared §5.8).
- Whichever of S-AS and C ships second defines how `"unspecified"` travels in a package:
  - either through a package-level declaration with reader parity;
  - or through an explicit refusal to export.
- Metadata edit (shared §5.9) offers "Ohne Angabe" once C ships.

**Slice A.** `assetTraits` maps `"unspecified"` to `null`. The stamp hint at `index.html:231`
stays accurate.

### 7.6 UI proposal (part of what Codex approves with C)

- Metadata dialog (`asset-dialogs.js:98-120`): a first option "Ohne Angabe" with the value
  `"unspecified"`, for both style and perspective.
- Upload default: "Ohne Angabe" for both. This replaces `painted`/`top` (`:110,182`).
- Pixel editor: style stays `pixel`, which is factual for its own output, and perspective defaults
  to "Ohne Angabe".
- An explicit user choice stores the enum value.

### 7.7 Test contracts

- **Existing tests stay authoritative and unchanged** until Codex approves C's contract. No test
  is rewritten on the strength of this document.
- Under this proposal:
  - `tests/test_review_maps_server.py:83-88` (absent → `other`/`top`) **stays valid unchanged**,
    because absence keeps its meaning.
  - `tests/test_c27_mapmaker_browser.py:271-279` (pixel dialog → `('pixel','top')`) and
    `tests/test_review_maps_browser.py:116-125,203` (upload default `painted`; "own images carry
    both") encode the **current dialog defaults**. They change only if Codex approves §7.6's
    default change.
- If the default change is approved, each replacement is at least as strict:
  - every flow selects explicitly the values it asserts;
  - a new assertion proves the untouched default stores `"unspecified"`;
  - every existing filter step remains.
- If only the option is approved but not the default, these tests stay unchanged, and the Medium
  residual stays open.
- New tests for C: parity fixtures I1–I9 on both sides, and C1–C8 (§11).

### 7.8 Gates for C (all required before any C implementation)

| Gate | Requirement |
| --- | --- |
| G-C1 | R0 is integrated and live. |
| G-C2 | The first-token-slice cache/IDB fence is settled (R0 acceptance §5). If C would be that first slice, C's Apply is re-reviewed to include the fence; it is not designed here. |
| G-C3 | The format owner and Codex approve the token, the marker, the scanner table and the parity fixtures. |
| G-C4 | FV16's own-asset edits are integrated, or explicitly sequenced, on the same functions. |
| G-C5 | The FV10 package stance (§7.5) is recorded. |
| G-C6 | Codex decides on the dialog default change and the matching test replacements (§7.7). |

**Until C ships,** the Medium residual "own-image defaults are indistinguishable from
declarations" stays open in Monitor.

---

## 8. Clipped tree: a specific residual, not closed here

- The reported asset ID is unknown.
- These do **not** identify or fix the report:
  - the generic crop tools (`cropCutSides`, `fitCropToContent`, `drawCropCompare`);
  - the tests `test_mapmaker_browser.py:1618` and `test_review_maps_browser.py:520`.
- **Procedure once the ID or map context arrives** (Codex, metadata first, no generation):
  1. Classify the reference: `builtin:tree` cannot be cropped; a catalog ID goes to step 2; a
     `custom:` ID goes to the FV10 path.
  2. Compare the catalog row `w`, `h`, `sheet` and `grid` with the source PNG's IHDR dimensions
     and the `color-source-lock.json` grid.
  3. Check the stored `crop` against the source bounds, and reproduce on the live UI at the
     reported zoom.
  4. Fix only the confirmed class (metadata, stored crop or render), with a regression test for
     that exact ID.
- Monitor keeps the line "review-web-clipped-tree: asset ID needed" open.

## 9. Content gaps, N08 and art

- **No gap can be shown from metadata.** "No pixel claim" does not mean painted.
- **No artwork is added, sourced, generated or derived in FV11.**
- **Approved original content** goes through FV16 with its restrictions. No Ducky group is a
  Mapmaker motif set.
- **Credits:** Anne remains the QR creator and Ducky the uploader. The Sternenstaub icons are
  third-party.
- **Unavailable rules additions** stay owner-deferred. Their technical packets are unaffected.

## 10. Resource budgets

| Budget | Limit |
| --- | --- |
| Record per scope | ≤ 131,072 UTF-16 code units (valid worst case 121,816). Hidden ≤ 500, packs ≤ 64, sets ≤ 12, ≤ 150 per set, names ≤ 40 code units. Over a limit: refuse with no `setItem`. Never truncate. |
| Read and validate | Length check before parse. ≤ 2,404 element checks. No recursion into unknown values. |
| Render | One pass over listed IDs with `Set` lookups. No storage access, network, decode or extra DOM per entry. Page size 64. |
| Identity network | 0 at startup. ≤ 1 confirmation per epoch, on a user action only, at most 2 checks + 1 refresh, ≤ 1 in flight, no retries, no polling. |
| Writes | Only on explicit actions. One `setItem` per action, or one `removeItem` for the reset. |
| Server and DB | None in A and B. C adds no endpoint and no migration. |

## 11. Acceptance matrix

Check types:
- **B** = browser test on the existing Mapmaker or Atlas fixtures;
- **S** = server or unit test;
- **L** = live check through the normal UI.

The fixtures must issue the CSRF cookies that `library.js:63` relies on. If a fixture disables
them, the cookie-rule cases need one that sets them.

**Slice A**

| ID | Scenario | Expected | Check |
| --- | --- | --- | --- |
| A1 | Tile panel, style "Gemalt" | 0 catalog tiles. The undeclared count and "Ohne Angabe" are named. Reset is visible. | B, L |
| A2 | Tile panel, "Ohne Angabe" or "Pixelgrafik" | Not empty. Pixel shows only `pixelArt:true` tiles. | B |
| A3 | Tile panel, "Draufsicht" with a catalog pack | 0 tiles. The count equals the pack's tile total. | B |
| A4 | Tile reset | All tile controls return to `""`. Focus stays in the group. The button hides. | B |
| A5 | Stamp regressions | `test_c27…:234-279` and `test_mapmaker_browser.py:1405,1515` are unchanged and green | B |
| A6 | 390 px width | No horizontal overflow from the new controls | B, L |

**Slice B: the draft's set, kept**

| ID | Scenario | Expected | Check |
| --- | --- | --- | --- |
| B1 | Hide the selected stamp in view "Alle" | It leaves the page, with the suffix "1 von dir ausgeblendet". It survives a reload in the same scope. | B, L |
| B2 | View "Ausgeblendete", then unhide | It is listed there. After unhide it is back in "Alle" and the count disappears. | B |
| B3 | Hide pack `kma-muller` | No entries of that pack in "Alle"; they appear under "Ausgeblendete". The entry toggle shows the pack hint. | B |
| B4 | Set "Battlemap Wald" with 2 stamps and 1 tile | The stamp view shows 2 and the tile view shows 1. Membership overrides hiding inside the set view. | B, L |
| B5 | Limits: 13th set, 151st member, 501st hide, duplicate or empty name | Refused with a message. The stored raw string is byte-identical, and a spy sees **no `setItem` call**. | B |
| B6 | `custom:`, manifest-hidden, unlisted built-in, or tile-as-symbol in the stamp panel | Actions disabled. The record never contains such an ID. | B |
| B7 | A saved document using hidden and set entries | Restore, library open, import, PNG/ZIP export, credits and re-save behave as without hides. Normalized JSON is identical. The server accepts it. | B, S |
| B8 | Fixed IDs with `kenney:forest`, `kenney:mountains` and `kenney-cartography` hidden | The initial selection is still `kenney:forest`. Landmass decorations validate. | B |
| B9 | Place-symbol pickers | A hidden ID leaves "Aktuelle Symbolpalette" but stays under "Zuletzt gewählt" and as the current value. | B |
| B10 | Document side effects | No Undo step. Generation, autosave status, dirty marker and `rdMapmaker.summary()` are unchanged. | B |
| B11 | Reset with a set view active | The view returns to `""`. The stored record is unchanged. | B |
| B12 | Guest, account A and account B in one browser | Keys are `…:guest`, `…:user:A` and `…:user:B`. No scope sees another scope's choices. | B, L |
| B13 | Signed in, list fails (offline) | `unresolved`. A pre-seeded guest record is **not read or applied**. "Konto prüfen" or a library refresh adopts `user:<id>`. | B |
| B14 | Library returns 409 `account_changed` or a final 401 | `stale`. Personal state is cleared from memory and controls are disabled. No write. The note is shown. After reload, the current account's scope applies. | B |
| B16 | `localStorage` throws on read or write | Read: `unavailable`, and the palette works. Write: refused with a toast; the stored value is unchanged and memory holds the base. | B |
| B17 | Unavailable stored IDs (a fixture removes a pack) | They are retained. An **unrelated** hide keeps them in the same order. The set view shows the count. Cleanup is disabled while a pack failed; explicit cleanup in a full-load session removes only the unlisted ones. | B |
| B19 | Set name `<img src=x onerror=…>`, and a name equal to a UI source string | Shown literally and untranslated. No markup runs. | B |
| B20 | Two tabs, sequential | A hide in tab 1 re-renders tab 2. A later hide in tab 2 keeps tab 1's hide. | B |
| B21 | Render budget with a set view and 500 hides | No extra request (including `/api/auth/check`) and no decode beyond the lazy thumbnails of the visible page | B |

**Slice B: Atlas, replacing the draft's B15 (finding 1)**

| ID | Scenario | Expected | Check |
| --- | --- | --- | --- |
| B15a | A world Editor opens the Atlas editor | Personal controls are present. The scope key is `…:user:<editor id>`. Hides that user made in the normal Mapmaker apply. | B, L |
| B15b | Hide in Atlas, then open the normal Mapmaker as the same user | The hide is present: same key, same record | B |
| B15c | World owner and Editor on one world | The owner's hides do not apply to the Editor, and the reverse | B |
| B15d | Inspect `localStorage` after Atlas actions | No key or value contains the world ID or a map ID | B |
| B15e | Atlas invariants | `ed.drafts === null`. No DraftStore is created by personal actions. The reload warning test (`test_atlas_browser.py:52-61`) is unchanged and green. | B |
| B15f | Atlas save with hides and sets | The PUT body document is identical to one without hides. Lease and revision behavior are unchanged. | B |

**Slice B: protection and units (finding 3)**

| ID | Scenario | Expected | Check |
| --- | --- | --- | --- |
| B18 | Stored value is `schema:2`, an unknown key, corrupt JSON, an invalid member, or an over-limit count | Each is protected: not applied, mutations disabled. After attempted actions the raw value is byte-identical. | B |
| B31 | Size bounds | A generated worst-case valid record (121,816 units) is accepted. A 131,073-unit value is protected, **with no `JSON.parse` call** (spy). | B |
| B30 | Scoped reset | The confirmation names the account ("{name}") or "ohne Anmeldung" and the protected reason. It removes only that key; other scopes, recent colors and landmass presets are untouched. If the raw value changed in another tab after the dialog opened, nothing is deleted. | B |

**Slice B: identity lifecycle (finding 4)**

| ID | Scenario | Expected | Check |
| --- | --- | --- | --- |
| B23 | A signed in; a second page in the same context logs out; **no library action**; page 1 tries a hide | `stale`. Nothing is written, and `user:A` is unchanged. No guest key appears. | B |
| B24 | As B23, but the second page signs in as B | The confirmation returns B → `stale`. `user:A` is unchanged. No `user:B` and no guest key. | B |
| B25 | **Delayed A response:** hold page 1's `/api/auth/check` (route interception); sign in as B in page 2; release | The action is refused and nothing is written. The test records whether `csrf_access_token` changed. A retry → `stale`. | B (G-B4) |
| B26 | Hold the check, fire `blur` or `visibilitychange`, release | Refused, nothing written. The next action issues a new check. | B |
| B27 | Check fails: network, timeout, 429, 500 | Refused. The record is unchanged and the state is not stale. Exactly the expected number of requests; no retry. | B |
| B28 | Request budget | Render, search, paging, focus and storage events issue 0 checks. N actions inside one epoch issue 1 check. After a blur, the next action issues exactly 1 more. | B |
| B29 | Expired access token with a refresh cookie | One refresh and one re-check → confirmed. The action succeeds. | B |
| B32 | Guest tab, then a sign-in in another page | The focus pre-check (or the next action) → `stale`. The guest key is not written after the sign-in. | B |

**Slice B: concurrency (finding 5)**

| ID | Scenario | Expected | Check |
| --- | --- | --- | --- |
| B22 | Forced interleaving (§6.6 b) | Storage holds Y only. After the storage event tab 1 shows X un-hidden. This documents last-writer-wins. | B |

**Slice C** (only after gates G-C1 to G-C6)

| ID | Scenario | Expected | Check |
| --- | --- | --- | --- |
| C1 | Untouched upload or pixel dialog | `"unspecified"` stored (pixel: style `pixel`, perspective `"unspecified"`). The document is v2 with the token. Listed under "Ohne Angabe". | B |
| C2 | Parity cases I1–I9 | Client and server give identical results and error classes | S, B |
| C3 | Reader without the token | Explicit refusal naming the token. The draft is held, and library or Atlas bytes are untouched. | S, B |
| C4 | Pre-R0 cached-tab exposure | Covered by the settled fence (G-C2), with recorded evidence | per R0 |
| C5 | Explicit selections only | Round trip as v1, byte-shape unchanged from today | S, B |
| C6 | Package export/import with `"unspecified"` | As the recorded FV10 stance (G-C5) | B |
| C7 | Existing tests | Unchanged, or the approved replacements are at least as strict (§7.7) | review |
| C8 | Co-occurrence with the FV16 token | Both tokens in `requires`. Each is dropped independently when unused. | S |

**Other**

| ID | Scenario | Expected | Check |
| --- | --- | --- | --- |
| T1 | Clipped tree | Stays open until an ID is supplied. Generic crop tests are not cited as a fix. | Monitor |
| G1 | Art and rights | No new asset files, no catalog or manifest change, no generated content in any diff | review |

## 12. Risks and tradeoffs

| Severity | Item | Handling |
| --- | --- | --- |
| High (constraint) | Personal choices must never affect resolvability or saved content. | D4, §6.10, B7–B10, B15e–B15f |
| Medium (accepted tradeoff) | Persistence is device-local: no sync, lost when browser data is cleared, kept after logout. | Disclosed, with a scoped reset. Same precedent as the per-account drafts. |
| Medium (**blocked**) | Own-image defaults cannot be told apart from declarations until C ships. | §7. Gates G-C1 to G-C6. Visible in Monitor. |
| Medium | Shared files: `ui.js`/`index.html` with FV09/FV12/FV03; `library.js`; `atlas-bridge.js` with the Atlas owner; C's files with R0/FV10/FV16. | The coordinator assigns base and ownership. Order A → B, and C is gated. B's Atlas hunk is a single call. |
| Medium (usability; safety resolved) | The effective live rate limit for `/api/auth/check` cannot be read from the repo. | The budget is bounded (§6.2.9) and fail-closed on 429. G-B3: Codex records the live value before B ships. If routine use would be refused, B stays unreleased; fail-closed is never relaxed. |
| Resolved (was Medium) | The Atlas world ID versus the user scope | D6, §6.3, B15a–B15f |
| Resolved (was Medium) | Identity lifecycle for local-only actions | D9, §6.2, B23–B29, B32 |
| Resolved (was Medium) | Units, read bounds and protection | D10, §6.4, B5, B18, B30, B31 |
| Low | Last-writer-wins between tabs | §6.6, B20, B22 |
| Low | A delayed matching A response with neither a cookie nor an epoch change (headless only) | §6.2.5. Lands only in A's own record. G-B4 records the evidence. |
| Low | The palette briefly renders unfiltered before the scope is adopted. | Accepted: preferences only, no data exposure |
| Low | Stale clears the personal view mid-session, for example after login expiry. | Intentional, for privacy. The note explains how to reload. |
| Low | Guest choices are not migrated into an account. | Explicit boundary |
| Low | A hidden `kenney:forest` can still be the initial selection. | Intended: selection is not listing (B8) |
| Low | Legacy documents keep their filled traits even after C. | Documented residual |
| Open input | Clipped-tree ID | §8, T1 |

No Critical finding and no High security or privacy finding:
- no `custom:` ID or image byte leaves the document;
- no new endpoint, cookie or auth path;
- no human-decision trigger. No owner permission is requested.

## 13. Rollout and rollback

- **A and B** are static client assets only. Rollback is the previous image.
  - Under older code the records are inert, because unknown `localStorage` keys are ignored.
  - There is no migration and no server change.
  - A later B version that changes the record must use `schema: 2`. This version then protects
    that record instead of overwriting it (§6.4 step 6).
- **C** follows R0's token rollout (§7.4). Rollback must stay at or above R0. There is no DB
  change.
- **Each slice is its own functional slice** with the AGENTS live-delivery record: journey, roles,
  acceptance, source commit, image identity, checks, live verification and rollback reference.

## 14. Deploy handoff (to Codex) and remaining gates

1. **Review this revised design.** Approve or amend D1–D11. A and B may be approved without C.
2. **Gates for A and B:**

   | Gate | Requirement |
   | --- | --- |
   | G-A1 | Approval of A. Base and ownership of `ui.js`, `index.html`, CSS and i18n on the integrated FV09/FV12/FV03 state. |
   | G-B1 | Approval of B, including D6, D9, D10 and D11. Ownership of `catalog-personal.js` (new) plus the hooks in `library.js` and `atlas-bridge.js`. The Atlas file owner agrees to the single `adoptIdentity` call. |
   | G-B2 | The full gauntlet is green with B1–B32 added. No existing test is modified, weakened or skipped, including `test_atlas_browser.py`, `test_c27_mapmaker_browser.py` and `test_mapmaker_browser.py`. |
   | G-B3 | A read-only record of the effective live limiter default for `/api/auth/check`, before B's release (§6.2.9). |
   | G-B4 | B25's evidence on whether a login as another user changes `csrf_access_token`. If not, the Low residual is recorded in Monitor. |
   | G-B5 | Live verification on `https://vtt.roll-drauf.de` through the normal UI: A1, B1, B4, B12, B15a and B23. Use a guest, two dedicated test accounts and a dedicated test world with an Editor. No real user data or quota. Record the journey, roles, commit, image and rollback image. |

3. **Order of work:** A, then B, then C once its gates clear. Make no other changes.
4. **C stays blocked** until G-C1 to G-C6 (§7.8). Its existing tests are untouched until then.
5. **Monitor keeps these open:**
   - T1, the clipped-tree ID;
   - the own-image residual until C;
   - the catalog-level classification beyond authored metadata, which needs an authored source;
   - N08 (no demonstrated gap; FV16 route);
   - the persistence tradeoff;
   - G-B4 if it applies.

## 15. Status, artifacts and next step

- **Status:** revised Apply complete. Not approved. No implementation.
- **Artifact:** this file, retained as a durable doc. The draft and the coordinator review are
  unchanged inputs.
- **Verification:** none run. This is an Apply pass with file tools only.
- **Next step:**
  1. A coordinator review of this revision.
  2. If accepted, the exact base and ownership for slice A, then B.
  3. C waits for its gates.
