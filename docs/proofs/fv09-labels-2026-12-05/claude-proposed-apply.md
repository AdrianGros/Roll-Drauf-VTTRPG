# FV09 label letter spacing + single arc: Apply proposal (Claude)

Status: **UNVERIFIED PROPOSED APPLY. Root must review it. This is not an implementation, not a delivery and not accepted.**
Snapshot: base a201fa696 plus the pending, uncommitted S2 path-node work (`source-snapshot.json`). I only read the source with file tools.
I ran no tests, browser, shell or git. This document replaces the label part of the old whole-format draft (§5.6/5.7, R-9).
That draft is treated as unaccepted. Coordinator finding 6 is answered in §3. It is not accepted as a tradeoff.

## 1. Inputs and current state (evidence)
- Metrics/draw: `render.js:38-48` `labelFont` turns the style's em spacing into px (`spacing·size`) and `labelText` uppercases with de-DE.
  `drawLabel` `:183-211` draws the pin or symbol unrotated at (x,y). The text centre is cy=y−0.9·size when there is a pin or symbol, otherwise y.
  It then rotates by `rot`, sets native `ctx.letterSpacing` only if supported (`:52,201`), and draws one centred `strokeText`+`fillText` run.
- Bounds: `labelBounds` `:55-73` uses measureText + spacing·UTF16-length (only if supported), h=1.3·size and pad 0.4·size, as a rotated AABB ∪ pin/symbol.
  All of these use `itemBounds`: hit `app.js:1642-1660` (AABB only for labels), marquee `selection.js:59`, outlines and invalidation `app.js:476,522,1878`,
  object list `ui.js:2065`, render culling `render.js:377`, collision hint `ui.js:1584-1593`, and preview `app.js:613` (createLabel `:1699-1717`).
- Copy/undo: there is no paste path. Items are copied via JSON (`app.js:44`, `selection.js:4`). Undo deletes keys missing from `before` (`app.js:1371,1532`).
  So undoing a first-time key is already handled. `liveEdit` (`app.js:1611`) uses Object.assign. Key removal follows `changePathAppearance` `:1599-1608`.
- Serializers and gates: JS `plainItem` `document.js:815-828` emits optional `symbol`/`font` only when set, and `requires` `:896-902`.
  Python normalizes labels at `mapmaker_document.py:449-467` and collects `used` at `:472-483`. Both registries are frozen (`document.js:156`, `.py:52`).
  The pre-decode key scans already cover scope `label` (`document.js:226-232`, `.py:172`). Both sides use the shared fixture `tests/fixtures/map_format/capabilities.json`.
- Editor: the inspector `#inspectLabel` (`index.html:326-335`) has text/style/colour/font/size/rot. Its bindings are at `ui.js:396-403,1412-1443` and sync at `:1566-1583`.

## 2. Solution boundary and data contract
- There are two independent tokens and keys on label items only. No schema, auth, dependency or art changes. Nothing from FV10 or later.
  - `label-tracking` → key `tracking`: a finite number in **0..0.5 em**. It **replaces** the style em factor. It is serialized with the existing `round()` (0.01).
    The UI step is 0.01. Em keeps the proportion under size changes and group scale (`selection.js:122`).
  - `label-arc` → key `arc`: an **integer in −180..180 degrees**, i.e. the angle the text's middle line subtends. +: ∩, −: ∪.
- Gate: if either key is present **at any value, including 0**, its token must be declared. Otherwise the document is refused as `capability_inconsistent` before decode.
  Both sides already scan `label` scope. Add the rows to both registries and to the fixture:
  `"label-arc": [["label","arc"]]` and `"label-tracking": [["label","tracking"]]`.
  The `round` validation `document.js:676`/`.py:438-442` is the model for these checks. Validators keep a declared value of 0 (lossless).
  A key outside its range or type is invalid (arc: `integer()` in Py, `Number.isInteger` in JS).
- Emission: the serializers copy a key only if it is present (`Object.hasOwn`). A token goes into sorted `requires` only if its key is emitted.
  Each token is independent. When neither key is present the output is v1, unchanged. The editor never creates `arc:0`: an arc of 0 removes the key.
  "Style default" removes `tracking`. Text, ids, font, style, colour, place and symbol are never rewritten.
- Rollout: advertise in the registry/fixture **in the same commit** as the complete renderer, editor and validators. Do not ship a partial token.

