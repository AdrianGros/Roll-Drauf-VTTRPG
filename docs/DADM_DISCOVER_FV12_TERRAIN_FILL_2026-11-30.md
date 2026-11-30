# DAD-M Discover — FV12 land fill, brush tips and coastline waves (source inventory)

Date: 2026-11-30 · Phase: **Discover only** · Task: FV12 · Author: Claude (file tools only)

No application, test, tool, catalog, register or other document was changed. No command, test, browser,
network, DB, production, image or art access was used. File:line references are from the worktree
`roll-drauf-vtt-fv05-discovery-20261129` as read on 2026-11-30. That worktree is at `010a867ce`, and
`vtt/static/mapmaker/index.html`, `js/app.js` and `js/ui.js` contain **uncommitted frozen candidate changes**, so
line numbers in those three files may move on the final integration base. No pass or green result is claimed for
any test cited here. Architecture, fill algorithm and semantics are **not** chosen here.

## 1. Input summary — traced acceptance and sources

| Ref | Source | Text (summary) |
| --- | --- | --- |
| FV12 | `docs/plans/VTT_NEXT_FULL_VERSION_2026-11-23.md:248-260`, JSON `…json:391-414` | Outcome: fill a closed land outline, add rough/triangular/polygon tips, render coastline waves. Acceptance: (a) fill only the intended active raster region with one Undo; preserve coastline, sea and other layers. (b) New tips/roughness preserve brush feel, texture toggle, image brushes and chosen colours. (c) Coast waves and new marks survive save/reload and exports within defined budgets. Depends on FV04, FV06. `decisions_or_inputs: []`. |
| M6 | `docs/CLAUDE_HANDOFF_MAPMAKER_27_2026-11-23.md:37, 77-81` | E01 fill a closed outline without damaging the coastline/other layers, one undoable action. E05 rough coast/triangle/polygon tips, respecting existing image tips. E06 coast waves in addition to existing coast colour/width. Explicitly deferred/nice-to-have. "Clarify semantics, layer reference, budget and Undo before implementation. No flood fill that silently changes other raster layers or the sea. Brush feel, texture toggle and own colours are preservation conditions." |
| S11 terrain | `docs/DADM_APPLY_CLAUDE_MAPMAKER_2026-11-23.md:168` | "Fill only inside the active raster layer's closed outline, one undo, sea and other layers untouched (D23). Rough/triangle tips next to image tips. Coast waves." The `D23` label is cited there but not defined in that document. The only other `D23` in `docs/` is an unrelated 2026-08-25 desktop audit row. |
| E01 | `docs/DADM_DISCOVER_MAPMAKER_REVIEW_2026-11-23.md:13` | Open. Stamp area fill and W02 brush clipping are explicitly **not** a colour fill tool. P2, needs its own fill/Undo/layer acceptance. |
| E05 | same `:17` | Extra tips/roughness open. Round/square/diamond and own image tips are the existing base. P2. |
| E06 | same `:18` | Coast colour/width and toggle exist. Waves remain a separate extension. P2. |

## 2. Current-state summary

| Capability | Status | Evidence |
| --- | --- | --- |
| Raster colour/material fill of a closed outline (E01) | **Absent** | No raster fill in `app.js`, `brush.js` or `tools.js`. The only "fill" is the stamp grid "Fläche füllen" (`app.js:1175-1204`, `AREA_MAX_ITEMS = 400` at `app.js:33`), which places stamp items in a rectangle on a stamps layer. |
| Paint limited by a reference (related, not a fill) | Present | "Malbegrenzung" clips a stroke to the alpha of a **lower** raster layer or to occupied tile cells. It never uses the sea or the active layer itself (`app.js:62-63, 714-750`; `brush.js:245-270, 362-365`; UI `index.html:177-178`, `ui.js:330, 398-408`). |
| Whole-layer raster generation with one Undo (precedent) | Present | Landmass adoption creates a **new** raster/tile layer, preflights layer/pixel/Undo budgets before allocation and sets `effects.coast = true` (`landmass-dialog.js:298-345`). |
| Tips round / square / diamond / image (E05 base) | Present | `brush.js:173-210`; select `index.html:162`; `ui.js:489, 665`. |
| Triangle, random polygon tip, roughness parameter (E05) | **Absent** | No such shape in `brushTip`. The only "roughness" is the landmass generator's `Küstenunruhe`, which shapes the generated outline and is not a brush tip (`landmass-dialog.js:82, 261`; `landmass.js:12`). |
| Coast effect: light halo + outline colour/width (E06 base) | Present | `render.js:359-382`: the layer is drawn with a light `rgba(206,232,226,0.85)` shadow, blur `26*scale`, then a `coastColor` shadow, blur `coastWidth*scale` (default `#3b2a1a`/2.5), then plain. Toggles: brush panel `index.html:171-175`, `ui.js:494-498, 1552-1557`; layer panel `index.html:373`, `ui.js:1468-1470, 1550-1551`. |
| Coast **waves** (E06) | **Absent** | No wave strokes or rings are derived from a raster edge anywhere in `render.js`. |
| Background sea waves | Present, **not coast waves** | `Renderer.buildSea` draws `round(w*h/9000)` faint strokes at uniformly random positions with fixed seed 7 over the whole map, including under land. They do not follow the coast (`render.js:242-271`). |
| Material motif `"waves"` | Present, **not coast waves** | Texture motif of the `lava` and `shallow` materials inside a 96 px tile (`brush.js:18-19, 121-128`). |

