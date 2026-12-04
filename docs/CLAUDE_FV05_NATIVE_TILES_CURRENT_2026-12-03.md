# FV05 native tile rotation/flip: current-source facts (Discover, 2026-12-03)

Status: Discover only. I used file tools only on the snapshot `31da21ab0` (`source-snapshot.json`). I ran nothing: no tests, lint, browser, git or network. I made no decision. Line refs point to this snapshot. **F** = fact read in source. **S** = suggestion for Apply, not approved. **Draft** = `DADM_APPLY_MAP_FORMAT_FV05_FV09_FV10_DRAFT_2026-11-30.md`. Its §5.1/§7.1/S-T contract (D6 `transforms` side list, `asset#t` runtime string, `tileRef`) is **unapproved**. Only its R0 gate is delivered. Out of scope here: calibration/field-count UI (Codex) and the snap anchor (13 vs 25 points, unanswered; current defaults stay).

## 1. Native cell representation and version/token gate (F)
- Runtime: tile layer `{grid:{size}, cells: Map<cellKey,int → assetId string>}`. `cellKey = row*1024+col` (`document.js:229,234-239`). The default grid is 32 (`TILE_GRID_DEFAULT`, `document.js:70`). Bounds are 8–256 (`LIMITS.tileGrid`, `:18`; server `mapmaker_document.py:334`).
- Serialized: `{grid:{size}, palette:[ids], cells:[col,row,paletteIndex,…]}`. `plainTiles` (`document.js:738-752`) is deterministic: row-major, with the palette in first-use order.
- Client validator: `validateTiles` (`document.js:527-554`) checks `len%3`, integers, in-bounds, no duplicates, and ids that pass `ASSET_RE` and are known. It returns only `{grid:{size},cells}`, so any other tile key is dropped.
- Server validator: `normalize_document` tile branch (`mapmaker_document.py:331-353`) does the same checks. It rebuilds the layer from `grid.size/palette/cells` only (`:353`), so unknown tile keys are dropped silently.
- Neither validator checks squareness. The palette lists only square tiles (`stamps.js:171,236`). `drawTiles` stretches any asset to `size×size` (`render.js:203`).
- **R0 is delivered**, symmetric on both sides:
  - Gate: `checkCapabilities` (`document.js:133-157`) and `check_capabilities` (`mapmaker_document.py:92-109`) accept version 1 or 2. v1 with `requires` → `capability_inconsistent`. v2 needs `requires`: 1–16 sorted, unique tokens matching `^[a-z][a-z0-9-]{0,31}$`. An unknown token → `capability_unsupported`, naming at most 3 tokens. Version >2 → `version_unsupported`.
  - The production registry `CAPABILITIES` is empty and frozen (`document.js:112`, `mapmaker_document.py:48`).
  - Both writers still emit only `version: 1` (`document.js:8,798`; `mapmaker_document.py:267`).
  - The gated-key scan (`scanGatedKeys` `document.js:160-187`, `_scan_gated_keys` `mapmaker_document.py:144-153`) runs only with a non-production probe registry. Its scopes are only `label` and `asset` (`document.js:115`, `mapmaker_document.py:53`). **There is no tile-layer scope.**
  - The draft path shows the token summary of a refused draft (`app.js:267-280`). Restore and hold paths are at `app.js:175-176,272,334-335`. I did not trace the quarantine end to end.
- Stamps already store free `rot`/`flip` (`mapmaker_document.py:367`; `plainItem` `document.js:727`; preview `app.js:620-623`). Tiles have no transform anywhere.

## 2. Which 29 Nov facts still hold (F)
- **Still true** (line numbers shifted): cell and serialized shape; `len%3` in both validators; server strip of extra tile keys; no squareness check; `drawTiles` is the only tile pixel producer; opaque string copying in Undo, eraser and selection; object-list grouping by asset string; credits/ids from `cells.values()` or the `palette`. The out-of-bounds guard in `setLayerProp` is still unreachable for occupied layers: `app.js:1057` returns before `:1063-1069`.
- **Superseded:** "only `version===1` accepted" is now the R0 v1|v2/token gate (above). The "5-value select only" is now presets plus an exact numeric field 8–256 and a current-value option (`ui.js:1641-1725`; `index.html:263,376`). The occupied-grid refusal and new-layer offer moved to `app.js:1051-1079` and `ui.js:1641-1644`.
- **Not re-verified** (file not in the snapshot; 29 Nov refs only): `landmass-dialog.js`, `brush.js` clip mask, `history.js` budget (60 steps/64 MiB), `thumbnails.js`, `play-map-library.js`, `endpoints/mapmaker.py`, `atlas.py`, `atlas_domain.py`, `play/map_library.py`, tests.