## 3. Grapheme and shaping contract (finding 6)
- Units: `Intl.Segmenter("de",{granularity:"grapheme"})` runs on `labelText(item)`, after uppercasing, because ß→SS changes the count.
  Extended grapheme clusters keep combining marks, emoji ZWJ/modifier/flag/keycap sequences and Hangul syllables whole. Clusters are never split.
- `labelLayoutMode(item)` in render.js returns `{mode, reason}`. It is the only classifier and is used by renderer and inspector:
  - **glyph**: Segmenter exists, the face is not Bad Script (`item.font` or the city/town style family), and every code point matches
    `\p{Script_Extensions}` in {Latin, Greek, Cyrillic, Armenian, Georgian, Han, Hiragana, Katakana, Hangul, Bopomofo, Common, Inherited}.
    The unit is the grapheme. Tracking and arc both work.
  - **word**: there is no RTL character, but the face is Bad Script or the text contains any other script (joining/conjunct LTR scripts, e.g. Devanagari).
    The unit is `granularity:"word"` segments, including spaces. Each word is drawn as **one shaped run**, so cursive joins and conjuncts stay intact.
    Arc works by bending between words. Tracking is **disabled and ignored (τ=0)**, because any letter spacing would cut the joins.
  - **run**: the text contains an RTL character (`[֐-ࣿיִ-﷿ﹰ-﻿\u{10800}-\u{10FFF}\u{1E800}-\u{1EFFF}]`),
    or `Intl.Segmenter` is missing. The label uses the **exact legacy draw/bounds path** and ignores both keys for display.
- The keys are always preserved when the mode disables them (editing text back to Latin restores the effect). Entered text is never altered or lost.
- Visible reason, only when a control is disabled for the selected label: `#selLayoutHint`.
  Bad Script: "Laufweite ist bei der Schreibschrift nicht verfügbar – die Buchstaben würden getrennt."
  word (other script): "Laufweite ist für diese Schrift nicht verfügbar; der Bogen biegt ganze Wörter."
  RTL: "Bogen und Laufweite sind für Text mit Rechts-nach-links-Schrift nicht verfügbar."
  Missing Segmenter: "Dieser Browser unterstützt Bogen und Laufweite nicht." No generic warnings.

## 4. Geometry (single shared `labelLayout(item)` in render.js)
- **Legacy path, bit for bit:** if neither key is present, the mode is run, or the text is empty, `drawLabel`/`labelBounds` run exactly as today.
  That includes native `letterSpacing`, the UTF-16 length term and the AABB hit. Otherwise `labelLayout` is used, and new labels from createLabel/preview stay legacy.
- Setup: s=size, F=`labelFont(item).font`, segments g_1..g_n.
  Set `measureCtx.letterSpacing="0px"` (and the draw ctx the same, when supported), so results do not depend on the browser.
  For each segment i, let B_i be the measured width of the text before it and E_i the width up to and including it (prefix measures keep kerning).
  w_i=E_i−B_i. τ = mode glyph ? (has tracking ? tracking : style spacing)·s : 0.
  p_i=B_i+(i−1)·τ, L=W(T)+(n−1)·τ (no trailing track), c_i=p_i+w_i/2−L/2 (offset along the line from the centre).
- Straight (no arc key): cluster i sits at P_i=(c_i,0) with ψ_i=0.
- Arc θ≠0: σ=sign θ, Θ=|θ|π/180, R=L/Θ (arc length = L on the middle line), φ_i=c_i/R.
  P_i=(R·sin φ_i, σ·R·(1−cos φ_i)) and ψ_i=σ·φ_i. The apex (text midpoint) stays at the anchor and the circle centre is (0,σR), y down.
  Glyphs stay upright to the outside on ∩ and to the inside on ∪, and read left to right.
- Item transform per cluster: M_i = T(x,cy)·Rot(rot°)·T(P_i)·Rot(ψ_i), with cy as legacy (y−0.9s if pin/symbol).
  Pin and symbol are unchanged, unrotated at (x,y). Draw with `textAlign=center` and `textBaseline=middle`.
  Pass 1 strokes the halo for all clusters (same strokeStyle, lineWidth=max(3,0.2s), round join), then pass 2 fills all of them, so no halo covers a neighbour.
