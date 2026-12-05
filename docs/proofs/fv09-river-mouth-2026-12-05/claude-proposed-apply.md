# FV09 river mouth into the two-colour sea: independent Apply proposal (Claude, 2026-12-05)

**Status: UNVERIFIED / PROPOSED. Awaiting root review. This is not an implementation and not a delivery.** I only read the scratch source and
ran no tests, browser, shell or git. Old draft §5.4/D9/Q4 (`DADM_APPLY_MAP_FORMAT_FV05_FV09_FV10_DRAFT_2026-11-30.md:114,348-360`) was never accepted.
I use it only as input. It is **not** owner approval. The owner-level basis is the build order: "river-to-sea treatment" (`VTT_PROTOTYPE_BUILD_ORDER_2026-12-03.md:17`).

## 1. Facts checked in code
- `pathShape` (`render.js:159-189`) **confirms the end-leg claim.** Uniform-curve branch: the last command is `quadraticCurveTo(P,P)` from `mid(prev,P)`, which is
  collinear, so the final half-leg is straight (2-point paths are straight end to end). Straight branch: the whole last leg is a `lineTo`. Mixed branch: `b` lies on
  `[p(n-2), mid]`, then `lineTo(last)`, so the stroke is straight from at most the midpoint. With repeated end points the trailing commands have zero length and the
  preceding bend ends at the last *distinct* leg's midpoint (`exit=p` when `next==p`). So the claim holds against the last distinct point D.
- **The start really is asymmetric.** The first quadratic leaves `p0` toward `p1` (control `p1`), and mixed `i===1` uses `entry=previous`. Nothing is straight there.
- Sea (`render.js:368-370`): `createLinearGradient(0,0,0.25w,h)` with stops `top→bottom`. Wave strokes come after it (16 % white). Paper/vignette are applied after all layers.
- `drawPath(ctx,item)` call sites: `render.js:451` (drawMap: composite, region, `renderExport` at scale, `snapshot.js` table/library/Atlas),
  `app.js:551` (new-path preview), `app.js:560` (polyline draft). `pathHit`/`pathBounds` do not draw and stay untouched.
- Join (`app.js:1329-1381`) copies `before` into `after` and reverses `theirs`. Revert deletes keys missing from `before`. Removing a style key in the same Undo
  step already has a precedent: `changePathAppearance` (`app.js:1614`) together with `liveEdit` snapshot `before` (`app.js:1632`).

## 2. Design (recommended: full `start|end`, single stroke, no clip, no offscreen)
**Data:** add optional `mouth: "start"|"end"` on paths, only allowed when `material === "river"`. When absent, `drawPath` runs today's code with no new branch,
so existing paths render byte-for-byte as before. Gate it behind the new token `path-mouth`, with the row `["path","mouth"]` in **both** `CAPABILITIES` registries
(`document.js:156`, `mapmaker_document.py:52`). The existing pre-decode `scanGatedKeys` (and the Python equivalent) then refuses an undeclared key before any decode.
Validators: `validatePath` (`document.js:664`) and the Python paths branch (`mapmaker_document.py:424`) both enforce the enum and the river-only rule. An invalid value
fails as an ordinary error and is never stripped. Writers: `document.js:826` emits `mouth`. Requires detection goes at `document.js:911` and `mapmaker_document.py:484`,
so a minimal version 2 is written only when a mouth exists. Old images do not know the token and refuse with `capability_unsupported`, leaving the file unchanged.

**Sea colour (projection, never stored):** `seaColorAt(doc,x,y)` gives `t = clamp((x·0.25w + y·h)/((0.25w)²+h²),0,1)` and a per-channel sRGB lerp of `doc.sea.top`
to `doc.sea.bottom`, rounded to 8 bit. This is the same parametrisation and interpolation that canvas uses for the `buildSea` gradient. It reads both values live from
`doc.sea`, so a sea edit (`app.js:2099-2101` already calls `invalidate(null)`) recolours every mouth. Wave strokes are deliberately left out (documented).

**Fade geometry (pure, testable `mouthFade(item, doc)` → `{x0,y0,x1,y1,sea}|null`):** E is the mouth point (absolute). D is the nearest distinct neighbour
(skipping duplicates). `u=(E−D)/|E−D|`, `len=|E−D|`, `hw=(width+extra)/2`, and `proj(q)=(q−E)·u` (≤0 inward). `L0=min(K·width, len/2)` with proposed K=6
(Deploy may fix it once, with a golden). **Guard:** `g = max(proj(p)+hw)` over every point except E's duplicates and D, combined with `proj(D)+hw`. The fade starts at
`s = max(−L0, g)`. If `−s < width`, then `null`: no blend, and the inspector shows "Mündung zu kurz oder Weg läuft zurück – keine Überblendung".
Every stroke pixel (curves stay inside their control hull, joins and caps inside ⊕ hw) of the other geometry then projects ≤ s, so it lies in the gradient's
material-coloured pad zone. **This is how the "unrelated segments" risk is closed without any clip.**
The same rule serves `start` (E=p0): the curved first leg only skews the isolines slightly at the mouth (cosmetic).

