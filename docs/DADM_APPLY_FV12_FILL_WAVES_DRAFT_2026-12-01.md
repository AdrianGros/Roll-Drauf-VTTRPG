# DAD-M Apply DRAFT — FV12 E01 outline fill and E06 coast waves (revision 2)

Date: 2026-12-01 · Phase: **Apply (draft for Codex review)** · Task: FV12 (E01, E06 only) · Author: Claude, file tools only

Status: design proposal, revision 2. The coordinator archived the first draft unchanged. This revision answers the six
findings in `DADM_APPLY_FV12_FILL_WAVES_COORDINATOR_REVIEW_2026-12-01.md` (§0.1). Nothing here is accepted,
implemented, executed or live. This file was the only write. No source, test, catalog, register or other document
was changed. No command, test, browser, network, DB, production, image or artwork access was used.

E05 tips/roughness and FV18 exact PNG are delivered live (source `4f930b416`, image `01e39729`). They are **out of
scope**: not reimplemented and not changed. Whole FV12 stays retained until its E01/E06 slices are delivered.

Evidence tags:

- **[S]** source fact, read 2026-12-01 in `roll-drauf-vtt-fv09-undo-20261130` (file:line). `app.js`, `brush.js`,
  `document.js`, `ui.js` and `index.html` carry uncommitted candidate hunks here. Deploy re-anchors on the base
  Codex names.
- **[A]** exact arithmetic from source constants (not measured).
- **[R]** a design decision of this draft.
- **[U]** unverified runtime behaviour or estimate. It must be measured before anyone relies on it.

## 0. Inputs and carried corrections

| Input | Use |
| --- | --- |
| Register FV12 (`docs/plans/VTT_NEXT_FULL_VERSION_2026-11-23.md:250-262`) | (a) Fill only the intended active raster region with one Undo, preserving coastline, sea and other layers. (c) Coast waves survive save, reload and export within budgets. FV04/FV06 are delivered live. |
| M6 E01/E06 (`docs/CLAUDE_HANDOFF_MAPMAKER_27_2026-11-23.md`), S11 | E01 fills inside a closed existing land outline and keeps its coast. E06 adds real coast-aligned waves. These are not E01: stamp area fill, Malbegrenzung, the landmass generator. These are not E06: the halo, random sea strokes, the `waves` motif. |
| Discover `DADM_DISCOVER_FV12_TERRAIN_FILL_2026-11-30.md` + its coordinator review | Inventory R1–R10 reused. **Hidden layers:** `targetLayer` already refuses them [S `app.js:764-767`], so this draft claims no hidden-painting defect. FV06 is live and preserved. |
| R0 acceptance (`…full-version-20261129/docs/DADM_APPLY_MAP_FORMAT_R0_ACCEPTANCE_2026-12-01.md`) | R0 is accepted as a design, but its code is **unshipped**. The production registry is empty and only v1 is written (§3). A presence table alone is insufficient: a token slice must extend the field scanner and validator parity itself (§3). The `1.0` numeric-type divergence is pre-existing (§5). The first token slice settles the cache/IDB fence, and static-cache evidence is required before any token release (§5). |
| **Coordinator review of draft 1** | Six medium findings. The retained decisions are kept unchanged (§0.1). |

### 0.1 Finding → resolution map

| # | Finding | Resolved in |
| --- | --- | --- |
| 1 | F1 memory: alpha retention, every buffer, lazy clip canvas, tile bound for any aspect/alignment | §3.5 (encoding, 176-tile proof, full table, existing vs new) |
| 2 | F1 atomicity: compose-before-snapshot, `end()` clears `active` before readback | §3.7 (allocate-then-write commit order, rollback per step, no `engine.end`) |
| 3 | F1 stale/cancel ownership | §3.6 (job token, generation/clip fences, ownership rules O1–O6) |
| 4 | W1 save fidelity | §4.3, §4.7.5–7 (presence-based persistence, no default materialisation) |
| 5 | W1 detection ownership | §4.7 (source facts vs future contract, W1-owned scanner, strict validators, Python bool) |
| 6 | W1 scratch cleanup | §4.5.3 (explicit `releaseWaveScratch`, strict/lenient failure, snapshot.js in scope) |

Retained without change: two independent slices; strict selected visible raster target; closed component with
edge refusal by default; one Undo with unchanged 64 MiB / 60-step limits; history preserved on refusal; actual
coast-aligned waves; old appearance when fields are absent; future R0, stale-reader and client/server dependencies.
F2 stays an optional proposal outside required F1.

What is still true in source [S]:

- No raster fill exists (`app.js`, `brush.js`, `tools.js`).
- No coast-following wave render exists. `render.js:359-382` draws only the halo, outline-shadow and plain passes.
- Both effect whitelists drop unknown `effects` keys (`document.js:303-305, 689-690`; `mapmaker_document.py:202-208`).

## 1. Design summary

| Slice | What the user gets | Format impact | Can start | Release gate |
| --- | --- | --- | --- | --- |
| **F1 Outline fill** | Pinsel → mode "Füllen". One tap fills the empty area enclosed by an outline on the active visible raster layer with the current material, colour, texture and opacity, honouring Malbegrenzung. Exactly one Undo step, or no change. | **None.** v1 pixels only. | After Codex accepts §3 | Own Deploy, full gauntlet, guarded live check |
| F2 (optional, not required) | Gap bridging ≤ 8 px; opt-in "Kartenrand schließt den Umriss" | None | After F1 is live | Own Apply addendum (§3.13) |
| **W1 Coast waves** | On a layer with Küstenlinie on, 1–4 concentric wave lines follow the coast. Count, spacing and colour are editable, persisted while off, and undoable. | New persisted keys → future capability token `coast-waves`, which needs a **live** R0 | Renderer-only work may start. It must not be released alone. | R0 live + first-token fence + client/server lockstep in one image (§4.10) |

F1 and W1 are independent: neither needs the other, and release order does not matter. Their only shared seam is
the existing 64 px coast dirty padding, which neither slice changes.

## 2. Source facts relied on [S]

| Topic | Fact | Where |
| --- | --- | --- |
| Brush state | `paintBrush {material, size, opacity 0.9, softness 45, pressureEnabled, shape, roughness, texture, colorEnabled, color, image}`. Transient. | `app.js:58-59` |
| Target fallback | `targetLayer(kind)` switches to another layer of that kind if the active one does not match. Hidden layers → toast + `null`. | `app.js:753-769` |
| StrokeEngine canvases | `base`, `mask` and `work` are map-size, created in the constructor. `engineFor` replaces the engine only when the map size changes, and `loadDocument` calls it. | `brush.js:349-356`; `app.js:180-183, 200` |
| Lazy clip canvas | `begin()` allocates map-size `this.clip` on the **first clipped stroke** and keeps it for the engine's lifetime. | `brush.js:373-386` (374) |
| begin/flush | `begin` clears `base` and `mask` completely and copies the layer into `base`. `flush` clears its `work` rect before drawing. Material tile via `brushMaterial(frozen)`. | `brush.js:364-367, 372, 471-474` |
| end/cancel | `end()` runs `flush()` and sets `this.active = null` **before** two `getImageData` allocations, so a readback failure leaves mutated pixels with no restore path. `cancel()` restores from `base` only while `active` is set. | `brush.js:495-505` (498, 502-503); `508-519` |
| Frame flush | `flushRender` flushes the engine only while `strokeActive`. | `app.js:305-312` |
| Stroke commit | Live preflight `canFit(rect.w*rect.h*8+256)`. `endStroke` commits **non-strict**; `put = putImageData + rev++ + invalidate(pad)`. | `app.js:1453-1520` (1472, 1495-1499) |
| Strict precedent | The eraser pushes `strict: true` and reverts on refusal. | `app.js:1715-1728` |
| History | 60 steps, 64 MiB. `canFit` compares a single step with `maxBytes`. A strict over-budget push is refused untouched. Accepted pushes evict the oldest steps. | `history.js:5-6, 37-63` (46, 57-60) |
| Generation | "bumped on every document mutation and on document replacement". Every history push/undo/redo → `onHistoryChange` → `markChanged` → `generation += 1`. `loadDocument` also bumps it and calls `cancelInteractions`. | `app.js:88-91, 1764-1775, 185-204` (188, 198) |
| Clip | Candidates are lower raster layers + tile layers. `clipOpts.layerId` is editor state: `setClip` does not bump generation. Raster reference → `{canvas}`; tile reference → `{cells,size}`. | `app.js:717-750` |
| Cancel/undo | `cancelInteractions` cancels input/stroke/erase/tiles. `undo`/`redo` call it first. | `app.js:1731-1762` |
| Setting effect props | `coast`, `coastColor` and `coastWidth` are effect keys. Undo of a previously absent key **deletes** it. `layerCommand` = 256 B. | `app.js:865-899` (868, 871) |
| Client validators | `num` accepts any finite number. Integer fields use `Number.isInteger` (rejects `true`). `bool` requires `typeof boolean`. `color` requires `#rrggbb`. Effects copy `coast` (default `false`) plus own `coastColor`/`coastWidth` only. | `document.js:217-233, 259, 438, 303-305` |
| Client writer | Emits `coast` always plus own `coastColor`/`coastWidth` only. `version: 1`. | `document.js:689-690, 707` |
| Server | Requires `type(version) is int and == 1`. `integer()` = `type(v) is int` (rejects `True`, `3.0`). `boolean()` = `type(v) is bool`. `color()` regex. Effects mirror the client. | `mapmaker_document.py:53-76, 147-150, 202-208` |
| Coast render | Halo pass, outline pass, plain pass. Source padded by `COAST_PAD = 64` when `effects.coast`. | `render.js:14, 359-382` |
| Dirty padding | Every raster invalidation pads by `coast ? COAST_PAD : 0`. | `app.js:310, 1484, 1492, 1498, 1519, 1574, 1656, 1677, 1694` |
| Renderer lifecycle | Owns `composite`, `sea` and `paper`. `setDocument` reuses `composite` when the size matches, then calls `renderRegion(null)`. `renderExport` creates a canvas and draws with **no try/finally**. | `render.js:223-240, 298-309, 411-419` |
| Snapshot cleanup | `renderPngBlob` zeroes its export canvas after `toBlob`. `renderStoredProject`'s `finally` zeroes **only** `composite`, `sea`, `paper` and the layer canvases. | `snapshot.js:62-77` (73-74), `115-139` (134-137) |
| Editor export | `renderPngBlob` on the editor's own renderer with an `isStale` generation guard. | `app.js:1942-1951` |
| Limits | maxSide 4096, ≤ 8 raster layers, Σ raster area ≤ 32 M px. Export ≤ 16 777 216 px, snapshot ≤ 64 Mi px. | `document.js:10-20`; `app.js:31`; `snapshot.js:10` |