## 3. Direct consumers that must interpret a transformed cell (F: producer → consumer)
| Area | Function, ref | Current use of cell value |
|---|---|---|
| Validate (client) | `validateTiles` `document.js:527-554`, called at `:400-405` | builds Map value = palette id |
| Validate (server) | `normalize_document` `mapmaker_document.py:331-353` | rebuild; strips extras |
| Gate | `checkCapabilities`/`check_capabilities`; scans above | empty registry; no tile scope |
| Serialize | `plainTiles` `document.js:738-752`; `serialize` `:765-800` | value → palette index |
| Asset ids | `referencedAssetIds` `document.js:58-69` (`:65-66`) | `cells.values()` / `palette` as ids |
| Materialize | `materialize` `document.js:642-663` | copies layer (spread) |
| Render | `drawTiles` `render.js:188-221` (`:196,203`); `drawMap` `:322`; `renderExport` `:411` | `stamps.get(value)`, untransformed `drawImage` |
| Tool preview | `drawTileOverlay` `app.js:629-663` (`:650-656`) | `tileOpts.asset`, untransformed |
| Paint/Undo | `beginTiles` `app.js:668-706`; `chooseTile` `:741-748`; `setTile` `:766-784` (`before===after` `:774`); `endTiles` `:786-825` (bytes `512+48n`); `cancelTiles` `:827-839` | string equality; copies values |
| Availability | `assetAvailable` `app.js:1383-1385`; check `:678`; `sanitizeAssetChoices` `:1388-1397`; `addTileVariant` `:751-764` | tool ids only, not cells |
| Eraser | `eraseAt` `app.js:1761-1793`; `restoreErased` `:1796-1804`; `putTiles` `:1870-1877` (bytes `:1864`) | opaque copy |
| Selection | `tileAt` `selection.js:42-51`; `rectangle` `:52-63`; `bounds` `:64-69`; move `:80-98`; delete `:108-110` | keys plus opaque values |
| Grid change | `setLayerProp` gridSize `app.js:1051-1069`; `newTileLayer` `:1077` | refuses occupied layers |
| Object list | `objectRows` `ui.js:1825-1839`; filter `:1597`; count `:1591` | groups/searches by value as asset id |
| Tile→symbol | `tileAsSymbol` `ui.js:1276-1279` | tool asset only |
| Image load | `ensureDocumentImages` `stamps.js:182-193` (`:190`) | `cells.values()` as ids |
| Credits | `creditsForDocument` `credits.js:18-46` (`:28`); `customAssetCredits` `:8-16` | values/palette as ids |
| PNG/ZIP | `renderPngBlob` `app.js:2133-2155`, `snapshot.js:62-77`; ZIP `serialize(…,{referencedOnly})` `app.js:2154` | render + ids |
| File/autosave | save `app.js:2088`, open `:2114-2115`; draft `:2053`, restore `:175-176,334-335` | V+S |
| Library | `library.js:213` (save), `:246-247` (load) | V+S; server normalizes |
| Thumbnail/table | `renderStoredProject` `snapshot.js:115-139`; `snapshotFromProject` `:101`; `thumbnailFromProject` `:106` | V+R; the table sees only the PNG |
| Atlas | `atlas-bridge.js:15` (load), `:37` (save + PNG) | V+S+R; server normalizes |
| Test hook | `summary()` `app.js:2214-2239` | `{col,row,asset}` from the value |

