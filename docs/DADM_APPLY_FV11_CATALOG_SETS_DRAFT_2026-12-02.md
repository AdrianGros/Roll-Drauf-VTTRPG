# Apply FV11 (draft): honest catalog filters, personal sets and hidden assets

Phase: **Apply, draft for Codex approval**. Task: FV11. Date: 2026-12-02. Profile: smallest
(`fast`) runtime cards plus the Apply card.

**Scope of this pass**
- This file is the only write. No runtime source, test, catalog, config, migration, register
  or existing doc was changed.
- No command, test, git, browser, network, database, production or nested-agent use took
  place.
- No image or art file was opened. Evidence comes from source, metadata JSON and docs read
  with file tools.
- Codex owns approval, implementation, tests, the full gauntlet, integration and live release.
- This packet is independent of the active Codex navigation CSS release. It touches only
  Mapmaker files and no shared navigation or `review-web` CSS.

**Evidence base**
- This worktree, `fix/fv09-optional-undo-20261130`. The session snapshot gives HEAD
  `446f81909`, with uncommitted FV09/FV12/FV01 edits in `ui.js`, `index.html`, `app.js` and
  others.
- Line numbers below are from that working copy. Re-anchor by symbol on the integration base.
- The FV16 own-image fields (`origin`, `rightsConfirmed`) are **not** present in this
  worktree: a search of `document.js` finds neither.

## 1. Input summary

- **Packet:** `docs/plans/VTT_NEXT_FULL_VERSION_2026-11-23.json:385-407` and `.md:232-248`.
  It requires:
  - an audit before assigning traits;
  - keeping the delivered unknown bucket, counts and reset;
  - personal hides and sets with a defined scope and persistence;
  - stable project asset IDs;
  - art only for demonstrated gaps;
  - checking the clipped tree against its exact source/crop.
- **Discover:** `docs/DADM_DISCOVER_FV11_CATALOG_SETS_2026-11-30.md`, with its coordinator
  review `..._COORDINATOR_REVIEW_2026-11-30.md`.
- **Source facts accepted from the coordinator** (metadata-only parse):
  - 31 packs, 91,060 raw rows, 91,060 distinct catalog IDs and 0 duplicate IDs.
  - 83,424 rows have `pixelArt:true`; 7,636 have `false` or no value.
  - The 6 built-ins give 91,066 known IDs.
  - These are catalog entries, not unique artworks.
- **What the catalog does and does not say:**
  - No entry has literal `style`, `perspective`, `category`, `tags`, `intendedUse` or
    `resolution` keys.
  - The authored `group` is the existing category.
  - `pixelArt` is a render hint that is reused as the only style claim. `false` or absent
    does **not** mean painted.
- **Registration and resolvability:**
  - The first registration of an ID wins (`stamps.js:194-197`).
  - Manifest-hidden entries stay resolvable (`stamps.js:234,245`), and the server knows them
    (`mapmaker_document.py` `known_assets`).
- **Binding constraints:**
  - No generated or derived art and no Ducky generative use.
  - Do not invent tags, style, perspective, rights or translations.
  - The clipped-tree ID is unknown.
  - Unavailable rules content is owner-deferred, but its technical packets are retained.
  - The FV17 0 % report stays closed.

## 2. Design summary (decisions)

| # | Decision | Justification |
| --- | --- | --- |
| D1 | **No new catalog claims.** Category = authored `group`. Style = `pixel` only for `pixelArt === true`, else `null` ("Ohne Angabe"). Perspective = `null` for every catalog and built-in entry. No intended-use or resolution trait is added. | The audit found no other authored source. Six packs mention "isometric" only in pack provenance, which is not a reviewed per-entry claim (coordinator review). |
| D2 | **Tile palette gets trait-filter parity** (slice A): style, perspective, "Ohne Angabe", undeclared count and reset. No category select is added. | Closes the Discover Medium "tile palette lacks parity" with the delivered stamp contract. Search already matches the group name (`stamps.js:196`). |
| D3 | **Personal hides and named sets are browser-local, scoped per account or guest** (slice B). There is no DB schema and no API. | This is the smallest complete behavior; see §6.1. |
| D4 | **The personal layer is a read-only overlay at render time.** It never mutates `palette.stamps`, `palette.groups` or `palette.tileGroups`. It never touches documents, Undo, autosave, validation, credits, Atlas, table snapshots or exports. | Discover High constraint: visibility must stay separate from resolvability. |
| D5 | **Only listed catalog and listed `builtin:` IDs can be hidden or added to sets.** `custom:` IDs, manifest-hidden parts and unknown IDs are refused. | Own images are per-document (`app.js:1219-1222`). Storing their SHA-256 IDs outside the document would cross the FV10 private boundary and could never resolve. |
| D6 | **Atlas editing does not mount the personal layer.** | `AtlasLibrary.accountId` is the **world ID** (`atlas-bridge.js:16`), not a user. Using it as a scope would mix data. Atlas never initializes personal storage (`atlas-bridge.js:1,9`). |
| D7 | **World map vs battlemap stays explicitly absent from the catalog.** Users build their own named sets for that, and the UI says the catalog makes no such claim. | Honest discovery without invented metadata (`CLAUDE_HANDOFF_MAPMAKER_27_2026-11-23.md:65`). |
| D8 | **Own-image "Ohne Angabe"** (slice C): a format-additive change that keeps absent style/perspective as absent, plus a dialog option. It is **gated**: it ships after the map-format, FV10 and FV16 own-asset edits are integrated, and it needs Codex's explicit approval of the changed test-encoded contract. | This is the only way to separate declared values from defaults (Discover Medium). It changes three delivered test contracts (§7.4). |

