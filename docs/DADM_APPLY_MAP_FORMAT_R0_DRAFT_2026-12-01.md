# DAD-M Apply DRAFT — R0 map-format compatibility gate and draft recovery

Date: 2026-12-01 · Phase: **Apply, draft for root review** · Task: R0 (compatibility/recovery foundation
of the shared FV05/FV09/FV10 map-format contract) · Author: Claude (file tools only).

**Status.** Design only. No code, test, catalog, register or other document was changed; this is the only
file written. No command, test, browser, network, DB, production or image access. Nothing here is green,
delivered or live. Root reviews before any implementation is assigned. Codex owns tests, integration,
push, deploy and live evidence.

**Authority.** `docs/DADM_APPLY_MAP_FORMAT_COORDINATOR_REVIEW_2026-12-01.md` (root review) overrides the shared
draft `docs/DADM_APPLY_MAP_FORMAT_FV05_FV09_FV10_DRAFT_2026-11-30.md`. This draft replaces the shared draft's R0
parts (§4.2–4.4 R0 rows, §9 R0 row, §10 R0, §11 R-1/R-3, §13 R0) and resolves review items 1–4 for R0
only. Items 5–6 stay open for later slices (§12). Token slices S-T … S-AS stay proposals.

## 1. Source rechecked (this worktree, narrow)

| Fact | Where |
|---|---|
| Client gate: object → `format` → `raw.version !== 1` → size; `validateAssets` (base64 + `pngDimensions`) runs before the layer loop and raster decode | `vtt/static/mapmaker/js/document.js:250-253,279-282,306,355-388` |
| Server gate: one combined `require` (dict, format, `type(version) is int`, `== 1`); `custom_assets` decodes + PIL-opens images before the layer loop | `vtt/mapmaker_document.py:147-150,173,118-136` |
| Errors: client `ValidationError` (message only), server `InvalidDocument(ValueError)` (message only) | `document.js:96,209`; `mapmaker_document.py:44-50` |
| Library save maps every `InvalidDocument` to 400 `invalid_document`; Atlas wraps it in `AtlasError` `invalid_atlas`, message passed through | `vtt/endpoints/mapmaker.py:159-162`; `vtt/atlas_domain.py:102-103`; `vtt/atlas.py:46` |
| Serializer always emits `version: 1`, key order format/version/meta/size/sea/layers/assets?, sets `meta.modified` to now | `document.js:674-708` |
| DraftStore: DB `rd-mapmaker` v1, store `drafts`, key `autosave` or `autosave:<scope>`; account scope `user:<id>`; one `put` per save | `storage.js:5-7,18-64`; `library.js:66-67` |
| Scope can switch mid-session to `user:<id>` without a load | `library.js:140-143` |
| Draft record `{savedAt, doc, fileClean, library}`; autosave serializes with `"binary"` (raster/asset `pngBytes`) | `app.js:1862-1869` |
| Restore: dialog first (`askRestore`), validation only after "yes"; any failure → `showError` → empty map → library; next edit autosaves over the draft key. "Zur Kartenauswahl" also leads to overwrite | `app.js:141-177`; `ui.js:2079-2096` |
| Atlas mode has no draft store | `atlas-bridge.js:9` |
| Editor loads `js/app.js` unversioned; nested imports unversioned; repo `infra/nginx/nginx.conf` has no cache directive; API blueprints send `private, no-store`, static files not checked | `index.html:15`; `endpoints/mapmaker.py:39-43` |
| First path curve: `moveTo(P0)`, then quadratic control `P1`, end `mid(P1,P2)` | `render.js:97-106` |
| Existing tests relying on today's behaviour | `test_review_maps_server.py:190` (`invalid_document`), `test_mapmaker_browser.py:667` (`version == 1`), `:762-789` and `:1462-1463` (restore/decline) |

## 2. Design summary