## 3. Slice F1 — outline fill (E01)

### 3.1 User journey and entry [R]

- **Mode switch.** Pinsel (B) → brush panel. A radio group `#brushMode` "Malen | Füllen" sits inside the existing
  `data-options="brush"` block. It is not shown for the eraser.
- **Gesture.** In "Füllen" a primary tap/click without a drag fills. It uses the existing `pathClick`-style release
  test [S `tools.js:200-202`]. Drag, pan, pinch and a second pointer never fill.
- **Disabled controls.** Size, softness, shape, roughness, pressure and preview are disabled with one shared hint:
  "Füllen nutzt Material, Farbe, Textur, Deckkraft und Malbegrenzung."
- **New controls.** `#fillThreshold` "Kantenschwelle" (5–90 %, default 25 %) and a polite status line `#fillStatus`.
- **State.** Mode and threshold are transient, like all brush state. There is no storage, no new shortcut and no
  FV06 change. The cursor circle is not drawn in fill mode.
- **Roles.** Unchanged. Anyone who opens the Kartenwerkstatt today gets the mode.

### 3.2 Strict target rule [R]

The fill uses `this.activeLayer()` only and never calls `targetLayer`. It refuses, without switching and without
writing, unless all of these hold:

1. The active layer is `kind === "raster"`.
2. `visible === true`.
3. `opacity > 0`.
4. The image brush is not active (§3.4).

This is a strictness choice for an area operation. It does not imply a defect in strokes. The sea is never a layer
and is never written.

### 3.3 Region semantics [R]

`a(p)` is the layer alpha (0–255) as read by the analysis. Reads happen only while the pixel fence holds (§3.6).

| Term | Definition |
| --- | --- |
| Threshold `T` | `round(255 × fillThreshold/100)`, default 64. Default paint is ≤ 230 alpha. A single minimum-pressure dab is ≈ 88 [S `brush.js:396-398`], so a 25 % threshold treats light pen outlines as walls. |
| Barrier `S` | `a(p) ≥ T`. |
| Seed | `⌊x⌋,⌊y⌋` of the tap. A seed in `S` → refuse. A seed outside the map → ignore. |
| Region `R` | The **4-connected** component of `¬S` containing the seed. A diagonal 1-px gap does not leak. |
| Closed | `R` has no pixel on the map border. Otherwise refuse "open" (F2 may add edge closure). |
| Backing graph | A directed graph on barrier pixels. There is an edge `p→q` iff `p,q` are 4-adjacent, `T ≤ a(q) < 255` and `a(q) ≥ a(p)`. For a source `p ∈ R` the second condition always holds, because `a(p) < T ≤ a(q)`. |
| Backing `E` | `{q : dist(R, q) ≤ K}` with `K = 24`, where `dist` is the shortest path length in that graph. Because edge existence depends only on the two endpoint alphas, `E` is a **set-valued function of (alpha, T, seed)**, independent of traversal order. Opaque pixels (`a = 255`) are never in `E`. |
| Mask `M` | `R ∪ E`, binary coverage. |
| Composite | `after = before OVER (paint × opacity × clip)`: the fill goes **behind** existing pixels. |
| Holes/lakes | Barrier marks inside `R` stay. A transparent pocket enclosed by marks is its own component. Clicking a lake fills only the lake. |
| Rect `U` | `bbox(R) ⊕ K` clamped to the map. This is the only area written and recorded. `E ⊂ U` because `K` graph steps never exceed `K` in Chebyshev distance. |

Qualified visual claims, stated only for the defined graph:

- **Monotone feather** (alpha rises from the inside to a ridge, the usual brush profile): `E` covers the inner
  feather up to the ridge or `K`. No seam of sea colour shows through.
- **Flat translucent plateau** (equal alpha across a band): equal alpha satisfies `a(q) ≥ a(p)`, so `E` can cross a
  plateau of width ≤ `K`. The fill colour then shows through the translucent outline pixels on the plateau's outer
  side too. The fill never reaches a pixel with `a < T` outside `R`, because `E ⊂ S`.
- **Non-monotone (rough or textured) outlines:** the climb stops at local alpha maxima. A translucent inner band can
  remain wherever the alpha dips before the ridge.
- **Very soft, wide outlines** (feather wider than `K`; e.g. size 800 at softness 100 has a 400 px feather [A]): a
  translucent band remains beyond 24 px. The remedy is to lower `T` or paint over it.

None of these is a hidden change. Every written pixel lies in `M`, and §3.11 F-A1 asserts the following:

- (i) every pixel outside `M` keeps its bytes;
- (ii) every pixel with `a = 255` keeps its bytes;
- (iii) every pixel of `M` equals `before OVER fill` within ±1 per channel;
- (iv) `effects` are unchanged.

The halo moves to the filled shape's edge because it is derived from layer alpha [S `render.js:367-376`]. That is
the expected look of filled land.

### 3.4 Paint rules [R]

- **Material, texture, colour:** `job.material = brushMaterial(job.settings)` [S `brush.js:149`, exported], frozen at
  the tap, exactly as `begin` does for strokes [S `brush.js:372`]. The pattern is map-anchored (`createPattern`
  repeat + `fillRect` in map coordinates), so fill and strokes meet without a seam.
- **Opacity:** `job.settings.opacity`. Pressure, size, softness, shape and roughness are ignored.
- **Malbegrenzung** has the same semantics as for strokes, but F1 applies it **directly** at commit (§3.7 C4):
  - Raster reference → `destination-in` from `clipLayer.canvas`. A 1:1 integer-offset draw equals the copy `begin`
    would make.
  - Tile reference → white cell rects into a scratch, then `destination-in`.

  F1 therefore **never allocates or touches `engine.clip`**.
- **Image brush** (`shape === "image" && image`) → refuse: "Mit dem Bildpinsel kann nicht gefüllt werden – wähle ein
  Material." There is no fallback.
- **Recent colours:** recorded only on a committed fill with own colour on and ≥ 1 changed byte, as for strokes.
- **Eraser:** no fill-erase mode.

### 3.5 Analysis representation, bounds and complete memory [R]/[A]

#### 3.5.1 Encoding

The map is divided into 256×256 tiles. Tile `(tx,ty)` covers `tw×th` pixels: 256, or the remainder at the right and
bottom edges. A tile record is created **lazily on first read** of any pixel in it:

