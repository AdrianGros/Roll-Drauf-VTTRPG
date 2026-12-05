// FV09 river mouth helper: pure geometry/color, no DOM, canvas or imports.
// Inputs are never mutated or stored.

const HEX = /^#[0-9a-fA-F]{6}$/;
const MAX_POINTS = 128;

const finite = (v) => typeof v === "number" && Number.isFinite(v);
const isObj = (v) => v !== null && typeof v === "object" && !Array.isArray(v);

function channels(hex) {
    return [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
}

// Sea color at absolute map point (x,y), matching the sea gradient
// createLinearGradient(0,0,0.25*w,h) with rounded 8-bit sRGB interpolation.
export function seaColorAt(doc, x, y) {
    if (!isObj(doc) || !isObj(doc.size) || !isObj(doc.sea)) return null;
    const { w, h } = doc.size;
    const { top, bottom } = doc.sea;
    if (!finite(w) || !finite(h) || w <= 0 || h <= 0 || !finite(x) || !finite(y)) return null;
    if (typeof top !== "string" || typeof bottom !== "string" || !HEX.test(top) || !HEX.test(bottom)) return null;
    const vx = 0.25 * w, vy = h;
    const denominator = vx * vx + vy * vy, projection = x * vx + y * vy;
    if (!finite(denominator) || !finite(projection)) return null;
    const t = Math.min(1, Math.max(0, projection / denominator));
    const a = channels(top), b = channels(bottom);
    return "#" + a.map((c, i) => Math.round(c + (b[i] - c) * t).toString(16).padStart(2, "0")).join("");
}

// Guarded local fade for a river item's chosen mouth endpoint.
// Returns {x0,y0,x1,y1,sea} (start of fade -> endpoint) or null when unavailable.
export function mouthFade(item, doc, casingExtra = 3) {
    if (!isObj(item) || item.material !== "river") return null;
    if (item.mouth !== "start" && item.mouth !== "end") return null;
    if (!finite(casingExtra) || casingExtra < 0) return null;
    const { x, y, width, points } = item;
    if (!finite(x) || !finite(y) || !finite(width) || width <= 0) return null;
    if (!Array.isArray(points) || points.length < 2 || points.length > MAX_POINTS) return null;
    for (const p of points) if (!isObj(p) || !finite(p.x) || !finite(p.y)) return null;

    // Absolute points ordered from the chosen endpoint inward.
    const abs = points.map((p) => ({ x: x + p.x, y: y + p.y }));
    if (item.mouth === "end") abs.reverse();
    const E = abs[0];
    let k = 1;
    while (k < abs.length && abs[k].x === E.x && abs[k].y === E.y) k++; // consecutive duplicates only
    if (k >= abs.length) return null;
    const D = abs[k];
    const len = Math.hypot(E.x - D.x, E.y - D.y);
    if (!finite(len) || len <= 0) return null;
    const ux = (E.x - D.x) / len, uy = (E.y - D.y) / len;

    const L0 = Math.min(6 * width, len / 2);
    const hw = (width + casingExtra) / 2;
    let g = -Infinity;
    for (let i = k; i < abs.length; i++) {
        g = Math.max(g, (abs[i].x - E.x) * ux + (abs[i].y - E.y) * uy + hw);
    }
    const s = Math.max(-L0, -len / 2 + hw, g);
    if (!finite(s) || -s < width) return null;

    const sea = seaColorAt(doc, E.x, E.y);
    if (sea === null) return null;
    return { x0: E.x + s * ux, y0: E.y + s * uy, x1: E.x, y1: E.y, sea };
}