| # | Decision (recommendation, root decides) | Why |
|---|---|---|
| R0-1 | Gate = fixed 9-step table on 3 top-level keys (§3.1), run before any other check and before any decode. | Review 4; cheap, bounded, no recursion. |
| R0-2 | Production capability registry is **empty**. R0 refuses every well-formed v2 document as unsupported and emits nothing new. | Review 4: empty registry rejects nonempty `requires`; no emittable token. |
| R0-3 | New classification lives on the error object (`reason`, `tokens`); existing messages, HTTP status and `code` values stay. | Preserve existing validation behaviour and API. |
| R0-4 | An unreadable draft is **moved** to one per-scope hold slot in a single IndexedDB readwrite transaction (get + put + delete). Commit or nothing. | Review 1: the only copy is never deleted before the replacement commits. |
| R0-5 | If the move cannot commit, the draft stays where it is and the tab enters **protected mode**: no automatic writes to that scope. | Review 1: failed quarantine keeps the original and blocks overwrite. |
| R0-6 | Recovery entry: File menu item "Gesicherter Entwurf …" + dialog (download, open if readable, discard). No URL, no archive. | Review 1: discoverable, explicit file path. |
| R0-7 | No IndexedDB version bump, no new object store, no server DB/schema, no dependency. | Constraint; the version-bump fence is deferred (§6.4). |
| R0-8 | "No loss" is claimed only for R0+ code. Pre-R0 tabs/caches and rollbacks below R0 are bounded, disclosed exposures with Deploy evidence. | Review 2. |
| R0-9 | Legacy compatibility = unchanged normalized shape, defaults and appearance under same-input/same-baseline comparison; no cross-encoder byte promise. | Review 3. |

## 3. Capability gate contract (review 4)

### 3.1 Gate table (both validators, same order)

| Step | Path | Accepted | Else `reason` | Message |
|---|---|---|---|---|
| 1 | document | plain object (JS `isPlainObject`, Py `dict`) | `format_invalid` | existing |
| 2 | `format` | `=== "rd-mapmaker"` | `format_invalid` | existing |
| 3 | `version` type | JS `Number.isInteger`; Py `type(v) is int` (bool excluded) | `format_invalid` | existing version text |
| 4 | `version` value | 1 or 2; integer ≥ 3 → `version_unsupported`; ≤ 0 → `format_invalid` | see left | existing version text |
| 5 | `requires` if v1 | key absent (`Object.hasOwn` / `in`), any value counts as present | `capability_inconsistent` | new M3 |
| 6 | `requires` if v2 | array / `list`, length 1–16 | `requires_invalid` | new M1 |
| 7 | each token | string matching `^[a-z][a-z0-9-]{0,31}$` | `requires_invalid` | new M1 |
| 8 | order | strictly ascending (ASCII; JS `<` equals Py `<`), so unique | `requires_invalid` | new M1 |
| 9 | membership | every token in this reader's registry | `capability_unsupported`, `tokens` = unknown ones | new M2 |

- Empty `requires: []` with v2 is `requires_invalid`: no conforming writer emits it (§3.4), so accepting it
  would add a path with no producer.
- v1 with `requires` (even `[]`) is `capability_inconsistent`. No writer has ever emitted the key; silently
  dropping it would read a capability claim as plain v1.
- Known existing divergence, unchanged by R0: JSON `1.0` parses to JS `1` (accepted) and to Python `1.0`
  (refused). Fixtures use integer literals and list this as a documented non-parity row, not a test case.
- Steps 1–9 touch at most 3 keys and 16 short strings. Nothing else is read.

### 3.2 Reason codes, messages and transport

| `reason` | Class for drafts | Notes |
|---|---|---|
| `format_invalid` | invalid | existing texts kept per side (client and server texts already differ) |
| `version_unsupported` | newer | existing "Nicht unterstützte Version {n}." (client) / existing server text |
| `requires_invalid` | invalid | M1 "Die Funktionsliste („requires“) der Karte ist ungültig." |
| `capability_unsupported` | newer | M2 "Diese Karte nutzt Funktionen einer neueren Kartenwerkstatt ({tokens}). Sie wurde nicht geöffnet und bleibt unverändert gespeichert." |
| `capability_inconsistent` | invalid | M3 "Die Karte ist widersprüchlich: Angaben einer neueren Version fehlen oder passen nicht zur Versionsnummer." |
| `invalid` | invalid | every existing check; default value |