| Field | Type | Content |
| --- | --- | --- |
| `alpha` | `Uint8Array(tw·th)` | Alpha channel copied out of one `getImageData(tile)` readback. **Retained** for the job, because the climb compares `a(q) ≥ a(p)`. |
| `state` | `Uint8Array(tw·th)` | bit 7 = in `R`. Bits 0–4 = climb depth (0 = not in `E`; 1…24 = in `E` at that BFS depth). Bits 5–6 = 0 (reserved). Barrier status is not stored; it is `alpha ≥ T`. |

Other job buffers:

- **Tile directory:** an `Array(tilesX·tilesY)` with ≤ 256 slots at 4096².
- **Work list:** one `Int32Array(2²⁰)` holding pixel indices `y·w + x < 2²⁴`. Phase 1 uses it as a LIFO scanline
  stack; phase 2 reuses it as a FIFO ring. Overflow in either phase → `too-complex`, with no change.

#### 3.5.2 Deterministic traversal

- **Phase 1** — scanline flood from the seed.
  - Each run is extended left and then right.
  - Rows above and below are pushed in ascending `x` order.
  - A pixel enters `R` only after the budget check that includes it passes. The check is: the area of
    `bbox(R ∪ {p}) ⊕ K`, clamped, satisfies `8·area + 512 ≤ maxBytes`; otherwise → `too-large`.
  - A border pixel entering `R` → `open`.
  - Reads only ever touch `R` pixels and their 4-neighbours.
- **Phase 2** — multi-source BFS climb, run only for a complete, closed, in-budget `R`.
  - Sources: scan `U` row-major; for each `R` pixel, inspect its neighbours in the order W, E, N, S. Every unmarked
    neighbour with `T ≤ a < 255` gets depth 1 and is enqueued.
  - Pop FIFO and inspect neighbours in the same W, E, N, S order. Enqueue `q` with depth `d+1` if `d < K`, `q` is
    unmarked, `T ≤ a(q) < 255` and `a(q) ≥ a(p)`.
  - BFS on an unweighted graph yields the exact `dist`, so `E` matches §3.3 regardless of order. The fixed order makes
    the queue length, and therefore any `too-complex` outcome, deterministic for a given input.

#### 3.5.3 Tile bound for arbitrary aspect and alignment [A]

Every read pixel lies in `U'` = `bbox(R) ⊕ 1` (phase 1) or `bbox(R) ⊕ K` (phase 2), where `R` is the in-budget
region. So all reads lie in a clamped rect `U` with `area(U) ≤ A_max = 8 388 544` px.

- A span of `n` pixels at worst alignment touches at most `⌊(n+254)/256⌋+1` tiles. Covering `c` tiles therefore needs
  `n ≥ 256(c−2)+2`.
- A 4096-px map side has at most 16 tiles.
- The tile count is maximised by `(cx, cy)` with `(256(cx−2)+2)(256(cy−2)+2) ≤ 8 388 544` and `cx, cy ≤ 16`:
  - `16 × 11 = 176` needs `3586 × 2306 = 8 269 316 ≤ A_max`, which is feasible.
  - `16 × 12` needs `3586 × 2562 = 9 187 332`, which is infeasible.
  - `15 × 12` needs `3330 × 2562 = 8 531 460`, infeasible.
  - `14 × 13` needs `3074 × 2818 = 8 662 532`, infeasible.
  - All other pairs give ≤ 169.

**Touched tiles ≤ 176 for any map ≤ 4096², any aspect and any alignment.** The starter map (2400×1600) has only
10×7 = 70 tiles. `fill.js` asserts the bound (`FILL_MAX_TILES = 176`); exceeding it is a programming error →
`too-complex`.

#### 3.5.4 Complete memory table

New allocations made by F1, upper bounds at 4096² [A]:

| Buffer | Bytes | Alive |
| --- | --- | --- |
| Tile `alpha` (≤ 176) | ≤ 176 × 65 536 = 11 534 336 | First read → release (C3) |
| Tile `state` (≤ 176) | ≤ 176 × 65 536 = 11 534 336 | First read → release (C3) |
| Tile directory + records | ≤ 32 768 | Job start → release |
| Work list `Int32Array(2²⁰)` | 4 194 304 | Job start → release |
| Readback `ImageData(256²)` | 262 144 each, one reachable at a time | Unreachable right after alpha extraction; ≤ 176 created per job |
| Mask tile `ImageData(256²)`, one, reused | 262 144 | C2 only |
| `before` `ImageData(U)` | 4·area ≤ 33 554 176 | C6 → retained by the history step (inside the 64 MiB cap) or dropped on refusal |
| `after` `ImageData(U)` | 4·area ≤ 33 554 176 | C7 → same |
| Frozen material tile | Reference to an existing `brushMaterial` cache entry; no copy | Job |

Peaks [A]:

- **Analysis / mask build (reachable):** 23 068 672 + 4 194 304 + 262 144 + 32 768 = **27 557 888 B (≈ 26.3 MiB)**.
- **Snapshot (reachable):** analysis is released (C3) before `before`/`after` are allocated, so the peak is
  `8·area ≤ 67 108 352 B` (64 MiB − 512 B). These are the only two pixel copies: no `engine.end`, no extra
  `getImageData` and no duplicate buffers. After the push they are the history step's own bytes, counted inside the
  existing 64 MiB cap.
- **Peak reachable new memory = 67 108 352 B.** It is not the sum of the two phases.
- **Worst-case resident if the GC has not yet reclaimed garbage [A bound, actual U]:** 67 108 352 + 27 557 888 +
  176 × 262 144 = **140 803 584 B (≈ 134.3 MiB)**. F-A13 measures the actual peak heap.

Existing canvases, not allocated by F1 and counted for completeness at 4096²:

| Canvas | Size | F1 use |
| --- | --- | --- |
| Layer canvas | 64 MiB | Read in tiles; written once (C9) |
| `engine.base`, `mask`, `work` | 3 × 64 MiB = 192 MiB | Scratch inside the synchronous commit only (rect `U`) |
| `engine.clip` | 64 MiB **only if** a clipped stroke already ran | **Not used and never allocated by F1** |
| Renderer `composite`, `sea`, `paper` | Up to 3 × 64 MiB | Unchanged |
| History | ≤ 64 MiB (cap) | The fill step lives inside it |

No project, history, export or snapshot cap is raised.

#### 3.5.5 Slicing

Each slice performs ≤ 65 536 pixel visits or one tile read, then `await yieldFn()` (default `setTimeout(0)`). The
fence check of §3.6 runs at the start of every slice. While the analysis runs, the UI shows "Fläche wird ermittelt …
(Esc bricht ab)". Runtime is [U] and measured in F-A13.

### 3.6 Job ownership, fences and cancellation [R]

`Editor.fillAt(point)` synchronously checks:

- the target rule (§3.2);
- no image brush;
- the seed is in the map;
- `this.fillJob === null`, `!this.strokeActive`, `!this.eraseGesture`, no tile gesture, `this.engine.active === null`.

It then creates:

```text
job = { id: ++this.fillSeq, controller: new AbortController(),
        doc: this.doc, generation: this.generation, engine: this.engine,
        layer, layerId: layer.id, rev: layer.rev,
        clip: { layerId: this.clipOpts.layerId /* after validateClip() */, layer: clipLayer|null,
                kind: clipLayer?.kind ?? null, rev: clipLayer?.kind === "raster" ? clipLayer.rev : null },
        settings: { ...this.paintBrush }, material: brushMaterial(settings), T, seed }
this.fillJob = job
```

A seed that is a barrier is refused before the job is set.

**Pixel/structure fence.** `fenceOk(job)` is checked at every slice start and again at commit:

```text
this.fillJob === job && !job.controller.signal.aborted
&& this.doc === job.doc && this.generation === job.generation
&& job.layer.rev === job.rev
&& this.clipOpts.layerId === job.clip.layerId
&& (job.clip.kind !== "raster" || job.clip.layer.rev === job.clip.rev)
```

- `generation` covers every history-recorded change and document replacement [S `app.js:88-91, 1764-1775, 198`].
  That includes layer visibility, opacity, name, order, deletion, coast effect, tile cells, stamps and Undo/Redo.
- `rev` covers pixel writes to the target.
- The clip terms cover the editor-only clip choice (no generation bump [S `app.js:739-743`]) and pixel writes to a
  raster reference.

**Commit-only fence** (in addition to the above):

