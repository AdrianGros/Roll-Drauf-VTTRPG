# Discover FV05: remaining grid contracts and native tile rotation

Status: **Discover only, source-only.** Read/Grep/Glob inspection of worktree `roll-drauf-vtt-fv05-discovery-20261129`, branch `docs/fv05-discovery-20261129`, base `010a867ce186cc962aa79a189c4a5771480b37cd`. No tests, commands, browser, git, network, database or production access. No application, test, tool, config or register file changed; this file is the only write. Nothing here was executed or live-verified. Line numbers refer to this base. This report chooses no format, transformation semantics or architecture. It does not approve the S2/S10 proposals.

## 1. Input

- Assignment: `docs/CLAUDE_HANDOFF_FV05_DISCOVERY_2026-11-29.md`. Rules: `AGENTS.md`, `CLAUDE.md`, `dadm/framework/runtime/cards/discover-card.md`.
- Scope register: `docs/plans/VTT_NEXT_FULL_VERSION_2026-11-23.md:128-145` (FV05 acceptance and decisions) and `.json:174-212` (`status: partial_delivered_verified`, `remaining`: "Arbitrary calibration, snap-anchor contract, native tile rotation and all format consumers still required.").
- Proposals, which are not accepted architecture: `docs/DADM_APPLY_CLAUDE_MAPMAKER_2026-11-23.md:159` (S2, N05/D9) and `:167` (S10: N06/D22, with N07, N04 and N09 "each get their own Apply").
- Delivered contract and evidence: `docs/DADM_APPLY_FULL_VERSION_LAYERS_2026-11-23.md:29-33`, `docs/DADM_MONITOR_FULL_VERSION_LAYERS_2026-11-23.md:15,28,34-35` (source `207c8e9fc`, image `sha256:384ab865…`).
- Original feedback index: `docs/DADM_DISCOVER_EDITOR_CREATOR_FEEDBACK_2026-11-23.md:7,31-36`. The source is the owner attachment `2026-11-23-1113-karteneditor-und-creation-engine-im-test.txt`, SHA-256 `32c7da18…`. That transcript is **not in the repository**; a Glob for it finds nothing.

Later delivered work that must be preserved: FV04 layer targeting/safety, the independent reference grid, FV06 brush/radial palette, FV07 objects/labels and FV08 path modes (handoff line 5; plan rows `:48-52`).

## 2. Current state summary

| FV05 acceptance item (plan `:136-139`) | Source state at base | Classification |
| --- | --- | --- |
| Reference grid visible during free placement, without forced snapping | Page-session flag `showReferenceGrid` (`app.js:74`), checkbox `#referenceGrid` (`index.html:117`, `ui.js:180-183`), drawn for non-tile tools (`app.js:404-405`). It does not touch `stampOpts.grid`. | **Delivered** (Monitor `:15`); test `test_full_version_layers_browser.py:177-192` |
| Grid change must not silently move tiles; safe new-layer path with Undo; old documents preserved | Occupied layers refuse an in-place change and offer a new empty layer (`app.js:877-882`, `ui.js:1622-1633`, `app.js:897-905`). Empty layers still change through an Undo command (`app.js:893`). | **Partly delivered.** Refusal and new-layer workflow are live. A deliberate *transform* of existing content does not exist. |
| Bounded numeric calibration and field-count/map-size workflow | Tile size is a 5-value `<select>` (16/24/32/48/64; `index.html:261,373`). There is no offset/origin, no field-count input and no map-size control. | **Absent** |
| Explicit 2×2 snap example | No snap pattern beyond the existing modes (section 3.3). The exact semantics are not recorded. | **Absent; semantics unproven** |
| Native cell rotation through validation, save/reload, PNG/ZIP, library and Atlas/table | Cells store only an asset id. No rotation in the format, runtime, renderer or validators. | **Absent** |

Register inconsistency (observation only, nothing changed): `VTT_NEXT_FULL_VERSION_2026-11-23.json:818-823` still lists N06 as `"open"` with an empty note. The same file's `completed_subscope` (`:208-211`) and the Monitor (`:15`) record the occupied-grid refusal as delivered. The `.md` table (`:411`) also says `open`.

## 3. Inventory

### 3.1 Grid size, reference grid and snap state