## 4. Can rotation/flip keep the original asset ids and bytes? (F, then S)
- F: catalog ids are pack references that a document cannot carry as bytes. Own-image ids are content-addressed (`customAssetId` = SHA-256 of the bytes, `document.js:49-51`; server `mapmaker_document.py:233-235`).
- F: a baked rotated copy would therefore get a new `custom:` id and count against the 32 / 4 MiB / 12 MiB / 8 Mpx caps (`document.js:31-35`). A catalog tile cannot be baked into the document at all.
- F: stamps already show the non-baking precedent: `rot`/`flip` are applied with `ctx.rotate`/`scale(-1,1)` at draw time (`app.js:620-623`).
- **Answer:** only per-cell transform metadata, applied when drawing, keeps every palette id and every embedded byte unchanged. The cell still references the same asset.
- F: the credits text already declares "Spiegelung" (mirroring) as an edit (`credits.js:40`). It does not mention rotation. Whether to add it is an Apply wording decision.

## 5. Immutable old-map and default requirements (F-derived)
- A v1 document without transforms must still read, normalize and re-save byte-identically on both sides. It keeps `version:1`, no `requires`, the same `cells` triples and palette order. Untransformed cells render pixel-identically.
- R0 recovery stays intact:
  - The production registry is extended only by a shipped, fully supported token.
  - An unknown token is still refused by name before decoding.
  - Draft hold/quarantine is unchanged.
  - `ValidationError`/`InvalidDocument` reasons and messages are unchanged.
- Current defaults are preserved: no transform on new paint, grid 32, numeric bounds 8–256, refusal of grid changes on occupied layers, stamp grid off, tile anchor `Math.floor` cell (`app.js:648-649,712`). Snap-anchor behaviour stays untouched.
- No schema, permission, quota, provider, asset or image change. The table, Atlas publication and server stay PNG-only renderers.

## 6. Risks (F-based)
- **High:** an extra tile key under `version:1` is silently stripped by both validators (`document.js:553`, `mapmaker_document.py:353`). Any persisted transform must therefore be token-gated (v2 + `requires`) so that R0+ readers and rollback images refuse it explicitly.
- **High:** no tile scope exists in the gated-key scan. A v1 or undeclared transform key would be dropped, not refused, unless a tile scope is added on both sides.
- **Medium:** the composite or opaque value contract is missed by an id-reading consumer (§3: `referencedAssetIds`, `ensureDocumentImages`, credits, `objectRows`, `drawTiles`, `summary`). That would show up as unknown ids, missing images or missing credits.
- **Medium:** non-square assets can reach tile layers through import, and the meaning of rotating them is undefined (the draft says stretch-then-rotate; unapproved).
- **Low:** files not in the snapshot (§2) may contain further cell readers. Deploy must re-grep `cells.` / `palette` in them.

## 7. Smallest coherent shipping boundary (S, for root's Apply)
- One token covering per-cell quarter-turns, with flip only if the owner confirms it (draft Q2 open; N09 names rotation only). It ships whole in one release:
  - both validators, with a tile scope in the gated-key scan;
  - `plainTiles`/`serialize` writing v2 only when a transform is used;
  - one cell-draw helper shared by `drawTiles` and the preview;
  - every id reader in §3 resolving the asset, with opaque copiers unchanged;
  - one entry in the Tile tool UI;
  - the `summary()` hook field.
- Excluded: tileset sheets, label/path tokens, rescaling occupied grids, snap anchors and calibration UI.

## 8. Acceptance outline (S; nothing run)
- **Parity:** one shared JSON case table gives the same accept/refuse/normalized output in pytest (`normalize_document`) and the browser (`validateDocument`):
  - valid transform;
  - each bound or type error;
  - transform on an empty cell;
  - duplicate cell;
  - key under v1;
  - undeclared key under v2;
  - declared but unused token, which re-emits v1.
- **Rejection:** the current R0 image (registry empty) refuses a transformed document by token name from file, draft (held, not overwritten), library and Atlas. Stored bytes stay untouched.
- **Roundtrip:**
  - A synthetic asymmetric square tile in every transform state gives pixel-identical results across editor, preview, PNG, ZIP (`.rdmap.json` + credits), thumbnail, table snapshot and Atlas PNG.
  - The transform survives file, draft, library save/load and Atlas save/backup/restore.
  - Palette ids and embedded bytes (SHA-256) are unchanged.
  - Undo/Redo, eraser and selection move/delete carry the transform. Object-list counts are unchanged.
  - Removing all transforms writes v1 again, byte-identical to a legacy fixture.
- **Blocking per prototype policy:** save/load integrity and legacy-fixture identity.
