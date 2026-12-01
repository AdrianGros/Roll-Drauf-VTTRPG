# Discover FV11: catalog metadata, world-map/battlemap discovery and personal sets

Phase: **Discover only**. Task: FV11. Date: 2026-11-30. Worktree base `e5c3182cf`, which also
holds the separate, uncommitted FV16 private-image declaration candidate (not live, see §I).
This file is the only write. No source, test, catalog, config, migration, register or other
doc was changed. No command, test, git, network, browser, DB, production, credential or
private-archive access took place, and no image was opened, decoded or transformed. Evidence
comes from source and metadata files read with file tools. Earlier reports are treated as
claims and rechecked against source where possible. Codex retains Apply, implementation,
execution, integration and delivery.

## Input summary

- Scope (`docs/plans/VTT_NEXT_FULL_VERSION_2026-11-23.json:389-414`, `.md:234-250`): audit
  real metadata before assigning style/perspective/resolution/category/intended use. Keep the
  delivered unknown bucket, counts and reset. Give personal hidden choices and named sets a
  defined scope and persistence, with stable project asset IDs. Add approved artwork only for
  demonstrated gaps. Check the clipped tree against its exact source/crop.
- Origins: E26 remainder/E27 (`DADM_DISCOVER_MAPMAKER_REVIEW_2026-11-23.md:38-39`), N08/N17
  (`DADM_DISCOVER_EDITOR_CREATOR_FEEDBACK_2026-11-23.md:35,44`), M4
  (`CLAUDE_HANDOFF_MAPMAKER_27_2026-11-23.md:61-65`), S9 proposal
  (`DADM_APPLY_CLAUDE_MAPMAKER_2026-11-23.md:166`, still a proposal).
- Binding owner decisions (`VTT_NEXT_FULL_VERSION_2026-11-23.json:1274-1298`):
  - Never generate images and never use Ducky art in a generative workflow. Preserve originals,
    attribution and source restrictions.
  - Unavailable English Oglan and other rules content is deferred.
  - The old unidentified 0 % report is closed under FV17 and is not resurrected here.
- Coordinator statement (not independently verified, no git access): live `5408db1e9` only
  adds six species descriptions. Catalog consumers equal this base.

## Current-state summary

The catalog's only authored classification is a per-entry `group` string, which acts as the
category, and a `pixelArt` boolean. `pixelArt` is primarily a rendering hint and doubles as
the only style claim.

No catalog entry makes a perspective claim. No catalog entry, pack, document or UI anywhere
has an intended-use field (world map vs battlemap) or a resolution class. Own images always
carry style/perspective, but a validator default can fill either value, and the result cannot
be told apart from a stated one.

The delivered honest filter, with its "Ohne Angabe" bucket, undeclared count and reset,
exists only in the **stamp** palette. Hidden assets and named sets do not exist; the only
"hidden" today is manifest-authored.

There is no server-side per-user preference store. Account-owned Mapmaker data today is the
project library only.

Asset IDs are referential identity for client and server validation, Atlas, table snapshots
and credits.

## Inventory

### A. Classification authority (authored vs fallback vs inference)