| Fact | Evidence |
| --- | --- |
| Default tile grid is 32 px | `document.js:69`, `createLayer` `document.js:137` |
| Format bounds for the grid are integers 8–256 (client and server) | `document.js:17,437`; `mapmaker_document.py:225` |
| The UI offers only 16/24/32/48/64 in both the tool panel and the layer panel | `index.html:261` (`#tileSize`), `:373` (`#layerGrid`) |
| The select is set from the layer value. A valid file value outside the five options (e.g. 8, 40, 70) has no matching option; browser behaviour is not verified. | `ui.js:1894`, `ui.js:1551` |
| Transient tool size `tileOpts.size` is page-session only | `app.js:68`; set before the guarded call at `ui.js:761-763` |
| After a refused change, `tileOpts.size` keeps the requested value while the select shows the layer value again. A later `addLayer("tiles")` uses `tileOpts.size` (`app.js:826`). This was not reproduced; impact is unconfirmed. | `ui.js:761`, `app.js:877-882`, `ui.js:1894` |
| The out-of-bounds guard at `app.js:884-890` can no longer trigger for occupied layers, because `:878` returns first. It is effectively dead. | `app.js:877-890` |
| Stamp snapping is a separate, optional, page-session grid (default off) with a free numeric 8–256 field | `app.js:60` (`grid: 0`), `index.html:248-249`, `ui.js:728-736`, `app.js:1390-1392` |
| The reference grid draws the stamp grid size when that grid is on, otherwise the targeted tile layer's size, otherwise `tileOpts.size` | `app.js:457` |
| The overlay is hidden when the cell is under 6 screen px (density cutoff) | `app.js:459` |
| The grid origin is always map pixel 0,0. No offset or rotation of the grid exists anywhere in the editor. | `app.js:460-467`, `document.js:153-155` |
| The stamp grid is only visible in non-tile tools when `#referenceGrid` is also on. With stamp snapping on and the reference grid off, snapping is invisible. | `app.js:404-405` |

### 3.2 Map dimensions and count limits

| Fact | Evidence |
| --- | --- |
| Map side 256–4096 integer px (client and server) | `document.js:11-12,257-261`; `mapmaker_document.py:153` |
| New and starter maps are fixed at 2400×1600. Grep found no map-size selection or resize path in the editor. | `starter.js:8-9,121-122,367` |
| `cols = ceil(w/size)`, `rows = ceil(h/size)`. When the size does not divide the map side, edge cells are partial and the drawing is clipped. Example: 2400/70 → 34.29. | `document.js:153-155`, `document.js:450-451`, `mapmaker_document.py:234` |
| Cell key `row*1024 + col`; the comment bounds it to ≤512 cells per side | `document.js:142-151` |
| Tiles: ≤65 536 per map; palette: ≤256 per layer; layers: ≤32 | `document.js:13,16,18`; `mapmaker_document.py:25-26,170,243` |
| Undo budget: 60 steps / 64 MiB. A tile step is estimated at `512 + changed*48` bytes; a layer delete at `256 + cells*48`. | `history.js:5-6`; `app.js:637,845` |
| PNG export ≤16 777 216 px (editor); snapshot ≤64 Mi px | `app.js:31`; `snapshot.js:10` |
| Project ≤50 MiB (client/server); Atlas map ≤16 MiB | `document.js:10`, `mapmaker_document.py:24,302`; `atlas_domain.py:106` |

### 3.3 Snap anchors: what exists

- **Tiles** paint the cell that *contains* the pointer: `Math.floor(point/size)` (`app.js:538`, `app.js:474-475`). The brush radius is counted in whole cells (`app.js:551-560`).
- **Stamps** with the stamp grid on round the stamp *centre* to the nearest grid *intersection*: `Math.round(p/grid)*grid`, clamped to the map (`app.js:1395-1400`, `app.js:807-809`). Test evidence: `test_c04_mapmaker_browser.py:263-267` asserts x/y at multiples of 40.
- **Tile selection move** snaps the offset to whole cells with `Math.round(dx/grid)` (`selection.js:76`).
- Path endpoint connection uses `PATH_SNAP = 32` map px. This is a separate FV08 concept, not grid-based (`app.js:32`).

So in a 2×2 grid section, tile placement currently reaches the **4 cell interiors**, and stamp snapping reaches the **9 intersections** (corners, edge midpoints and centre). The two sets come from different tools, different grid sizes (`tileOpts.size`/layer versus `stampOpts.grid`) and different object types. No tool offers cell-centre snapping for stamps or intersection placement for tiles.

