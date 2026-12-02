# FV12 F1 fill: engine pixel gate review (design only)

Phase: Apply (a bounded review addendum to the accepted F1 Apply). Task: FV12 E01/F1, gate F-A1 (`rings.hard`).
Date: 2026-12-02. Author: Claude (Opus 5.5), using the existing subscription. Tools used: file read and this one write.
I ran no tests, commands, browser, git, database or network, and I read no images. Codex owns measurement, acceptance,
implementation and delivery.

Evidence labels: **[S]** source read in this worktree. **[M]** measured by Codex's gate run (the log and result
files named below). **[A]** my own arithmetic or deduction. **[U]** unverified; needs measurement before anyone relies
on it.

## 1. Findings

1. **The failing assertion is an oracle representation defect. Nothing shows a compose defect.** The oracle compares
   the *unpremultiplied* `getImageData` readback with an exact real-valued OVER formula. Some inputs are themselves
   rounded readbacks [S `tests/test_fv12_fill_browser.py:97,107-110`]. The canvas stores 8-bit **premultiplied**
   pixels. The accepted C5 also quantizes twice: the fill operand is stored before the layer is blended over it
   [S `fill.js:392-398`; Apply draft §3.7 C5, line 374]. In §2 I give a concrete pixel where a *perfectly
   correctly rounded* implementation of exactly the oracle's own model (opacity 0.9 → 230/255) reads back 178. The
   oracle expects 176, so `rgbDev = 2` [A]. No canvas implementation of accepted C5 can satisfy this oracle for all
   inputs.
2. **The RGB gate `oa ≥ 0.75` never excludes anything in F-A1** [A]. `oa = ab + af(1−ab) ≥ af = 0.902` for every
   pixel when opacity is 0.9 (`PAINT`, test line 82). The comment at lines 202–203 says the gate removes the
   premultiplication error. It does not, and its explanation is incomplete. The dominant error is not the `before`
   readback (weighted by `ab`, at most 0.5·ab/255). It is the fill quantized twice, followed by a 255/A′ magnification
   and a rounding at the result readback (§2).
3. **The `hard` ring structural invariants held in Chromium** [M, inferred from the assertion order]. The failure is
   at line 204, so lines 199–201 passed for `hard`: `status == refStatus == ok`, `maskMismatch == 0`,
   `outsideChanged == 0`, `opaqueChanged == 0`. The log also shows `alphaDev 1`, `rgbDev 2`, `e 706`,
   `changedInM 65563` and `clipUntouched True` [M log:24-25].
   - Byte-exact `outsideChanged` covers the translucent outer fringe of the ring, which lies in U but outside M.
   - So `drawImage(layer.canvas)` itself copies source pixels without loss [A from M]. The only lossy steps inside M
     are the stored fill operand and the blend term.
4. **`alphaDev = 1` rules out the oracle's own model** [A]. Under correct rounding with α_F = 230, the after-alpha is
   `ab + round(230·n/255)`. That is exactly `Math.round(255·oa)` (line 108), so alphaDev would be 0.
   - At least one of these must therefore be true: the stored fill alpha is 229, not 230; the engine uses a float
     opacity of 0.9; or the engine's /255 is approximate.
   - 229 is plausible because `float32(0.9)·255 = 229.49999…` [U].
   - Measurement M2 decides which.
5. **Untested so far** [M]: the run stopped after its first failure (`-x`; log:552-554, result.json `tests: 1`).
   Firefox and the `soft`/`pressure`/`plateau`/`rough` rings were never evaluated. Nothing in this review claims
   they pass.

## 2. Concrete pixel representation and the counterexample

The pipeline for one pixel of M with `clip = null`:

