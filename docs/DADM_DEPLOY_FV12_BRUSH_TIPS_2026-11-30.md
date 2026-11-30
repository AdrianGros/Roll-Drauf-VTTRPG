# FV12 E05 triangle/polygon tips and roughness · Deploy handoff (worker candidate)

Phase: Deploy (implementation candidate). Task: FV12 slice E05 only, per
`docs/DADM_APPLY_FV12_BRUSH_TIPS_2026-11-30.md`. Worker: Claude, file tools only, in
`/home/admin/projects/roll-drauf-vtt-fv09-undo-20261130` on git base `446f81909` with the archived
numeric/species/Undo candidates present in the tree. **Status: candidate source + test source
only. Nothing was executed, committed, pushed or deployed; nothing here is delivered.**
Closed-outline fill, coast-following waves and full FV12 remain open.

## Implementation summary

- `vtt/static/mapmaker/js/brush.js`
  - New exports: `TIP_SAMPLES` (32), `PREVIEW_TIP_SEED`, `tipRoughness(value)` (integer 0–100,
    anything else 0), `strokeSeed(x, y)`, `tipContour(shape, roughness, seed)`.
  - `brushTip(radius, softness, shape, roughness = 0, seed = 0)`: for `round`/`square`/`diamond`
    at roughness 0 the old code path, old cache key `${r}|${soft}|${shape}` and old pixels are
    untouched (the seed is ignored there). Triangle, polygon and any roughness > 0 use a new
    contour path with key `contour|${r}|${soft}|${shape}|${roughness}|${seed-or-0}`; the seed is
    part of the key only where it affects the mask (polygon, or roughness > 0). Same tip cache,
    same bound (`> 64` eviction) and the same half-pixel radius quantization.
  - Contours are star-shaped unit outlines: triangle = upward equilateral, circumradius = dab
    radius; polygon = six vertices, seeded phase, angular jitter ±¼ sector, radii 0.55–1
    normalised so the largest is exactly the dab radius (always a simple polygon, visibly
    unlike a circle). Roughness subdivides the base outline to ≤ 32 samples
    (`floor(32 / vertices)` per edge, round = 32-gon on the circle) and moves each sample
    inward by up to `0.5 × roughness/100` of its radius with a seeded stream that is
    independent of the polygon stream. Raising roughness only deepens the same notches. The
    rough contour is always inside the base outline, so it never reaches beyond the existing
    extent (square keeps its existing half-side = radius extent).
  - Masks use the contour's gauge function per pixel with exactly the feather formula already
    used for square/diamond, so softness feathers the chosen contour. Contours are frozen and
    kept in a separate bounded cache (16 entries), so generation happens once per
    shape/roughness/seed and is only scaled as the radius changes with pressure.
  - `StrokeEngine.begin` freezes `roughness` (normalized) and `tipSeed` (an explicit finite
    `settings.tipSeed`, else `null`). The first `dab` of a stroke without a seed sets
    `tipSeed = strokeSeed(firstX, firstY)`. Every later dab and radius in that stroke reuses it.
    No per-dab jitter. All raster engines of one eraser gesture (scope "all visible") get the
    same first point and therefore the same contour.
  - Image tips: when the shape is `image` or an image is being painted (`image && !erase`),
    roughness is forced to 0 and the old image key/mask path is unchanged. Only if an image is
    combined with the new triangle/polygon shapes does the image key gain
    `|shape|seed-or-0`, so those new masks cannot collide in the cache.
  - Opacity (single composite in `flush`), pressure/spacing, material, texture, custom colour,
    clip, Undo snapshots and the existing budget preflight/hidden-layer refusal are untouched.
- `vtt/static/mapmaker/index.html`: two options are added to the existing `#brushShape` select,
  between "Raute" and "Gewähltes Bild". A new range sits right below it:
  `#brushRoughness` (0–100, step 1, default 0) with `#brushRoughnessLabel` and
  `#brushRoughnessOut`, `aria-describedby="brushImageInfo"`. It is in the shared brush/eraser
  group, so both tools show it.