## 3. Solution boundary

**In scope**
- Slice A: tile trait filters.
- Slice B: personal hides, hidden packs and named sets, in both the stamp and tile panels.
- Slice C: own-image unspecified traits (gated).
- The clipped-tree check procedure, without executing it.
- Acceptance and deploy handoff.

**Out of scope**
- New art, Ducky use, or any image reading or derivation.
- Bulk or per-pack retagging.
- Pack-level "isometric" claims, resolution classes and an intended-use field.
- A server preference store.
- Cross-device sync, and set import/export files.
- Migrating guest choices into an account.
- Personal layer in Atlas, the table or the snapshot.
- Translating catalog labels, group or pack names, or user set names.
- Unavailable rules content.
- The FV17 report.
- The FV16 public-release policy.

## 4. Slices, order and proposed file ownership

The coordinator confirms the exact base and ownership. Proposed:

| Slice | Files (proposed owner: FV11 implementer) | Depends on |
| --- | --- | --- |
| A tile parity | `vtt/static/mapmaker/js/ui.js` (`bindTile*`, `buildTilePalette`, `renderTilePalette`, shared trait helpers); `vtt/static/mapmaker/index.html` (tile panel `:263-283`); `mapmaker.css` if needed; UI catalog files (`vtt/static/i18n/ui.de.json`, `ui.en.json`, plus the generator the UI-catalog check requires); new tests in `tests/test_mapmaker_browser.py` or a new `tests/test_fv11_catalog_browser.py` | integrated FV09/FV12 UI state (shared `ui.js` / `index.html`) |
| B personal layer | new `vtt/static/mapmaker/js/catalog-personal.js` (store, validation, pure filter predicate); `ui.js` (render integration, controls); `library.js` (exposes the resolved scope and the stale signal, read-only); `index.html` (controls plus `#catalogPersonalDialog`); `mapmaker.css`; UI catalog files; new browser tests | A (shared render helpers) |
| C own-image unspecified | `vtt/static/mapmaker/js/document.js` (`validateAssets`, asset serializer `:677`); `vtt/mapmaker_document.py` (asset normalize `:140-141`); `asset-dialogs.js` (`metadata` `:97-118`, upload `:182`, pixel `:446`); `ui.js` (own-asset list text if it renders traits); tests listed in §7.4 | integrated map-format R0, FV10 and FV16 own-asset edits on the same functions; Codex contract approval |

A and B need no server, DB, migration or API change. C changes document normalization but
not the input grammar, the format version or the database.

## 5. Classification contract (slice A, applied to both palettes)

**Trait values**
- `assetTraits(stamp)` (`ui.js:127-130`) stays the single source:
  - catalog and built-in entries: `{style: pixelArt===true ? "pixel" : null, perspective: null}`;
  - own images: their stored `style` and `perspective` (see slice C for `null`).
- `null` means **no claim**. It is matched only by "Ohne Angabe" (`unknown`). It is never
  read as painted, ink or top view.
- Built-ins have no `pixelArt` (`stamps.js:280`), so they count as `null`/`null`.

**Tile panel controls**
- New `tileStyle` and `tilePerspective` selects with the same option sets
  (`STYLE_FILTERS` and `PERSPECTIVE_FILTERS`, `ui.js:120-123`).
- New `tileFilterReset`, with `TILE_FILTER_IDS = [tileSearch, tilePack, tileStyle,
  tilePerspective, tileView]`. `tileView` arrives with slice B; before B the list has four
  IDs.
- New `tileTraitHint`: "Stil und Perspektive geben nur eigene Kacheln an; Katalogpakete
  kennen nur „Pixelgrafik“."