- `{tokens}`: grammar-checked tokens, sorted, first 3 joined by ", ", then " +N" if more. Rendered via
  `textContent` only (existing `showError`, `ui.js:2033-2036`).
- Client: `ValidationError` gains `reason` (default `"invalid"`) and `tokens` (default `[]`); `fail()` is
  unchanged; new internal `failGate(reason, message, tokens)`. Client M1–M3 go through `VTTUi` and the
  Codex locale task.
- Server: `InvalidDocument(message, reason="invalid", tokens=())`; `require()` unchanged. Server M1–M3 are
  German literals like the existing server messages.
- HTTP unchanged: library 400 `invalid_document`, Atlas `invalid_atlas`, `error` text names the tokens.
  R0 adds no response field and owns no endpoint/Atlas file. Library/Atlas GET → open refuse client-side.

### 3.3 Validation order and decode guard

1. Gate steps 1–9 (§3.1).
2. Gated-key presence pass (§3.4), skipped entirely when the active registry has no rows (production R0).
3. Existing checks in their existing order, unchanged: size, meta, sea, layer count, own images
   (base64 decode, PNG header, SHA-256, PIL open), layers (raster decode), items, tiles, 50 MiB cap.

Guarantee: a refusal from steps 1–2 never runs `base64ToBytes`, `pngDimensions`, `sha256Hex`,
`base64.b64decode`, `hashlib` or `Image.open`, and never iterates tile `cells`, label text, lore, titles or
asset source/license strings. The restore path (§4.2) calls the gate alone before showing any dialog.

### 3.4 Gated-key table and writer rule (mechanism shipped empty)

Registry shape, identical on both sides: `{ token: [[scope, key], …] }`, frozen
(`Object.freeze` / `MappingProxyType` of tuples). Scope enum and exact container path:

| Scope | Container | Bound |
|---|---|---|
| `doc` / `meta` / `sea` | `raw`, `raw.meta`, `raw.sea` | 3 objects |
| `layer` | `raw.layers[i]` | i < 32 |
| `effects` | `raw.layers[i].effects` (raster) | i < 32 |
| `tiles` | `raw.layers[i]` with `kind == "tiles"` (layer keys only; `cells` never read) | i < 32 |
| `asset` | `raw.assets[k]` | k < 32 |
| `stamp` / `path` / `label` | `raw.layers[i].items[j]` for kind `stamps` / `paths` / `labels` | ≤ 2000 items total |

- Check is own-key presence only. Values are never inspected. Non-object containers are skipped (the
  existing checks refuse them later). Scanning stops at the bounds; anything beyond is refused by the
  existing count checks. Cost ≤ ~2100 × rows key lookups.
- Present key whose token is not declared (including any v1 document) → `capability_inconsistent`,
  **regardless of value, including default values**.