Wording risk: the layer-panel label reads "Küstenlinie und Brandung" (`index.html:373`). The only "surf" in the code is the blurred light halo (`render.js:370-372`). It must not be counted as delivered E06 waves.

## 3. Inventory

### 3.1 Brush engine and feel (preservation baseline)

- **State:** `paintBrush = { material:"forest", size:64, opacity:0.9, softness:45, pressureEnabled:true, shape:'round', texture:1, colorEnabled:false, color:'#8ea566', image:null }` and a separate `eraserBrush` with its own `shape` (`app.js:58-59`). The `brush` getter selects one by tool (`app.js:44`). The shared `#brushShape` select writes `ed.brush.shape`, so it changes the **eraser's** shape while the eraser is active (`ui.js:489`).
- **Pressure feel:** pressure is read only for `pointerType === "pen"` (`tools.js:39`). Radius is `size/2*(0.25+0.75p)` and alpha is `0.35+0.65p`, with p clamped to [0.05, 1] (`brush.js:279-282`). Dab spacing is `max(1, 2r*0.12)` with carry (`brush.js:24, 288-299`). Coalesced pointer samples are used (`tools.js:316-324`). The pressure row is hidden until a pen is seen (`index.html:183`, `tools.js:169`).
- **Stroke model:** dabs accumulate at full strength into `mask` and are composited once with opacity over a `base` copy taken at stroke start, so overlapping dabs do not build up (`brush.js:1-3, 250-272, 328-372`).
- **Tips:** cached by `r|soft|shape`, at most ~64 entries (`brush.js:173-210`). Square/diamond are built per pixel with `ImageData`, costing dim² work per new cache key (`brush.js:183-192`). Round uses an arc or radial gradient.
- **Image brush:** the image is downscaled to ≤256 px (`brush.js:139-146`), then masked per dab by the **round** tip, because shape `'image'` falls through to the round branch (`brush.js:304-317`). It paints original colours. Colour/texture controls are disabled while it is active (`ui.js:663-671`). It is reset to round when its asset becomes unavailable (`app.js:1225-1228`; `ui.js:517-518`).
- **Texture/colour:** `brushMaterial` tints and attenuates the material tile by `texture` and `color` (`brush.js:148-170`, cache 32). The texture slider is at `index.html:170` and `ui.js:488`. Recent colours are recorded only when a stroke changed pixels (`app.js:1457, 1503-1507`; `ui.js:544-564`).
- **Other tip consumers:** brush preview strip (`ui.js:686-705`, its own `StrokeEngine`), eraser gestures (`app.js:1535-1571`, per-layer engines), starter `paintPath` (`brush.js:402-408`), and the cursor, which is always a circle of `size/2` regardless of shape (`app.js:418-421`). Hotkeys `[ ] { }` nudge size/softness (`tools.js:9-10`). Wheel modifiers are Shift = size and Alt = material for the brush (`tools.js:496-497`). The FV06 quick-palette/shortcut contract owns further bindings.

### 3.2 Transient vs persisted