### 3.4 The requested 2×2 example

The only record is the paraphrase `DADM_DISCOVER_EDITOR_CREATOR_FEEDBACK_2026-11-23.md:31`: "Zusätzlich an Ecken/Zwischenpositionen einrasten; Beispiel vier Ausgangsplätze plus neun Schnittpunkte." The same row notes that "halbes Raster" and the 13-point pattern are not automatically identical. The anchor, overlap and object type have to be fixed in Apply with a 2×2 example. A Grep for `Schnittpunkt`, `13 Punkte` and `halbes Raster` across the repository finds only this file. The transcript (03:51–04:42) is not available here.

**The exact semantics are unproven.** "4 + 9 = 13" is consistent with cell centres plus grid intersections of a 2×2 block, but the source does not establish:

- which tool or object type should snap (tiles, stamps or both);
- which point of the object is the anchor (centre or a corner);
- whether a tile placed on an intersection would overlap four cells, which the current cell model cannot represent (section 3.5);
- whether "half grid" means a separate step size.

### 3.5 Tile-cell representation, validation, storage and versioning

| Layer | Representation | Evidence |
| --- | --- | --- |
| Runtime | `layer.grid = {size}`, `layer.cells: Map<cellKey:int, assetId:string>` | `document.js:137,141-151` |
| Serialized (file, autosave, library, Atlas) | `{grid:{size}, palette:[assetId…], cells:[col,row,paletteIndex, …]}`, a flat triple list. The palette is in first-use order of row-major sorted keys and is deterministic. | `document.js:434,641-656` |
| Client validator | Requires `cells.length % 3 === 0`, integer triples, in-bounds col/row, valid palette index, no duplicate cell, known asset | `document.js:435-462` |
| Server normalizer | Same checks, `len(cells) % 3 == 0`. **It rebuilds the layer from only** `grid={"size": size}`, `palette`, `cells`. Any other key in `grid` or on the layer is **silently dropped**. | `mapmaker_document.py:222-244` |
| Version | `format: "rd-mapmaker"`, `version: 1`. The client rejects any other version (`document.js:6-7,252`); the server does the same (`mapmaker_document.py:148-150`) and always writes `version: 1` (`:158`). | as cited |
| Optional-field precedent | Path `curve`, label `font`, coast fields and `assets` were added as optional v1 fields where absent means old behaviour (`document.js:303-304,507,532`; `mapmaker_document.py:205-208,274,284-287,299-300`; tests `test_feedback_b05_schema.py`, `test_feedback_b06_schema.py:7`). This is precedent only, not a format decision. | as cited |
| Squareness | The catalog marks an asset as a tile only if `w === h` (`stamps.js:236`), and own images likewise (`stamps.js:171`). **Neither validator checks squareness of tile-palette assets** (`document.js:443-447`, `mapmaker_document.py:230-231`). An imported file can reference a rectangular stamp or own image in a tile layer; `drawTiles` then stretches it to `size×size` (`render.js:203`). | as cited |
| Stamp rotation (contrast) | Stamps/labels already have free `rot` in −360…360 plus `flip`, drawn with `ctx.rotate` (`document.js:486-487`, `mapmaker_document.py:258`, `render.js:150-152`). That is free-object rotation (N13/FV07), not native cell rotation (`DADM_DISCOVER_EDITOR…:36,40`). | as cited |

### 3.6 Every consumer of tile cells or grid size

Client, `vtt/static/mapmaker/js/`:

