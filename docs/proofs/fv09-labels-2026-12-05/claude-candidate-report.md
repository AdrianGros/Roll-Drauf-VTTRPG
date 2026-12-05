# FV09 label geometry helper — Claude candidate (UNVERIFIED, NOT INTEGRATED, NO TESTS RUN)

Source contract: root ACCEPTED `docs/DADM_APPLY_FV09_LABELS_2026-12-05.md`. Only file: `vtt/static/mapmaker/js/label-layout.js` (new, pure ES module, no deps, no imports). Not executed in any engine; no tests, browser, lint or gauntlet run.

Exports:
- `labelLayoutMode({text,cursive=false})` → `{mode,reason}`. Order: missing `Intl.Segmenter` → run/`segmenter-unavailable`; RTL scripts or RLM/RLE/RLO/RLI/ALM → run/`rtl`; any code point outside Apply whitelist (Latin, Greek, Cyrillic, Armenian, Georgian, Han, Hiragana, Katakana, Hangul, Bopomofo, Common, Inherited) or other bidi controls (LRM/LRE/LRO/PDF/LRI/FSI/PDI) → run/`unsupported-script`; `cursive` → word/`cursive`; else glyph/null.
- `localLabelLayout({text,font,size,spacing,cursive,tracking,arc},ctx)` → frozen `{mode,reason,units,bounds}`; run → `units:[]`,`bounds:null`. Units `{text,x,y,angle(rad),box}`; box = unit's own `actualBoundingBox*` ink (finite fallback advance/2, 0.65×size) + halo `max(3,0.2×size)/2`, unrotated centered/middle. Bounds = AABB of rotated/translated unit boxes.
- `clearLabelLayoutCache()` (extra hook, not in contract; root may drop it).

Behaviour: gap τ = `tracking×size` when tracking is a finite number, else `spacing` (px, i.e. render.js `labelFont().spacing`); word mode τ=0. τ=0 and arc falsy → one whole shaped run (keeps fi). Else grapheme (glyph) or word (cursive, spaces included) segments via `Intl.Segmenter("de-DE")`, each measured standalone (advance = own `width`, no prefix widths). Exact Apply formulas for L, c_i (no trailing gap), R=L/Θ, φ, centre, angle=σφ; arc0 or L=0 → straight, no division by zero. Text passed through byte-for-byte; no uppercase. Measuring wraps save/try/finally restore, sets font/center/middle/`letterSpacing="0px"` when supported. Cache: Map, FIFO-bounded 256, key = mode, font, size, spacing, tracking presence+value, arc, text; cleared on `document.fonts` `loadingdone`. Cached layouts are deep-frozen and shared.

Residual issues (none judged a medium blocker to the contract):
1. Empty text returns glyph mode, `units:[]`, `bounds:{0,0,0,0}` (not null) — root must still union pin/symbol bounds; confirm it does not misread this as legacy.
2. Whitespace units yield tiny halo-only boxes around their centre; harmless for union, but hit tests may see small boxes inside gaps.
3. Cache key omits ctx identity (assumes metrics depend only on font string); `loadingdone` only fires in documents with `document.fonts` (not workers).
4. FIFO eviction, not LRU. `Intl.Segmenter("de-DE")` word segmentation locale fixed; grapheme results are locale-independent.
5. RTL script list is minimal (Hebrew, Arabic, Syriac, Thaana, NKo, Samaritan, Mandaic, Adlam); others still fall to run via `unsupported-script` (reason text differs only).
6. Unverified: real-font ink metrics, fallback-font behaviour, Firefox/Chromium parity, both-engine fi preservation, arc visuals.