```text
this.engine === job.engine && job.engine.active === null && !this.strokeActive && !this.eraseGesture
&& job.doc.layers.includes(job.layer) && job.layer.visible && job.layer.opacity > 0
&& this.activeLayerId === job.layerId && this.tool === "brush" && this.brushMode === "fill"
&& (!job.clip.layer || this.clipCandidates().includes(job.clip.layer))
```

Ownership rules:

- **O1 — start.** Only `fillAt` sets `this.fillJob`, and only when it is `null`.
- **O2 — clear.** Only `cancelFill()` or the job's own settle handler clears it. The settle handler clears only
  `if (this.fillJob === job)`, so an older completion or `finally` can never clear a newer fill.
- **O3 — cancel.** `cancelFill()`: `const job = this.fillJob; if (!job) return; this.fillJob = null;
  job.controller.abort();` then status "Füllen abgebrochen." The lock is released **synchronously**, so a new stroke
  or fill may start in the same task.
- **O4 — engine.**
  - The fill never reads or writes `engine.active` and never calls `begin`, `addPoint`, `flush`, `end` or `cancel`.
  - It uses `engine.base`, `mask` and `work` only inside the synchronous commit block (§3.7), guarded by
    `engine.active === null`.
  - A later stroke cannot see fill residue: `begin` clears `base` and `mask` fully, and `flush` clears its `work` rect
    [S `brush.js:364-367, 474`]. The commit's `finally` also clears `U` in all three.
  - The frame loop flushes only while `strokeActive` [S `app.js:305-312`], so it never interacts with a fill.
- **O5 — stale analysis.** A continuation whose job was aborted or replaced returns `cancelled` at its next slice
  without touching editor state. Its settle handler sees `this.fillJob !== job` and does nothing: no status, no lock
  change, no history.
- **O6 — fence failure.** A current job whose fence fails returns `stale` → refuse "Die Karte wurde währenddessen
  geändert – Füllen abgebrochen." The job is then cleared via O2.

Cancel sources (all call `cancelFill()`):

- Escape, staged before tool exit like a gesture [S `tools.js:624-627`];
- `cancelInteractions`, hence Undo/Redo and `loadDocument` [S `app.js:1731-1762, 188`];
- tool switch or `#brushMode` switch;
- active-layer switch.

Things that do **not** cancel:

- **Brush settings and threshold:** frozen in `job`; a change applies to the next tap, as for strokes.
- **Layer-panel changes and clip choice:** caught by the fence at the next slice.
- **Pan, zoom and pinch:** remain available and do not affect the job.
- **Lock:** while `this.fillJob` is set, `beginStroke`/`beginErase` return `false` and further fill taps are ignored.
- **Export during analysis:** renders the pre-fill state. A later commit bumps `generation`, which the export's
  existing `isStale` guard already sees [S `app.js:1944-1948`].

### 3.7 Commit order, atomicity and rollback [R]

The commit runs **synchronously in one task** when the analysis returns `ok` and the full fence holds. The layer
canvas is mutated in exactly one place (C9), after every allocation has succeeded.

| Step | Action | Writes |
| --- | --- | --- |
| C0 | Full fence (§3.6) | — |
| C1 | `bytes = 8·area(U) + 512`; `history.canFit(bytes)`. Phase 1 already guarantees this; re-checked defensively. | — |
| C2 | Clear `engine.mask` in `U`. Write the coverage of `M` tile by tile: fill one reused 256² `ImageData` with 255/0 alpha, then `putImageData`, clipped to `U`. | Scratch |
| C3 | `field.release()`: drop all tile arrays, the directory and the work list. | — |
| C4 | `work`: clear `U`; pattern `fillRect(U)`; `destination-in` mask. Clip: raster → `destination-in` `clipLayer.canvas` (U). Tiles → `base` cleared in `U`, white `fillRect` of cells meeting `U`, then `destination-in` `base` (U). | Scratch |
| C5 | `base`: clear `U`; `globalAlpha = opacity`, draw `work`; `globalAlpha = 1`, source-over draw `layer.canvas` (U). Result: `before OVER paint`. | Scratch |
| C6 | `before = layerCtx.getImageData(U)` | Allocation 1 |
| C7 | `after = baseCtx.getImageData(U)` | Allocation 2 |
| C8 | Byte compare. Equal → no-op (e.g. clip excludes everything): existing clipped no-op hint, no write, no step. | — |
| C9 | `layerCtx.putImageData(after, U.x, U.y)`; `layer.rev += 1` | **Layer** |
| C10 | `history.push({label: "Umriss füllen", bytes, strict: true, undo: put(before), redo: put(after)})` with `put` = `putImageData` + `rev++` + `invalidate(pad(U, coast ? COAST_PAD : 0))`, as strokes do [S `app.js:1495-1499`]. Returns `false` → `put(before)`, refuse. | Layer (restore only) |
| C11 | `invalidate(pad(U, …))`, `noteLayerUse`, recent colour, status. If older steps were evicted (step count or bytes [S `history.js:57-60`]): "Ältere Schritte wurden aus dem Verlauf entfernt." | — |
| finally | Clear `U` in `base`, `mask` and `work`; `field?.release()`; drop `before`/`after` if not pushed; O2 clear. | Scratch |

Because the commit state is `put(after)` and Redo is the same `put(after)`, the committed pixels and the Redo pixels
are identical by construction. Undo is `put(before)`. This is the same get→put round trip that stroke Undo already
relies on [S `app.js:1495-1504`]; F-A9 asserts exactness in both browsers [U].

Failure outcomes. Each is deterministic and injectable by test-side prototype wrappers (call-count N throws), with
no product switch:

| Failure at | Outcome |
| --- | --- |
| C2–C8 (incl. `getImageData` throwing at C6 or C7) | No layer write happened. Refuse "Füllen fehlgeschlagen (Speicher) – die Karte ist unverändert." History, generation, recent colours and pixels are exact. `rev` is unchanged. |
| C9 throws before writing | Same as above. |
| C9 writes then throws (simulated partial) | `put(before)` runs (no allocation: `before` already exists) → exact pixels. Refuse "… die Ebene wurde auf den Stand davor zurückgesetzt." History and generation are exact. `rev` is bumped twice, which only invalidates the encode cache. |
| C10 `push` returns `false` | Same restore path. |
| Restore itself throws (double failure; outside the designed guarantee) | Visible blocking error "Die Ebene konnte nicht sicher wiederhergestellt werden – bitte die Karte neu laden." `markChanged()` is called so the editor does not claim the state is saved. History is unchanged. Disclosed as residual risk K8, never silent. |

Generation changes only on success, via `onHistoryChange` [S `app.js:1764-1775`]. `engine.active` stays `null`
throughout, so `cancel()` is never needed.

### 3.8 Refusal and no-op outcomes

DE source strings; EN through the catalog. Unless a row says otherwise, nothing is written: no pixel change, no
history change, no recent colour, no generation change.

| Case | Status / toast |
| --- | --- |
| Target not a visible raster with opacity > 0 | "Füllen braucht eine sichtbare Malebene als aktive Ebene." |
| Seed is a barrier | "Hier ist schon Farbe – klicke in eine leere Fläche innerhalb eines Umrisses." |
| Open | "Der Umriss ist nicht geschlossen. Schließe die Lücke mit dem Pinsel oder senke die Kantenschwelle." |
| Over budget | "Diese Fläche ist zu groß für den Verlauf. Teile sie mit einer Linie und fülle die Teile einzeln." (never automatic) |
| Work-list cap / tile assert | "Diese Fläche ist zu verwinkelt zum Füllen." |
| Image brush | §3.4 text |
| Cancelled / stale | §3.6 texts |
| Commit failure | §3.7 texts |
| Clip leaves nothing | Existing clipped no-op hint |

### 3.9 History arithmetic [A] (unchanged)

`HISTORY_MAX_BYTES = 67 108 864`. A fill is accepted iff `8·area + 512 ≤ 67 108 864`, that is `area ≤ 8 388 544`.

| Rect `U` | Bytes | Outcome |
| --- | --- | --- |
| Starter 2400×1600 | 30 720 512 | Accepted (may evict, disclosed) |
| 2896×2896 | 67 095 040 | Accepted |
| 3586×2306 (176-tile case) | 66 154 528 + 512 = 66 155 040 | Accepted |
| 2897×2897 | 67 141 384 | Refused |
| 4096×2048 | 67 109 376 | Refused (over by 512 B) |
| 4096×4096 | 134 218 240 | Refused. No cap raise, no history clear, no multi-step split. |

Rejected history alternatives:

- **Compressed steps:** change history semantics and need an async encode inside the commit.
- **Re-deriving `after` at redo time:** canvas rounding is not guaranteed reproducible.
- **Sparse storage:** saves ≤ 9 % for compact shapes.

### 3.10 Interfaces and bounded files [R]

```text
vtt/static/mapmaker/js/fill.js        NEW, no DOM/UI:
  FILL_TILE=256, FILL_UNDERLAP=24, FILL_WORK_CAP=1<<20, FILL_SLICE=65536, FILL_MAX_TILES=176
  async analyzeFill(layerCanvas, seed, { threshold, maxBytes, fenceOk, yieldFn })
     -> { status: "ok"|"barrier"|"open"|"too-large"|"too-complex"|"stale"|"cancelled",
          rect?, field?, stats: { visits, tilesRead, stateBytes, maxQueue } }
  writeFillMask(field, rect, maskCanvas)                  // C2
  composeFill(engine, layer, rect, { material, opacity, clip })   // C4–C5, scratch only
  clearFillScratch(engine, rect)                          // finally
vtt/static/mapmaker/js/app.js   fillAt, cancelFill, commitFill (C0–C11), fillJob/fillSeq, lock checks in
                                beginStroke/beginErase, cancelInteractions → cancelFill, cursor skip
vtt/static/mapmaker/js/tools.js fill tap gesture → ed.fillAt; Escape staging
vtt/static/mapmaker/js/ui.js    #brushMode, #fillThreshold, #fillStatus, disabled-row hint
vtt/static/mapmaker/index.html  the three controls in data-options="brush"
i18n task + generated ui.de.json / ui.en.json
tests/test_fv12_fill_browser.py NEW
```

- **Unchanged:** `brush.js`, `render.js`, `history.js`, `document.js`, `snapshot.js` and `mapmaker_document.py`, plus
  every E05/FV18 file and behaviour. `fill.js` uses only `engine.w`, `h`, `base`, `mask`, `work` and `active` (read),
  the exported `brushMaterial`, and `cellOf` from `document.js`.
- **Test hooks:** only internal function arguments (`fenceOk`, `yieldFn`) and returned `stats`. Fault injection uses
  test-side prototype wrappers. No global, URL or storage switch.
- **Ownership:** `app.js`, `ui.js`, `index.html` and the catalogs carry other candidates' hunks. Deploy integrates
  exact hunks on the Codex-named base.

### 3.11 F1 acceptance (synthetic fixtures only)

Run in Chromium and Firefox, DE and EN, paper and night, at 390 and 1440 widths. Rings, discs, lines and mazes are
drawn in test code on 512², 2400×1600, 4096×2048 and 4096² maps. No artwork and no production data.

- **F-A1 Closed ring.** Hard, default-soft and pressure-varying rings. Interior = material at the chosen opacity.
  §3.3 (i)–(iv) hold pixel by pixel. A flat-plateau ring and a rough ring confirm the qualified behaviour of §3.3
  (`E` = BFS set computed independently in the test).
- **F-A2 Open ring.** A 3 px gap → `open`. Layer bytes, history (length, bytes, labels), recent colours and
  `generation` are unchanged. Lowering `T` → the fill succeeds.
- **F-A3** A barrier seed is refused. A component touching the edge is refused.
- **F-A4** Holes stay. Enclosed pockets stay empty. A lake fills alone.
- **F-A5 Malbegrenzung.**
  - A raster reference and a tile reference clip as for strokes.
  - A deleted or moved reference → existing notice, then unclipped.
  - Excluding everything → no-op, no step.
  - `engine.clip` stays `undefined` across clipped fills when no clipped stroke ran before.
- **F-A6 Material parity.** Own colour on/off, texture 0/50/100, a procedural and a photo material, opacity 30/90.
  Interior pixels equal a hard full-coverage stroke with the same settings on an empty layer. Exact equality is
  expected [U]; any difference beyond ±1 fails.
- **F-A7** Image brush → refused. Switching back to a material → allowed.
- **F-A8 Target rules.** Each of these is refused with `activeLayerId` unchanged: stamps, paths, labels or tiles
  active; hidden raster; opacity 0. After a success, all other layers and `doc.sea` are equal.
- **F-A9 One Undo.** History +1 with label "Umriss füllen". Undo → exact before bytes. Redo → exact after bytes, equal
  to the commit state. On a coast layer, the composite equals `renderRegion(null)`.
- **F-A10 Budget.**
  - With three prior steps, a 4096² ring larger than `A_max` → refused with history unchanged, and no `getImageData`
    larger than one tile before refusal (spy).
  - 4096×2048 refused; 2896² accepted.
  - Eviction disclosure shown.
- **F-A11 Analysis bounds.**
  - Worst alignment: a 4096² map with a component whose `U` is 3586×2306 at offset (255, 255) → `stats.tilesRead =
    176` and `stateBytes ≤ 23 068 672`.
  - A synthetic maze overflows the work list → `too-complex`, unchanged.
  - Repeating the same input gives identical `stats.maxQueue` and outcome (determinism).
- **F-A12 Cancel and stale ownership.** Slices are controlled by a test `yieldFn`.
  - (a) **Cancel then new stroke.** Esc mid-analysis, then a full stroke in the same task. The old job's slices are
    released afterwards. Result: stroke pixels and its single step intact, `engine.active` sequence undisturbed,
    `fillJob === null`, no fill write, no late status.
  - (b) **Cancel then new fill.** Only the second fill commits; history +1.
  - (c) Clip choice changed or switched off mid-analysis → `stale`, no write.
  - (d) Clip reference `rev` bumped mid-analysis → `stale`.
  - (e) Through the normal layer panel mid-analysis — visibility, opacity, rename, reorder, delete or coast toggle on
    any layer → `stale` (generation fence), no write.
  - (f) Document open/new mid-analysis → cancelled; the new document is untouched.
  - (g) Undo mid-analysis → cancelled, and the previous step is undone.
  - (h) Pan, zoom or pinch mid-analysis → the commit proceeds normally.
  - (i) Brush/eraser during analysis → refused; after cancel → allowed immediately.
- **F-A13 Measurement (evidence, not a claim).** Analysis + commit time and peak JS heap for the largest accepted
  fill on 2400×1600 and on the 176-tile case at 4096², in both browsers. Recommended desktop pass line: ≤ 1 s total.
- **F-A14 Persistence.** File, autosave and library → still `version: 1` without `requires`. PNG round-trip is
  identical. The server accepts.
- **F-A15 Consumers.** PNG ×1/×2, ZIP, thumbnail and table/Atlas snapshots show the fill.
- **F-A16 UI.** Keyboard reachable, hint shown, no overflow at 390 px, polite status.
- **F-A17 Preserved behaviour.** These suites stay unchanged and green:
  - FV12 tips (`test_fv12_brush_tips_browser.py`); B06; FV06; FV04; FV07; FV08;
  - landmass; C04 history; FV09 optional-property Undo; FV18.