| Consumer | What it reads or writes | Evidence |
| --- | --- | --- |
| `render.js drawTiles` | `grid.size`, cell → `drawImage(image, col*size, row*size, size, size)`; no transform | `render.js:187-221`; called from `drawMap` `:322` |
| Tool preview overlay | Draws the selected tile image in the hovered cell; no transform | `app.js:476-487` |
| Tile gesture / Undo | `setTile` compares `before === after` as strings; `endTiles` diffs with `!==`; Undo/Redo `put` writes values back | `app.js:592-650,659-660` |
| Eraser (active/visible scope) | Deletes and restores cell values | `app.js:1588-1618,1691-1692` |
| Selection (pick, box, move, delete) | Copies `Map` values opaquely; moves by whole cells | `selection.js:41-110` |
| Brush clip mask | Uses only occupied keys plus size | `brush.js:247-266`, `app.js:749` |
| Landmass generator tile output | Fills cells with one asset string at `tileOpts.size` | `landmass-dialog.js:225,290-296,318-322` |
| Object list / layer filters / counts | Groups cells by asset string; filters by name | `ui.js:1572,1578,1583,1722-1735` |
| Credits / referenced ids / image loading | Iterate cell values as asset ids, or the serialized `palette` | `credits.js:27-28`, `document.js:56-68`, `stamps.js:182-193` |
| Tile-as-symbol | Copies the tile asset and grid size into the stamp tool | `ui.js:1256-1257` |
| Test hook `rdMapmaker.summary()` | Exposes `{grid, tiles:[{col,row,asset}]}` (many browser tests depend on it) | `app.js:2036` |
| Serialize / validate / materialize | See 3.5 | `document.js:249-325,550-571,669-704` |
| Autosave draft (IndexedDB, binary) and restore | `serialize(…,"binary")`, then `validateDocument(…,{rasterSource:"binary"})` | `app.js:1859,154-156` |
| File save / open | `serialize(…,"file")`, `validateDocument` | `app.js:1880-1926` |
| PNG export and ZIP bundle | `renderPngBlob` → `Renderer.renderExport`; ZIP holds PNG + `.rdmap.json` + CREDITS | `app.js:1928-1962`, `snapshot.js:62-77`, `render.js:411-419` |
| Personal library save/load | `serialize`, then `validateDocument` + `materialize` | `library.js:212,245-247` |
| Library thumbnails | `thumbnailFromProject` → full validate/render | `thumbnails.js:36`, `snapshot.js:106-139` |
| Atlas editor bridge | load: `validateDocument`; save: `serialize` + client-rendered PNG | `atlas-bridge.js:15-16,37` |
| DM table library import | `snapshotFromProject` renders the PNG in the browser and uploads it; the table never sees cells | `play-map-library.js:172,204-221,282` |

Server:

| Consumer | Behaviour | Evidence |
| --- | --- | --- |
| Personal library `POST/PUT /projects` | `normalize_document`, then stores the *normalized* JSON (unknown fields are lost) | `endpoints/mapmaker.py:160,181` |
| Atlas copy-from-library, save, backup/restore | `atlas_domain.bundle` → `normalize_document`; the PNG is only verified and re-encoded with PIL, never rendered from cells | `atlas.py:193,228,314`; `atlas_domain.py:84-107` |
| Table snapshot upload | Verifies PNG, `grid_size` 16–300 and revision; never reads the mapmaker document | `play/map_library.py:61-83,215` |

Conclusion of the trace: **tile pixels are produced only by the client `drawTiles`**, which feeds the editor, PNG, ZIP, thumbnails, Atlas PNG and table snapshot. **Tile data is validated in two places**, client `validateDocument` and server `normalize_document`, and the server persists only what it re-emits.

### 3.7 Table grid: a separate calibration domain

- `CampaignMap.grid_size` is an integer, default 32 (`models/campaign_map.py:19`). The import dialog defaults to 70 with a range of 16–300 (`play-map-library.js:56,199-201`; `play/map_library.py:68`). DM scene settings also use 16–300 (`play/scene_settings.py:48-50`). Generic map create/update only requires a value >0 (`campaigns/routes.py:1063-1068,1172-1178`).
- Changing the table grid freezes legacy token world positions and demands explicit fog-reset confirmation (`scene_settings.py:56-70`). This is an existing in-repo precedent for "a grid change must not move content", in another domain.
- Optional physical calibration exists as `CampaignMapScale.meters_per_square` (`models/campaign_map_scale.py:1-12`). There is no grid offset.
- The mapmaker tile size is **not** carried to the table grid; the DM types it separately. N07's "Karte darauf ausrichten" (`DADM_DISCOVER_EDITOR…:34`) does not say whether it means the editor, the table or both. **Unresolved.**

### 3.8 Persisted versus transient state

| Persisted in the document | Transient (page session, never exported) |
| --- | --- |
| `size`, per tile layer `grid.size`, `palette`, `cells`; stamp `x/y/rot/flip` | `showReferenceGrid` (`app.js:74`), `stampOpts.grid` (`app.js:60`), `tileOpts.size/radius/variants` (`app.js:68`), grid offer state (`ui.js:1622-1633`), recent-layer use (Monitor `:14`) |

