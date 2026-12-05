# CLAUDE FV09 per-node curvature — bounded technical Apply draft (2026-12-04)

**Status: UNVERIFIED PROPOSED APPLY. Requires root review. Not implementation, not delivery.**
Source snapshot `6186ea730a2c72bb1f085b4b9b31703d1ea7237f` (source-snapshot.json). No tests, browser, git or
deployment were run. Line numbers refer to that snapshot. Scope: FV09 E13 only (per-node corner/curve/hardness).
Out of scope: node insert/delete, river mouths, place relations, label shaping, FV10, schema/dependency/auth/image changes.

## 1. Discover facts used (current producers/consumers of path points)
- Geometry: `render.js:98-107` `pathShape` is the single shape for draw (`:113-130`), hit (`:108-111`), preview
  (`app.js:545-557`, draft rubber `:551-557`) and export. `pathBounds` (`render.js:90-96`) = point AABB + `width/2+5`.
- Legacy curve chain (correcting old draft §5.3, coordinator finding 5): `moveTo(P0)`; for i=1..n-1
  `quadraticCurveTo(ctrl Pi, end Mi=mid(Pi,Pi+1))`, last i: `quadraticCurveTo(P[n-1],P[n-1])`. So node 1's piece is
  **P0 → quad(ctrl P1, end M1)** — the first leg is fully owned, with no straight lead to mid(P0,P1); the last leg
  is half-owned (a degenerate quad acting as the line M[n-2]→P[n-1]). The old draft's "line m1→a" with m1=mid(P0,P1)
  is therefore **not** equivalent at round=1. `curve:false` is the plain `lineTo` polyline.
- Point mutations that today rebuild points as `{x,y}` and would drop node metadata:
  1. `tools.js:364` node-0 drag re-base map (`index===0 ? {x:0,y:0} : {x:p.x-dx, y:p.y-dy}`).
  2. `tools.js:366` non-zero node drag replaces the point with a fresh `{x,y}`.
  3. `app.js:1331` join `absolute()` map → `{x,y}`.
  4. `app.js:1349-1350` join reversal/merge (operates on the stripped absolute copies).
  5. `app.js:1356` join relative map → `{x,y}`.
  6. `document.js:666-669` `validatePath` point map; `document.js:804` `plainItem` point map (file/draft/library/PNG writer).
  7. `mapmaker_document.py:424-426` server point normalisation; `:458` token detection only knows path-style.
- Mutations that already keep or never carry metadata: freehand decimation `tools.js:340` (filter keeps objects; new
  paths have none); node draft/freehand pushes `tools.js:110,343,452-453` (new points, none); undo/redo
  `app.js:1523-1529` (full JSON snapshot, removes absent keys, so nested `round` is atomic); `liveEdit/commitEdit`
  `app.js:1574-1603`; group scale excludes paths (`selection.js:119`). Copy/duplicate/group-move were not located in
  this snapshot's read portions — Deploy must grep and confirm they copy points by spread/snapshot.
- Node editing: `tools.js:48` `nodeUnder`, `:253-260` pathNode gesture (shift or `ed.editPathNodes`), `:462-463` one
  `updateItem` "Wegpunkt verschieben". Handles: `app.js:528-542`. Inspector: `index.html:344-355`, `ui.js:1389-1395,1529-1537`.
- Gates: `document.js:156-159` / `mapmaker_document.py:51-54` immutable registries (`tile-transform`, `path-style`);
  header `checkCapabilities` (`document.js:180-204`, py `:98-115`); pre-decode `scanGatedKeys` (`document.js:207-240`,
  py `:157-167`) with scopes `label|asset|tiles|path`, ≤32 layers, ≤2000 items; per-item check `document.js:659`, py
  `:413-415`; minimal sorted writer `document.js:883-888`, py `:455-464`. Fixture `tests/fixtures/map_format/capabilities.json`.
  Today an unknown point key (e.g. `round`) is **silently stripped**, not refused.