| Stage | Operation | Representation | Quantization |
| --- | --- | --- | --- |
| Layer (`before`) | stored layer canvas | 8-bit premultiplied `(c′, ab)` [U internal format, standard for Skia] | none |
| P1 | `work`: pattern `fillRect` [S `fill.js:384-386`] | procedural material tiles are opaque (`fillRect` base, overlays on opaque) [S `brush.js:56-57`] | exact |
| P2 | `destination-in` mask; mask alpha is exactly 0/255 [S `fill.js:347-348`; M `maskMismatch 0`] | P or 0 | exact |
| P3 | `base`: `globalAlpha = opacity`, draw `work` [S `fill.js:395-396`] | fill operand `(F′, α_F)` | **#1**: `F′ = q(P·g)`, `α_F = q(255·g)`, where g ∈ {0.9, 0.9f, 229/255, 230/255} [U] |
| P4 | `base`: source-over draw layer [S `fill.js:397-398`] | `R′ = c′ + q(F′·n/255)`, `A′ = ab + q(α_F·n/255)`, n = 255−ab | **#2**: one /255 per channel; exact when ab = 0 and when ab = 255 [M `opaqueChanged 0`] |
| Read | `getImageData(base)` [S test:94] | unpremultiplied `u = q(R′·255/A′)` | **#3**, magnified by 255/A′ ∈ [1, 1.11] |
| Oracle | line 110 | real-valued `(u_b·ab + P·af·(1−ab))/oa`, with `u_b` a rounded readback and `af = 230/255` assumed | none in the oracle; inputs already rounded |

**Counterexample:** every step uses the oracle's own model, with correct rounding everywhere [A]. The values are
generic: the contract must hold for any outline colour and any material or own colour. They are not the hard ring's
actual pixel, which is unknown.

| Step | Exact | Stored / read |
| --- | --- | --- |
| Fill operand `178·230/255` | 160.549 | F′ = 161, α_F = 230 |
| Layer pixel | premultiplied 9 at α 15 | readback `9·255/15` = 153 |
| Blend term `161·240/255` | 151.529 | 152 |
| Result `R′ = 9 + 152` | single-rounding value 160.105 | 161 |
| Result alpha `15 + 230·240/255` | 231.471 | 231 |
| Readback `161·255/231` | 177.727 | **178** |
| Oracle line 110: `(153·15/255 + 178·(230/255)·(240/255)) / (231.471/255)` | 176.380 | **176** |

- The readback differs from the oracle by **2**, while `oa = 0.908 ≥ 0.75` and the alpha deviation is 0.
- The decomposition is: +0.424 (P3 rounding, weighted by n/255), +0.471 (P4 rounding), ×255/231, plus +0.359 from
  the result alpha rounding (231 vs 231.471). That gives a real deviation of 1.347, which reads as 2.
- In the stored premultiplied units the same pixel deviates by **0.47** from `before′ + F′·n/255` (§4).

Under correct rounding, an interior pixel (ab = 0) cannot deviate by 2. The bound is |u − P| ≤ 1.114 before
rounding, so the read value is ±1 [A]. The measured 2 should therefore lie on the translucent inner fringe of the
ring (R pixels with 0 < a < 64, or E). M1 must confirm this.

## 3. Product check

`composeFill` matches accepted C4–C5 step for step [S `fill.js:362-400` vs Apply draft lines 373–374]:

- the pattern is map-anchored, exactly like the test's `paintCanvas` (test:95-96);
- the mask is `destination-in`;
- the raster/tile clip paths match;
- in `base`: clear, then `globalAlpha = opacity` work, then `globalAlpha = 1` source-over layer;
- `engine.clip` is never touched.

The MessageChannel port closing (`fill.js:43-61`) does not affect pixels.

**No `fill.js`, `app.js` or other product change is recommended.**

## 4. Recommended correction: test oracle only (Option A)

Keep the tolerance and every assertion. Compare (iii) in the representation the canvas stores and in which
Porter–Duff OVER is defined: 8-bit premultiplied. Use the fill operand the engine actually stored, and check that
operand independently against the material. The bound is still 1 stored unit.

Bounded edit, only in `tests/test_fv12_fill_browser.py`:

- the `check` helper, lines 93–111;
- the F-A1 assertion block, lines 202–204.

Everything else stays unchanged: F-A2 to F-A6, the UI, catalogs and product files.