### 3.9 Coverage relevant to FV05 (source inspection only, none run here)

- Server tile contract: `tests/test_mapmaker_tiles_server.py:29-64` (normalized shape, 13 invalid cases including `len%3`, tile count).
- Client import contract: `tests/test_mapmaker_browser.py:1815-1845`.
- Paint, Undo, refused resize, new layer, file/autosave/import round trip, ZIP credits: `test_mapmaker_browser.py:1724-1812`. It asserts the exact `cells` triple list at `:1790`, so any change to the serialized shape breaks this assertion by design.
- FV05 slice: `test_full_version_layers_browser.py:39-61` (occupied grid), `:177-192` (reference grid is view-only).
- Stamp grid snapping: `test_c04_mapmaker_browser.py:259-267,293-…`.
- Table/Atlas snapshot rendering: `test_review_maps_browser.py:259`. Library round trip: `test_mapmaker_library.py:82-91` (`saved == normalize_document(...)`). Atlas: `test_atlas.py:92` (backup round trip).
- Table grid change: `test_ui_playtable_complete.py:60`.
- **Not covered:** rotation (nothing to test); tile sizes outside the five select options in the UI; non-square palette assets in tile layers; partial edge cells for non-divisor sizes; the transient `tileOpts.size` after a refusal; legacy v1 documents meeting a future format extension in each consumer.

## 4. Dependencies

- **FV04** (delivered): `targetLayer`, hidden-layer refusal and recent-use bookkeeping wrap every tile write (`app.js:508-510`). FV05 changes must keep them.
- **FV07** objects/labels: the object list groups tiles by asset string (`ui.js:1729-1735`). Stamp `rot` presets (N13) are a separate concept that must not be conflated with N09.
- **FV06** brush/radial and **FV08** path modes share the overlay, the pointer routing (`app.js:404-406`) and the snap vocabulary (`PATH_SNAP`).
- **FV10** tileset packages: depends on FV05 (plan `:224`). Grid metadata of imported sheets and the tile squareness rule meet here.
- **FV18**: release verification for every consumer listed in 3.6.
- Server and client validators must change in lockstep (`mapmaker_document.py:3`: "Keep limits in step with … document.js").

## 5. Risks (severity-rated)

| Sev. | Risk | Basis |
| --- | --- | --- |
| **High** | **Silent data loss of any new tile field through the server.** `normalize_document` re-emits only `grid.size/palette/cells`. A client-only extension would round-trip through file and autosave but would be stripped on library save, Atlas save/copy/restore and re-validation, with no error. | `mapmaker_document.py:244`; `endpoints/mapmaker.py:160-181`; `atlas_domain.py:102` |
| **High** | **Version gate breaks compatibility both ways.** Both validators accept only `version === 1`. A version bump makes older open tabs, cached clients and stored drafts mutually unreadable; a v1 extension must be truly optional to keep legacy documents byte-identical after normalization (`test_mapmaker_library.py:91`, `test_review_maps_server.py:61-67`). | `document.js:252`; `mapmaker_document.py:148-158` |
| **High** | **The `len % 3` triple invariant is hard-coded** in both validators, `plainTiles` and tests. Any per-cell extension touches all of them at once. | `document.js:449,453-459,641-656`; `mapmaker_document.py:233-241`; `test_mapmaker_browser.py:1790` |
| Medium | **Opaque string cell values.** At least 12 consumers (3.6) treat a cell value as an asset id (string equality, grouping, credits, image loading). Changing what a cell value is ripples through Undo, eraser, selection, object list and credits. | `app.js:600,617`; `ui.js:1729-1735`; `credits.js:28`; `document.js:64`; `stamps.js:190` |
| Medium | **2×2 snap semantics unproven.** Implementing "13 points" without the transcript could pick the wrong anchor or object type. Intersection placement for *tiles* is not representable in the cell model. | 3.3–3.4 |
| Medium | **Rectangular assets in tile layers** are accepted by both validators and stretched. Rotating a stretched non-square image by 90° changes its apparent aspect, so defined semantics are needed (refuse, letterbox or other). Not chosen here. | `stamps.js:171,236`; `document.js:443-447`; `render.js:203` |
| Medium | **Calibration versus existing select-only UI.** Valid documents with sizes outside 16/24/32/48/64 cannot be shown in the selects. Non-divisor sizes create partial edge cells. The table grid is a separate value (default 70) with no link to the editor. | `index.html:261,373`; `ui.js:1894`; `document.js:153-155`; `play-map-library.js:56` |
| Medium | **Deliberate content transform is still absent.** Any rescale/transform of occupied cells must preserve old documents and fit the Undo budget (65 536 cells × 48 B ≈ 3 MiB estimate, within 64 MiB) and the tile limit. | `app.js:877-905`; `history.js:5-6` |
| Low | Transient `tileOpts.size` diverges from the visible select after a refusal and may create a later layer at the refused size. Unreproduced. | `ui.js:761`, `app.js:826`, `ui.js:1894` |
| Low | Dead out-of-bounds guard in `setLayerProp` could mislead an Apply that assumes it protects resizes. | `app.js:884-890` |
| Low | Register N06 status is inconsistent with the delivered subscope. | `.json:818-823` versus `:208-211` |