- Declared token with no present key → accepted; dropped on re-emission.
- Writers emit a gated key only when its value differs from the default (absent = today's behaviour).
  `requiredFeatures(plain)` / `required_features(result)` = sorted tokens with ≥ 1 present row key in the
  **emitted** document. Non-empty → `version: 2` and `requires` inserted right after `version`; empty →
  exactly today's v1 object. A declared default-valued key is therefore normalized away and can turn the
  document back into v1.
- R0 production: registry `{}` → `requiredFeatures` is always `[]` → client and server emit only v1.

### 3.5 Registry immutability and parity fixtures

- Snapshot `tests/fixtures/map_format/capabilities.json` = `{}` in R0. Both sides assert their constant
  equals it. A later slice may only **append** a token with its rows; a shipped token's rows and meaning
  never change (an incompatible change needs a new token). Reviewers check the snapshot diff is append-only.
- Production tokens never start with `x-`. Tests use the synthetic registry
  `{"x-probe": [["label","probe"],["asset","probe"]]}` passed through the new optional `registry`
  argument; production writers never take that argument, so `x-probe` cannot be emitted.
- `tests/fixtures/map_format/compat_cases.json`: list of
  `{id, registry: "production"|"probe", doc, expect: {ok, reason?, tokens?, version?, requires?}}`.
  Docs are tiny synthetic JSON. Image fields, where present, are deliberately invalid strings
  (`"data:image/png;base64,!!!!"`), never images. Messages are not compared (they already differ).
- Minimum rows: version `"2"`, `2.5`, `true`, `0`, `-1`, `3`; v1 + `requires` `[]`, `["a"]`, `null`;
  v2 + `requires` missing, `null`, `"a"`, `{}`, `[]`, 17 tokens, `["A"]`, `["1a"]`, `["a_b"]`, 33 chars,
  `[1]`, `["b","a"]`, `["a","a"]`, `["zz-future"]`, `["a","b","c","d"]` (3 shown +1); probe registry:
  v1 + `probe` on a label (also with default value) → inconsistent, v2 `["x-probe"]` + key → ok, v2
  declared unused → ok and re-emitted as v1, v2 `["x-probe"]` + undeclared extra token → unsupported.
- pytest runs every case through `normalize_document`; the browser test runs the same file through
  `validateDocument` (and `serialize` for re-emission rows). Both must match `expect` exactly.

## 4. Draft hold and recovery (review 1)

### 4.1 Keys and record (same store, no schema change)

- Hold key = `"held:" + draftKey` → `held:autosave` (guest) or `held:autosave:user:<accountId>`. Pre-R0 code
  reads only `autosave*` keys (`storage.js:7,21`) and never touches it.
- **At most one hold record per scope.** Value:
  `{kind:"rd-mapmaker-held-draft", v:1, heldAt, reason:"newer"|"invalid", code, tokens(≤3), tokenCount(≤16),
  version, identity, draft}`.
- `draft` is the value returned by `get(draftKey)` **inside the hold transaction** (a fresh structured
  clone, binary `pngBytes` included), not the copy that went through validation. R0 never normalizes,
  re-serializes or mutates it.
- `identity = savedAt|version|requires.join(",")|binaryBytes`, where `binaryBytes` sums `byteLength` of
  `doc.layers[i].pngBytes` (i < 32) and `doc.assets[k].pngBytes` (k < 32). Cheap, no hashing.
- Metadata overhead < 1 KiB. Content is moved, not copied, so after commit storage use is unchanged.

### 4.2 Restore flow (replaces `app.js:141-177` branch; Atlas unchanged)

1. Load draft as today; additionally `loadHeld()` (failure → treated as none, no error dialog).
2. If `draft.doc`: run the gate (§3.1) only. Gate refusal → skip `askRestore`, go to step 4 with that
   reason.
3. Gate passed → existing `askRestore`. "Yes" → existing validation/materialize. `ValidationError` →
   step 4 with its reason. Any other error (`ensureDocumentImages`, `materialize`, memory) is treated as
   transient: no move, **protected mode** (§4.4), draft retried on next load. "Zur Kartenauswahl" keeps
   today's semantics (user declined a readable-gate draft).
4. `hold()` (§4.3); show the outcome message (§4.6) in the existing error dialog; continue to the
   existing empty map + library. The store is marked inspected.

### 4.3 Atomic hold transaction and outcomes

One `readwrite` transaction on `drafts`: `get(draftKey)` → `get(heldKey)` → decide → writes.

| Condition inside the tx | Writes | Outcome |
|---|---|---|
| draft key missing or identity ≠ classified | none | `gone` (another tab moved/replaced it); if held identity = classified → `already_held` |
| held slot empty | `put(record, heldKey)`, `delete(draftKey)` | `held` |
| held slot has same identity | `put(record, heldKey)` (dedup overwrite), `delete(draftKey)` | `already_held` |
| held slot has different identity | none | `protected` (slot occupied) |
| `abort`/`error` (QuotaExceededError, UnknownError, InvalidStateError) | rolled back by IndexedDB | `protected` (`quota` / `error`) |
| store unavailable (`AutosaveUnavailable`) | none | existing `unavailable` state; nothing can overwrite either |

The held slot is overwritten only by the same identity or by explicit discard, never by a different record.

### 4.4 Protected mode (per DraftStore instance, i.e. per scope and tab)

- `DraftStore.save()` rejects with new `DraftProtected` before opening a transaction.
- `scheduleAutosave` returns early; status state `held`: "Autosave pausiert – ein Entwurf wird
  geschützt (Datei → Gesicherter Entwurf)". `needsLeaveWarning` treats it like no autosave.
- Library save, file save and export stay available.
- Ends only by explicit discard of the blocking record in the recovery dialog (then the hold is retried
  once) or by reload. No automatic retry loop.

### 4.5 First-write guard, precedence and release

- **First-write guard.** A DraftStore whose key was not loaded in this tab (scope switch,
  `library.js:140-143`) runs its first `save` as one tx: `get(draftKey)`; if the value has a `doc` that
  fails the gate, perform the §4.3 hold in the same tx and then `put` the new record; slot occupied
  → abort, `protected`. Then `inspected = true`; later saves are plain `put`. Deep-invalid v1 drafts in
  a switched scope are overwritten as today (gate only, no full validation; disclosed).
- **Precedence.** An ordinary draft at the draft key always gets the existing restore dialog first.
  A held record never auto-opens, never displaces or blocks the ordinary draft, and is offered only by
  a startup toast and the File menu.
- **Open (readers whose registry covers the record).** Uses existing `confirmReplace`, validates
  `held.draft.doc` with `rasterSource:"binary"`, loads it, remembers its identity. The next successful
  autosave writes the draft key and deletes the held key **in the same tx** if the identity still
  matches. If autosave fails or is unavailable, the held record stays.

### 4.6 Recovery entry and messages

- `index.html`: File menu button `heldDraftBtn` "Gesicherter Entwurf …", hidden unless the current scope
  has a held record or the tab is protected; `<dialog id="heldDraftDialog">` listing at most 2 entries
  (held slot, and the blocked draft-key record in protected mode): title (≤ 80 chars), saved time,
  reason text, tokens. Buttons: "Als Datei herunterladen", "Öffnen" (only if the gate passes here),
  "Löschen …" (second confirmation inside the dialog), "Schließen". Keyboard reachable, primary focused.
- Download: `JSON.stringify` of `draft.doc` with `layers[i].pngBytes`/`assets[k].pngBytes` replaced by
  `png` data URLs (bytes unchanged); a replacer refuses any other binary value with an explicit message
  and keeps the record. File name `<slug>-gesichert.rdmap.json`. Download never deletes anything.
- Outcome messages (new literals): held/newer "Dieser Entwurf stammt aus einer neueren Kartenwerkstatt
  ({tokens}) und wurde sicher aufbewahrt: Datei → Gesicherter Entwurf."; held/invalid "Der lokale
  Entwurf konnte nicht gelesen werden ({message}). Er wurde unverändert aufbewahrt: Datei → Gesicherter
  Entwurf."; protected "Der lokale Entwurf konnte weder geladen noch umgelagert werden. Autosave ist
  pausiert, damit er nicht überschrieben wird. Datei → Gesicherter Entwurf: herunterladen oder löschen."
- Malformed held value (wrong `kind`/`v`, no `draft`): listed as damaged with download (if JSON-able)
  and discard only; never deleted automatically.

## 5. Legacy compatibility (review 3)

- R0 changes no v1 normalization rule, default, appearance or serializer output. The only v1 behaviour
  change is the reserved top-level `requires` key (§3.1 step 5). Error objects gain fields; texts,
  HTTP status and codes are unchanged. R0 owns no `render.js` hunk.
- Comparisons are **same input, same baseline, same environment** only:
  - **C1 server.** Codex captures goldens from the assigned integration base *before* R0 hunks
    (`normalize_document` result + encoded bytes for every existing legacy fixture, same interpreter
    and `json.dumps` settings). R0 must reproduce them. Input `png` strings are kept verbatim
    (`mapmaker_document.py:139`).
  - **C2 client.** Same browser build: `serialize(materialize(validateDocument(F)))` equals the
    pre-R0 capture as parsed JSON except `meta.modified` (always "now", `document.js:683`). Own-image
    bytes must be byte-identical to input (content-hash IDs). Raster layers compare by decoded RGBA,
    not compressed bytes.
  - **C3 appearance.** Existing pixel/golden tests stay unchanged and green.
- Not promised: identical PNG or JSON bytes across browsers, encoders (the FV18 exact-PNG candidate
  changes compressed raster bytes) or Python versions. Original custom PNG bytes are always retained.

## 6. Stale readers, caches and rollback (review 2)

1. **Claim boundary.** R0+ code never deletes or overwrites a draft it cannot read, except by explicit
   discard, within the first-write-guard and multi-tab limits (§11). Nothing is claimed for pre-R0 code.
2. **Pre-R0 exposure.** Pre-R0 code can still run after R0 is live: tabs opened before the deploy,
   cached `index.html`/`js/*.js` (unversioned imports; static cache headers unknown), or a rollback below
   R0. Such a page restoring a v2 draft shows "Nicht unterstützte Version 2.", loads an empty map and
   may overwrite the draft. Exposure starts only when a token slice writes v2 drafts.
3. **Evidence Codex records at R0 Deploy** (before any token slice): production response headers
   (`Cache-Control`, `Expires`, `ETag`, `Last-Modified`, `Age`, proxy) for `/mapmaker/index.html`,
   `js/app.js`, `js/document.js`, `js/storage.js`; whether a service worker controls `/mapmaker/`; R0
   live time. The first token slice's Apply cites this and states the residual window. If the headers
   allow long or heuristic caching, root decides a separate bounded cache-header task before that slice.
4. **Deferred fence (recommendation for the first token slice, not R0).** Opening IndexedDB at
   version 2 with the same store would make pre-R0 pages fail with `AutosaveUnavailable` instead of
   overwriting. Not in R0: it is a client DB version change and blocks while old tabs hold v1
   connections. R0 prepares it: `db.onversionchange = () => { db.close(); dbPromise = null; }`.
5. **Supported rollback.** R0 → pre-R0 before any token slice: safe; held keys stay inert and reappear
   after redeploy. After a token slice: supported targets are images ≥ R0 (routine root/Codex
   decision). A rollback below R0 then is a degraded incident mode with the consequence in item 2;
   stored library/Atlas documents stay untouched and are refused explicitly until redeploy. No new
   owner approval gate.

## 7. Interfaces

```text
document.js  export const CAPABILITIES = Object.freeze({});            // R0 empty
             export const CAPABILITY_SCOPES = [...10 scopes, §3.4];
             export function checkCapabilities(raw, registry = CAPABILITIES)
                 -> { version, requires }  | throws ValidationError{reason, tokens}
             export function requiredFeatures(plainDoc, registry = CAPABILITIES) -> string[]
             validateDocument(raw, { knownAssets, rasterSource, registry = CAPABILITIES })
             ValidationError: + reason (default "invalid"), + tokens (default [])
             serialize(): unchanged signature; version/requires from requiredFeatures (R0: v1)
mapmaker_document.py  CAPABILITIES = MappingProxyType({})
             check_capabilities(raw, registry=CAPABILITIES); required_features(doc, registry=CAPABILITIES)
             normalize_document(raw, registry=CAPABILITIES)
             InvalidDocument(message, reason="invalid", tokens=())
storage.js   DraftStore: + heldKey, inspected, protectedReason
             loadHeld() -> record|null; hold(draft, gate) -> {outcome, reason}
             save(record, { releaseIdentity? }); discardHeld(); discardDraft()  // explicit only
             export class DraftProtected extends Error
app.js       init restore branch (§4.2); scheduleAutosave/runAutosave/needsLeaveWarning (§4.4);
             openHeld(), downloadHeld(), refreshHeldDraft()
ui.js        heldDraftDialog binding; STATUS_TEXT.held
```

## 8. Acceptance criteria (Codex executes; nothing run here)

- **A1** Every `compat_cases.json` row gives the expected result on server and client; both registry
  constants equal `capabilities.json` (`{}`).
- **A2 decode guard.** Server: with `base64.b64decode`, `hashlib.sha256` and `Image.open` spied, rows
  refused by steps 1–9 (incl. invalid image strings and a raster layer) record zero calls. Client: the
  same rows return the gate reason, never an image error.
- **A3** Production `requiredFeatures` is `[]` for every legacy fixture; `serialize` output has
  `version: 1`, no `requires`, today's key order; the server never emits v2.
- **A4** C1–C3 (§5) hold. Existing tests stay unchanged: `test_review_maps_server.py:190`,
  `test_mapmaker_browser.py:667,762-789,1462-1463`, all restore-dialog users (e.g.
  `test_fv06_brush_controls_browser.py:39`, `test_landmass_browser.py:51`). No test is weakened.
- **A5 newer draft.** A seeded draft `version 2, requires ["zz-future"]` (synthetic, built in test code)
  shows no restore dialog, an error naming `zz-future`, an empty map, an empty draft key and a held record
  whose `draft` deep-equals the seeded value (binary bytes equal). An edit autosaves an ordinary draft;
  reload shows the ordinary restore dialog first, then the held toast/menu; the held record is unchanged.
- **A6 invalid draft.** A v1 draft failing full validation after "yes" is held as `invalid`; "Öffnen" is
  not offered; download is.
- **A7 transient.** An injected `ensureDocumentImages` failure moves nothing, enters protected mode; the
  draft key keeps its `savedAt` after edits plus 3 s; reload offers it again.
- **A8 recovery dialog.** Download parses to the original doc with `pngBytes` → `png` (decoded bytes
  identical). Two-step discard deletes only that key; the menu item hides afterwards.
- **A9 open/release.** A test-seeded held record readable by the current reader opens via
  `confirmReplace`; the first autosave writes the draft and deletes the held key in one tx; with autosave
  forced to fail the held record stays.
- **A10 guard.** After a simulated scope switch onto a key holding a gate-refused draft, the first
  autosave holds it and writes the new record in one tx.
- **A11** Atlas editor shows no held UI and creates no keys. Library/Atlas/file open of the synthetic v2
  doc show M2 naming the token; stored bytes unchanged (library GET returns them raw).

## 9. Resource and failure tests

| ID | Injection | Expected |
|---|---|---|
| F1 | `QuotaExceededError` on `put(heldKey)` | tx aborts; draft key value identical; `protected`; no autosave writes; download works; discard unlocks |
| F2 | `tx.abort()` after put, before complete | original intact, nothing held |
| F3 | held slot has a different identity | `protected`; both records intact; dialog lists both |
| F4 | held slot has the same identity | `already_held`; one record |
| F5 | two tabs start on the same unreadable draft | exactly one held record, empty draft key, no exception |
| F6 | IndexedDB missing/blocked | existing `unavailable` path; nothing moved |
| F7 | ~45 MiB synthetic random binary draft | hold commits; draft key absent after commit; download completes within the test timeout |
| F8 | malformed held value | shown as damaged; never auto-deleted |
| F9 | unexpected binary outside the two positions | download refused explicitly; record kept |
| F10 | test page opens the DB at version 2 | R0 tab closes its connection; next autosave reports `unavailable`; no loop |
| F11 | 1000 random gate-refused docs incl. 17×32-char tokens | each refused within the gate; no decode spy call |

All data is synthetic and generated in test code. No art, no images from packs.

## 10. Rollout and recovery

- R0 is format-inert: v1 in, v1 out; every v2 refused explicitly. No migration, no server DB or schema
  change, no IndexedDB version change, no dependency, no feature token.
- Order: Codex captures C1/C2 baselines on the assigned base → R0 hunks → new tests → locale task for
  new client literals → full gauntlet (`docs/GAUNTLET.md`) → push/deploy → live acceptance (A5 with a
  synthetic draft in a test browser profile, A11 file open) → §6.3 evidence → R0 recorded as rollback
  reference.
- Recovery: R0 rolls back cleanly to the previous image (held keys inert). Token slices may go live only
  after R0 is live, recorded, and §6.3 evidence exists.

## 11. Risks and tradeoffs

| Sev. | Risk | Handling |
|---|---|---|
| Medium | Pre-R0 pages (open tabs, caches, rollback below R0) overwrite v2 drafts | Bounded claim (§6); evidence before first token slice; deferred IDB fence |
| Medium | Parity drift between validators | One fixture file, registry snapshot, append-only rule |
| Low-Med | Two tabs on one scope: last writer wins (existing); an R0 tab already past its first write can overwrite a newer tab's v2 draft | Unchanged existing race; disclosed |
| Low-Med | Deep-invalid v1 draft in a switched scope is overwritten (gate-only guard) | Today's behaviour; full validation per first write would be too costly |
| Low | Protected mode pauses autosave until explicit action | Status + leave warning + library/file save remain |
| Low | Held slot of one record can block a second, different unreadable draft | Protected mode, never loss; user discards explicitly |
| Low | `1.0` version parity gap (existing) | Documented, unchanged |

Tradeoff: a little fixed code in both validators and DraftStore in exchange for explicit refusal and a
recoverable draft instead of a silent empty map.

## 12. Later-slice items kept open (not resolved here)

- **Review 5, S-PN path geometry — unresolved.** Legacy first curve is `moveTo(P0)`,
  `quadraticCurveTo(P1, mid(P1,P2))` (`render.js:99-104`); shared draft §5.3 starts at `mid(P0,P1)` and its
  round=1 equivalence claim is false. S-PN must keep the exact legacy branch when no node override
  exists and prove it with goldens. Not part of R0.
- **Review 6, S-LT/S-LA glyph layout — unresolved.** Grapheme clusters, combining marks, joined scripts
  and font shaping (Bad Script joins) need an explicit contract and supported-font evidence before code.
- **Review 7.** Q2 flip, Q5 presets, Q6 bound, Q7 edit transactions, Q8 package representation, Q9
  declaration versioning are root design decisions. The FV05 snap pattern and the FV16 publication
  surfaces remain owner-pending; this draft answers neither.
- Retained scope: S-T, S-PS, S-PN, S-PM, S-PP, S-LT, S-LA, S-AE, S-AS stay proposals with their FV05/FV09/FV10
  register scope. Source credit and art restrictions unchanged; no art generation, no credit change.

## 13. Deploy handoff (R0 only; integrate by hunk on the root-assigned base)

The worktree carries uncommitted candidates in several of these files; Deploy uses the exact base
root assigns and never copies whole files.

| Path | Ownership |
|---|---|
| `vtt/mapmaker_document.py` | gate, registry, `required_features`, `InvalidDocument` fields, `normalize_document(registry=)` |
| `vtt/static/mapmaker/js/document.js` | gate, registry, `requiredFeatures`, `ValidationError` fields, `serialize` version line |
| `vtt/static/mapmaker/js/storage.js` | hold key/record, atomic tx, protected mode, first-write guard, release, `onversionchange` |
| `vtt/static/mapmaker/js/app.js` | restore branch `:141-177`, autosave/leave-warning hunks, held actions |
| `vtt/static/mapmaker/js/ui.js` | held dialog binding, `held` status text |
| `vtt/static/mapmaker/js/library.js` | one hunk at `:140-143`: refresh held state after scope switch |
| `vtt/static/mapmaker/index.html` | File-menu button, `heldDraftDialog` markup |
| `vtt/static/i18n/ui.de.json`, `ui.en.json` | via Codex locale task/catalog generation only |
| new: `tests/test_map_format_compat_server.py`, `tests/test_map_format_compat_browser.py`, `tests/test_mapmaker_held_draft_browser.py`, `tests/fixtures/map_format/{compat_cases,capabilities}.json`, Codex-captured legacy goldens under `tests/fixtures/map_format/legacy/` | R0 tests |

Not owned: `render.js`, `endpoints/mapmaker.py`, `atlas.py`, `atlas_domain.py`, `atlas-bridge.js`, any
pack, art, credits or register file.

## 14. Limitations

- Nothing was run. Statements come from reading the cited lines in this worktree.
- Not verified: production static cache headers, service workers, live image vs worktree, browser
  IndexedDB quota behaviour for the F7 size, legacy fixture lines cited from the shared draft
  (`test_review_maps_server.py:59-68`, `test_mapmaker_library.py:91`).
- The live/gauntlet facts in the shared draft are coordinator statements, not rechecked here.