- **F-A18 Commit failure injection.**
  - Injection points: throws at C2, C4, C6 (`getImageData` #1), C7 (#2), C9-before-write, C9-write-then-throw, and
    C10 `push → false` (test-side stub).
  - Expected each time:
    - exact before bytes (`getImageData` over `U` and over the whole layer);
    - history length, bytes and labels unchanged;
    - `generation` unchanged;
    - recent colours unchanged;
    - `fillJob === null` and `engine.active === null`.
  - A following stroke and Undo/Redo of earlier steps work normally.

### 3.12 F1 rollout and recovery

- App-only change. No schema, migration or format change. Filled documents stay v1 and are readable by every reader.
- Rollback = the previous recoverable image.
- Live acceptance uses a disposable synthetic map in the normal UI.

### 3.13 F2 optional follow-up (proposal; not an FV12 or full-version requirement)

- **Gap bridging** `g ∈ 0..8` (default 0): the barrier is dilated by radius `g` per tile with a `g` halo. Documented
  leak tolerance ≤ `g` px.
- **"Kartenrand schließt den Umriss"** (default off).
- Both reuse §3.5–§3.9. Each needs its own addendum and acceptance.

## 4. Slice W1 — coast waves (E06)

### 4.1 What is delivered [R]

Concentric lines on the water side at distances `s, 2s, …, n·s` from the land edge, fading outward. They are not
the halo, the random sea strokes [S `render.js:251-270`] or the `waves` motif [S `brush.js:121-128`].

### 4.2 Render contract [R]

- **Condition:** drawn iff the layer is visible, `opacity > 0`, `effects.coast === true` and `effects.waves ===
  true`. With `waves` absent or `false`, `drawRaster` runs today's exact code path.
- **Land** `L = a ≥ 128`.
- **Distance:** `d(p)` is the exact Euclidean pixel-centre distance to `L`. It uses a separable exact EDT
  (Felzenszwalb–Huttenlocher) on squared integers, clamped at `(D+1)² = 3481`, with `D = 58`.
  - Clamped values only replace values ≥ 3481 > 58² by smaller ones that still exceed 58².
  - So every `d ≤ 58` is exact, and every `d > 58` yields alpha 0 [A].
- **Rings:** `cov_k = clamp(1.25 − |d − k·s|, 0, 1)`; `α_k = 0.8·(n+1−k)/n`; alpha =
  `round(255·max_k cov_k·α_k)` via a `Uint8Array(3482)` lookup per parameter set; RGB = `waveColor`. Rings never
  cover `L`.
- **Order:** halo → **waves** → outline → plain. `globalAlpha = layer.opacity`.
- **Edges:** lakes get inward rings. The off-map area is not land.
- **Resolution:** waves are computed at map resolution and drawn through the current transform. Scale 2 is upscaled
  and thumbnails are downscaled (accepted tradeoff, K6).
- **Failure modes** (new `strict` argument threaded `drawMap → drawRaster`):
  - `renderExport` is **strict**: a wave-pass exception propagates, so the export or snapshot fails visibly and no
    wave-less PNG is produced.
  - `renderRegion` (editor composite) is **lenient**: the frame is drawn without that layer's waves, and the editor
    shows one notice "Küstenwellen konnten gerade nicht gezeichnet werden." Data is unchanged. This is display-only
    and disclosed.

### 4.3 Parameters, defaults, bounds and persistence semantics [R]

| Key (`raster layer.effects`) | Type, bound | Render default if absent | UI |
| --- | --- | --- | --- |
| `waves` | boolean | `false` | `#brushWaves` "Küstenwellen" in `#brushCoastControls`; disabled with hint while coast is off |
| `waveCount` | integer 1–4 | 3 | range "Wellenlinien" |
| `waveSpacing` | integer 4–14 | 8 | range "Wellenabstand (px)" |
| `waveColor` | `#rrggbb` | `#cee8e2` | colour "Wellenfarbe" |

Save-fidelity rules (answers finding 4):

- **P1 — presence persists.** Each key persists **iff it is an own property**, independently of `waves`. So
  `waves: false` with `waveCount: 4` is saved and reloaded as such. Turning waves off never discards configured
  values.
- **P2 — no materialisation.** The following never write absent keys: validate, materialise, UI refresh, render.
  - Rendering and the UI resolve defaults at read time (`effects.waveCount ?? 3`).
  - Enabling waves on an old map writes only `waves: true`.
  - Each control writes only its own key, on `change`.
- **P3 — legacy bytes.** A document where all four keys are absent on every raster layer serialises exactly as today:
  v1, today's key set and order.
- **P4 — presence requires the token.** Any present wave key, including `waves: false` alone, requires `coast-waves`
  → v2. This holds even when nothing is drawn.
- **P5 — return to v1.** Possible only when no raster layer has any wave key **and** no other shipped token's
  presence rule fires. Two paths:
  - Undo of first-time sets, which deletes keys [S `app.js:871`].
  - "Wellenangaben entfernen": one W1 step that deletes all present wave keys of the layer, while Undo restores
    exactly the previous own keys. This button belongs to the W1 removal contract and is not a separate scope item.

Extent: `n·s + 1.25 ≤ 57.25` px, and `WAVE_MAX_EXTENT = D = 58 < COAST_PAD = 64` [A]. Waves draw only with
`coast` on, so every invalidation site already pads by 64 [S `app.js:310, 1484, 1492, 1498, 1519, 1574, 1656, 1677,
1694`; `render.js:361`], as does F1's `put`. None of them changes. W1 adds an assertion `WAVE_MAX_EXTENT <
COAST_PAD` with a test, and updates the `COAST_PAD` comment. Effect toggles re-render fully via `afterLayerChange`
[S `app.js:782-794`].

### 4.4 Region-vs-full exactness [R]

1. An output pixel depends only on `L` within 58 px of it.
2. `drawRaster` computes the window `region ⊕ 58`, clamped. The existing source rect is `region ⊕ 64`.
3. Integer squared distances make the EDT independent of window size once the window covers `p ⊕ 58`.
4. Band ImageData is drawn 1:1 at integer offsets.

Therefore `renderRegion(rect) = renderRegion(null)` at scale 1. W-A3 proves this in both browsers.

### 4.5 Computation, memory, cleanup and cost

#### 4.5.1 Band processing [R]

Output rows are processed in bands of ≤ 512. Each band reads its output rows plus 58 rows above and below
(≤ 628 rows) across the window width. Per band:

1. Read back alpha.
2. Column EDT into `g²`.
3. Drop the readback.
4. Row EDT per output row → lookup table → ring `ImageData`.
5. `putImageData` into the scratch canvas.
6. `drawImage` it.

Rows whose `g²` values are all clamped are skipped (zero output).

#### 4.5.2 Complete memory per wave pass at width 4096 [A]

| Buffer | Encoding | Bytes | Alive |
| --- | --- | --- | --- |
| Readback | `ImageData(w × 628)` | 10 289 152 | One band: unreachable after the column pass; one per band |
| Column result `g²` | `Uint16Array(w × 628)` (≤ 3481) | 5 144 576 | One pass; reused across bands |
| Ring | `ImageData(w × 512)` | 8 388 608 | One pass; reused across bands |
| Scratch canvas backing | `w × 512 × 4` | 8 388 608 | Renderer-owned (§4.5.3) |
| Column buffers (`n = 628`) | `f` Uint16, `v` Int32, `z` Float64(n+1), out Uint16 | 10 056 | One pass |
| Row buffers (`n = 4096`) | `v` Int32, `z` Float64(n+1), `d²` Uint16 | 57 352 | One pass |
| Lookup | `Uint8Array(3482)` | 3 482 | One pass |

- **Reachable peak** (during band k's column pass): **32 281 834 B (≈ 30.8 MiB)**.
- **Unreclaimed readback garbage** at 4096² (8 bands): ≤ 7 × 10 289 152 = 72 024 064 B [A bound; actual U, measured
  in W-A9].
- Nothing is cached between passes. `encodeCache` is unaffected because waves never change pixels or `rev`.

#### 4.5.3 Scratch lifecycle (answers finding 6) [R]

- `Renderer` gets `this.waveScratch = null` and `releaseWaveScratch()`. The release is idempotent: if present, set
  `width = height = 0`, then `null`.
- **Allocation.** Lazy, on the first wave pass. Size: the window width × `min(512, rows)`. Grow-only, up to
  `w × 512` (≤ 8 MiB at width 4096).
- **Explicit release points:**
  1. `setDocument(doc)` — start. Covers live document replacement (`loadDocument` → `setDocument` [S `app.js:201`])
     and every snapshot renderer.
  2. `renderExport` — `try { draw } catch (e) { canvas.width = canvas.height = 0; throw e } finally {
     this.releaseWaveScratch() }`. The export canvas is zeroed on throw too. Today it is only zeroed after `toBlob`
     [S `snapshot.js:73-74`].
  3. `renderStoredProject`'s `finally` [S `snapshot.js:134-137`] **adds** `renderer.releaseWaveScratch()`. The
     existing loop does not cover a new property, so `snapshot.js` joins W1's file list.
- Per-pass typed arrays and `ImageData` are locals. They become unreachable on every exit of the pass, including
  `throw`, because the pass is wrapped in `try/finally`, which also restores the `ctx` state.
- **Stale paths:**
  - `isCurrent()` false before the renderer exists → no allocation [S `snapshot.js:117`].
  - False after image load → the `throw` passes through the extended `finally`.
  - The editor export `isStale` throws before `renderExport` [S `snapshot.js:69`], so nothing is allocated by the
    export.

#### 4.5.4 Cost [U]

About 25–40 typed-array operations per window pixel.

| Render | Window pixels |
| --- | --- |
| Full, 4096² | ~20.6 M |
| Full, starter map | ~4.7 M |
| Live frame, brush 64 | ~310² |
| Live frame, brush 800 | ~1046² |
| Thumbnail of a 4096² map | The full map, computed **twice**: `setDocument` composite + `renderExport` [S `snapshot.js:124-126`] |

No time is claimed. The measurement gate (W-A9) records Chromium and Firefox desktop numbers against these
recommended pass lines, measured on top of the no-wave baseline:

| Case | Pass line |
| --- | --- |
| Full re-render, 2400×1600 | ≤ 300 ms |
| Full re-render, 4096² | ≤ 1500 ms |
| Thumbnail, 4096² | ≤ 3000 ms |
| Live frame, default brush | ≤ 8 ms median |

Whether the CPU EDT meets the live-frame line is **unknown**. If any line fails, W1 is not released. A bounded ring
cache then gets its own Apply addendum; it is never slipped into Deploy.

### 4.6 Consumer consistency [S → R]

| Consumer | Path | Waves | Failure mode |
| --- | --- | --- | --- |
| Editor composite | `renderRegion → drawMap → drawRaster` | Yes, exact (§4.4) | Lenient + notice |
| PNG ×1/×2 | `renderPngBlob → renderExport` | Yes; ×1 equals the composite | Strict |
| ZIP | PNG + `serialize(file)` | PNG has rings; JSON is v2 | Strict |
| Library thumbnail | `thumbnailFromProject → new Renderer` | Yes, once validation accepts the token | Strict export; cleanup §4.5.3 |
| Table/Atlas snapshot | `snapshotFromProject` | Yes | Strict; cleanup §4.5.3 |
| Server | `normalize_document` (validation only) | Lockstep (§4.7) | — |

### 4.7 Persistence and future-token ownership

#### 4.7.1 Source facts [S] (today, separate from any future contract)

- Client and server drop unknown `effects` keys and accept only version 1 (§2).
- The server `integer()` already rejects Python `bool` and `float`. The client `Number.isInteger` rejects booleans
  but cannot tell JSON `3.0` from `3`.
- R0 (accepted design, unshipped):
  - empty production registry and v1-only writes;
  - a presence table alone is insufficient;
  - **a token slice must itself extend the bounded field scanner and validator parity for its real keys** (R0 §3);
  - `1.0` numeric divergence is pre-existing;
  - static-cache evidence is needed before any token release;
  - the first token slice settles the cache/IDB fence (R0 §5).

There is no shipped generic nested-field mechanism and no stable `CAPABILITIES` API. W1 therefore cannot rely on a
registry row for detection.

#### 4.7.2 Ownership table [R]

| Item | Owner | Note |
| --- | --- | --- |
| Header gate, typed reasons, unknown-token refusal before decode, held slot, every-save guard, recovery menu | R0 | Must be live before any W1 release |
| Static cache/service-worker evidence | R0 Deploy | Before any token release |
| Bounded cache/IDB stale-reader fence | **The first token slice to reach Deploy**, which is W1 if first | Own reviewed addendum before that slice's code; not designed here |
| Registry row `coast-waves` | W1 | One append-only row in R0's **shipped** constant. Names follow shipped R0, not the draft. |
| Field scanner for the four keys (client + server) | **W1** | §4.7.3 |
| Strict value validators, writer, `requires` derivation | **W1** | §4.7.4–6 |
| Fixture rows | **W1**, appended to the R0-owned `capabilities.json` / `compat_cases.json` | Append-only diff |
| `coast-waves` contract | **W1, immutable once shipped** | Key set, bounds, presence rule and render meaning are frozen. New styles (dashed/foam) or keys need a **new** token. |

#### 4.7.3 Detection (W1-owned, bounded)

- `WAVE_KEYS = ["waves", "waveCount", "waveSpacing", "waveColor"]`.
- **Client:** inside the existing raster-layer validation loop, on the **raw** `layerIn.effects` before
  normalisation: `Object.hasOwn(effectsIn, k)` for each key. Cost ≤ 8 raster layers × 4 checks.
- **Client writer:** the same check on in-memory `layer.effects`.
- **Server:** `k in effects` on the raw dict in the raster branch (`mapmaker_document.py:202-208` area).
- Non-raster layers are not scanned. Their `effects` stay ignored, as today.
- Legacy `coast`, `coastColor` and `coastWidth` are never gated.

Token-aware reader matrix (client and server identical):

| Header | Any wave key present | Outcome |
| --- | --- | --- |
| v1, no `requires` | no | ok (today) |
| v1 | yes | `capability_inconsistent` |
| v2, `requires` ∋ `coast-waves`, only known tokens | yes | Validate values → ok |
| v2, `requires` ∋ `coast-waves` | no | Accept, re-emit by presence (v1 if nothing else requires). If shipped R0 defines a stricter declared-unused rule, that rule applies identically on both sides and the fixture row records it. |
| v2 without `coast-waves` | yes | `capability_inconsistent` |
| Any unknown token | any | `capability_unsupported` (R0 gate, before decode) |

#### 4.7.4 Validators (each present key individually; never clamp)

| Key | Client | Server | Rejected examples (both sides) |
| --- | --- | --- | --- |
| `waves` | `typeof v === "boolean"` | `boolean(v)` (`type is bool`) | `0`, `1`, `"true"`, `null` |
| `waveCount` | `Number.isInteger(v) && 1 ≤ v ≤ 4` | `integer(v, 1, 4)` (`type is int` → rejects `True`/`False`) | `0`, `5`, `2.5`, `"3"`, `true`, `false`, `null` |
| `waveSpacing` | `Number.isInteger(v) && 4 ≤ v ≤ 14` | `integer(v, 4, 14)` | `3`, `15`, `true`, `null` |
| `waveColor` | existing `color()` | existing `color()` | `"#fff"`, `"red"`, `123`, `null` |

- Explicit messages, e.g. "Wellenlinien: ganze Zahl zwischen 1 und 4 erwartet."
- JSON text `3.0`: the client parses it as `3` and accepts; the server sees a `float` and rejects. This is the
  pre-existing numeric-type divergence (R0 §5). It is recorded as a fixture row with both outcomes and is not claimed
  as parity. W1 writers never emit it.

#### 4.7.5 Writer (client `serialize` and server re-emission)

- After `coastColor`/`coastWidth`, emit each own-present wave key in `WAVE_KEYS` order with its normalised value.
  Absent keys are never emitted (P1, P2).
- `requires` is derived from presence across all raster layers → `["coast-waves"]` → `version: 2`, with the header
  placement of shipped R0.
- With no wave key anywhere and no other token → exactly today's v1 (P3).

#### 4.7.6 Undo

- The four keys join the effect list in `setLayerProp` [S `app.js:868`]: one 256 B step each, `change`-committed
  ranges, with labels "Küstenwellen", "Wellenlinien", "Wellenabstand", "Wellenfarbe".
- "Wellenangaben entfernen" is one `layerCommand`: apply deletes all present wave keys; revert restores exactly the
  previous own keys.

#### 4.7.7 Fixtures (append-only)

- `capabilities.json`: the `coast-waves` row.
- `compat_cases.json`, one row each for:
  - v1 legacy byte control;
  - v1 + each single key → inconsistent;
  - v2 + `waves: true`;
  - v2 + `waves: false` + `waveCount: 4` → re-emitted unchanged;
  - v2 + `waveColor` only;
  - declared without keys;
  - v2 with another token + wave key → inconsistent;
  - every rejected example in §4.7.4;
  - Python `True` for count/spacing;
  - the `3.0` divergence row;
  - unknown token beside `coast-waves`.
- Client and server must give identical results, except the documented `3.0` row.

### 4.8 W1 interfaces and bounded files [R]

```text
vtt/static/mapmaker/js/waves.js     NEW, pure: WAVE_KEYS, WAVE_DEFAULTS, WAVE_BOUNDS, WAVE_MAX_EXTENT=58,
                                     hasWaveKeys(effects), waveParams(effects), waveLut(params),
                                     ringBand(alphaWindow, winRect, outRect, params, buffers) -> ImageData
vtt/static/mapmaker/js/render.js    waveScratch + releaseWaveScratch; setDocument release; drawMap/drawRaster
                                     `strict` arg + wave pass (try/finally); renderExport try/catch/finally;
                                     onEffectError hook (editor notice); COAST_PAD comment + assertion
vtt/static/mapmaker/js/snapshot.js  renderStoredProject finally: renderer.releaseWaveScratch()
vtt/static/mapmaker/js/document.js  raw-key detection, validators, writer, requires derivation, registry row (shipped R0 seam)
vtt/mapmaker_document.py            detection, validators, re-emission, registry row (shipped R0 seam)
vtt/static/mapmaker/js/app.js       setLayerProp effect keys + labels; removeWaveSettings(id); effect-error notice
vtt/static/mapmaker/js/ui.js, index.html  five controls in #brushCoastControls; refresh never writes
tests/fixtures/map_format/capabilities.json, compat_cases.json   append rows (R0-owned, append-only)
i18n task + catalogs; tests/test_fv12_waves_browser.py, tests/test_fv12_waves_schema.py   NEW
```

W1 does not change `brush.js`, `history.js`, `fill.js`, the tips or FV18 PNG encoding.

### 4.9 W1 acceptance (synthetic fixtures only)

Run in Chromium and Firefox, DE and EN, paper and night, at 390 and 1440 widths.

- **W-A1 Old appearance.** Synthetic v1 documents without wave keys: composite and ×1 export are pixel-equal to the
  pre-W1 build (same browser, same input). Serialised output is byte-equal.
- **W-A2 Geometry.** Disc r = 200 on a 1024² map with n = 3, s = 8:
  - peaks at d = 8, 16 and 24 (±0.5 px), with alphas 0.8/0.53/0.27·255 (±2);
  - alpha 0 on `L`, and 0 beyond 57.25 px at n = 4, s = 14.
- **W-A3 Region = full.** Random rects, including edge and coast-crossing ones, at maximum parameters → pixel-equal.
- **W-A4 Invalidation paths.** Stroke, cancel, undo/redo, erase (both scopes), F1 fill (if present) and landmass
  adoption → composite = full re-render.
- **W-A5 Visibility and order.**
  - Hidden → no rings. Opacity 0.5 → ring alpha halved (±1).
  - Layer order is respected. Lakes get rings.
  - Coast off + waves on → no rings, and the keys persist.
- **W-A6 Save fidelity.**
  - Set count 4, spacing 12, colour X, waves on → off → save/reload (file, autosave, library). Expected: `waves: false`
    with all three values preserved, v2.
  - An old map opened and saved without touching waves → byte-equal v1, no defaults materialised.
  - Changing only the colour on an old map → v2 carrying only `waveColor`. Undo → v1.
  - "Wellenangaben entfernen" → v1 when nothing else requires v2. Undo → previous keys and v2.
  - The library/Atlas server round trip keeps exactly the present keys.
- **W-A7 Detection and validators.**
  - Every §4.7.7 row gives identical client/server outcomes, except the documented `3.0` row.
  - A wave key on a non-raster layer is ignored, as today.
  - A probe reader without the token refuses with `capability_unsupported` before any PNG decode.
- **W-A8 Consumers.** ×1 PNG = composite. ×2 PNG, ZIP (v2 JSON + PNG), thumbnail and table/Atlas snapshot show the
  rings.
- **W-A9 Measurement gate.** §4.5.4 lines plus peak heap per pass, in both browsers.
- **W-A10 UI.** Controls are disabled with a hint while coast is off. Stored values are shown while waves are off.
  Keyboard and 390 px layout work. Catalog strings in DE and EN.
- **W-A11 Preserved behaviour.** B06 coast/schema, landmass, FV09, FV12 tips, FV18, FV04/06/07/08 and all R0 suites
  stay unchanged and green.
- **W-A12 Scratch cleanup.** Canvases are tracked by a test-side wrapper around `createCanvas`.
  - 20 repeated thumbnails of a wave map: after each settles, every tracked canvas has `width = height = 0`.
  - Injected `getImageData` failure inside the wave pass during a thumbnail or snapshot → rejection with message,
    same cleanup.
  - Stale (`isCurrent` false after image load) → same cleanup.
  - Editor PNG export (success, injected failure, stale) → export canvas zeroed and editor `waveScratch === null`
    afterwards.
  - Document replacement → `waveScratch === null`. The next live frame reallocates within ≤ `w × 512`.
- **W-A13 Failure modes.** An injected wave failure in the editor composite → frame without waves + notice, document
  unchanged. The same failure in export → visible export error and no PNG blob.

### 4.10 W1 rollout and recovery

- Client and server ship in **one** image. A client-only or server-only release is not allowed.
- Renderer-only work may be reviewed earlier. Until persistence ships it is unreachable, because validators drop the
  keys today.
- **No migration.** A document becomes v2 only when a user sets a wave key. There is no premature production data.
  Live acceptance uses a disposable synthetic map.
- **Supported rollback:** an image ≥ R0 without the token. Wave documents are then refused as newer and held, never
  dropped. Rolling back to a pre-R0 image after wave documents exist is outside R0's supported rollback; if ever
  forced, it is disclosed as an exposure.
- If the measurement gate fails, W1 stays unreleased and visibly incomplete.

## 5. Rejected alternatives [R]

| Alternative | Why not |
| --- | --- |
| Fill via `targetLayer` | It switches the target silently for an area operation. |
| Fill through `engine.begin/end` (draft 1) | `end()` clears `active` before allocating, so a mutation could be left without Undo (finding 2). Holding `engine.active` across async slices also couples the fill to stroke ownership. |
| Compose directly onto the layer, then snapshot | Mutates before allocations succeed. |
| Fill via the lazy `engine.clip` copy | +64 MiB at 4096² for no benefit in a synchronous commit. |
| Analysis on a frozen full-layer copy | 64 MiB per fill. Lazy tiles plus the rev fence read only what the component touches. |
| Raising caps, clearing history or splitting into several Undo steps | Excluded. |
| Dropping wave keys when `waves` is false (draft 1) | Loses configured values (finding 4). |
| Registry row alone as detection | R0 ships no generic field mechanism (finding 5). |
| Baked wave pixels on a new layer | Not editable. `w·h·4+512` exceeds 64 MiB at 4096². |
| GPU offset/blur/`ctx.filter` tricks | Break exactness; browser differences. |
| Vector contouring | Far larger scope. |
| Waves independent of coast | Needs a new padding predicate at ten sites. |
| Ring cache / worker / library in W1 | Only if the measurement gate fails, via its own addendum. |

## 6. Risks and tradeoffs

| # | Sev. | Risk | Mitigation |
| --- | --- | --- | --- |
| K1 | Medium | W1 depends on unshipped R0 and the first-token fence. Pre-R0 pages can mishandle v2. | Release-gated (§4.7.2, §4.10). F1 is independent. |
| K2 | Medium | Unmeasured EDT cost; live frames may miss 8 ms. | Memory bound, row skipping, measurement gate; cache only via addendum. |
| K3 | Medium | Fill analysis time on phones [U]. | Slicing, Esc/Undo cancel, early stops, F-A13. |
| K4 | Low | Plateau bleed and rough/soft residual bands (§3.3). | Qualified claims, threshold control, tests. |
| K5 | Low | Large fills evict older steps. | Disclosed; strict push. |
| K6 | Low | ×2 export rings are upscaled. | Accepted for exactness and cost. |
| K7 | Low | Line drift in candidate-touched files. | Re-anchor; exact hunks. |
| K8 | Low | Browser-internal `putImageData` failure after a partial write, followed by a failed restore. | Not deterministic. Visible blocking error + `markChanged`; injected variants tested (F-A18). |
| K9 | Low | GC timing can raise resident memory above the reachable peaks (§3.5.4, §4.5.2). | Bounds stated; measured in F-A13 and W-A9. |

## 7. Retained genuine product ambiguities (no owner gate inferred)

1. **Map border:** F1 refuses; F2 proposes opt-in.
2. **Outlines on another layer:** not E01 as written. Malbegrenzung already covers limiting by a lower layer.
3. **Wave line styles:** W1 ships continuous fading lines. Other styles need a new token.

## 8. Deploy handoff

- **F1** may proceed to Deploy after Codex accepts §3:
  1. fresh worktree on the named base;
  2. own the §3.10 files and integrate overlapping hunks exactly;
  3. quick gauntlet while working, full gauntlet before integration;
  4. Codex commits, pushes, verifies image/Compose identity, does a guarded app-only release and the live DM journey
     (Pinsel → Füllen on a synthetic map, Undo/Redo, save/reload, export).

  The evidence record covers F-A1–F-A18 in both browsers, the F-A13 numbers, the rollback image and the source
  commit.
- **W1** may start renderer-only work after review: `waves.js`, the render pass, scratch lifecycle, and W-A1–A5,
  A9, A12 and A13 on in-memory synthetic documents. Persistence, UI and any release wait for:
  - R0 live with its evidence;
  - the first-token fence (W1's own addendum if it is first);
  - client/server lockstep in one image.

  Until then W1 is reported as incomplete, never as delivered.
- Codex owns all execution, tests, integration, commits, pushes, deployment and live acceptance. This draft claims
  none of them. No scope, permission, schema, rules-engine, publication, marketplace, artwork, provenance or cap
  change is introduced.
