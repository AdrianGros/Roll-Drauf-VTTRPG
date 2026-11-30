# DAD-M Discover — FV09 line styles, node curves and text geometry: current contracts and consumers

Date: 2026-11-30 · Phase: **Discover only** · Task: **FV09** · Author: Claude (source reading only)

This report records facts only. It does not decide on a format, version, UI or architecture,
does not choose answers to the owner's design questions, and does not mark FV09 or any register
item complete. S7 and S11 in `docs/DADM_APPLY_CLAUDE_MAPMAKER_2026-11-23.md:164,168` are
**proposals**, not accepted implementation (CLAUDE.md: "later slices remain proposals").

## 1. Input summary

- Register: `docs/plans/VTT_NEXT_FULL_VERSION_2026-11-23.json:308-337` (FV09, `planned_input_needed`,
  depends on FV07/FV08; decision input "Define optional/versioned line, node, relation and text
  fields and compatibility behavior in Apply").
- Source refs:
  - E13: per-node straight/curved and curve hardness (`docs/DADM_DISCOVER_MAPMAKER_REVIEW_2026-11-23.md:25`).
  - E15: field/road/forest-trail presets (`:27`).
  - E17 relation part: associate paths with nearby places (`:29`; register E17 `partial`, json:717-724).
  - E18: river colour joining the sea, own path palette (`:30`).
  - E19: dotted/dashed borders, one line concept for roads/rivers/borders (`:31`).
  - N14: label along a bend (`docs/DADM_DISCOVER_EDITOR_CREATOR_FEEDBACK_2026-11-23.md:41`, `design_needed`).
  - N15: letter spacing separate from font size, no second font picker (`:42`).
- Delivered and to be preserved: FV07 (object list, label/symbol preview, rotation presets) and
  FV08 (click-per-node drawing, explicit draw/edit switch), source `d116b767…`, recorded in
  `docs/DADM_DEPLOY_MONITOR_FV07_FV08_2026-11-24.md:5-7,19`.
- Proposal context (not accepted): S7 bundles per-node `corner`/tension, line style enum
  road/trail/river/border plus dash, optional path `color`, river-to-sea end colour, optional
  `places:[id]`, label `tracking`. Its wording is ambiguous: "One versioned format change" next to
  "Optional fields only, absent means today's behaviour" (`DADM_APPLY_CLAUDE_MAPMAKER_2026-11-23.md:164`).
  Apply has to settle which of these applies.

Read-only constraints honoured: no commands, tests, git, network, browser, DB, production or images.
I read the working tree at base `010a867ce` plus two uncommitted candidates. The FV05 numeric-grid
candidate modifies `vtt/static/mapmaker/{index.html,js/app.js,js/ui.js}`. Its deploy record says it
touches only tile-size code (`docs/DADM_DEPLOY_FV05_NUMERIC_GRID_2026-11-29.md:53-59`). **Line
numbers below for those three files are from the working tree and may differ slightly from the base
commit.** I did not check the live image against this source.

## 2. Current-state summary

- **Format:** `rd-mapmaker` version 1. The client and the server each enforce exactly version 1
  (`vtt/static/mapmaker/js/document.js:6-7,252`; `vtt/mapmaker_document.py:147-150,158`).
- **Both validators are whitelists.** They build fresh objects and silently drop unknown keys
  (`document.js:501-510,533-546`; `mapmaker_document.py:253-297`). The server stores only the
  normalized document (`mapmaker_document.py:1-4,301`; `vtt/endpoints/mapmaker.py:160,181`).
- **Paths** have one material enum `road|river`, a width, and a **whole-path boolean `curve`**
  (absent means `false`). Points are relative to the origin, at most 128. The path has an optional
  name, a fixed two-tone colour per material, no dash and no free colour.
- **Curve rendering** is an approximating quadratic chain. Interior nodes are control points and do
  not lie on the drawn line. Local corner/curve control **is absent**.
- **Labels** are drawn straight and rotated about a centre. Tracking is a fixed em factor per style
  and grows with font size. It is applied only if the browser supports `ctx.letterSpacing`. The
  optional `font` family exists. Curved text **is absent**.
- **Selection, hit-test, marquee, culling and dirty regions** all use axis-aligned bounds
  (`itemBounds`). Paths also do a stroke hit test. Labels are hit by their bounding box only.
- **Crossings:** an explicit endpoint join exists (same layer and material, ≤32 px). Crossings are
  never joined, and no junction or crossing-node concept exists.
- **Places** are label items carrying a `place` object. No item-to-item relation exists anywhere in
  the format. Atlas places are a separate UUID graph with no reference to map label IDs.
- **Sea** is a two-colour linear gradient background. River colours are constants. No river-to-sea
  link exists.
- **Every PNG consumer renders in the browser**: export, ZIP, thumbnails, the table snapshot, the
  Atlas copy, Atlas save and therefore Atlas publication. The server never renders vector geometry.

## 3. Relevant inventory

### 3.1 Persisted shapes (v1, exact)

| Object | Client validation | Server validation | Serialization |
|---|---|---|---|
| Path item | `document.js:491-511`: `{id, x∈[-w,2w], y∈[-h,2h], material∈{road,river}, width∈[2,80], curve:bool (default false), points:[{x∈[-2w,2w], y∈[-2h,2h]}] 2..128, points[0]=={0,0}, name? ≤80}` | `mapmaker_document.py:265-277`: same enum, ranges and point rules; `curve` default False; `name` only when non-empty | `document.js:626-629`: values rounded to 0.01; `curve` always written as boolean; `name` only when truthy |
| Label item | `document.js:513-547`: `{id, x, y, text≤80, style∈6 LABEL_STYLES, size∈[8,200], rot∈[-360,360] (default 0), color #rrggbb (default #3b2a1a), pin:bool, place:{kind∈6, lore≤500}\|null, symbol:{asset,size∈[16,320]}\|null (needs place), font?∈{cinzel,badscript,literata}}`; empty text needs symbol or pin (`:531`) | `mapmaker_document.py:278-296`; comment "Family only; size/spacing/case stay with the style" (`:285`) | `document.js:633-638`: `symbol`/`font` only when set |
| Sea | `document.js:272-276` `{top,bottom}` #rrggbb with defaults | `mapmaker_document.py:165-166` | `document.js:680` |
| Limits | `document.js:9-38` (items 2000, pathPoints 128, pathName 80, labelText 80, labelSize 8–200, rotation 360, fileBytes 50 MiB) | `mapmaker_document.py:24,249,268,274,279-282,302` | — |
| IDs | `ID_RE /^[A-Za-z0-9_-]{1,40}$/`, unique per document (`document.js:87,234-239`); `newId` = prefix + time + counter (`:98-105`); prefixes `w` (path), `p` (label) (`app.js:1425,1433`) | `mapmaker_document.py:175-179` | — |

Item kind is inferred from which keys are present, not stored. `"points" in item` means a path,
`"asset" in item` a stamp, anything else a label (`document.js:627,630`; `render.js:86`). `'text' in
item` is also used to recognise labels (`app.js:1343`; `ui.js:1803`).

### 3.2 Runtime and rendering

- `pathShape` (`render.js:97-106`): with `curve:false` a polyline. With `curve:true` each node is
  the control point of a `quadraticCurveTo` whose end is the midpoint to the next node; the last
  segment ends on the last node. The curve passes through the first and last nodes only.
- `drawPath` (`render.js:112-125`): an outline stroke (river `#294d5b` / road `#4d3527`, width +3/+4)
  and an inner stroke (river `#5d93a0` / road `#ab8759`), round cap/join. There is no `setLineDash`
  and no per-item colour. `setLineDash` appears only in overlays (`app.js:348,397,412`;
  `selection.js:127`).
- `pathHit` (`render.js:107-110`): `isPointInStroke` on the same `pathShape` with
  `lineWidth = width + 2·tolerance`. That is the inner width, not the casing. The tolerance is
  6/zoom (`app.js:1372`). The tests assert that hits follow the curved geometry
  (`tests/test_feedback_b05_browser.py:69-70`).
- `pathBounds` (`render.js:89-95`): AABB of the control points plus `width/2+5`. This contains the
  current curve because the quadratic-midpoint chain stays inside the control hull.
- Labels: `LABEL_FONTS` (`render.js:17-24`) sets weight, family, tracking in em and upper-case per
  style. `labelFont` (`:37-42`) computes `spacing = f.spacing × item.size`. `drawLabel`
  (`:157-185`) translates to (x, cy), with cy raised by 0.9·size when there is a pin or symbol
  (`:171`). It rotates by `rot`, sets `ctx.letterSpacing` only when supported (`:51,175`), centres
  the text, and draws a halo `strokeText` (width max(3, 0.2·size)) followed by `fillText`.
- `labelBounds` (`render.js:54-72`): AABB of the rotated text box. Width = `measureText` +
  `spacing × length` (only when supported). Height 1.3·size, plus 0.4·size padding, unioned with
  the pin and symbol boxes.
- Font family/weight strings in `LABEL_FONTS` pass through `globalThis.VTTUi(...)` (`render.js:18-23`).
- `replacedTitleLabel` / `drawTitle` (`render.js:128-135,339-357`) is a separate heading rule that
  hides one realm label.
- Sea: `buildSea` (`render.js:242-272`) draws a linear gradient from (0,0) to (0.25w, h) between
  `sea.top` and `sea.bottom`, plus seeded wave strokes. The UI controls are `seaTop`/`seaBottom`
  (`ui.js:1450-1451,2159-2160`).
- There are two "river" concepts. The raster brush material `river` (base `#5d93a0`, `brush.js:20`)
  is used by the starter map (`starter.js:228,236`). The vector path material `river` uses the same
  inner tone (`render.js:121`). Neither is tied to the sea colours. On the map, water is the sea
  background showing through transparent raster pixels. The land/sea boundary therefore exists only
  as raster alpha, not as vector data.
- Composition order (`render.js:312-337`): sea → layers in order (culled by `itemBounds ∩ region`,
  `:327`) → title → paper/vignette/frame. A new path layer is inserted after the last raster layer
  (`app.js:962-967`).

### 3.3 Editing, selection, preview and Undo

- Defaults: `pathOpts = {material:"road", width:14, curve:true, mode:"freehand"}` (`app.js:67`).
  New paths are smoothed, but absent or old documents are straight
  (`tests/test_feedback_b05_schema.py:11-16`). `labelOpts` (`app.js:61`).
- Freehand drawing (`tools.js:203-212,331-343,444-456`) samples every 28 px. At 128 points it drops
  every second point and doubles the spacing. No other simplification exists.
- FV08 node drafting (`tools.js:86-139`; UI `ui.js:867-900`) keeps the draft outside the document.
  Undo removes draft nodes first (`app.js:1754`).
- Node editing (`tools.js:251-258,351-366,460-461`) only drags existing nodes. Dragging node 0
  re-bases the origin (`:357-362`). Each drag is one `updateItem` step "Wegpunkt verschieben". Node
  insert or delete on a committed path is **absent** (no matches in mapmaker source).
- Overlays (`app.js:339-392`): a dashed gold AABB around the selected item, and node handles drawn
  at the control points (`:358-363`). On curved paths the handles therefore sit off the visible
  line. The path preview and draft use `drawPath` (`:368-392`). The FV07 label preview uses
  `drawLabel(createLabel(cursor,{preview:true}))` (`:429-434`; `createLabel` at `:1428-1446`).
- Hit-test (`app.js:1371-1389`): reverse layer and item order, AABB plus tolerance, then `pathHit`
  for paths. Labels and stamps are hit by AABB only. Marquee selection uses AABB intersection
  (`selection.js:52-62`). Group bounds are the union of AABBs (`:64-69`).
- Inspector edits (`ui.js:349-352,1257,1279-1282,1299-1302,1329`) go through `liveEdit` →
  `commitEdit` → `updateItem` (`app.js:1304-1369`, 512 bytes per step). A style change resets size
  to the style default (`ui.js:1302`). The FV07 rotation presets write `rot` (`ui.js:1329`).
- Group move (`selection.js:70-104`) shifts origins only and clamps each origin to the map. Delete
  (`:105-117`) splices items with no reference cleanup. Scale (`:118-125`) excludes paths (`:119`).
- `connectPathEndpoints` (`app.js:1101-1158`) is an explicit action. It joins endpoints only, within
  the same layer and material and `PATH_SNAP = 32` (`app.js:32`), with at most 128 merged points. The
  selected path's width and curve are kept, the other path's name is adopted only if the selected
  one has none, and the other item is removed. Its Undo deletes keys not present before (`:1148`).
  The UI says crossings stay separate (`ui.js:292-293`). Covered by
  `tests/test_review_maps_browser.py:366-398`.
- Duplicate, copy and paste of objects in the editor: **absent** (no matches). Document-level copies
  exist (library "save copy", Atlas copy; see §3.4). Both keep all item IDs.
- History budget (`history.js:1-6,37-60`): 60 steps / 64 MB. Byte costs are fixed estimates: path
  add 1024 + 24·points (`app.js:976`), join 1024 + 32·points (`:1155`), property edit 512 (`:1312`).

### 3.4 Consumer matrix (every path/label/sea consumer found)

| Consumer | Entry | Validation / serialization | Render | Notes |
|---|---|---|---|---|
| File save/open | `app.js:1890-1892`, `1905-1926` | `serialize(file)`; `validateDocument` | — | 50 MB check `app.js:1908` |
| Autosave (IndexedDB) | `app.js:1864`; restore `app.js:143-156`; `storage.js` | `serialize(binary)`; `validateDocument(rasterSource:binary)` | — | per-account store `library.js:66-67,142` |
| Private library save/copy/open | `library.js:202-234` (copy `:43,208`), open `:236-254` | client `serialize`; server `normalize_document` stores normalized bytes (`endpoints/mapmaker.py:160-188`); quota from normalized length (`:176`) | — | The save response returns project metadata, not the document (`:191`), so the client is not told about stripped fields |
| PNG export | `app.js:1933-1949` | — | `snapshot.js:62-77` → `Renderer.renderExport` (`render.js:411-419`) | in-editor renderer |
| ZIP export | `app.js:1951-1967`, `zip.js` | `serialize(file,{referencedOnly})` | same PNG path | plus `CREDITS.txt` |
| Library thumbnails | `thumbnails.js:36` → `snapshot.js:106-113` | `validateDocument` | new `Renderer`, ≤256 px | |
| Table snapshot (DM) | `play-map-library.js:161-196,204+` → `snapshotFromProject` | `validateDocument` (`snapshot.js:118`) | new `Renderer`, 1:1 | The server stores only the PNG as Asset/CampaignMap and never the document (`vtt/play/map_library.py:1-8`). Fonts are loaded by `snapshot.js:12-38` because the table page does not load the editor CSS |
| Atlas copy from library | `atlas-author.js:65-71` → `atlas.py:187-197` | server re-normalizes the stored library doc via `atlas_domain.bundle` (`atlas_domain.py:99-107`, 16 MiB) | client `snapshotFromProject` PNG | |
| Atlas edit/save | `atlas-bridge.js:14-16,32-40` → `atlas.py:223-230` | `validateDocument` / `serialize` / `normalize_document` | `renderPngBlob(1)` in the editor | size must stay unchanged |
| Atlas publication/reader | `atlas.py:244-262` | projection plus PNG only; no vector document is published | frozen PNG from the last save | |
| Atlas backup/restore | `atlas.py:264-274,284-315` | bundles re-normalized via `normalize_document`; publication PNGs re-encoded (`atlas_domain.py:84-97`) | — | |
| Atlas places graph | `atlas_domain.py:46-82` | UUID ids (`:25-28`), `map_id`, x/y, ≤32 `links` between places | — | no field refers to map label IDs (grep found none) |
| FV07 object list | `ui.js:1786-1810` | — | — | names derive from the `material` binary ("Fluss/Weg ohne Namen", `:1809`) |
| Places panel | `ui.js:1755-1784` | — | — | "places" = labels with `place` |

### 3.5 Capability status (absent vs partial vs present)

| Capability (ref) | Status | Evidence |
|---|---|---|
| Whole-path smoothing | present (boolean) | `document.js:507`; `render.js:102` |
| Per-node corner/curve/tension (E13) | **absent** | single `curve` flag only; `points` hold `{x,y}` only |
| Node insert/delete on committed path | **absent** | §3.3 |
| Road / river line kinds (E15/E19) | partial: 2-value `material` enum | `document.js:494`; `mapmaker_document.py:266` |
| Trail / border kinds (E15/E19) | **absent** | same enum |
| Dashed / dotted lines (E19) | **absent** in document/render | §3.2 |
| Free path colour (E18) | **absent**; label colour present; sea two colours present | `render.js:118-121`; `document.js:541,272-276` |
| River-to-sea colour treatment (E18) | **absent** | §3.2 |
| Crossing connection on explicit action | partial: endpoint join only; mid-path/crossing join absent; implicit join never | `app.js:1101-1158`; `ui.js:293` |
| Path naming (E17) | present | `document.js:500,509`; `ui.js:349-351` |
| Path–place relation (E17) | **absent** | no relation field; places = labels |
| Font family choice (N15) | present (3 families) | `document.js:44,532`; `ui.js:341-346` |
| Letter spacing (N15) | partial: fixed per style, ∝ size, not editable, depends on browser support | `render.js:17-24,41,51,175` |
| Curved labels (N14) | **absent** (straight rotation only) | `render.js:173` |
| Selection geometry | AABB for all kinds; stroke hit for paths only | §3.3 |

### 3.6 Tests touching this area (read only, **not executed**, no pass claim)

- `tests/test_feedback_b05_schema.py:11-16,33-39`: old paths stay straight; `curve` must be boolean; the library keeps `curve`.
- `tests/test_feedback_b05_browser.py:59-78`: curve nodes, round trip versus server, curved hit test.
- `tests/test_review_maps_server.py:161+`: path names and label families are bounded and optional.
- `tests/test_review_maps_browser.py:366-398` (endpoint join, crossing not joined, Undo/Redo, save) and `:401-422` (family separate from style, round trip).
- `tests/test_mapmaker_browser.py:851-858,885` (river/road material, width); `tests/test_fv07_fv08_mapmaker_browser.py:52-74` (FV07/FV08 scene); `tests/test_full_version_layers_browser.py:203-204`; `tests/test_mapmaker_library.py:30`.
- Not found by my searches: tests for tracking/letterSpacing, how closely label bounds fit the glyphs, dash, path colour, **Undo of a first-time-added optional key**, or behaviour without `letterSpacing`.

## 4. Dependencies

- FV07 (object list, preview via `createLabel`/`drawLabel`, rotation presets via `rot`) and FV08 (node draft/edit switch). Any change to a line or label field has to flow through `createLabel`, the draft `item` (`tools.js:95-96,209-210`), `objectName`, and the inspector refresh (`ui.js:1396-1411`).
- Client `document.js` and server `mapmaker_document.py` have to stay in step (stated in `mapmaker_document.py:3`). The Atlas reuses the server validator (`atlas_domain.py:11,102`).
- `snapshot.js` font loading (five faces) is the only font source for table and Atlas renders.
- History budget and the 128-point limit (shared by drawing, join and validators).
- FV05 / FV10 handle format compatibility separately (register json:1138, "FV05/FV09/FV10 define backwards compatibility…"). I did not check whether their decisions overlap.

## 5. Risks and assumptions (source-only; severity is my assessment)

| # | Sev. | Risk | Evidence |
|---|---|---|---|
| R1 | **High** | **Silent field loss.** Both validators drop unknown keys. If a client with new fields saves to a server without them (or after a rollback), the library or Atlas stores the document without those fields and the client is not told. A cached old client opening a new document drops the fields on its next save. Both sides check for version 1 exactly, so a version bump would instead make older clients, servers and the rollback image reject such documents outright. Either way, rollout order and rollback behaviour need an explicit contract. | `document.js:252,501-510`; `mapmaker_document.py:149,253-297`; `endpoints/mapmaker.py:191` |
| R2 | **High** | **Undo may not remove first-time-added optional keys.** `updateItem.set` does `Object.assign(item, snapshot(state))` without deleting keys missing from `state`. Adding a path `name` or label `font` to an item that lacked it, then pressing Undo, appears to leave the key in place. Every optional-field proposal in S7 would inherit this. `connectPathEndpoints` already works around it (`:1148`). This is **not verified by execution**; no test found covers it. | `app.js:1304-1313,1349-1351`; `tools.js:209-210`; `app.js:1444` |
| R3 | Medium-High | **Bounds drive culling, dirty regions, hit test, marquee and selection.** Curves that overshoot the control hull, curved text, larger casings or dash caps would leave stale editor pixels if bounds are not widened in step. A full-map PNG export would still look right, so preview and export could disagree. | `render.js:85-95,327`; `app.js:297-298,1381`; `selection.js:59,65` |
| R4 | Medium | **Old appearance.** Existing `curve:true` paths depend on the exact quadratic-midpoint construction, with handles at control points. Any per-node model has to reproduce this when its fields are absent. The join merge, freehand decimation and node-0 re-basing all rewrite `points` and would need rules for any per-node data. | `render.js:97-106`; `app.js:1131-1138`; `tools.js:338,357-362` |
| R5 | Medium | **Place relations span two ID spaces.** Map labels with `place` use document-local IDs; Atlas places use UUIDs. Nothing enforces references in the item model: delete, layer delete, join and import do no cleanup. Document copies keep the IDs. Whether a relation would be visible in the Atlas projection or publication is undefined. | `document.js:87`; `atlas_domain.py:25-28,46-82,109-121`; `selection.js:105-117` |
| R6 | Medium | **`material` is used as a binary river/not-river switch in many places**: render colours and widths, Undo labels, object names, the join same-material rule, both enums, and the UI selects. New line kinds touch all of them. | `render.js:118-121`; `app.js:956,976,1117`; `ui.js:1809`; `index.html:197,335` |
| R7 | Medium | **Tracking geometry.** Spacing is style em × size; N15 asks for it to be independent of size. Without `ctx.letterSpacing`, both drawing and bounds omit tracking, so PNGs rendered client-side (table, Atlas, export) differ by browser. Bounds add trailing spacing × length; I could not settle from source how that combines with centred alignment. | `render.js:41,51,58,175-176` |
| R8 | Medium | **Curved text has to fit with** rotation presets (FV07 `rot`), the pin/symbol offset, the replaced-title rule, the halo stroke and AABB hit tests. Cursive Bad Script glyphs placed one by one may lose their joins. Only the five faces in `snapshot.js` are available to the table and Atlas. | `render.js:128-135,157-185`; `snapshot.js:14-20` |
| R9 | Medium | **"River meets sea" has no vector geometry.** Water is the background showing through transparent raster pixels, and the sea is a two-stop gradient. Automatic treatment would need raster sampling or an explicit endpoint convention. Raster "river" and vector "river" share a name and a colour. | `render.js:242-250,318`; `brush.js:20`; `starter.js:228` |
| R10 | Low-Medium | Item kind is inferred from key presence (`points`/`asset`/`text`). New field names must not reuse those keys on other kinds. | `document.js:627-630`; `render.js:86`; `app.js:1343` |
| R11 | Low | Canvas font strings pass through `VTTUi`, so a locale entry could change label metrics. | `render.js:18-23` |
| R12 | Low | Table maps and published Atlas images are frozen PNGs, so they keep their old look. Re-sharing or re-saving an old document after a renderer change would show the new look. | `map_library.py:1-8`; `atlas.py:247` |
| R13 | Low | Path hit width uses the inner width, not the casing (+3/+4). History byte costs are fixed estimates, so richer per-node data is under-counted. | `render.js:108,119`; `app.js:1312` |

Assumptions: the working-tree source of the mapmaker files matches base `010a867ce` for path and
label code (based on the FV05 candidate's own file list, not git). The live image was not compared.

Source-only unknowns:
- (a) `ctx.letterSpacing` support in the acceptance browsers.
- (b) Whether R2 reproduces at runtime.
- (c) How many stored library/Atlas documents rely on defaults (no DB access).
- (d) Whether the live image source equals this tree for these files.
- (e) Glyph-run behaviour of the shipped faces on curves.

## 6. Open questions (owner/Apply; not resolved here)

1. **Format strategy:** optional v1 fields or a version change; client/server rollout order;
   rollback-image behaviour; handling of old cached clients (R1). S7 wording is ambiguous on this.
2. **Local curvature:** what "corner/curve/hardness per node" means next to the whole-path `curve`
   flag; what absent values mean; whether node insert/delete is in scope.
3. **Line kinds:** whether trail and border are new `material` values or a separate style field;
   whether dash/dot is part of the kind or independent; whether borders live in the path layer;
   whether the free colour applies to fill, casing or both.
4. **River-to-sea:** which "sea" is meant (the `doc.sea` gradient or painted water); manual or
   automatic; which end of the river.
5. **Relations:** target ID space (map label places or Atlas places), cardinality, behaviour on
   delete/join/import, visibility to Atlas readers.
6. **Crossings:** what the explicit crossing action produces (split, shared node, junction),
   and whether the same-material rule applies.
7. **Tracking:** unit (px or em), added to or replacing the style default, range, fallback without
   browser support.
8. **Curved text:** geometry primitive (arc, follow a path, own baseline); interplay with `rot`,
   pin/symbol, cursive fonts; shape of the selection and hit geometry.
9. Whether the R2 Undo behaviour is fixed inside FV09 or as a separate slice (coordinator).

## 7. Next step (minimum bounded Apply evidence)

Before a bounded FV09 Apply can be reviewed:

1. Codex runs an R2 reproduction (Undo after first-time `name`/`font`) and records the result.
2. Codex confirms that the live mapmaker source matches this tree for `document.js`, `render.js`,
   `tools.js`, `app.js` path/label code and `mapmaker_document.py`.
3. Owner answers to Q1–Q8, or an explicit owner decision to split FV09 into slices. One possible
   split: line kinds/colour/dash; node curvature; relations; tracking; curved text.
4. Golden-render fixtures exist for current `curve:false/true` paths of both materials and labels in
   all six styles (with and without `letterSpacing`), as the "old appearance" baseline. Codex
   creates them before any renderer change.
5. The Apply turns §3.4 into one acceptance row per consumer, including the client validator,
   server validator, Atlas bundle/restore, autosave and table snapshot. It also states the bounds
   contract (R3) and the reference-integrity rules (R5).

No register entry was edited. FV09 remains `planned_input_needed`.