## 6. Assumptions

- The base `010a867ce` contains the live FV05 partial slice from `207c8e9fc`; this was inferred from the Monitor and the matching code (`app.js:877-905`, `ui.js:1622-1633`), not checked against the running image.
- `drawTiles` is the only tile pixel producer; this rests on Grep of `drawTiles`, `renderExport` and `drawMap` under `vtt/static`. No server-side renderer of mapmaker documents was found.
- Browser behaviour for a `<select>` value with no matching option was not observed.

## 7. Missing evidence and open questions (for owner or Apply)

1. **The N04 transcript segment (03:51–04:42)**, or an owner sketch of the 2×2 example: which objects snap, which anchor, whether tiles may sit on intersections, and whether "half grid" is separate.
2. **N07 target:** editor tile grid, table grid, or both? Is the "50×70" field count meant to derive the pixel size from a fixed map, or the map size from a fixed pixel size? Is a grid offset/origin needed to align to imported battlemap art (no offset exists today)?
3. **N06 remainder:** is a deliberate rescale/transform of occupied tiles still wanted beyond the delivered "new layer" path (S10 D22 listed both)? If so, what happens to cells that leave the map?
4. **N09 rotation semantics:** quarter turns only or more; is mirroring included; how are rectangular or stretched assets treated; should the object list and erase distinguish rotated variants?
5. **Format strategy for rotation** (optional v1 field versus version bump, and per-cell versus palette-level). This is deliberately not chosen here; section 5 lists the constraints.
6. **Legacy fixtures:** an inventory of stored library and Atlas documents by tile grid sizes in use. This needs production read access, which was not available.

## 8. Next evidence and smallest useful Apply boundary

Smallest evidence before Apply (read-only, Codex-owned):

- Retrieve the N04/N07/N09 transcript excerpts from the owner attachment, or ask the owner for the 2×2 example directly.
- Run, without changing them, the existing tile contract tests (`test_mapmaker_tiles_server.py`, `test_mapmaker_browser.py:1724-1845`, `test_full_version_layers_browser.py:39-61,177-192`) to record a green baseline at the integration base.
- Optionally, one browser probe: open a valid document with `grid.size: 40` and record what `#tileSize`/`#layerGrid` show. Separately, record `tileOpts.size` after a refused resize.

The Apply should be split into independent contracts, as S10 already suggests:

- **A1, calibration (N07):** UI and validation bounds for numeric tile size within the existing 8–256 format range; field-count/map-size relationship; edge-cell behaviour; optional link to the table grid. Can be format-preserving if no offset is introduced.
- **A2, snap anchors (N04):** only after question 1 is answered. Transient tool state unless the owner requires persistence.
- **A3, native cell rotation (N09):** format contract covering both validators, `plainTiles`, `drawTiles` and the preview overlay, every 3.6 consumer, the test hook, legacy v1 documents and a server-strip regression test.
- **A4 (if confirmed), occupied-content transform (N06 remainder):** with Undo budget and preservation of the old layer.

Each contract must name the preserved FV04/FV06/FV07/FV08 behaviour and the full consumer list from section 3.6 as acceptance scope. This report does not state that FV05 is complete, that any test ran, or that any proposal is approved. Codex decides the Apply after the current release.