**Tile counting** mirrors `renderPalette`, using the same `undeclared` rule
(`ui.js:1009-1018`):
- Results: "{p0} Kacheln · Seite {p1} von {p2}", plus
  " · {count} weitere ohne Stil-/Perspektivangabe ausgeblendet".
- Empty: "Keine Kacheln mit dieser Angabe. {count} passende Kacheln haben keine
  Stil-/Perspektivangabe – „Ohne Angabe“ zeigt sie."

**Unchanged**
- The stamp panel contract, its strings and the tests `test_c27_mapmaker_browser.py:234-278`
  and `test_mapmaker_browser.py:1405,1515`.
- Page size 64.
- Lazy thumbnails.

**Refactor rule:** extract a shared pure helper,
`filterEntries(ids, stamps, filters, personal) → {ids, undeclared, personalHidden}`.
- Both palettes use it.
- One pass over the listed IDs, with no extra full-catalog pass.

## 6. Personal hides and sets (slice B)

### 6.1 Persistence choice (technical, no owner gate)

**Recommendation:** browser `localStorage`, keyed per scope, using the same scoping model as
the draft store:
- `user:<id>` once the library has resolved the account;
- `guest` without sign-in;
- disabled while the account is unknown (`storage.js:18-22`, `library.js:66-67,140-143`).

**Why this is complete:**
- FV11 acceptance needs a *defined* scope and persistence, not cross-device sync.
- Account scoping prevents the cross-account mixing the coordinator flagged for unscoped keys.
- Precedents for device-local, per-account Mapmaker data already exist. The per-account
  IndexedDB draft store holds whole maps, and landmass presets and recent colors are
  browser-local.

**Why not a server store now:**
- It would need a new model, migration, endpoint, quota policy, conflict handling and
  rollback plan.
- No acceptance item requires those.
- The versioned record (§6.2) uses the same stable IDs, so a later server store can import
  it without an ID change. That is a possible follow-up, not a promise.

**Disclosed limits** (shown in the dialog):
- Choices stay on this device and in this browser.
- They are lost when browser data is cleared.
- They remain after logout until "Alles löschen".

### 6.2 Storage record contract

- **Key:** `rd.mapmaker.catalogPersonal.v1:<scope>`, where `<scope>` is `guest` or
  `user:<positive integer>`.
- **Value:**

```json
{"schema":1,
 "hidden":["kenney:forest","color:lpc-castle_wall_3"],
 "hiddenPacks":["kma-muller"],
 "sets":[{"id":"k3f9a2q1","name":"Battlemap Wald","ids":["color:2dpixx-forest_tree_2","builtin:pin"]}]}
```

**Validation on read.** Invalid parts are dropped, the record never throws, and the result is
cleaned in memory only. Nothing is written back until the user makes the next explicit
mutation.
- `schema === 1`. For `schema > 1`, the layer is **read-only**: it shows a note and never
  overwrites newer data. Any other value counts as an empty record.
- `hidden`: unique valid stored IDs (§6.3), at most 500.
- `hiddenPacks`: unique values matching `^[a-z0-9][a-z0-9-]{0,50}$` or equal to `builtin`;
  never `custom`; at most 64.
- `sets`: at most 12.
  - `id` matches `^[a-z0-9]{8}$` and is unique.
  - `name` goes through `cleanText(name, 40)` (`document.js:117`), must be non-empty, and
    must be unique case-insensitively (`toLocaleLowerCase("de")`).
  - `ids`: unique valid stored IDs, at most 150 per set.
- The serialized record is at most 128 KiB (UTF-16 length ≤ 131,072).

**Writes**
- Each mutation re-reads the key, applies the single operation, validates and writes.
- If a limit would be exceeded, the operation is **refused** with a message and never
  truncated silently.
- If `setItem` throws, the in-memory change is rolled back and the toast reads "Persönliche
  Auswahl konnte nicht gespeichert werden."
- Writes happen only on explicit user actions, never on search keystrokes or rendering.
- Storage is read on initialization and on `storage` events for the same key, never during
  rendering.

### 6.3 ID rules

- **Storable IDs:**
  - `^(kenney|kma|color):[a-z0-9_-]{1,40}$`, the same grammar as `stamps.js:11`;
  - `^builtin:(compass|pin|mountain|tree|house|castle)$` (`stamps.js:108-115`,
    `mapmaker_document.py:82`).
- **Refused:**
  - `custom:` IDs (D5);
  - manifest-hidden (unlisted) entries;
  - tile-as-symbol IDs in the stamp panel (they belong to the tile panel);
  - any ID not currently listed in the acting panel's groups, excluding the custom group.
- **Kind follows the catalog:**
  - A set may hold stamp and tile IDs.
  - The stamp panel shows members that are listed in `palette.groups`.
  - The tile panel shows members that are listed in `palette.tileGroups`.