```js
// check(): replaces the single composeFill call (line 93) and the per-pixel oracle (lines 105-110), clip == null only.
const material = B.brushMaterial(settings), opacity = settings.opacity;
let fill = null;
if (!clip) {  // (iii-a) operand as THIS engine stores it: same scratch canvases, empty layer, same call
    F.composeFill(engine, layerOf(w, h), rect, {material, opacity, clip: null});
    fill = read(engine.base, rect);
}
F.composeFill(engine, layer, rect, {material, opacity, clip});              // unchanged real compose
// mask/before/after/paint reads unchanged (lines 94-96)
const pm = (v, a) => Math.round(v * a / 255);                               // stored premultiplied value
const reprOk = (v, a) => a === 0 || Math.abs(v - pm(v, a) * 255 / a) <= 0.5; // readback is a nearest unpremultiply
// in the loop, after the existing `if (clip) continue;` (outside/opaque/mask checks unchanged):
const ab = before[i + 3], fa = fill[i + 3], A = after[i + 3], n = 255 - ab;
for (const [v, a] of [[before, ab], [fill, fa], [after, A]]) for (let c = 0; c < 3; c++) if (!reprOk(v[i + c], a)) reprMismatch++;
fillDev = Math.max(fillDev, Math.abs(fa - 255 * opacity * paint[i + 3] / 255));                   // stored opacity ±1
for (let c = 0; c < 3; c++) fillDev = Math.max(fillDev, Math.abs(pm(fill[i + c], fa) - pm(paint[i + c], paint[i + 3]) * fa / 255));
alphaDev = Math.max(alphaDev, Math.abs(A - (ab + fa * n / 255)));                                // (iii-b) alpha
for (let c = 0; c < 3; c++)
    rgbDev = Math.max(rgbDev, Math.abs(pm(after[i + c], A) - (pm(before[i + c], ab) + pm(fill[i + c], fa) * n / 255)));
// diagnostics only (not asserted): the old readback metric, the worst pixel {x, y, before, fill, after, paint, ab},
// and interiorDiff = max |after − fill| bytes over pixels with ab = 0 (expected 0).
```

Python, F-A1 block:

- keep `alphaDev <= 1 and rgbDev <= 1` unchanged;
- add `fillDev <= 1` and `reprMismatch == 0`;
- rewrite the comment at lines 202–203 to say that (iii) is measured in stored premultiplied units.

The `oa ≥ 0.75` gate becomes unnecessary because there is no division by the result alpha. Removing it covers more
pixels, never fewer.

Why ±1 holds for any correct 8-bit SrcOver [A]:

- **Recovery.** Suppose the readback is a nearest-integer unpremultiply, with either tie direction. Then
  `|u·a/255 − c′| ≤ 0.5·a/255 < 0.5` when a < 255, and u = c′ when a = 255. So `pm` returns the stored value exactly.
  The new `reprMismatch == 0` assertion enforces this precondition. If it fails, the oracle is reported as
  inapplicable; there is no silent fallback.
- **Composite.** `R′ − (c′ + F′n/255)` is a single /255 rounding. It is ≤ 0.5 when correctly rounded, and < 1 for the
  usual approximations `(v+255)>>8` and `v·(256−a)>>8` [A; which one each engine uses is U]. Alpha behaves the same
  way.
- **Operand.** `α_F ∈ {229, 230}` vs 229.5 gives a deviation of ≤ 0.5. `F′` vs `P·α_F/255` is one rounding, < 1.
  F-A6 parity stays as it is.
- **Counterexample (§2):** stored units 0.47 (rgb) and 0.47 (alpha); fillDev 0.45 (rgb: `161` vs
  `178·230/255 = 160.55`) and 0.5 (alpha: 230 vs 229.5). It passes, as it should.

The corrected oracle still catches these defect classes: wrong order (fill over before), wrong or doubled opacity,
wrong or misanchored material, mask errors, and altered layer pixels.

**Disclosed tradeoff.** In the old readback units, the corrected oracle accepts deviations of 2 at pixels with a
translucent `before`, as in the counterexample. I have not derived a tight bound. The tolerance is still one 8-bit
unit, but it is now measured in the stored representation rather than the derived unpremultiplied view. That is a
**contract interpretation**, so decision D1 belongs to the coordinator. I am not making it silently.