| Data | Persistence | Evidence |
| --- | --- | --- |
| Brush/eraser settings (shape, size, softness, opacity, texture, colour toggle, image) | **Transient**, editor memory only | `app.js:58-59`. No storage writes for these in `ui.js`. |
| Recent brush colours | `localStorage` (browser, not project) | `ui.js:544-555`; FV06 test `test_fv06_brush_controls_browser.py:20` ("not project state"). |
| Clip choice (`clipOpts.layerId`) | Transient; cleared on document load | `app.js:63, 195`. |
| Raster pixels (all painted marks, any future fill pixels) | **Persisted** as one PNG per raster layer at map size | Serialize `document.js:683-700`. Client validate `document.js:298-305, 408-430`. Server `mapmaker_document.py:199-221` (PNG must equal map size, single frame). |
| Coast effect | **Persisted** as `effects.coast` (bool), optional `coastColor` (#rrggbb), `coastWidth` (0–16) | Client `document.js:302-304, 684-685`; server `mapmaker_document.py:202-208`. Both are whitelists, so **any other effect key is dropped** on validate/normalize. |
| Sea | `doc.sea {top, bottom}`. The wave pattern is regenerated (seed 7) and never stored | `render.js:242-271`. |
| Coast-toggle history | 256-byte `layerCommand` (one Undo step) | `app.js:865-899`. |

### 3.3 Raster Undo: touched rect, budgets, dirty invalidation

- **History budget:** 60 steps and 64 MiB of retained bytes (`history.js:5-6`). `canFit(bytes)` only checks one step against `maxBytes` (`history.js:37-39`). A non-strict step larger than the budget **clears the whole history** (`history.js:49-54`). A `strict` step is refused untouched (`history.js:46`). Older steps are evicted until bytes ≤ 64 MiB (`history.js:57-60`).
- **Stroke command:** stores before/after `ImageData` of the clamped union of touched dab rects (`brush.js:374-385`; `app.js:1491-1502`). bytes = before + after = **8 B per touched px**. The live preflight `rect.w*rect.h*8+256` cancels the whole stroke with a toast instead of clearing history (`app.js:1464-1474`). The commit goes through non-strict `commit()` (`app.js:1737-1742`).
- **Erase command:** strict, multi-layer (rasters/tiles/stamps), reverted on refusal (`app.js:1576, 1673-1726`).
- **Landmass precedent:** preflight `w*h*4+512` (new layer, one copy) + `canAddRaster()` + layer limit, before allocation (`landmass-dialog.js:306-314`; `app.js:796-800`).
- **Size arithmetic** (derived from the constants, not measured):

  | Case | Value |
  | --- | --- |
  | Maximum rect the stroke model can retain | ≈ 64 MiB / 8 ≈ 8.39 M px (≈ 2896²) |
  | Starter map 2400×1600 (`starter.js:8-9`), full-layer rect | 3.84 M px → 30.7 MB, about half the budget, evicting older steps |
  | Maximum map 4096² (`document.js:12`) | 16.8 M px → 134 MB, **cannot** be retained under this model |
  | Raster limits | ≤ 8 raster layers, Σ area ≤ 32 M px (`document.js:14, 19`; `mapmaker_document.py:201`) |

- **Dirty invalidation:** `invalidate(rect)` unions into `dirtyRect`, and `null` means everything (`app.js:291-295`). `flushRender` pads live stroke rects by `COAST_PAD` when the layer has coast (`app.js:305-318`). The same padding is used on stroke end (`app.js:1481-1489`), undo/redo put (`app.js:1492-1496`), cancel (`app.js:1516`) and erase paths (`app.js:1571, 1653, 1691`). `COAST_PAD = 64` is justified only by blur 26 (σ≈13, 64≈5σ) "to keep region re-renders exact" (`render.js:13-14`). `renderRegion` clips and redraws all layers for the region (`render.js:298-309`). `drawRaster` reads a source rect enlarged by the pad (`render.js:359-364`).

### 3.4 Drawing/input → render → export consumers

| Consumer | Location | Budget |
| --- | --- | --- |
| Pointer gestures → `beginStroke`/`continueStroke`/`endStroke`/`cancelStroke` | `tools.js:186-197, 316-319, 441, 57`; `app.js:1450-1517` | Undo preflight |
| Raster target resolution | `targetLayer("raster")` returns the active layer, else the **topmost visible raster**, else **any raster (incl. hidden)**, and switches the active layer (`app.js:752-761`) | — |
| Editor composite (region re-render) | `Renderer.renderRegion` → `drawMap` (`render.js:298-337`) | `COAST_PAD` |
| PNG export | `app.js:1933-1949` → `snapshot.js:62-77` → `renderExport` (`render.js:410-419`, blur scaled by `scale`) | `MAX_EXPORT_PIXELS = 16 777 216` (`app.js:31`) |
| ZIP bundle (PNG + project) | `app.js:1951-1965`, `zip.js:20-64` | as PNG + serialize |
| Library thumbnails | `thumbnails.js:36` → `snapshot.js:106-113` (`maxSide 256`) | queued |
| Table/Atlas snapshot of stored project | `snapshot.js:101-103, 115-129` | `MAX_SNAPSHOT_PIXELS = 64 Mi px` (`snapshot.js:10`) |
| Save/reload (file, autosave/library, Atlas) | `serialize` (`app.js:1864, 1890`), `materialize` (`app.js:156, 1918`; `library.js:247`; `atlas-bridge.js:16`) | 50 MB file (`document.js:10`; `mapmaker_document.py:24, 302`) |
| Server validation | `vtt/mapmaker_document.py:199-221` | No server-side renderer. The server never draws coast/waves (only this file mentions `coast` among `vtt/*.py`). |

Consequence (fact from the code structure): anything drawn by `Renderer.drawRaster`/`drawMap` reaches every listed render consumer. Anything stored only as raster pixels reaches save/reload/export without format changes. Anything stored as a new layer property needs client validate + serialize + server normalize.

### 3.5 Exact UI entry points

| Entry | Location |
| --- | --- |
| Tool rail | Brush `index.html:83` (B), eraser `index.html:87` (E) |
| Tool layer target | `#toolLayer` (`index.html:153`, Alt+↑/↓) |
| Brush panel | `#brushShape` `index.html:162` · `#brushTexture` `170` · coast block `#brushCoastControls`/`#brushCoast`/`#brushCoastColor`/`#brushCoastWidth` `171-175` · `#brushClip` + hint `177-178` · pressure `183` |
| Layer panel coast | `#layerCoastRow`/`#layerCoast` `index.html:373` |
| Landmass dialog (generated coast roughness) | `landmass-dialog.js:82` |
| Stamp area fill | stamp tool path to `fillArea` (`app.js:1175`) |

No entry point exists for raster fill, new tips or waves.

### 3.6 Existing relevant tests (read, **not executed**)

| Test | Covers |
| --- | --- |
| `tests/test_feedback_b06_browser.py:55-78` | Square/diamond/round/image tip alpha samples, image-brush bound ≤256, cancel restores |
| `tests/test_feedback_b06_browser.py:81-129` | Brush/eraser independence, image brush, coast colour/width persisted via `normalize_document`, Undo/Redo at 1440/390 |
| `tests/test_feedback_b06_schema.py:11-16` | Coast-effect normalization and rejections |
| `tests/test_landmass_browser.py:10-41, 62-83` | One-Undo adoption, `effects.coast` persisted, preflight with no full raster allocation |
| `tests/test_c04_mapmaker_browser.py:87-89, 170` | History `canFit`/strict |
| `tests/test_fv06_brush_controls_browser.py:20-109` | Colour history not project state, shortcuts, clipped no-op |
| `tests/test_review_maps_browser.py:341-356` | Clip / deleted reference |
| `tests/test_c27_mapmaker_browser.py:354-373` | `#brushShape` image↔round |

No matches were found for raster fill, triangle/polygon tips or coast waves in the patterns searched.

## 4. Dependencies

- **FV04** (delivered, verified at `207c8e9fc`): layer targeting/overview. The `targetLayer` fallback above is still in source.
- **FV06** (partial): brush quick palette, colour history and shortcut bindings. New tip options and any new tool or binding must fit its contract (`docs/DADM_APPLY_FV06_BRUSH_QUICK_PALETTE_2026-11-24.md`).
- **i18n:** new UI text goes through `tools/i18n/tasks/` + `build_catalog.py` (`CLAUDE_HANDOFF_MAPMAKER_27_2026-11-23.md:99`).
- **Format:** any persisted wave or fill parameter touches `document.js` and `mapmaker_document.py` together.

## 5. Risks and assumptions

| # | Severity | Risk | Evidence |
| --- | --- | --- | --- |
| R1 | **High** | Under the current before/after-rect model, a fill whose bounding rect exceeds ≈8.39 M px cannot be retained as one Undo step (4096² = 134 MB). A starter-sized full fill takes about half of the 64 MiB budget and evicts older steps. Non-strict `commit()` clears all history on overflow. The cost must be checked before any `getImageData`/allocation. | `history.js:5-6, 46-60`; `app.js:1469, 1737-1742`; `brush.js:382-383` |
| R2 | **High** | Persisted layer effects are whitelisted on the client and the server. A new wave/fill parameter stored as an effect would be silently dropped on save/normalize and fail "survive save/reload" unless all three sites change. | `document.js:302-304, 684-685`; `mapmaker_document.py:202-208` |
| R3 | Medium | Region re-render exactness assumes coast influence ≤ 64 px. Waves reaching further than `COAST_PAD` would create editor seams that differ from full exports. All invalidation sites hard-code `COAST_PAD`. | `render.js:13-14, 361-362`; `app.js:310, 1481-1495, 1516, 1571, 1653, 1691` |
| R4 | Medium | The coast effect is derived from the **entire** alpha of its layer. Filling inside an outline on a coast-enabled layer changes that alpha, so the halo/outline is recomputed around the new shape. Inner shadows of a ring outline would be covered. This is an inference from the render code, not executed. "Preserve coastline" (pixels of the outline vs the visual coast effect) needs an explicit Apply definition. | `render.js:359-381` |
| R5 | Medium | "Intended active raster": `targetLayer` may switch to the topmost visible raster, or to a **hidden** raster when no visible one exists. A fill must not silently change a different or invisible layer. | `app.js:752-761` |
| R6 | Medium | Rough/random tips vs caching and cost: tips are cached by `r\|soft\|shape` (≤64). Square/diamond are built per pixel. Per-dab variation would bypass the cache or need bounded variants. The preview strip, cursor (circle only), eraser and starter `paintPath` all consume `brushTip`. | `brush.js:173-210, 302-325, 402-408`; `ui.js:686-705`; `app.js:418-421` |
| R7 | Medium | Image brush feel: image tips are masked by the round tip today. Combining image brushes with new tip shapes would change image-brush output unless that is defined. The shared `#brushShape` also writes the eraser's shape. | `brush.js:304-317`; `ui.js:489`; `app.js:59` |
| R8 | Medium | Worktree drift: `app.js`, `ui.js` and `index.html` carry frozen uncommitted candidates. Line refs must be re-anchored on the final integration base. | git status at session start |
| R9 | Low | Render-cost budgets: export ≤16.8 M px, snapshot ≤64 Mi px, thumbnail 256 px. Wave count/cost must be bounded per area (the sea uses `w*h/9000` as precedent). Shadow blur scales with export scale. | `app.js:31`; `snapshot.js:10, 111`; `render.js:260, 371` |
| R10 | Low | The label "Küstenlinie und Brandung" can be misread as existing waves. The sea background strokes and the "waves" texture motif are not coast-aligned and must not be counted as E06. | `index.html:373`; `render.js:251-270`; `brush.js:121-128` |

Assumptions: no live/production state was inspected. The deployed image is assumed to match `010a867ce` for the mapmaker files (not verified). Sizes in §3.3 are arithmetic from the constants.

## 6. Open questions for Apply

These are design questions to settle in Apply. They are not new owner-approval requirements.

1. What defines the "closed outline": the active layer's alpha only, or another reference? Which alpha threshold, and how are gaps and anti-aliased edges handled? What happens when the region is open and leaks to the map edge?
2. What does the fill paint: the current material, colour, texture and opacity? Does it honour Malbegrenzung? What about the image brush?
3. How is the Undo cost kept within §3.3, and is the step strict or refused, given R1?
4. What does "preserve coastline" mean under R4?
5. Are waves a render-time effect of a coast layer (persisted parameters, R2/R3) or painted pixels (persist automatically but are not editable)? What are their bounded parameters and their maximum extent relative to `COAST_PAD`?
6. Tips: fixed or seeded-random orientation and shape per dab? Does roughness apply to image tips, and to the eraser? What does the cursor and preview show?

## 7. Minimum evidence for the bounded next Apply

- The exact target-layer rule for fill (no hidden or other-layer writes, R5), and a cost preflight before allocation with the numeric thresholds from §3.3 (R1).
- A persistence contract for every new parameter across client validate, serialize and server normalize, with round-trip tests in the style of `test_feedback_b06_schema.py` and `test_feedback_b06_browser.py:120-129` (R2).
- A wave extent bound vs `COAST_PAD`, plus an equality check of region re-render vs full render, and export/thumbnail/snapshot budget behaviour (R3, R9).
- Preservation checks for existing tips/pressure/texture/colour/image brush. The `test_feedback_b06_browser.py:55-78` sample style is a template (R6, R7).
- One-Undo/Redo and refusal-without-history-loss cases, modelled on `test_landmass_browser.py` and the strict erase path.
- UI entry placement within the brush panel and FV06 bindings, with DE/EN strings through the i18n task path.
- Re-anchoring line refs on the integration base the coordinator names (R8).

**Next step:** Codex reviews this Discover. A bounded FV12 Apply then defines the target state for E01/E05/E06 (possibly as separate slices) within the boundary above. No implementation is authorized by this document.