- **Stored IDs that cannot be resolved this session** (pack failed or entry not loaded,
  e.g. `stamps.js:242`) are **kept**, ignored in rendering and reported in the set view:
  "{count} Einträge dieses Sets sind derzeit nicht verfügbar." They are removed only by the
  explicit action "Nicht verfügbare Einträge entfernen". Unavailable entries count toward
  the limits.
- **Hidden packs** match on `stamp.pack` of the registered entry. IDs are globally unique, so
  each ID has exactly one pack.
- The custom pack and the "Eigene Bilder" group are never hideable.

### 6.4 View, filter order, counts and reset

A new `stampView` select (and `tileView` in the tile panel), labelled "Auswahl", with these
options:
- `""` "Alle außer Ausgeblendeten" (the default);
- `set:<id>` "Set: {name}";
- `hidden` "Ausgeblendete".

The view is page-lifetime only and is never stored, like the other filters.

**Filter order for each listed entry, in the same single pass:**
1. **View membership:**
   - `""`: personally hidden entries (by entry or by pack) are skipped. If such an entry
     would pass steps 2–3, `personalHidden += 1`.
   - `set:<id>`: the entry must be in the set. Set membership overrides hiding inside the
     set view.
   - `hidden`: the entry must be hidden by entry or by pack.
2. **Search, pack and category:** unchanged (`ui.js:1013`).
3. **Traits:** unchanged, including the `undeclared` count, which counts only entries that
   passed step 1.

**Display order:** catalog order, so group headings stay contiguous (`ui.js:1040-1049`). It
is not set-insertion order.

**Count texts** (stamp versions shown; the tile versions replace Symbole with Kacheln):
- Suffix " · {count} von dir ausgeblendet" when `personalHidden > 0`.
- Empty with personal hides: "Keine Symbole gefunden. {count} passende Symbole hast du
  ausgeblendet – „Ausgeblendete“ zeigt sie."
- The existing undeclared texts keep their wording.
- If both counts are non-zero, both clauses appear: personal first, then undeclared.

**Reset**
- `stampView` and `tileView` join `STAMP_FILTER_IDS` (`ui.js:124`) and `TILE_FILTER_IDS`.
- Reset sets every control to `""`.
- Reset **never** changes stored hides or sets.
- The visibility rule (`ui.js:1030`) is unchanged.

### 6.5 Normal UI entry and controls

**Entry:** Kartenwerkstatt → tool "Symbol" (stamp) or "Kachel" (tile) → options panel. No
URL or hidden route.

**Roles:** anyone using the Mapmaker (guest or signed in). The Atlas DM editor does not mount
the layer (D6). Player/table surfaces are not affected.

**Per panel** (IDs given with the `stamp` prefix; the tile panel uses `tile`):
- `stampView` (Auswahl), placed after Kategorie (`index.html:226`). The tile panel places it
  after Asset-Paket (`:277`).
- **Selected-entry actions,** next to `stampSelected` (`:232`) and `tileSelected` (`:278`).
  They act on `ed.stampOpts.asset` or `ed.tileOpts.asset`; a crop acts on its asset ID.
  - `stampHideToggle`: "Ausblenden" or "Wieder einblenden".
    - Disabled with an explanatory `title` when the ID is not storable (§6.3).
    - Disabled when the entry is hidden only through its pack: "Über Paket „{pack}“
      ausgeblendet – unter „Sets verwalten …“ einblenden."
  - `stampAddToSet`: a select with placeholder "Zu Set hinzufügen …" and one option per set.
    - Choosing an option adds the entry and resets the select.
    - Toast: "„{label}“ zu „{name}“ hinzugefügt." If the entry is already a member: "… ist
      bereits in „{name}“."
    - While a set view is active, `stampRemoveFromSet` appears: "Aus diesem Set entfernen".
  - `stampManageSets`: "Sets verwalten …" opens the single shared `#catalogPersonalDialog`.
- **Dialog `#catalogPersonalDialog`** ("Meine Sets und Ausblendungen"), a native `<dialog>`
  with focus return:
  - **Scope note, `catalogPersonalScope`:**
    - "Nur in diesem Browser für dein Konto gespeichert."
    - "Nur in diesem Browser gespeichert (ohne Anmeldung)."
    - The unavailable and stale texts from §6.6.
  - **Honesty note:** "Der Katalog gibt nicht an, ob ein Motiv für Weltkarten oder
    Battlemaps gedacht ist. Eigene Sets sammeln deine Auswahl dafür."
  - **Sets:** create (name input plus "Neues Set"), rename, delete (with confirmation),
    "Nicht verfügbare Einträge entfernen", and the member count "{count} Einträge".
  - **Hidden packs:** a pack select plus "Paket ausblenden", and a list of hidden packs, each
    with "Einblenden". The pack names come from `palette.packs` and are not translated.
  - "Alle persönlichen Einstellungen in diesem Browser löschen" (with confirmation). It
    clears only the current scope's key.