Proposed wording for Apply §3.3 (iii): "… equals `before OVER fill` within ±1 per channel of the stored 8-bit
premultiplied representation. `fill` is the 8-bit raster the engine writes over an empty layer, and it equals material
× opacity within ±1 stored unit (F-A6 parity unchanged)."

## 5. Other options (not recommended)

- **B. Single-stage C5:** draw the layer first, then draw the fill with `destination-over` and `globalAlpha`. This
  changes accepted C5 and needs a new acceptance. It saves one quantization only on float/GPU paths [U]. Even with
  single correct rounding, I found inputs with a real-valued readback deviation of 1.163: ab 107, c′ 90, P 236, which
  reads 227 vs 226 = 1 [A]. So it does not guarantee the old oracle. I did not prove an integer 2 here; Codex could
  settle that offline by enumeration if B is ever considered.
- **C. Per-pixel JS compositing with `putImageData`:** a design expansion. It adds transient ImageData of several
  bytes per pixel of U beyond the accepted memory claims, risks F-A6 parity with canvas strokes, and only matches the
  oracle by copying its formula.
- **D. Raise RGB to ±2, or gate RGB on alpha:** this loosens the tolerance or skips pixels. Excluded by instruction
  and **not proposed**.

If D1 rejects the stored-unit reading, the honest result is this: unpremultiplied ±1 against the real formula is
incompatible with the accepted two-stage C4–C5 (§2), and B is not guaranteed either. The remaining choices are C, or
amending the contract, and both are owner/coordinator decisions.

## 6. Measurements needed (Codex)

- **M1 — worst pixel, Chromium `hard`:** x, y, ab, before, after, paint; old and new deviations; how many pixels
  exceed 1. This confirms 0 < ab < 255 and a stored-unit deviation < 1. If the stored-unit deviation is ≥ 1, **stop**:
  the hypothesis is wrong and C5 needs product investigation, with no tolerance change.
- **M2 — operand quantization per engine:** α_F (229 or 230) and the F′/P relation, read from the fill operand. This
  explains `alphaDev 1`.
- **M3 — readback rounding:** `reprMismatch` in both engines.
- **M4 — path consistency:** `interiorDiff = 0` between the operand compose and the real compose. A GPU↔CPU switch
  after a readback is possible [U].
- **M5 — remaining runs:** Firefox, plus the soft, pressure, plateau and rough rings. Only then F-A2 to F-A6.

## 7. Acceptance for this correction

- Same assertions and limits as before: status, mask, outside/opaque, alpha/rgb ≤ 1, r and changedInM > 50 000,
  clipUntouched, e > 500, rect budget. Plus `fillDev ≤ 1` and `reprMismatch == 0`.
- Both engines and all five rings pass, and the M1–M4 values are recorded in the Deploy evidence.
- No product, catalog or generated file is touched.
- No pass is claimed until Codex runs it.

## 8. Risks

| ID | Severity | Risk | Handling |
| --- | --- | --- | --- |
| P1 | Medium | D1 may judge the stored-unit reading to be a loosening. | Decide D1 explicitly. The old metric is reported alongside. |
| P2 | Low | The operand comes from the product's own compose (circular). | Independent `fillDev` against the material, plus F-A6. |
| P3 | Low/Med | Canvas path switch between the two composes. | `interiorDiff` diagnostic, M4. |
| P4 | Medium | Unmeasured rings or Firefox may fail for other reasons. | M5. Any non-pixel failure is a separate finding. |

## 9. Next action

1. **Coordinator:** decide D1 (stored premultiplied units for (iii), wording in §4).
2. **Codex:** apply the §4 edit to `check` and the F-A1 block, or assign it as a bounded edit. Run it first as a
   measurement (M1–M5) in Chromium and Firefox. It becomes the F-A1 gate only after D1.
3. If M1 shows a stored-unit deviation ≥ 1, return here with the worst-pixel record. No tolerance change.