## 2. Data contract
- Field: `points[i].round`, finite number in [0,1], rounded to 0.01 like other numbers; allowed only for interior
  i = 1..n-2. On `points[0]` or `points[n-1]` → validation error (both sides, same message class "Ungültiger Wegpunkt").
- Effective value `e_i = hasOwn(points[i],"round") ? points[i].round : (curve ? 1 : 0)`. Whole-path `curve` stays an
  independent control; toggling it changes only nodes without `round`. Explicit 0/1 are retained (never collapsed to
  absence), so absence ≠ explicit default survives save/load and a later `curve` toggle.
- All other point keys keep today's behaviour (ignored). No other item fields change; style, path/label IDs, assets untouched.

## 3. Geometry (corrected construction, `pathShape` only)
1. If n ≤ 2, or every interior `e_i === 0` → exact legacy `lineTo` branch (today's `curve:false` code, verbatim).
2. Else if every interior `e_i === 1` → exact legacy quadratic branch (today's `curve:true` code, verbatim, incl. the
   degenerate final quad). Hence no-override paths and all-extreme overrides are byte-for-byte the old path commands.
3. Mixed only: anchors per interior node i: entry `A_i = (i===1 ? P0 : M[i-1])`, exit `B_i = M_i` (the legacy quad's own
   start/end). With r=e_i: `a_i = lerp(Pi, A_i, r)`, `b_i = lerp(Pi, B_i, r)`.
   `moveTo(P0)`; for i=1..n-2: if r===0 `lineTo(Pi)`; else { `lineTo(a_i)` unless it equals the current point;
   `quadraticCurveTo(Pi, b_i)` }; finally `lineTo(P[n-1])`.
- Properties: a node with r=1 emits exactly its legacy quad (a_i=A_i, b_i=B_i); r=0 emits the legacy polyline corner.
  b_{i-1} and a_i both lie on leg P[i-1]P[i] in order, so connecting lines are collinear and G1 where r>0. Changing
  r_i only alters the span A_i..B_i (local). Every piece lies in the triangle (a_i,Pi,b_i) ⊂ point hull, so
  `pathBounds` still contains it; hit, preview, draft rubber and PNG export share `pathShape` and agree.
- Not claimed: pixel identity of a mixed path to either legacy mode, or dash phase identity in mixed mode.
- Reversal: the legacy chain is direction-asymmetric (first leg fully owned, last half). Reversing during join already
  changes a reversed `curve:true` path's look today; per-node data moves with its point and the same deliberate,
  undoable change applies. Not "fixed" here (would alter legacy pixels).

## 4. Point preservation (Deploy changes, smallest form)
- `tools.js:364`: `index===0 ? {x:0,y:0} : {...p, x:p.x-dx, y:p.y-dy}` (point 0 never carries `round`).
- `tools.js:366`: `{...gesture.orig.points[gesture.node], x:…, y:…}`.
- `app.js:1331`: `({...p, x:path.x+p.x, y:path.y+p.y})`; `:1356`: `({...p, x:p.x-merged[0].x, y:p.y-merged[0].y})`.
  Reversal/merge at `:1349-1350` then carries fields. Join adds no node data: the junction point comes from a former
  endpoint (no `round`) and takes the selected path's `curve` default; new endpoints are former endpoints. Selected
  path's `curve`, name rule, same-material rule, PATH_SNAP and point limit stay as today.
- Readers/writers: `validatePath` and py normaliser copy `round` when present (after range/interior checks);
  `plainItem` emits `round` only when `hasOwn`. Defensive invariant after join/re-base: assert endpoints carry no `round`.

## 5. Capability gate `path-nodes`
- Add immutable token `"path-nodes": [["point","round"]]` (JS frozen; py tuple) beside unchanged `tile-transform` and
  `path-style` rows. Add bounded scope `"point"` to `PROBE_SCOPES` both sides: scan path items under the existing
  ≤32-layer / ≤2000-item budget, then `points.slice(0,128)` plain objects; checked before any decode. Undeclared
  `round` → `capability_inconsistent` (refused, never stripped). Row grammar remains `[scope,key]`/`[scope,key,literal]`.
- Per-item defence in `validatePath`/py paths branch: any point with `round` and token not declared → same reason.
- Writers: add `path-nodes` iff some emitted point has `round` (including explicit 0/1); `requires` sorted
  (`path-nodes` < `path-style` < `tile-transform`), version 1 when empty. Unknown future tokens still give
  `capability_unsupported` with raw R0 recovery; current production rejects `path-nodes` files the same way (rollback note).
- Update shared fixture `capabilities.json` with the new token; existing rows unchanged.

## 6. Prototype UI (single, smallest)
- Path inspector, shown only for one selected path with ≥3 points: `<select id="selPathNode">` "Wegpunkt" listing
  interior points "2 … n-1" (1-based) plus "– keiner –"; endpoints are never listed.
- With a node chosen: `<select id="selPathNodeShape">` "Wie Weg (Standard)" / "Ecke" / "Kurve"; slider
  "Kurvenhärte" 0–100 % (round = 1 − h; Ecke = 100 %, Kurve default 0 %), enabled for Kurve; button "Zurücksetzen"
  removes `round`. Standard = absent. EN: Point / Same as path / Corner / Curve / Curve hardness / Reset via VTTUi keys.
- Tap (no move) on an existing handle in node mode also selects that interior node; drag works as today. No new gesture.
- Selected node: transient `ed.pathNodeIndex` (editor state only; not in doc, draft, history or any persisted
  property); cleared on selection change, path change, undo/redo out of range. Overlay `app.js:535-540` draws that
  handle larger with a contrasting ring, matching the dropdown.
- Edits: build `points.map(p=>({...p}))`, set/delete `round`, `liveEdit({points})` for slider input, `commitEdit()` on
  change/select → one `updateItem` step; Undo/Redo restores the whole snapshot including key absence.

## 7. Acceptance (prototype gate; broad matrices after v1)
1. Shared JS/py fixtures: token table, sorted minimal `requires`, undeclared `round` refused before decode, `round`
   on first/last, out-of-range, non-number refused; bounds (32 layers/2000 items/128 points) honoured; unknown token
   → `capability_unsupported` with raw recovery; absence vs explicit 0/1 preserved through both validators/writers.
2. Legacy pixels: no-override `curve:false`/`true` paths and all-0 / all-1 override paths render identical to the
   snapshot baseline (same input, same browser); path commands identical to legacy branch.
3. Mixed: single override changes only span A_i..B_i; hit test on the new geometry; bounds contain the stroke; preview = render.
4. Metadata-preserving drags: node 0 re-base, interior node, last node; join start/end with reversal; endpoints stay
   free of `round`; selected `curve` semantics unchanged.
5. Atomic Undo/Redo of set, change, reset (key removed) and of join/drag carrying `round`.
6. Roundtrips: file, draft autosave, library save/load, PNG-embedded document.
7. UI: DE/EN labels, phone + desktop inspector, dropdown/handle highlight agree; existing path-style and tile tests unchanged.
8. Deploy record per AGENTS.md (journey, roles, commit, image, checks, live verification, rollback image).

## 8. Risks / open items for root
- Medium: rollback to the prior image refuses saved `path-nodes` maps (expected R0 behaviour; recoverable raw).
- Low: mixed-mode dash phase differs from legacy; history byte estimate stays fixed (existing R13).
- Low: copy/duplicate/group-move point handling not inspected here — verify in Deploy.
- Decision for root: "Kurvenhärte" direction and Kurve default hardness are UI wording only.

**Deploy handoff:** implement §3–§6 in `render.js`, `tools.js`, `app.js`, `document.js`, `mapmaker_document.py`,
`ui.js`, `index.html`, fixture; run `tools/gauntlet.py --prototype` plus §7 focused checks; report red results as red.
