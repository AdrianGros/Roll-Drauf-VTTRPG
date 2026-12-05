# FV09 river-mouth helper candidate (Claude, 2026-12-05)

Status: UNVERIFIED candidate. No tests run, no shell/browser. NOT integrated (no imports, draw, inspector, format or Undo changes).
Source: root-accepted `docs/DADM_APPLY_FV09_RIVER_MOUTH_2026-12-05.md`. File: `vtt/static/mapmaker/js/river-mouth.js`.

Exports:
- `seaColorAt(doc,x,y)` -> lowercase `#rrggbb` or null. t = clamp01(dot((x,y),v)/|v|^2), v=(0.25*doc.size.w, doc.size.h),
  matching `render.js` `createLinearGradient(0,0,w*0.25,h)`; per-channel `Math.round` sRGB lerp of `doc.sea.top`->`bottom`.
- `mouthFade(item,doc,casingExtra=3)` -> `{x0,y0,x1,y1,sea}` or null. Absolute points = item.x/y + point offsets;
  E = chosen endpoint; only consecutive identical points after E skipped; D = next point; guard g over all
  points from D onward (incl. nonconsecutive revisits to E); s=max(-L0,-len/2+hw,g); null if -s<width.
  Start = E+s*u, end = E, sea = seaColorAt(E).

Validation: river material, mouth start|end, finite x/y/width>0, 2..128 finite points, finite casingExtra>=0,
valid doc size (>0) and sea hex. Any failure -> null. Inputs not mutated or stored.

Real residuals:
- Untested: no JS unit cases yet for gate cases, endpoint/top-bottom colors, return paths or duplicates.
- `casingExtra` 3 duplicates `PATH_MATERIALS.river.extra` in `path-style.js`; caller should pass it explicitly.
- Point limit 128 hard-coded here; it should match document.js `LIMITS.pathPoints` (not checked).
- Guard uses control points plus the derived half-leg. I did not check it against the real curve/node
  construction in `drawPath`, so it is unverified whether curved spans stay inside that bound.
- No gradient creation; root must build it from x0,y0->x1,y1 and substitute strokeStyle in each existing pass.
- Hex parsing accepts uppercase input, output is lowercase; sea fields rejected unless exactly `#rrggbb`.