- Boxes: each cluster has a local rect [−w_i/2−0.2s, w_i/2+0.2s]×[−0.65s−0.2s, 0.65s+0.2s] transformed by M_i.
  `labelBounds` = the union of the corner AABBs ∪ pin/symbol (so culling, invalidation, outlines and the list stay correct).
  New `labelHit(item,pt,tol)`: inverse-transform pt by each M_i and test it against the rect grown by tol, or test the pin (r=12)/symbol box. `app.js:1652` calls it for labels when the layout is non-legacy.
  New `labelIntersects(item,rect)`: the rect hits any cluster AABB or the pin/symbol box. It is used by marquee `selection.js:59`.
  Clicks or marquees in the empty arc interior therefore select nothing. The collision hint keeps the union AABB.
- Cache: key = font|text|tracking|arc|mode, max 256 entries. Clear it on `document.fonts` `loadingdone`, so metrics measured before the fonts load do not persist.

## 5. Producers/consumers to change (and only these)
- `render.js`: labelLayoutMode, labelLayout, the branch in drawLabel/labelBounds, labelHit and labelIntersects. Export the PNG through the same `drawLabel` (`:380`).
- `app.js`: label hit branch; `liveLabelLayout(patch)` = liveEdit plus deletion of the null keys (as in `:1604`), with commit on `change`.
- `selection.js:59`: marquee uses labelIntersects.
- `index.html`/`ui.js`, label inspector only:
  - range `selTracking` 0..50 (/100 em). It shows the style default when the key is absent, with the output label "Stil", plus a "Stilstandard" button.
  - range `selArc` −180..180 step 1, with no presets; `0` deletes the key.
  - `#selLayoutHint`. Disabled states come from labelLayoutMode. Placement options and preview are unchanged.
- `document.js`: CAPABILITIES rows, validateLabel, plainItem and requires. `mapmaker_document.py`: CAPABILITIES, label branch and `used`. Fixture `capabilities.json`.
- Not changed: style table, LABEL_FONTS spacing, fonts/art, schema/DB, auth/roles, replacedTitleLabel (`render.js:154`).

## 6. Acceptance criteria and capped tests (prototype gate + focused browser)
1. Legacy parity: a mocked-ctx command log of drawLabel and the labelBounds values are identical before and after for all 6 styles × pin/symbol/font.
   Check both with and without `letterSpacing` support (forced). Files without the keys still save as v1 with the same JSON shape.
2. Gate (JS+Py, shared fixture): an undeclared `tracking:0` or `arc:0` is refused before decode. Out-of-range values and a non-integer arc are invalid.
   Declared round-trip keeps 0. Only tracking emits `["label-tracking"]` and only arc emits `["label-arc"]`. Undo of the first-time key returns v1.
3. Layout: e+U+0301, 👨‍👩‍👧, 🇩🇪 and 1️⃣ are each one cluster. Bad Script → word (tracking disabled, arc bends words). Arabic and Hebrew → run, with legacy commands.
   No Segmenter → run. Text survives save/reload byte for byte.
4. Shared geometry: draw, bounds, hit and marquee use the same M_i (unit). Browser: on a 180° label, a click at the chord midpoint is not a hit, a click on a glyph is, and an interior-only marquee selects nothing.
5. Intended-role journey (map author in the Kartenwerkstatt on the live VTT): select a label, set Laufweite and Bogen, save, reload and export the PNG.
   The PNG and canvas look the same. Player surfaces receive only the existing outputs, with no new data path.

## 7. Unresolved medium risks (not accepted)
- M1: per-glyph drawing breaks standard Latin ligatures (Literata "fi") and contextual alternates in glyph mode, even at τ=0.
  Root must decide whether glyph mode uses word runs when τ=0 and only arc is set, or accepts this visual loss. Golden review needed.
- M2: Atlas/table consumers (`snapshot.js` from Discover R8) are not in this snapshot.
  If they draw labels from the document instead of the exported PNG, they need the same render.js layout or a refusal, and that must be verified first.
- M3: ICU/Segmenter differences between acceptance browsers (Indic conjuncts) are handled by word mode, but there is no evidence for the real browsers yet.
- M4: the pending S2 edits touch the same registries, serializers and `liveEdit` area. Rebase after root validates S2. The token order stays sorted.
- M5: if `Intl.Segmenter` is missing in a browser actually used for acceptance, that browser shows labels with keys in legacy form only. This must be confirmed live.

## 8. Deploy handoff
After root accepts this, or decides M1/M2: implement §5 in one FV09 slice, run §6 with `tools/gauntlet.py --prototype` plus the focused browser checks, then deploy and verify live per AGENTS.md.