- After a hide, the selected entry stays selected (`ed.stampOpts` is unchanged), so
  "Wieder einblenden" is the immediate way back. Toast: "„{label}“ ausgeblendet."
- **No document Undo step:** personal actions never call `ed.commitEdit`, history, the
  generation counter or autosave.

### 6.6 Lifecycle, guest behavior, account switches and staleness

| State | Behavior |
| --- | --- |
| Guest (no `csrf_access_token`, `library.js:63`) | Scope `guest`. Fully usable. It is never shown to, merged into or overwritten by an account scope. |
| Signed in, account resolved (`library.accountId` set, `library.js:140-143`) | Scope `user:<id>`, initialized once. If the account resolves later (library refresh after an offline start), the layer initializes then. |
| Signed in, account unknown (auth present but the list failed or is offline) | Layer disabled: views fixed to `""`, actions disabled. Note: "Persönliche Auswahl ist erst nach der Kontoprüfung verfügbar." Guest data is never read as a fallback. |
| Library reports `401` or `account_changed` (`endpoints/mapmaker.py:33-36`, `library.js:88-99`) | Layer becomes **stale**: the in-memory state still filters the open page, but all mutations are disabled until reload. Note: "Konto geändert oder abgemeldet – persönliche Auswahl nach dem Neuladen wieder bearbeitbar." The scope is never switched in-page. |
| Atlas editor (`app.js:101,147`) | Not mounted (D6). The palette is unfiltered by personal choices, and the controls are absent. |
| `localStorage` missing, blocked or throwing on read | Layer unavailable. Note: "Persönliche Auswahl ist in diesem Browser nicht verfügbar." The palette works as today. |
| Record `schema > 1` | Read-only (§6.2). |
| Another tab, same scope | A `storage` event for the same key reloads the state and re-renders both panels. Near-simultaneous writes are last-writer-wins per operation (Low). |
| Logout | The record stays in this browser (disclosed). Precedent: per-account drafts stay in IndexedDB. |

### 6.7 Explicit non-effects (must hold)

- **Resolution and validation:**
  - `palette.stamps`, `groups` and `tileGroups` are never mutated.
  - Validation is unchanged: restore (`app.js:154`), import (`app.js:1918`), library
    (`library.js:245`), Atlas (`atlas-bridge.js:15`), snapshot (`snapshot.js:118`) and
    server `known_assets`.
- **Saved documents** that reference hidden or set entries load, render, select, export,
  save and re-save byte-identically (apart from normal timestamps).
- **Credits:** they derive only from referenced IDs (`credits.js:23-48`).
- **Pickers (N17):** the "Aktuelle Symbolpalette" group follows the current page, so it
  follows the view. Recent stamps (`ui.js:1080,1122`) and the current value
  (`ensureSymbolOption`, `ui.js:1112-1117,1134`) remain even when hidden. The hint at
  `ui.js:302` stays accurate.
- **Fixed IDs are unaffected:**
  - initial `kenney:forest` (`ui.js:995`) and the sanitize fallback (`app.js:1228`): the
    selection may be a hidden entry;
  - landmass decorations `kenney:mountains|forest` and `builtin:mountain|tree`
    (`landmass-dialog.js:47`);
  - starter templates;
  - tile variants;
  - image brush;
  - `tileAsSymbol`.
- **Own images:** the "Eigene Bilder" listing (`stamps.js:176-181`), the custom budgets and
  the FV10 page-cache boundary are unchanged. No `custom:` ID or byte reaches storage.

### 6.8 User labels and localization

- **Set names are user content:**
  - rendered with `textContent` or `option.text` only;
  - passed as a parameter (`VTTUi("Set: {name}", {name})`) and **never** used as a `VTTUi`
    source string, so the literal lookup cannot translate or alter them;
  - never sent anywhere.
- **New fixed strings** use the German source and the existing UI-catalog process. English
  entries are UI microcopy for the new controls, not content translation.
- Catalog labels, group and pack names stay as authored.

## 7. Slice C: own-image "Ohne Angabe" (gated)

### 7.1 Contract

**Validators**
- Validators (`document.js:340-344,395-396`; `mapmaker_document.py:95-97,140-141`) keep an
  absent or `null` `style`/`perspective` as **absent**. Invalid strings still fail.
- Allowed values are unchanged (`ASSET_STYLES`, `ASSET_PERSPECTIVES`).