| Trait | Where authored | Consumer | Nature |
| --- | --- | --- | --- |
| Pack identity/title | `assets/packs.json:1-177` (only `id`, `name`, `manifest`, optional `palette`) | `stamps.js:263-276` | authored |
| Entry fields | v2 palette rows `[id,file,label,w,h,group,sheet,grid,pixelArt,defaultSize]` (`stamps.js:212-217`); v1 `manifest.stamps` | `stamps.js:219-231` | authored |
| Category | entry `group`, fallback `"Symbole"` (`stamps.js:225`); select lists non-custom stamp groups (`ui.js:939-941`) | `ui.js:974` | authored + fallback label |
| Style (catalog) | `pixelArt === true` → `"pixel"`, otherwise `null` (`ui.js:127-130`) | filter `ui.js:968-979` | authored flag reused as claim; `false` means "no claim" |
| Perspective (catalog) | none; always `null` (`ui.js:129`) | filter | absent |
| Style/perspective (own) | upload dialog defaults: style `painted` (`asset-dialogs.js:208`), pixel editor `pixel` (`:472`), perspective preset `top` (`:117`); validators fill absent values with `other`/`top` (`document.js:341-345,409-410`; `mapmaker_document.py:97-101,154-155`) | `ui.js:128`, `stamps.js:171-172` | declared **or** default, indistinguishable |
| Tile vs stamp | catalog: authored `tiles` list **and** square (`stamps.js:235-236`); own: square only (`stamps.js:171`) | `stamps.js:199`, tile palette | catalog authored+gate; own image is **inferred** from dimensions |
| Listed vs hidden | authored `hidden` list/flag; unlisted entries stay resolvable (`stamps.js:194-198,234,245`) | palette | authored |
| Resolution | entry `w`/`h`, sheet `grid` (`stamps.js:221,229-230`); per-source `grid` in `color-source-lock.json` (e.g. `:17`) | sizing/crop | raw dimensions only, no class |
| Intended use (world/battle) | none in any manifest, palette, doc or UI (search of `vtt/static/mapmaker/**/*.{js,html}` finds only texture `purpose: "material"`, `stamps.js:254`) | — | absent |
| Provenance | `exportCredit`/author/source/license per manifest (`stamps.js:258`); `color-source-lock.json` per-source `author`, `license`, `source`, `archiveSha256`, `pixelArt`, `provenance` (`:5-19`) | credits | authored |

Top-level keys of every `*/palette.json`:
- All carry `name`, `author`, `source`, `license`, `licenseUrl`, `exportCredit`,
  `schemaVersion`, `rows` and `textures`.
- Some also carry `hidden`/`tiles`.
- None carries `style`, `perspective`, `category`, `tags`, `intendedUse` or `resolution`.

The `kma-muller` manifest has the same provenance key set plus `stamps` (pattern evidence,
not a full parse of every manifest).

