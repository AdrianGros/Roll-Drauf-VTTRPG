// FV09 local label geometry. Font/style choice stays in the shared renderer.
// Contract: docs/DADM_APPLY_FV09_LABELS_2026-12-05.md. Font/style selection and
// uppercase stay in render.js; this module only segments and measures the given
// text with the given font string. Root calls it only for active new layouts.

const SUPPORTED = /^[\p{Script_Extensions=Latin}\p{Script_Extensions=Greek}\p{Script_Extensions=Cyrillic}\p{Script_Extensions=Armenian}\p{Script_Extensions=Georgian}\p{Script_Extensions=Han}\p{Script_Extensions=Hiragana}\p{Script_Extensions=Katakana}\p{Script_Extensions=Hangul}\p{Script_Extensions=Bopomofo}\p{Script_Extensions=Common}\p{Script_Extensions=Inherited}]*$/u;
// RTL scripts and right-to-left marks/embeddings/overrides/isolates.
const RTL = /[\p{Script_Extensions=Hebrew}\p{Script_Extensions=Arabic}\p{Script_Extensions=Syriac}\p{Script_Extensions=Thaana}\p{Script_Extensions=Nko}\p{Script_Extensions=Samaritan}\p{Script_Extensions=Mandaic}\p{Script_Extensions=Adlam}\u061c\u200f\u202b\u202e\u2067]/u;
// Remaining bidi format controls are Common but unsafe to split: conservative run.
const BIDI_CONTROL = /[\u200e\u202a\u202c\u202d\u2066\u2068\u2069]/u;
const CACHE_LIMIT = 256;
const cache = new Map();

if (globalThis.document?.fonts?.addEventListener) {
    globalThis.document.fonts.addEventListener("loadingdone", () => cache.clear());
}

function segmenter(granularity) {
    return new Intl.Segmenter("de-DE", { granularity });
}

/** Layout mode for already-transformed label text. */
export function labelLayoutMode({ text, cursive = false }) {
    const s = String(text ?? "");
    if (typeof globalThis.Intl?.Segmenter !== "function") return { mode: "run", reason: "segmenter-unavailable" };
    if (RTL.test(s)) return { mode: "run", reason: "rtl" };
    if (BIDI_CONTROL.test(s) || !SUPPORTED.test(s)) return { mode: "run", reason: "unsupported-script" };
    if (cursive) return { mode: "word", reason: "cursive" };
    return { mode: "glyph", reason: null };
}

function finite(v, fallback) {
    return Number.isFinite(v) ? v : fallback;
}

// Measure each independently drawn unit: own advance plus own ink box (+ halo).
function measureUnits(ctx, font, size, parts) {
    const halo = Math.max(3, 0.2 * size) / 2;
    const out = [];
    ctx.save();
    try {
        ctx.font = font;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        if ("letterSpacing" in ctx) ctx.letterSpacing = "0px";
        for (const text of parts) {
            const m = ctx.measureText(text);
            const advance = Math.max(0, finite(m.width, 0));
            const left = finite(m.actualBoundingBoxLeft, advance / 2);
            const right = finite(m.actualBoundingBoxRight, advance / 2);
            const ascent = finite(m.actualBoundingBoxAscent, size * 0.65);
            const descent = finite(m.actualBoundingBoxDescent, size * 0.65);
            out.push({
                text, advance,
                box: { x: -left - halo, y: -ascent - halo,
                    w: Math.max(0, left + right) + 2 * halo, h: Math.max(0, ascent + descent) + 2 * halo },
            });
        }
    } finally {
        ctx.restore();
    }
    return out;
}

function unionBounds(units) {
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const u of units) {
        const cos = Math.cos(u.angle), sin = Math.sin(u.angle);
        const { x, y, w, h } = u.box;
        for (const [px, py] of [[x, y], [x + w, y], [x, y + h], [x + w, y + h]]) {
            const tx = u.x + px * cos - py * sin;
            const ty = u.y + px * sin + py * cos;
            if (tx < x0) x0 = tx; if (tx > x1) x1 = tx;
            if (ty < y0) y0 = ty; if (ty > y1) y1 = ty;
        }
    }
    return Object.freeze({ x: x0, y: y0, w: x1 - x0, h: y1 - y0 });
}

function freezeLayout(mode, reason, units, bounds) {
    const frozen = units.map((u) => Object.freeze({
        text: u.text, x: u.x, y: u.y, angle: u.angle, box: Object.freeze({ ...u.box }),
    }));
    return Object.freeze({ mode, reason, units: Object.freeze(frozen), bounds });
}

/**
 * Local (unrotated item, centered at 0,0) layout of an active new-layout label.
 * spacing: canonical style spacing in px (render.js labelFont().spacing).
 * tracking: explicit em value (finite number) or absent (undefined/null).
 * arc: integer degrees; 0/absent = straight. Returned objects are frozen.
 */
export function localLabelLayout({ text, font, size, spacing, cursive = false, tracking, arc }, ctx) {
    const s = String(text ?? "");
    const { mode, reason } = labelLayoutMode({ text: s, cursive });
    if (mode === "run") return freezeLayout(mode, reason, [], null);
    const sz = Math.max(0, finite(Number(size), 0));
    const hasTracking = typeof tracking === "number" && Number.isFinite(tracking);
    const arcDeg = finite(Number(arc), 0) || 0;
    const style = finite(Number(spacing), 0);
    const key = JSON.stringify([mode, font, sz, style, hasTracking, hasTracking ? tracking : null, arcDeg, s]);
    const hit = cache.get(key);
    if (hit) return hit;

    const gap = mode === "word" ? 0 : (hasTracking ? tracking * sz : style);
    let parts;
    if (s === "") parts = [];
    else if (gap === 0 && !arcDeg) parts = [s]; // one shaped run: keeps ligatures/kerning
    else parts = Array.from(segmenter(mode === "word" ? "word" : "grapheme").segment(s), (x) => x.segment);

    const measured = measureUnits(ctx, font, sz, parts);
    const n = measured.length;
    const total = measured.reduce((a, m) => a + m.advance, 0) + Math.max(0, n - 1) * gap;
    const theta = (Math.abs(arcDeg) * Math.PI) / 180;
    const sigma = Math.sign(arcDeg);
    const curved = theta > 0 && total > 0;
    const radius = curved ? total / theta : 0;
    let before = 0;
    const units = measured.map((m, i) => {
        const c = before + i * gap + m.advance / 2 - total / 2;
        before += m.advance;
        if (!curved) return { text: m.text, x: c, y: 0, angle: 0, box: m.box };
        const phi = c / radius;
        return { text: m.text, x: radius * Math.sin(phi), y: sigma * radius * (1 - Math.cos(phi)),
            angle: sigma * phi, box: m.box };
    });
    const bounds = units.length ? unionBounds(units) : Object.freeze({ x: 0, y: 0, w: 0, h: 0 });
    const layout = freezeLayout(mode, reason, units, bounds);
    if (cache.size >= CACHE_LIMIT) cache.delete(cache.keys().next().value);
    cache.set(key, layout);
    return layout;
}

/** Test/integration hook: drop cached metrics (e.g. after font faces change). */
export function clearLabelLayoutCache() {
    cache.clear();
}