**Serializer**
- The serializer (`document.js:677`) omits null traits.
- Normalization stays idempotent.
- Documents whose assets already carry values are unchanged.

**Dialogs** (`asset-dialogs.js:103-110`)
- A first option "Ohne Angabe" (value `""` → stored absent) is added.
- Upload default: style and perspective "Ohne Angabe". This replaces the `painted`/`top`
  preselection (`:110,182`).
- Pixel editor: style stays `pixel`, which is factual for its own output (`:446`).
  Perspective is "Ohne Angabe".

**Rendering**
- `stamps.js:171` gives `pixelArt: style === "pixel"`, so null renders with smoothing,
  exactly as `other` does today.
- The palette filter then shows these images under "Ohne Angabe" (`ui.js:128`).

### 7.2 Compatibility

- **No format version bump:** absent values were already valid input on both validators.
  Only the normalized output now preserves absence.
- **Rollback:** older clients and servers fill `other`/`top` when reading and re-saving.
  That loses the "unspecified" marker but no data.
- **Legacy defaults stay indistinguishable:** documents saved before C already store
  explicit values, which C cannot tell apart from defaults. This is a residual (Low).

### 7.3 Gate

- C edits the same functions as the in-flight map-format R0 work, FV10 and the FV16
  own-asset fields.
- The coordinator assigns C's base only after those are integrated.

### 7.4 Test-encoded contracts that change

The replacements must be at least as strict. No test is weakened.

| Test | Today | Replacement |
| --- | --- | --- |
| `tests/test_review_maps_server.py:83-88` | absent → `('other','top', …)` | absent → keys absent or `None`; explicit values round-trip; invalid values still rejected; idempotence (`:82`) still asserted |
| `tests/test_c27_mapmaker_browser.py:271-278` | pixel asset `('pixel','top')` | untouched pixel dialog stores `('pixel', absent)`; perspective "unknown" filter shows it; explicit "Draufsicht" selection stores `top`; then the existing filter steps run |
| `tests/test_review_maps_browser.py:116-123,203` | own images "carry both"; upload default `painted` | explicit selections in the test flow; a new assertion that the untouched upload stores both traits absent |

### 7.5 Until C ships

The Medium residual "own-image defaults are indistinguishable" stays open and visible in
Monitor. The stamp hint (`index.html:231`) remains accurate for what the filter uses.

## 8. Clipped tree: specific residual (not closed here)

The reported asset ID is unknown. The existing generic crop tools and tests do **not**
identify or fix the report:
- `cropCutSides`, `fitCropToContent` and `drawCropCompare` in `ui.js`;
- `test_mapmaker_browser.py:1618` and `test_review_maps_browser.py:520`.

**Check procedure once the ID or the map context arrives** (Codex; metadata first, no
generation):
1. **Classify the reference:**
   - `builtin:tree` cannot be cropped (`ui.js:1086`);
   - catalog ID → step 2;
   - `custom:` → FV10 path.
2. **Compare the catalog row** `w`, `h`, `sheet` and `grid` (the palette row) with the source
   PNG's IHDR dimensions and the `color-source-lock.json` grid.
3. **Check the placed item's stored `crop`** against the source bounds, reproducing on the
   live UI at the reported zoom.
4. **Fix only the confirmed class:** catalog metadata, stored crop or render. Add a
   regression test for that exact ID.

FV11 Monitor keeps the line "review-web-clipped-tree: asset ID needed" open.

## 9. Content gaps, N08 and art

- **No gap can be demonstrated from metadata.** The 7,636 entries without a pixel claim and
  the 6 built-ins have no style claim. "Painted" cannot be counted, and false is not
  painted.
- **No artwork is added, sourced, generated or derived in FV11.**
- **Approved original content** goes through FV16 with the restrictions preserved. No Ducky
  group is a Mapmaker motif set (Discover §G).
- **Credits:** Anne remains the QR creator credit and Ducky the uploader. The Sternenstaub
  icons are third-party, not Ducky originals.
- **Unavailable rules additions** remain owner-deferred. Their technical packets are
  unaffected.

## 10. Resource budgets and contracts (summary)

| Budget | Limit |
| --- | --- |
| Storage per scope | ≤ 128 KiB serialized; hidden ≤ 500; hidden packs ≤ 64; sets ≤ 12; ≤ 150 IDs per set; names ≤ 40 characters. Over a limit: refuse, never truncate on write. |
| Render | Single pass over the listed IDs per render with O(1) `Set` lookups. No storage access, network, image decoding or extra DOM per entry. Page size 64. |
| Network, server and DB | None in A and B. C has no new endpoint and no migration. |
| Writes | Only on explicit user actions. One `setItem` per action. |

## 11. Acceptance matrix