Upstream source text in `color-source-lock.json` names "isometric" for six packs:
- `kenney-iso` (`:55-62`)
- `green-village` (`:76`; its provenance at `:83` says "manuell gezeichnete isometrische
  Dorfobjekte")
- `2dpixx-ruins` (`:168-175`)
- `2dpixx-interior` (`:184-191`)
- `2dpixx-village` (`:200-207`)
- `medieval-props` (`:237`)

This is recorded source provenance, not appearance. Nothing proves it applies to **every**
entry in those packs.

### B. Counts provable from metadata (no images, no commands)

- **Pixel-art flags by pack.** Row-tail pattern search over the 17 `palette.json` packs gives
  two disjoint groups:
  - `pixelArt` `true` only (10 packs): `kenney-rpg`, `kenney-tiny`, `lpc-revised`,
    `lpc-castle`, `castle-rpg`, `2dpixx-{forest,cave,snow,town,mountain}`.
  - `false` only (7 packs): `kenney-iso`, `kenney-rts`, `green-village`, `medieval-props`,
    `2dpixx-{ruins,interior,village}`.
- **Manifest-only packs** (`kenney-cartography`, the 12 `kma-*` and `polyhaven-terrain`)
  contain no `"pixelArt": true`. So they, the six built-ins (`stamps.js:108-115`) and the
  seven `false` packs fall into "Ohne Angabe" for style. **All** catalog entries do so for
  perspective.
- **Import-report claims** (`assets/import-report.json:1-80`, authored by the import tool and
  not recounted here):
  - KMA stamps per pack: muller 1631, myer 148, kensett 387, zuodong 347, ishikawa 754,
    hyacinth 196, homann 429, vischer 959, van-der-aa 192, gomboust 607, blaeu 513,
    walser 255. Sum 6418.
  - `polyhaven-terrain`: 0 stamps, 8 textures, which matches 8 `purpose` keys in its
    manifest.
- **Not sourced:** entry counts of the 17 palette packs and of `kenney-cartography`. They are
  single-line JSON without a count field. No statistic is given.

### C. Palette, filter, count, reset and placement consumers

- **Stamp palette**
  - Filters: search, pack, category, style and perspective (`ui.js:124,962-980`).
  - Undeclared count and messages (`ui.js:984-990`).
  - Reset over all five filter IDs (`ui.js:335-340`; visible only while a filter is set,
    `:991`).
  - Pages of 64 entries (`:981`).
  - Regression guards: `tests/test_c27_mapmaker_browser.py:234` and
    `tests/test_mapmaker_browser.py:1389,1499,1618`.
- **Tile palette:** only search and pack (`ui.js:807-815`), with no trait filter, unknown
  bucket or reset. Own tiles are listed first (`stamps.js:286`, `ui.js:798`).
- **Place-symbol pickers:** `#placeSymbol` and `#selSymbol` are fed from page-lifetime recent
  stamps plus the **current palette page** (`ui.js:1000,1080-1095`). Any change to the page's
  contents therefore reaches these pickers (N17).
- **Fixed-ID consumers that must survive hiding:**
  - initial selection `kenney:forest` (`ui.js:956`);
  - landmass decorations `kenney:mountains|forest` and `builtin:mountain|tree`
    (`landmass-dialog.js:47`);
  - starter templates (`starter.js`);
  - session `recentStamps` and `stampSizes`, which are never saved (`ui.js:149-151,1041`).

### D. Asset identity and reference consumers (stable IDs)

- **Catalog IDs** must match `^(kenney|kma|color):[a-z0-9_-]{1,40}$` and a pack-specific
  prefix (`stamps.js:11,220-222`). Built-ins are `builtin:*` (`mapmaker_document.py:84`).
- **Own IDs** are `custom:<sha256 of PNG bytes>` (`mapmaker_document.py:36,127`;
  `document.js:388-389`).
- **Server validation:** `known_assets()` reads `packs.json` and every manifest/palette,
  including hidden entries (`mapmaker_document.py:81-94`), and uses the result for every
  document (`:187`).
- **Client validation:** checks against `palette.stamps` in the following places:
  - restore (`app.js:154`)
  - file import (`app.js:1918`)
  - library (`library.js:245`)
  - Atlas (`atlas-bridge.js:15`)
  - table/thumbnail rendering (`snapshot.js:118`)
- **Own images** are only offered and available inside the document that embeds them
  (`stamps.js:176-181`, `app.js:1208-1224`). Decoded own images can remain cached in the
  page-wide `stamps` map (`stamps.js:154,165`). That is the FV10 private-cache boundary.

### E. Existing preference/settings storage and auth/version constraints

- **Server:**
  - The `User` model has no preference column (`vtt/models/user.py`).
  - `MapViewSettings` and `PageHierarchyState` are map- and campaign-scoped, not user-scoped
    (`vtt/models/ui_playtable.py:6-18`).
  - The only account-owned Mapmaker store is `MapmakerProject` (`models/mapmaker_project.py:9-22`).
    It sits behind a JWT-guarded blueprint (`endpoints/mapmaker.py:27-32`) and has a
    revision conflict 409 (`:94-96`) and a storage quota 507 (`:99-103`).
  - Consequence: account-scoped sets would need new server storage (model/migration). That is
    a fact for Apply, not a decision taken here.
- **Browser-local precedents:**
  - `vtt.display.v1`: has a `schema` field, is cleaned on read and is explicitly
    browser-local (`static/js/display-preferences.js:3-15,29`).
  - `rd.mapmaker.recentColors.v1` (`ui.js:48,554-565`).
  - `rd-mapmaker-landmass-presets`: max 12 rows, versioned and validated on read
    (`landmass-dialog.js:44-60`).
  - None of these localStorage keys is account-scoped.
  - The IndexedDB drafts store **is** scoped as `user:<id>`, `guest` or disabled while auth
    state is unknown (`storage.js:5-21`, `library.js:61-67,142`).
- **Guests:** the Mapmaker works without sign-in for file and local work
  (`library.js:63-65`).

### F. Export, library, Atlas, table and private-cache boundaries

- Credits derive from referenced IDs plus pack credits (`credits.js:23-48`). Atlas save sends
  the same credits (`atlas-bridge.js:39`). Table and thumbnail snapshots load the catalog
  independently (`snapshot.js:41-48`).
- Palette visibility affects none of these paths. They depend on what a document references.
- The Atlas editing path never initializes personal library or draft storage
  (`atlas-bridge.js:1`). Whether personal sets exist in that context is an Apply boundary.

### G. Ducky/source inventory (permission facts only)

- **Preserved groups** (`docs/proofs/ducky-asset-discovery-2026-11-24/summary.json:10-39`):
  Backgrounds 3, Banner und Co Kg 13, Dices 17, QR-Code 1, Rollen-Icons 12, Visitenkarte 4,
  Vorlagen 1. That is 51 records and 50 unique files.
- **Restrictions** (`:45-50`): no new generation, no generative use, original bytes
  unchanged, no AI processing.
- **Status and credits:** this is an inventory, not a public release (`:56`). The QR-Code
  creator credit is Anne, the uploader Ducky (`:40-44`).
- **Not a map content source:** no group is a Mapmaker stamp/tile motif set. No VTT source
  references these originals.
- **Separate earlier import:** `vtt/static/assets/sternenstaub/ATTRIBUTIONS.md:3-24` is a
  text-derived import of third-party PD/CC icons from a Dev-Discord forum. Its attachments
  were explicitly not used, so it is **not** Ducky original art.

### H. Clipped tree

- **Identity:** still unidentified (`VTT_NEXT_FULL_VERSION_2026-11-23.json:1033-1038`;
  `DADM_DISCOVER_DUCKY_ASSETS_2026-11-24.md:26`; `DADM_MONITOR_REVIEW_WEB_2026-11-22.md:38`).
  `builtin:tree` (`stamps.js:112`) and the decoration IDs (`landmass-dialog.js:47`) are tree
  references in source, not an identification.
- **Existing generic tooling:**
  - crop-cut detection `cropCutSides`/`fitCropToContent` (`ui.js:67,84`);
  - comparison view `drawCropCompare` (`ui.js:1178`);
  - tests `test_review_maps_browser.py:520` and the all-catalog placement/edge-crop check
    `test_mapmaker_browser.py:1618`.
- **Possible defect classes, none confirmed:**
  - catalog-authored `w`/`h`/`grid` vs source;
  - a user-chosen crop stored on a placed item;
  - not applicable to built-ins, which cannot be cropped (`ui.js:1047`).
- **Missing identity ≠ confirmed crop defect.**

### I. FV16 candidate in this worktree (not live, uncommitted)

- **Contract:** `docs/DADM_DEPLOY_FV16_PRIVATE_IMAGE_DECLARATIONS_2026-11-30.md:19-63`. It
  adds the optional own-image fields `origin` (`human|ai|unknown`) and strict
  `rightsConfirmed` (`document.js:391-403`; `mapmaker_document.py:39-40,139-150`), the upload
  and pixel dialog controls, the own-image list line (`ui.js` `refreshCustomAssets`) and
  credit lines.
- **Declared untouched:** `stamps.js`, the catalog, style/perspective rules, IDs and the
  format version (`:44-46,56-57`).
- **Relevance to FV11:** the candidate is provenance, not classification. FV11 Apply must
  rebase on whatever FV16 state is integrated.
- **Line numbers:** `ui.js` references above use this worktree. Lines after about `:430` may
  shift by the candidate hunk relative to `e5c3182cf`.

## Dependencies

- FV04 (delivered).
- FV10 (private-cache and own-asset editing contract).
- FV16 (provenance, public release and any added artwork).
- FV13 only if sets become world- or campaign-scoped.
- The delivered E26 filter and its tests.

## Risks and findings

| Sev. | Finding | Evidence |
| --- | --- | --- |
| High (constraint) | Hiding or sets that remove entries from `palette.stamps`, or that rename IDs, would make saved maps fail client/server validation. Visibility must stay separate from resolvability. | §D |
| Medium | Catalog style rests on a render hint. `pixelArt:false` reads as "no claim", not "not pixel". There are zero perspective claims, so filters show most packs only under "Ohne Angabe". | §A, §B, `stamps.js:305`, `ui.js:1013` |
| Medium | Own-image style/perspective may be validator or dialog defaults (`top`/`other`) yet are filtered as declared, which over-claims. | §A |
| Medium | World-map vs battlemap discovery has no authored field anywhere. Tile-ness and size are not valid proxies (`CLAUDE_HANDOFF_MAPMAKER_27_2026-11-23.md:65`). | §A |
| Medium | The tile palette lacks the delivered trait/unknown/count/reset parity. | §C |
| Medium | Account persistence has no existing store. Local keys are not account-scoped, which leaks on shared browsers. Guests can only use local storage. | §E |
| Medium | Own `custom:` IDs are per-document. A cross-project set cannot carry or resolve their bytes and must respect `assetAvailable` and the private-cache boundary. | §D, FV10 |
| Medium | Palette-page changes propagate into the place-symbol pickers (N17), and fixed default IDs must survive hiding. | §C |
| Low | Own images are classified as tiles purely by square dimensions (inference). | `stamps.js:171` |
| Low | Sternenstaub third-party icons could be mistaken for Ducky originals. | §G |
| Low | N08 ("more painted motifs") cannot be shown as a content gap from metadata, because most packs make no style claim. | §B |

## Assumptions

- The pattern searches reflect compact JSON row tails. Per-entry uniformity of `pixelArt`
  within a pack follows from the disjoint file sets, not from a full parse.
- Import-report counts are tool claims and were not recounted.
- The coordinator's live-state statement holds.

## Open inputs (none blocks Apply)

- **Clipped tree:** the asset ID or the map/screenshot context is needed before any crop fix.
- **Added artwork:** requires owner-approved original content, tracked in FV16. No Ducky
  group currently maps to a Mapmaker motif gap.
- **Persistence scope (account, local or both):** a routine Apply design choice informed by
  §E. Owner input is welcome but not a gate.

## Out of scope / deferred

- AI or generative image work and any Ducky generative use.
- Bulk retagging or classification by appearance.
- New content-rights inference.
- English Oglan and other unavailable rules.
- The FV17-closed 0 % report.
- FV16 public-release policy.

## Next step: minimal FV11 Apply boundary

1. **Classification contract.** Define:
   - which authored sources may back a claim (manifest field, `color-source-lock.json`
     provenance, pack title);
   - pack vs entry granularity;
   - `null` = no claim;
   - how own-image defaults are told apart from declarations;
   - intended use as a separate trait or explicitly absent;
   - whether the tile palette gains filter parity.

   Keep the unknown bucket, counts, reset and the tests in §C.
2. **Personal hide/sets.** Define:
   - scope (account, local or guest);
   - ID rules for catalog, `builtin:` and per-document `custom:` IDs;
   - behavior for missing or unavailable IDs;
   - ordering relative to existing filters, counts, reset and pickers;
   - explicit non-effect on documents, credits, Atlas, table and exports;
   - storage versioning;
   - offline and cross-device semantics.
3. **Gaps.** Add content only after step 1 shows a gap, only with approved originals via
   FV16, and with restrictions preserved.
4. **Clipped tree.** Define the check procedure. Execution waits for the asset ID.

Verification: none run (Discover, file tools only). FV11 remains open.