**Render:** when `mouthFade` is non-null, `drawPath` creates a linear gradient `T=E+s·u → E` for each pass: the casing gets `0: casing (incl. pathCasing(color)) → 1: sea`,
the inner stroke gets `0: color||inner → 1: sea`. It replaces only `strokeStyle` on the **same single `ctx.stroke(path)`** with the same `setLineDash`, width, caps
and node rounding. Consequences: dashes keep their gaps (no solid tail). Layer `globalAlpha` still applies once (no overlay, no double opacity). The gradient is vector
data in map space, so a 2× export stays sharp and nothing gets allocated. `pathBounds` does not change, so dirty-region rects stay correct, and absolute coordinates
make partial and full renders identical. Rejected options: a whole-path gradient (colours unrelated segments), a tail overlay (fills dash gaps, double alpha),
complementary clips (AA seam under opacity) and a local offscreen raster (blur and allocation risk).

**Signature:** `drawPath(ctx, item, doc = null)`. Without `doc`, or without `mouth`, the old code runs exactly. Pass `this.doc` at `render.js:451`, `app.js:551` and `app.js:560`.

**Edits / Undo:** the inspector gets a river-only select "Mündung ins Meer: keine/Anfang/Ende", routed through `changePathAppearance({mouth: v||null})`.
Add `"mouth"` to its key list at `app.js:1614`. A material change away from river deletes `item.mouth` in that same `changePathAppearance` call, before
`commitEdit`, giving one Undo step. Node edits keep the meaning "start/end". The draw tool does not set a mouth in v1.

**Join (`app.js:1352-1361`):**
- **Refused, with a toast:** the mouth sits at the joined endpoint (`own` at `mine`, or `other` at `theirs`), or both rivers carry a mouth.
- **Carried otherwise:** an own mouth keeps its label (with `mine=end` own start stays start, with `mine=start` own end stays end). The other path's far-end mouth
  becomes `mine==="end" ? "end" : "start"`.
- `after` sets or deletes `mouth` explicitly, and revert already restores the old state. Path style and `curve` stay those of the selected path, as today.

**End-only alternative (legitimate, not recommended here):** the guard makes `start` as cheap as `end`. If root rejects the curved-start skew, ship enum `"end"` only
with the visible hint "Mündung = letzter Punkt". Adding `start` later then needs a new token, because existing validators would reject the value.
**Reversal is not a workaround:** uniform curves are not reverse-symmetric, so reversing would change the shape.

## 3. Acceptance criteria and focused tests (prototype gate plus browser checks)
1. Data: JS and Py roundtrip of `mouth` start/end. `mouth` on road/trail/border or a bad value gets an error. Undeclared `mouth` gets `capability_inconsistent` before decode.
   A registry without `path-mouth` (old image) gets `capability_unsupported` and the file stays unchanged. A document without a mouth still writes version 1.
2. Old paths: pixel-identical golden renders for road/river, curve true/false, mixed `round`, dash, color, with no mouth.
3. Endpoint colour: the pixel at E on the inner line ≈ `seaColorAt(E)` (tolerance for AA/waves). The pixel at `T−width` equals the unmodified river colour. Endpoint
   near the top versus the bottom gives different colours. Editing `sea.top` changes the mouth with no path change. Mid-path pixels stay unchanged.
4. Hook path (an earlier leg crosses beyond E's projection): the earlier leg's pixels are unchanged, and the fade shrinks or is null with the hint.
5. Dashed river with a mouth: gap pixels stay background (no fill). Layer opacity 0.5: the mouth pixel equals `0.5·sea + 0.5·bg` (no double alpha).
6. 2× export: the mouth pixel colour matches 1× at the scaled position with no blur. A partial `renderRegion` over the mouth equals a full render.
7. Undo: changing material away from river removes `mouth`, and one Undo restores both. Join refusal and carry cases, plus their Undo.
8. Live: the Mapmaker inspector by its intended (map author/DM) role, then save/reload, then PNG, ZIP and table snapshot agree. Deployment evidence per AGENTS.md.

## 4. Open risks (honest)
- **Medium:** owner approval for "explicit manual mouth" (as opposed to water detection) was never captured. Old Q4 is unanswered. This proposal stays manual,
  per this task's scope. Root/owner should confirm it before Deploy rather than treat it as accepted.
- **Medium:** I did not read the Python pre-decode scan and assume it mirrors `scanGatedKeys` the way existing rows do. Deploy must verify that.
- Low: on a sharp bend just before the mouth, the outer halo can take ≤ hw/L of the fade (continuous colour). Waves and paper make the match approximate, not exact.
- Out of scope: relations, labels (pending label-arc/tracking work in the source is untouched), FV10.