Check types: **B** = browser test (Playwright, existing Mapmaker fixtures), **S** = server
or unit test, **L** = live verification on `https://vtt.roll-drauf.de` through the normal
Kartenwerkstatt UI.

| ID | Scenario | Expected | Check |
| --- | --- | --- | --- |
| A1 | Tile panel, style "Gemalt" | 0 catalog tiles. The count line names the undeclared count and „Ohne Angabe“. Reset is visible. | B, L |
| A2 | Tile panel, style "Ohne Angabe" or "Pixelgrafik" | Non-empty. Pixel matches only `pixelArt:true` tiles. | B |
| A3 | Tile panel, perspective "Draufsicht", catalog pack | 0 tiles. The count equals the pack's tile total and the message points to „Ohne Angabe“. | B |
| A4 | Tile reset | All tile filter controls return to `""`. Focus stays in the group. The button hides. | B |
| A5 | Stamp panel regressions | `test_c27…:234-278` (before C), `test_mapmaker_browser.py:1405,1515` unchanged and green | B |
| A6 | Phone width (390 px) | Tile and stamp panels have no horizontal overflow from the new controls (FV03 boundary). | B, L |
| B1 | Hide the selected stamp in view "Alle außer Ausgeblendeten" | The entry leaves the page. The suffix shows "1 von dir ausgeblendet". It survives a reload in the same scope. | B, L |
| B2 | View "Ausgeblendete", then "Wieder einblenden" | The entry is listed there. Unhide restores it in "Alle". The count disappears. | B |
| B3 | Hide pack `kma-muller` in the dialog | No `kma:` entries of that pack in "Alle". It is listed under "Ausgeblendete". Toggle on a pack-hidden entry is disabled with the pack hint. | B |
| B4 | Create set "Battlemap Wald", add 2 stamps and 1 tile | Stamp view shows the 2 stamps, tile view shows 1 tile. Membership overrides hiding inside the set view. | B, L |
| B5 | Limits | The 13th set, 151st member, 501st hide, or a duplicate or empty name is refused with a message. The stored record is unchanged. | B |
| B6 | `custom:`, manifest-hidden or tile-as-symbol selection in the stamp panel | The hide and add actions are disabled. No such ID is ever stored (inspect the record). | B |
| B7 | Saved document that uses hidden and set entries | Restore, library open, file import, PNG/ZIP export, credits and re-save behave as without hides. Normalized JSON is identical. Server save accepts it. | B, S |
| B8 | Fixed IDs | With `kenney:forest`, `kenney:mountains` and the `kenney-cartography` pack hidden: the initial stamp selection is still `kenney:forest`, and the landmass decoration places `kenney:forest`/`kenney:mountains` items that validate. | B |
| B9 | Place-symbol pickers | A hidden ID drops out of "Aktuelle Symbolpalette" but stays under "Zuletzt gewählt" and as the current `selSymbol` value of an existing place. | B |
| B10 | No document side effects | A hide, unhide or set edit adds no Undo step. The generation counter, autosave status and dirty marker are unchanged. | B |
| B11 | Reset with view = set | View returns to `""`. Stored sets and hides are unchanged. | B |
| B12 | Guest vs account in one browser | Guest hides are not visible after sign-in as A. A's hides are not visible to B or to the guest. Keys are `…:guest`, `…:user:A`, `…:user:B`. | B, L |
| B13 | Signed in with the library list failing (offline) | Layer disabled with a note. Guest data is not used. After a successful refresh the layer initializes for `user:<id>`. | B |
| B14 | Account switch in another tab, then a library request returns 409 `account_changed` or 401 | Mutations disabled with the stale note. The scope key is unchanged. After reload the new account's scope is used. | B |
| B15 | Atlas editor (`?atlas_world=…`) | No personal controls. Palette unfiltered. No key is read or written. The world ID is never used as a scope. | B |
| B16 | `localStorage` throwing on read or write | Read: layer unavailable and the palette works. Write: the operation is rolled back with a toast. | B |
| B17 | Stored IDs unavailable this session (fixture removes a pack) | Retained in storage. The set view shows "{n} … nicht verfügbar". Explicit cleanup removes them. | B |
| B18 | Record `schema: 2` or corrupt JSON | `schema:2`: read-only and never overwritten. Corrupt: treated as empty, and nothing is written until a user mutation. | B |
| B19 | Set name `<img src=x onerror=…>` and a name equal to an existing UI source string | Shown literally and not translated. No markup is executed. | B |
| B20 | Two tabs, same scope | A hide in tab 1 re-renders tab 2 through the `storage` event. | B |
| B21 | Render budget | Filtering the full catalog with a set view and 500 hides adds no network request and no image decode beyond the visible page's lazy thumbnails. | B |
| C1 | Untouched upload or pixel dialog (after C) | Upload stores no style or perspective. Pixel stores `pixel` and no perspective. Both are listed under „Ohne Angabe“. | B |
| C2 | Server normalize (after C) | Absent stays absent, explicit values round-trip, invalid values are rejected, normalization is idempotent. | S |
| C3 | Older reader (rollback) of a C document | Loads with `other`/`top` fill and no error. | S |
| C4 | Replacement tests in §7.4 | At least as strict as before. | review |
| T1 | Clipped tree | Remains open until an ID is supplied. Generic crop tests are not cited as a fix. | Monitor |
| G1 | Art and rights | No new asset files, no catalog or manifest change, no generated content in the diff. | review |