- `vtt/static/mapmaker/js/ui.js`: imports `PREVIEW_TIP_SEED`. In `bindBrush` the roughness
  range writes `ed.brush.roughness` (i.e. the active tool's own brush/eraser object) and
  redraws the preview. In `syncBrush` the range follows `ed.brush` on every tool switch and is
  disabled while an image is loaded or the shape is `image`. The preview passes the fixed
  `tipSeed: PREVIEW_TIP_SEED` through the same `StrokeEngine`.
- `vtt/static/mapmaker/js/app.js`: only the two default objects change. `paintBrush` and
  `eraserBrush` each gain `roughness: 0`.
- No new tool enum, shortcut, quick-palette layout, coastline parameter, renderer, preference,
  project field, format/version, permission or schema change. The circular cursor is still the
  diameter indicator. The jagged contour is shown only in the shared preview.

## Files changed (worker writes)

| File | Change |
| --- | --- |
| `vtt/static/mapmaker/js/brush.js` | contour masks, roughness, stroke seed, image key for new shapes |
| `vtt/static/mapmaker/js/ui.js` | import, roughness range binding, sync/disable, preview seed |
| `vtt/static/mapmaker/index.html` | two `<option>`s, one range/label/output |
| `vtt/static/mapmaker/js/app.js` | `roughness: 0` in the brush and eraser default objects |
| `tests/test_fv12_brush_tips_browser.py` | new browser tests (below) |
| `docs/DADM_DEPLOY_FV12_BRUSH_TIPS_2026-11-30.md` | this handoff |

Nothing else was written. The pre-existing dirty worktree changes (numeric, species, Undo
candidates, including `ui.js`/`app.js`/`index.html` hunks of those slices) were preserved. I
did not open `/srv/migration/.../baseline.json`.

## New app-authored literals (Codex owns locale task + catalog generation)

| Source (de) | Proposed en | Where |
| --- | --- | --- |
| `Dreieck` | `Triangle` | `#brushShape` option `triangle` |
| `Zufälliges Vieleck` | `Random polygon` | `#brushShape` option `polygon` |
| `Kantenrauheit` | `Edge roughness` | `#brushRoughnessLabel` |

The new elements carry no `data-ui-key` yet, because the worker cannot compute catalog keys.
Generation must add the keys and the locale entries while keeping the 3902 prior UI messages
and 847 names / 147 terms / 6 descriptions / 64 pins. The output text `N %` reuses the
existing unit pattern. Until generation runs, EN users see these three German strings.

## Tests written (not run)

`tests/test_fv12_brush_tips_browser.py`, on the real Flask testing site (`site` fixture from
`test_mapmaker_library_browser`), with its own module-scoped Chromium/Firefox launcher.

1. `test_tip_masks_seeds_roughness_and_stroke_pixels[chromium|firefox]`: imports the shipped
   `brush.js` and checks:
   - round/square/diamond at roughness 0 match, pixel for pixel, a golden copy of the pre-FV12
     tip drawing (four radius/softness pairs each), and return the identical cached object with
     and without the new arguments;
   - triangle: three vertices, area within 5 % of the equilateral area, apex ≥ 0.9 r above and
     base 0.4–0.5 r below centre, nothing beyond r + 1 px, hard edge binary, seed irrelevant;
     softness 100 feathers it;
   - polygon: six vertices, largest radius exactly 1, smallest ≥ 0.5. The same seed is
     regenerated identically after cache eviction, a different seed gives a different contour
     and mask, it differs from round in > 10 % of round's pixels, and nothing lies beyond the
     radius;
   - roughness for all five manual shapes: 30–32 samples ≤ 32, reach ≤ 1, coverage strictly
     falls 0 > 30 > 100, the rough mask stays inside the base mask, seeded variation, clamp;
   - one stroke: seed equals `strokeSeed(first dab)`, and dabs at radius 20 (twice) and 12
     equal the frozen-seed tip exactly. Changing the settings object after `begin` has no
     effect, and another stroke gets another polygon;
   - opacity composited once (`[255,0,0,128]`), clip keeps outside pixels, pressure 0.2 scales
     the dab (18 px tip, alpha ≈ 0.48);
   - image brush: identical layer pixels for roughness 0/80/100 + explicit seed (fresh image
     brush per stroke), original green kept;
   - eraser removes only the triangle contour.
2. `test_tip_choices_draw_undo_redo_and_persist_as_raster_pixels[...]`: four cases,
   chromium-paper-de-1440, chromium-night-en-390, firefox-paper-de-390, firefox-night-en-1440.
   Each case checks:
   - the option list and the defaults;
   - shape/range/output/preview are visible inside the viewport;
   - the preview changes per shape and returns identically when a shape is chosen again (fixed
     seed);
   - the roughness range moves with real keyboard input (End/Home/ArrowRight) and its output
     follows;
   - the eraser keeps its own shape and roughness across tool switches;
   - roughness is disabled with the image brush and enabled again after choosing a material;
   - a real canvas drag; Undo/Redo twice restores exact pixels with exactly one history step;
   - the v1 file has the same key structure as before drawing, only the painted raster layer's
     `png` changed, and no brush setting key appears; `normalize_document` gives the same
     result;
   - reloading the file and the autosaved draft gives exact pixels; brush settings are back
     to their defaults after reload;
   - the library copy opens on a second device with exact pixels;
   - no page errors and no CSP violations.

Existing tip, brush, image, clip, modifier-shortcut and budget tests were not edited. No skip,
lowered timeout or known-failure change.

## Verification

**Not run by the worker** (file tools only). I ran no tests, no ruff, no gauntlet and no browser,
and I made no commit, push, deploy or live check. Codex must run the targeted before/after for
`tests/test_fv12_brush_tips_browser.py`, `tests/test_feedback_b06_browser.py`,
`tests/test_c27_mapmaker_browser.py`, `tests/test_mapmaker_browser.py` (brush, pressure,
eraser and budget tests) and the FV06 quick-palette test. Then `tools/gauntlet.py --quick`,
then a fresh default-base full gauntlet on the final fingerprint. After that comes the live
journey defined in the Apply: DM/Player Maps → brush → triangle/polygon/roughness → draw →
Undo/Redo → save/reload, plus image/hash/health/rollback.

## Acceptance checklist (candidate state)

- [x] Triangle and seeded six-vertex polygon added; round/square/diamond/image kept
- [x] Roughness 0–100, ≤ 32 samples, inward only, within existing extent
- [x] Old manual masks and cache identity unchanged at roughness 0 (by construction; test written)
- [x] One seed per stroke, reused across radii; preview uses a fixed seed through `StrokeEngine`
- [x] Image brush path unchanged, roughness forced off and the control disabled
- [x] Independent brush/eraser state, default 0; no project/preference/schema fields
- [x] Tip cache bound and quantization kept; seed/roughness in new cache keys
- [ ] Tests executed green in Chromium and Firefox (Codex)
- [ ] Locale catalog generated for the three new literals (Codex)
- [ ] Quick + full gauntlet green, commit, push, deploy, live verification (Codex)

## Residual risks and uncertainty

- Medium: the tests are unexecuted. Pixel-exact patch comparisons assume integer-offset
  `drawImage` blits are exact in both engines, which is the same assumption existing tests
  make. The persistence equality follows the precedent of `test_feedback_b06`. If the server
  re-encodes PNGs with premultiplied rounding, the second-device equality may need review; it
  must not be weakened without owner approval.
- Low: the seed comes from the first dab position (so every eraser engine in one gesture
  agrees). Two strokes started on the same half-pixel get the same polygon. That is
  deterministic, not random per click.
- Low: large brushes (up to 800 px) with pen pressure generate a new contour tip per
  half-pixel radius, with a per-pixel `atan2` loop like the existing square/diamond loops
  plus a sector search. Cost is bounded by the tip cache, but very large pressure strokes
  may feel slower.
- Low, pre-existing and not changed: the image tip key ignores square/diamond, so an image
  combined with those shapes shares one cached mask. The new shapes avoid this.
- Low: when an image is loaded and the user picks a non-image shape, roughness stays disabled
  because the engine paints the image. This matches the Apply's "disabled for image".
- `FORBIDDEN` keys in the test include `shape`. An empty map has no items carrying such a
  key. If normalization ever adds one, the assertion would flag it for review.

## Next step

Codex: review the diff, add the locale task (three literals) and regenerate the catalog, run
the targeted tests before/after, then quick and full gauntlet. Then integrate on the recorded
baseline hashes, commit, push, deploy and verify live with rollback reference. Fill/waves stay
separate FV12 work.