## 12. Risks and tradeoffs

| Severity | Item | Handling |
| --- | --- | --- |
| High (constraint) | Personal choices must never affect resolvability or saved content. | D4, §6.7, B7–B9 |
| Medium | Device-local persistence: not cross-device, lost on clearing browser data, stays after logout. | Disclosed in the dialog; per-scope "Alles löschen"; same precedent as the per-account drafts. A server store is a possible later packet that reuses the same IDs. **Accepted tradeoff.** |
| Medium | Own-image defaults are indistinguishable from declared values until C ships. C changes three test-encoded contracts. | §7. Stays visible in Monitor. C needs Codex contract approval and replacement tests at least as strict. |
| Medium | Shared-file ownership: `ui.js`/`index.html` with FV09/FV12/FV03 work in progress; `document.js`/`mapmaker_document.py`/`asset-dialogs.js` with map-format R0, FV10 and FV16. | The coordinator assigns the base and ownership. A → B → C order. C is gated (§7.3). |
| Medium | The Atlas `accountId` is a world ID. | D6, B15 |
| Medium | The catalog style claim rests on a render hint (`pixelArt`); the catalog has no perspective, intended-use or resolution traits. | D1, D7: kept as "Ohne Angabe" with honest hints. No invented claims. |
| Medium | Panel length and phone layout get more controls. | Compact placement, the dialog for management, A6 |
| Low | Last-writer race between two tabs; unavailable IDs count toward the limits. | §6.6, cleanup action |
| Low | Guest choices are not migrated into the account. | Explicit boundary. A possible follow-up. |
| Low | A hidden `kenney:forest` can still be the initial selection. | Intended (selection ≠ listing). B8. |
| Low | Legacy documents with defaulted traits stay indistinguishable even after C. | Documented residual |
| Open input | Clipped tree ID | §8, T1 |

No Critical finding, and no High security or privacy finding. Neither `custom:` IDs nor
image bytes leave the document. No human-decision trigger fires, and no owner permission is
requested.

## 13. Rollout and rollback

- **A and B** are static client assets only. Rollback is the previous image. Under old code,
  stored records are inert, because unknown `localStorage` keys are ignored. No data
  migration.
- **C:** rollback is the previous image. C documents stay readable by old code (§7.2). There
  is no DB change.
- **Each slice is its own functional slice** with the AGENTS live-delivery record: user
  journey, roles, acceptance, source commit, image identity, checks, live verification and
  rollback reference.

## 14. Deploy handoff (to Codex)

1. **Approve or amend** D1–D8. Assign the integration base and file ownership per §4. C is
   only approved together with its §7.4 contract change.
2. **Implement A** as the shared `filterEntries` helper plus tile parity, then **B**
   (`catalog-personal.js` plus integration), then C when gated in. Make no other changes.
3. **Verification:**
   - Run `tools/gauntlet.py --quick` while working and the full gauntlet before
     integration.
   - Add new tests for A1–A6, B1–B21 and C1–C4.
   - Existing tests are not weakened or skipped. Only the §7.4 replacements, and only in
     C.
4. **Live verification** on `https://vtt.roll-drauf.de`:
   - Run A1, B1, B4 and B12 through the normal Kartenwerkstatt UI as a guest and with two
     dedicated test accounts.
   - Change no real user quota.
   - Record the journey, the roles (guest and signed-in Mapmaker user; Atlas DM excluded),
     the image ID and the rollback image.
5. **Monitor keeps these open:**
   - T1, the clipped tree ID;
   - the own-image residual until C;
   - the persistence tradeoff;
   - N08 (no demonstrated gap, FV16 route).

## 15. Status, artifacts and next step

- **Status:** Apply draft complete. Not approved. No implementation.
- **Artifacts:** this file. Retention: durable docs. The Discover and the coordinator review
  are inputs and were not modified.
- **Verification run:** none. This was an Apply pass with file tools only.
- **Next step:** Codex reviews this draft and either approves it or records amendments, then
  issues the slice-A Deploy assignment with base and ownership.
