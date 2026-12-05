globalThis.VTTUi ||= (source,parameters={}) => globalThis.VTTI18n?.literal(source,parameters) ?? source.replace(/\{([a-zA-Z0-9_]+)\}/g,(m,k)=>Object.prototype.hasOwnProperty.call(parameters,k)?String(parameters[k]):m);
globalThis.VTTUiHTML ||= source => globalThis.VTTUi(source).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
// Document model, limits and import validation for the rd-mapmaker v1 format.
import { sha256Hex } from "./sha256.js";
import { PATH_MATERIALS, PATH_STYLE, pathStyleFields, usesPathStyle } from "./path-style.js";
import { PLACE_RELATION_LIMIT, placeLabels } from "./path-places.js";
import { encodeRasterPng } from "./raster-png.js";

export const FORMAT = "rd-mapmaker";
export const VERSION = 1;

export const LIMITS = Object.freeze({
    fileBytes: 50 * 1024 * 1024,
    minSide: 256,
    maxSide: 4096,
    layers: 32,
    rasterLayers: 8,
    items: 2000,
    tiles: 65536,
    tileGrid: [8, 256],
    tilePalette: 256,
    rasterArea: 32000000,
    title: 80,
    layerName: 40,
    labelText: 80,
    lore: 500,
    stampSize: [4, 512],
    labelSize: [8, 200],
    rotation: 360,
    pathPoints: 128,
    pathName: 80,
    // Project-bound own PNG images (vtt/mapmaker_document.py MAX_CUSTOM_*).
    customAssets: 32,
    customAssetBytes: 4 * 1024 * 1024,
    customAssetTotalBytes: 12 * 1024 * 1024,
    customAssetSide: 2048,
    customAssetPixels: 8000000,
    assetLabel: 80,
    assetSource: 200,
    assetLicense: 120,
});

export const LAYER_KINDS = ["raster", "paths", "stamps", "labels", "tiles"];
export const ASSET_STYLES = ["pixel", "painted", "ink", "other"];
export const ASSET_PERSPECTIVES = ["top", "side", "isometric", "other"];
/** Shipped label families only (see snapshot.js FONT_FACES); the style keeps size, spacing and case. */
export const LABEL_FAMILIES = ["cinzel", "badscript", "literata"];
export const CUSTOM_ASSET_RE = /^custom:[0-9a-f]{64}$/;

/** Content-addressed identity of an own PNG image. */
export function customAssetId(bytes) {
    return `custom:${sha256Hex(bytes)}`;
}

export function isCustomAsset(id) {
    return typeof id === "string" && CUSTOM_ASSET_RE.test(id);
}

/** Every asset id a runtime or serialized document actually shows (stamps, place symbols, tiles). */
export function referencedAssetIds(doc) {
    const ids = new Set();
    for (const layer of doc.layers || []) {
        for (const item of layer.items || []) {
            if (item.asset) ids.add(item.asset);
            if (item.symbol && item.symbol.asset) ids.add(item.symbol.asset);
        }
        if (layer.cells instanceof Map) for (const value of layer.cells.values()) ids.add(tileAsset(value));
        else for (const asset of layer.palette || []) ids.add(asset);
    }
    return ids;
}

// ---- native tile transforms (token "tile-transform") ----------------------
// Runtime cell value: the plain asset id for t=0, otherwise `asset#t`. `#` is
// outside ASSET_RE, so the base id is unambiguous. t is 1..7: t&3 = clockwise
// quarter-turns, t&4 = horizontal mirror applied before the rotation.
export const TILE_TRANSFORM = "tile-transform";
const TILE_SEP = "#";

/** Runtime cell value → {asset, t}. Values without a valid suffix are untransformed. */
export function tileRef(value) {
    if (typeof value !== "string") return { asset: value, t: 0 };
    const at = value.indexOf(TILE_SEP);
    if (at < 0) return { asset: value, t: 0 };
    const t = Number(value.slice(at + 1));
    return { asset: value.slice(0, at), t: Number.isInteger(t) && t >= 1 && t <= 7 ? t : 0 };
}

/** Inverse of tileRef: legacy plain string for t=0. */
export function tileValue(asset, t = 0) {
    const turn = t & 7;
    return turn ? `${asset}${TILE_SEP}${turn}` : asset;
}

/** Base asset id of a runtime cell value (grouping, credits, images, lookups). */
export function tileAsset(value) {
    return tileRef(value).asset;
}

/**
 * Compose a world-axis operation onto t. "cw": r+1; "flipH": r=-r, f^=1;
 * "flipV": r=2-r, f^=1 (all mod 4). Coordinates never change.
 */
export function composeTileTransform(t, op) {
    let r = t & 3;
    let f = (t >> 2) & 1;
    if (op === "cw") r = (r + 1) & 3;
    else if (op === "ccw") r = (r + 3) & 3;
    else if (op === "flipH") { r = (4 - r) & 3; f ^= 1; }
    else if (op === "flipV") { r = (6 - r) & 3; f ^= 1; }
    else throw new Error("unknown tile transform");
    return r | (f << 2);
}
export const TILE_GRID_DEFAULT = 32;
export const LABEL_STYLES = {
    realm: { name: globalThis.VTTUi("Reich"), size: 72 },
    region: { name: globalThis.VTTUi("Region"), size: 40 },
    city: { name: globalThis.VTTUi("Stadt"), size: 40 },
    town: { name: globalThis.VTTUi("Ort"), size: 30 },
    water: { name: globalThis.VTTUi("Gewässer"), size: 34 },
    feature: { name: globalThis.VTTUi("Landmarke"), size: 28 },
};
export const PLACE_KINDS = {
    city: "Stadt",
    town: "Dorf",
    castle: "Burg",
    harbor: "Hafen",
    ruin: "Ruine",
    landmark: "Landmarke",
};

const ID_RE = /^[A-Za-z0-9_-]{1,40}$/;
const COLOR_RE = /^#[0-9a-fA-F]{6}$/;
const ASSET_RE = /^(?:(?:builtin|kenney|kma|color):[a-z0-9_-]{1,40}|custom:[0-9a-f]{64})$/;
const PNG_PREFIX = "data:image/png;base64,";
const PNG_SIGNATURE = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];
// Control characters except tab and newline (lore may contain line breaks).
const CONTROL_RE = /[\u0000-\u0008\u000b-\u001f\u007f]/g;

/**
 * Refused document. `reason` (typed, internal) and `tokens` classify gate refusals;
 * every existing check keeps reason "invalid" and its existing message.
 */
export class ValidationError extends Error {
    constructor(message, reason = "invalid", tokens = []) {
        super(message);
        this.reason = reason;
        this.tokens = Object.freeze([...tokens]);
    }
}

// ---- capability gate (vtt/mapmaker_document.py CAPABILITIES) -------------
// The production registry lists only fully implemented tokens and is
// immutable; nothing in a document, request or storage can extend it. Each
// token maps to its gated [scope, key] rows. Writers emit version 1 unless a
// token's field is actually used. Tests may pass an internal probe registry.
export const CAPABILITIES = Object.freeze({
    "path-mouth": Object.freeze([Object.freeze(["path", "mouth"])]),
    "path-places": Object.freeze([Object.freeze(["path", "places"])]),
    "label-arc": Object.freeze([Object.freeze(["label", "arc"])]),
    "label-tracking": Object.freeze([Object.freeze(["label", "tracking"])]),
    "path-nodes": Object.freeze([Object.freeze(["point", "round"])]),
    "tile-transform": Object.freeze([Object.freeze(["tiles", "transforms"])]),
    "path-style": Object.freeze([["path", "dash"], ["path", "color"], ["path", "material", "trail"], ["path", "material", "border"]].map(Object.freeze)),
});
const MAX_REQUIRES = 16;
const TOKEN_RE = /^[a-z][a-z0-9-]{0,31}$/;
const PROBE_SCOPES = ["label", "asset", "tiles", "path", "point"];
export const NEWER_REASONS = Object.freeze(["version_unsupported", "capability_unsupported"]);

/** Display form of grammar-checked tokens: sorted, first three, then "+N". */
export function tokenSummary(tokens) {
    const list = [...tokens].sort();
    return list.slice(0, 3).join(", ") + (list.length > 3 ? ` +${list.length - 3}` : "");
}

function failGate(reason, message, tokens = []) {
    throw new ValidationError(message, reason, tokens);
}

/**
 * Bounded header gate, run before every other check and before any decode.
 * Reads only `format`, `version` and `requires` (at most 16 short tokens).
 * Returns {version, requires} or throws ValidationError with a typed reason.
 */
export function checkCapabilities(raw, registry = CAPABILITIES) {
    if (!isPlainObject(raw)) failGate("format_invalid", "Die Datei enthält kein Kartenobjekt.");
    if (raw.format !== FORMAT) failGate("format_invalid", "Keine Roll-Drauf-Kartendatei (format fehlt oder falsch).");
    const version = raw.version;
    const versionText = () => `Nicht unterstützte Version ${String(version).slice(0, 10)}.`;
    if (!Number.isInteger(version) || version < 1) failGate("format_invalid", versionText());
    if (version > 2) failGate("version_unsupported", versionText());
    if (version === 1) {
        if (Object.hasOwn(raw, "requires")) failGate("capability_inconsistent", globalThis.VTTUi("Die Karte ist widersprüchlich: Angaben einer neueren Version fehlen oder passen nicht zur Versionsnummer."));
        return { version: 1, requires: [] };
    }
    const requires = raw.requires;
    const invalid = () => failGate("requires_invalid", globalThis.VTTUi("Die Funktionsliste („requires“) der Karte ist ungültig."));
    if (!Array.isArray(requires) || requires.length < 1 || requires.length > MAX_REQUIRES) invalid();
    for (let i = 0; i < requires.length; i += 1) {
        const token = requires[i];
        if (typeof token !== "string" || token.length > 32 || !TOKEN_RE.test(token)) invalid();
        if (i > 0 && !(requires[i - 1] < token)) invalid();
    }
    const unknown = requires.filter((token) => !Object.hasOwn(registry, token));
    if (unknown.length) {
        failGate("capability_unsupported", globalThis.VTTUi("Diese Karte nutzt Funktionen einer neueren Kartenwerkstatt ({tokens}). Sie wurde nicht geöffnet und bleibt unverändert gespeichert.", { tokens: tokenSummary(unknown) }), unknown);
    }
    return { version: 2, requires: [...requires] };
}

/** Gated-key check (before any decode): undeclared gated key → inconsistent, never stripped. */
function scanGatedKeys(raw, declared, registry) {
    const rows = [];
    for (const [token, entries] of Object.entries(registry)) {
        for (const row of entries) {
            if (![2, 3].includes(row.length) || !PROBE_SCOPES.includes(row[0])) throw new Error("unsupported probe scope or row");
            if (!declared.includes(token)) rows.push(row);
        }
    }
    if (!rows.length) return;
    const check = (container, scope) => {
        for (const row of rows) {
            const [rowScope, key, value] = row;
            if (rowScope === scope && Object.hasOwn(container, key) && (row.length === 2 || container[key] === value)) {
                failGate("capability_inconsistent", globalThis.VTTUi("Die Karte ist widersprüchlich: Angaben einer neueren Version fehlen oder passen nicht zur Versionsnummer."));
            }
        }
    };
    if (Array.isArray(raw.layers)) {
        for (const [kind, scope] of [["labels", "label"], ["paths", "path"]]) {
            let budget = LIMITS.items;
            for (const layer of raw.layers.slice(0, LIMITS.layers)) {
                if (!isPlainObject(layer) || layer.kind !== kind || !Array.isArray(layer.items)) continue;
                for (const item of layer.items.slice(0, budget)) {
                    if (!isPlainObject(item)) continue;
                    check(item, scope);
                    if (kind === "paths" && Array.isArray(item.points)) {
                        for (const point of item.points.slice(0, LIMITS.pathPoints)) if (isPlainObject(point)) check(point, "point");
                    }
                }
                budget -= Math.min(budget, layer.items.length);
            }
        }
        for (const layer of raw.layers.slice(0, LIMITS.layers)) {
            if (isPlainObject(layer) && layer.kind === "tiles") check(layer, "tiles");
        }
    }
    if (Array.isArray(raw.assets)) {
        for (const entry of raw.assets.slice(0, LIMITS.customAssets)) if (isPlainObject(entry)) check(entry, "asset");
    }
}

let idCounter = 0;
export function newId(prefix, taken) {
    let id;
    do {
        idCounter += 1;
        id = `${prefix}${Date.now().toString(36).slice(-4)}${idCounter.toString(36)}`;
    } while (taken && taken.has(id));
    return id;
}

export function collectIds(doc) {
    const ids = new Set();
    for (const layer of doc.layers) {
        ids.add(layer.id);
        for (const item of layer.items || []) ids.add(item.id);
    }
    return ids;
}

export function cleanText(value, max) {
    return String(value ?? "").replace(CONTROL_RE, "").trim().slice(0, max);
}

export function clamp(value, min, max) {
    return Math.min(max, Math.max(min, value));
}

export function createLayer(kind, name, size, taken) {
    const layer = {
        id: newId(({ raster: "r", paths: "w", stamps: "s", labels: "t", tiles: "k" })[kind], taken),
        name,
        kind,
        visible: true,
        opacity: 1,
        effects: { coast: false },
        items: kind === "raster" || kind === "tiles" ? undefined : [],
        canvas: null,
        rev: 0,
    };
    if (kind === "raster") layer.canvas = createCanvas(size.w, size.h);
    if (kind === "tiles") Object.assign(layer, { grid: { size: TILE_GRID_DEFAULT }, cells: new Map() });
    return layer;
}

// ---- tile layers -----------------------------------------------------------
// Runtime cells: Map(cellKey → asset id). The key packs column and row; the
// grid never exceeds 4096 / 8 = 512 cells per side.

export function cellKey(col, row) {
    return row * 1024 + col;
}

export function cellOf(key) {
    return { col: key % 1024, row: Math.floor(key / 1024) };
}

export function tileGridSize(doc, size) {
    return { cols: Math.ceil(doc.size.w / size), rows: Math.ceil(doc.size.h / size) };
}

export function countTiles(doc) {
    return doc.layers.reduce((sum, layer) => sum + (layer.kind === "tiles" ? layer.cells.size : 0), 0);
}

export function createCanvas(w, h) {
    const canvas = document.createElement("canvas");
    canvas.width = w;
    canvas.height = h;
    return canvas;
}

export function countLayers(doc, kind) {
    return doc.layers.filter((layer) => layer.kind === kind).length;
}

export function countItems(doc) {
    return doc.layers.reduce((sum, layer) => sum + (layer.items ? layer.items.length : 0), 0);
}

export function findItem(doc, itemId) {
    for (const layer of doc.layers) {
        if (!layer.items) continue;
        const index = layer.items.findIndex((item) => item.id === itemId);
        if (index >= 0) return { layer, item: layer.items[index], index };
    }
    return null;
}

// ---- PNG helpers ---------------------------------------------------------

export function base64ToBytes(b64) {
    const binary = atob(b64);
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i += 1) bytes[i] = binary.charCodeAt(i);
    return bytes;
}

export function pngDimensions(bytes) {
    if (!(bytes instanceof Uint8Array) || bytes.length < 33) return null;
    for (let i = 0; i < PNG_SIGNATURE.length; i += 1) {
        if (bytes[i] !== PNG_SIGNATURE[i]) return null;
    }
    const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    const chunkLength = view.getUint32(8);
    const chunkType = String.fromCharCode(bytes[12], bytes[13], bytes[14], bytes[15]);
    if (chunkLength !== 13 || chunkType !== "IHDR") return null;
    return { w: view.getUint32(16), h: view.getUint32(20) };
}

// ---- validation ----------------------------------------------------------

function fail(message) {
    throw new ValidationError(message);
}

function isPlainObject(value) {
    return value !== null && typeof value === "object" && !Array.isArray(value);
}

function num(value, min, max, label) {
    if (typeof value !== "number" || !Number.isFinite(value) || value < min || value > max) {
        fail(`${label}: Zahl zwischen ${min} und ${max} erwartet.`);
    }
    return value;
}

function bool(value, fallback) {
    if (value === undefined) return fallback;
    if (typeof value !== "boolean") fail("Ja/Nein-Wert erwartet.");
    return value;
}

function color(value, label) {
    if (typeof value !== "string" || !COLOR_RE.test(value)) fail(`${label}: Farbe im Format #rrggbb erwartet.`);
    return value.toLowerCase();
}

function id(value, ids) {
    if (typeof value !== "string" || !ID_RE.test(value)) fail("Ungültige Kennung in der Datei.");
    if (ids.has(value)) fail(`Kennung „${value}“ ist doppelt vergeben.`);
    ids.add(value);
    return value;
}

/**
 * Validate an untrusted parsed document. Returns a fresh normalized object
 * whose raster layers carry `pngBytes` (Uint8Array) instead of data URLs.
 * Throws ValidationError; never mutates the current document.
 *
 * `rasterSource` lets autosave pass already-binary PNG data
 * (layer.pngBytes as ArrayBuffer/Uint8Array) instead of a data URL.
 */
export function validateDocument(raw, { knownAssets: catalog, rasterSource = "dataurl", registry = CAPABILITIES }) {
    // Gate first: a refusal here never decodes, hashes or walks layer content.
    const gate = checkCapabilities(raw, registry);
    scanGatedKeys(raw, gate.requires, registry);

    if (!isPlainObject(raw.size)) fail("Kartengröße fehlt.");
    const w = raw.size.w;
    const h = raw.size.h;
    for (const side of [w, h]) {
        if (!Number.isInteger(side) || side < LIMITS.minSide || side > LIMITS.maxSide) {
            fail(`Kartengröße muss zwischen ${LIMITS.minSide} und ${LIMITS.maxSide} Pixeln liegen.`);
        }
    }

    const metaIn = isPlainObject(raw.meta) ? raw.meta : {};
    const meta = {
        title: cleanText(metaIn.title, LIMITS.title) || globalThis.VTTUi("Unbenannte Karte"),
        seed: Number.isInteger(metaIn.seed) ? metaIn.seed : 0,
        created: cleanText(metaIn.created, 40),
        modified: cleanText(metaIn.modified, 40),
        showTitle: bool(metaIn.showTitle, false),
    };

    const seaIn = isPlainObject(raw.sea) ? raw.sea : {};
    const sea = {
        top: seaIn.top === undefined ? "#2f5d6e" : color(seaIn.top, "Meeresfarbe"),
        bottom: seaIn.bottom === undefined ? "#7fa9a8" : color(seaIn.bottom, "Meeresfarbe"),
    };

    if (!Array.isArray(raw.layers) || raw.layers.length < 1) fail("Die Karte hat keine Ebenen.");
    if (raw.layers.length > LIMITS.layers) fail(`Höchstens ${LIMITS.layers} Ebenen erlaubt.`);

    const assets = validateAssets(raw.assets, rasterSource);
    const knownAssets = assetLookup(catalog, assets);
    const ids = new Set();
    let rasterCount = 0;
    let itemCount = 0;
    let tileCount = 0;
    const layers = raw.layers.map((layerIn, index) => {
        if (!isPlainObject(layerIn)) fail(`Ebene ${index + 1} ist ungültig.`);
        if (!LAYER_KINDS.includes(layerIn.kind)) fail(`Ebene ${index + 1}: unbekannte Art.`);
        const layer = {
            id: id(layerIn.id, ids),
            name: cleanText(layerIn.name, LIMITS.layerName) || `Ebene ${index + 1}`,
            kind: layerIn.kind,
            visible: bool(layerIn.visible, true),
            opacity: layerIn.opacity === undefined ? 1 : num(layerIn.opacity, 0, 1, "Deckkraft"),
            effects: { coast: false },
        };
        if (layer.kind === "raster") {
            rasterCount += 1;
            if (rasterCount > LIMITS.rasterLayers) fail(`Höchstens ${LIMITS.rasterLayers} Malebenen erlaubt.`);
            if ((rasterCount * w * h) > LIMITS.rasterArea) fail("Die Malebenen sind zusammen zu groß.");
            layer.effects.coast = isPlainObject(layerIn.effects) ? bool(layerIn.effects.coast, false) : false;
            if (isPlainObject(layerIn.effects) && Object.hasOwn(layerIn.effects, 'coastColor')) layer.effects.coastColor = color(layerIn.effects.coastColor, 'Konturfarbe');
            if (isPlainObject(layerIn.effects) && Object.hasOwn(layerIn.effects, 'coastWidth')) layer.effects.coastWidth = num(layerIn.effects.coastWidth, 0, 16, 'Konturbreite');
            layer.pngBytes = rasterBytes(layerIn, rasterSource, w, h);
            return layer;
        }
        if (layer.kind === "tiles") {
            const tiles = validateTiles(layerIn, knownAssets, w, h, layer.name, gate.requires);
            tileCount += tiles.cells.size;
            if (tileCount > LIMITS.tiles) fail(`Höchstens ${LIMITS.tiles} Kacheln pro Karte erlaubt.`);
            return Object.assign(layer, tiles);
        }
        if (!Array.isArray(layerIn.items)) fail(`Ebene „${layer.name}“: Elementliste fehlt.`);
        itemCount += layerIn.items.length;
        if (itemCount > LIMITS.items) fail(`Höchstens ${LIMITS.items} Kartenelemente erlaubt.`);
        layer.items = layerIn.items.map((itemIn) => (layer.kind === "stamps"
            ? validateStamp(itemIn, ids, knownAssets, w, h)
            : layer.kind === "paths" ? validatePath(itemIn, ids, w, h, gate.requires)
                : validateLabel(itemIn, ids, knownAssets, w, h, gate.requires)));
        return layer;
    });

    const targets = new Set(placeLabels({layers}).map(item=>item.id));
    for (const layer of layers) if (layer.kind === "paths") for (const item of layer.items) {
        if (item.places?.some(id=>!targets.has(id))) fail("Ein verknüpfter Ort fehlt in dieser Karte.");
    }
    return { meta, size: { w, h }, sea, layers, assets };
}

/**
 * Catalog ids resolve against the loaded palette; own images only against this
 * document's embedded list, never against images another document registered.
 */
function assetLookup(catalog, assets) {
    const own = new Map(assets.map((asset) => [asset.id, { w: asset.width, h: asset.height }]));
    return {
        has: (id) => (CUSTOM_ASSET_RE.test(id) ? own.has(id) : catalog.has(id)),
        get: (id) => (CUSTOM_ASSET_RE.test(id) ? own.get(id) : typeof catalog.get === "function" ? catalog.get(id) : null),
    };
}

function choice(value, allowed, fallback, label) {
    if (value === undefined || value === null) return fallback;
    if (typeof value !== "string" || !allowed.includes(value)) fail(`${label}: unbekannter Wert.`);
    return value;
}

function assetBytes(entry, source) {
    if (source === "binary") {
        const data = entry.pngBytes;
        if (data instanceof Uint8Array) return data;
        if (data instanceof ArrayBuffer) return new Uint8Array(data);
        fail("Eigenes Bild ohne Bilddaten.");
    }
    const png = entry.png;
    if (typeof png !== "string" || !png.startsWith(PNG_PREFIX)) fail("Eigene Bilder müssen eingebettete PNG-Daten enthalten (keine Links oder SVG).");
    if (png.length > PNG_PREFIX.length + Math.ceil(LIMITS.customAssetBytes / 3) * 4) fail("Ein eigenes Bild ist größer als 4 MiB.");
    const b64 = png.slice(PNG_PREFIX.length);
    if (!/^[A-Za-z0-9+/]*={0,2}$/.test(b64)) fail("Beschädigtes eigenes Bild.");
    try {
        return base64ToBytes(b64);
    } catch (_error) {
        return fail("Beschädigtes eigenes Bild.");
    }
}

/** Own PNG images: bounded count, bytes, sides and pixels; id = SHA-256 of the bytes. */
export function validateAssets(list, source = "dataurl") {
    if (list === undefined || list === null) return [];
    if (!Array.isArray(list)) fail("Eigene Bilder: Liste erwartet.");
    if (list.length > LIMITS.customAssets) fail(`Höchstens ${LIMITS.customAssets} eigene Bilder pro Karte erlaubt.`);
    const seen = new Set();
    let total = 0;
    let pixels = 0;
    return list.map((entry) => {
        if (!isPlainObject(entry)) fail("Ungültiges eigenes Bild.");
        const { width, height } = entry;
        for (const side of [width, height]) {
            if (!Number.isInteger(side) || side < 1 || side > LIMITS.customAssetSide) fail(`Eigene Bilder dürfen höchstens ${LIMITS.customAssetSide} Pixel je Seite haben.`);
        }
        pixels += width * height;
        if (pixels > LIMITS.customAssetPixels) fail("Eigene Bilder haben zusammen mehr als 8 Millionen Pixel.");
        const bytes = assetBytes(entry, source);
        if (bytes.length > LIMITS.customAssetBytes) fail("Ein eigenes Bild ist größer als 4 MiB.");
        total += bytes.length;
        if (total > LIMITS.customAssetTotalBytes) fail("Eigene Bilder sind zusammen größer als 12 MiB.");
        const dims = pngDimensions(bytes);
        if (!dims || dims.w !== width || dims.h !== height) fail("Eigenes Bild ist kein PNG der angegebenen Größe.");
        const id = customAssetId(bytes);
        if (entry.id !== id || seen.has(id)) fail("Kennung eines eigenen Bilds passt nicht zu seinen Bilddaten oder ist doppelt.");
        seen.add(id);
        return {
            id,
            label: optionalText(entry.label, LIMITS.assetLabel) || "Eigenes Bild",
            width,
            height,
            style: choice(entry.style, ASSET_STYLES, "other", "Bildstil"),
            perspective: choice(entry.perspective, ASSET_PERSPECTIVES, "top", "Perspektive"),
            source: optionalText(entry.source, LIMITS.assetSource),
            license: optionalText(entry.license, LIMITS.assetLicense),
            bytes,
        };
    });
}

function optionalText(value, max) {
    if (value !== undefined && value !== null && typeof value !== "string") fail("Text erwartet.");
    return cleanText(value, max);
}

function rasterBytes(layerIn, source, w, h) {
    let bytes;
    if (source === "binary") {
        const data = layerIn.pngBytes;
        if (data instanceof Uint8Array) bytes = data;
        else if (data instanceof ArrayBuffer) bytes = new Uint8Array(data);
        else fail("Malebene ohne Bilddaten.");
    } else {
        const png = layerIn.png;
        if (typeof png !== "string" || !png.startsWith(PNG_PREFIX)) {
            fail("Malebenen müssen eingebettete PNG-Daten enthalten (keine externen Bilder).");
        }
        const b64 = png.slice(PNG_PREFIX.length);
        if (!/^[A-Za-z0-9+/]*={0,2}$/.test(b64)) fail("Beschädigte PNG-Daten.");
        try {
            bytes = base64ToBytes(b64);
        } catch (_error) {
            fail("Beschädigte PNG-Daten.");
        }
    }
    const dims = pngDimensions(bytes);
    if (!dims) fail("Malebene ist kein gültiges PNG.");
    if (dims.w !== w || dims.h !== h) fail(`Malebene hat ${dims.w}×${dims.h} statt ${w}×${h} Pixel.`);
    return bytes;
}

/**
 * Tile layer: {grid: {size}, palette: [asset ids], cells: [col, row, paletteIndex, …],
 * transforms?: [col, row, t, …]} (token "tile-transform"; occupied cells only, t 1..7).
 */
function validateTiles(layerIn, knownAssets, w, h, name, declared = []) {
    const size = isPlainObject(layerIn.grid) ? layerIn.grid.size : undefined;
    if (!Number.isInteger(size) || size < LIMITS.tileGrid[0] || size > LIMITS.tileGrid[1]) {
        fail(`Kachelebene „${name}“: Kachelgröße muss zwischen ${LIMITS.tileGrid[0]} und ${LIMITS.tileGrid[1]} Pixeln liegen.`);
    }
    const palette = layerIn.palette;
    if (!Array.isArray(palette) || palette.length > LIMITS.tilePalette) fail(`Kachelebene „${name}“: ungültige Kachelliste.`);
    if (new Set(palette).size !== palette.length) fail(`Kachelebene „${name}“: Kachel doppelt aufgeführt.`);
    for (const asset of palette) {
        if (typeof asset !== "string" || !ASSET_RE.test(asset) || !knownAssets.has(asset)) {
            fail(`Unbekannte Kachel „${String(asset).slice(0, 60)}“ – das Paket ist nicht geladen oder passt nicht.`);
        }
    }
    const flat = layerIn.cells;
    if (!Array.isArray(flat) || flat.length % 3 !== 0 || flat.length / 3 > LIMITS.tiles) fail(`Kachelebene „${name}“: ungültige Zellen.`);
    const cols = Math.ceil(w / size);
    const rows = Math.ceil(h / size);
    const cells = new Map();
    for (let i = 0; i < flat.length; i += 3) {
        const [col, row, index] = [flat[i], flat[i + 1], flat[i + 2]];
        if (![col, row, index].every(Number.isInteger) || col < 0 || row < 0 || col >= cols || row >= rows
            || index < 0 || index >= palette.length) fail(`Kachelebene „${name}“: Zelle außerhalb der Karte oder ohne Kachel.`);
        const key = cellKey(col, row);
        if (cells.has(key)) fail(`Kachelebene „${name}“: Zelle ${col},${row} ist doppelt belegt.`);
        cells.set(key, palette[index]);
    }
    if (Object.hasOwn(layerIn, "transforms")) {
        // Defence in depth: the gated-key scan already refused undeclared keys before any decode.
        if (!declared.includes(TILE_TRANSFORM)) failGate("capability_inconsistent", globalThis.VTTUi("Die Karte ist widersprüchlich: Angaben einer neueren Version fehlen oder passen nicht zur Versionsnummer."));
        const list = layerIn.transforms;
        const invalid = () => fail(globalThis.VTTUi("Kachelebene „{name}“: ungültige Kacheldrehungen.", { name }));
        if (!Array.isArray(list) || list.length % 3 !== 0 || list.length > cells.size * 3) invalid();
        const seen = new Set();
        for (let i = 0; i < list.length; i += 3) {
            const [col, row, t] = [list[i], list[i + 1], list[i + 2]];
            if (![col, row, t].every(Number.isInteger) || col < 0 || row < 0 || col >= cols || row >= rows || t < 1 || t > 7) invalid();
            const key = cellKey(col, row);
            if (!cells.has(key) || seen.has(key)) invalid();
            seen.add(key);
            cells.set(key, tileValue(cells.get(key), t));
        }
    }
    return { grid: { size }, cells };
}

function validateCrop(value, asset, knownAssets) {
    const source = typeof knownAssets.get === "function" ? knownAssets.get(asset) : null;
    if (!source || !isPlainObject(value)) fail("Ausschnitt ohne bekannte Bildmaße.");
    for (const key of ["x", "y", "w", "h"]) if (!Number.isInteger(value[key])) fail("Ausschnitt muss ganzzahlige Bildpixel verwenden.");
    const { x, y, w, h } = value;
    if (x < 0 || y < 0 || w < 1 || h < 1 || x + w > source.w || y + h > source.h) fail("Ausschnitt liegt außerhalb des Quellbilds.");
    return { x, y, w, h };
}

function validateStamp(itemIn, ids, knownAssets, w, h) {
    if (!isPlainObject(itemIn)) fail("Ungültiges Symbol.");
    if (typeof itemIn.asset !== "string" || !ASSET_RE.test(itemIn.asset)) fail("Ungültige Symbolkennung.");
    if (!knownAssets.has(itemIn.asset)) {
        fail(`Unbekanntes Symbol „${itemIn.asset}“ – das Symbolpaket ist nicht geladen oder passt nicht.`);
    }
    return {
        id: id(itemIn.id, ids),
        asset: itemIn.asset,
        ...(itemIn.crop === undefined || itemIn.crop === null ? {} : { crop: validateCrop(itemIn.crop, itemIn.asset, knownAssets) }),
        x: num(itemIn.x, -w, 2 * w, "Position"),
        y: num(itemIn.y, -h, 2 * h, "Position"),
        size: num(itemIn.size, LIMITS.stampSize[0], LIMITS.stampSize[1], "Symbolgröße"),
        rot: itemIn.rot === undefined ? 0 : num(itemIn.rot, -LIMITS.rotation, LIMITS.rotation, "Drehung"),
        flip: bool(itemIn.flip, false),
    };
}

function validatePath(itemIn, ids, w, h, declared) {
    if (!isPlainObject(itemIn) || !Array.isArray(itemIn.points)
        || itemIn.points.length < 2 || itemIn.points.length > LIMITS.pathPoints) fail("Ungültiger Weg oder Fluss.");
    if (!Object.hasOwn(PATH_MATERIALS, itemIn.material)) fail("Unbekanntes Wegmaterial.");
    if (usesPathStyle(itemIn) && !declared.includes(PATH_STYLE)) failGate("capability_inconsistent", globalThis.VTTUi("Die Karte ist widersprüchlich: Angaben einer neueren Version fehlen oder passen nicht zur Versionsnummer."));
    const style = {};
    if (Object.hasOwn(itemIn, "mouth")) {
        if (!declared.includes("path-mouth")) failGate("capability_inconsistent", globalThis.VTTUi("Die Karte ist widersprüchlich: Angaben einer neueren Version fehlen oder passen nicht zur Versionsnummer."));
        if (itemIn.material !== "river" || !["start", "end"].includes(itemIn.mouth)) fail("Ungültige Flussmündung.");
        style.mouth = itemIn.mouth;
    }
    if (Object.hasOwn(itemIn, "places")) {
        if (!declared.includes("path-places")) failGate("capability_inconsistent", globalThis.VTTUi("Die Karte ist widersprüchlich: Angaben einer neueren Version fehlen oder passen nicht zur Versionsnummer."));
        const values=itemIn.places;
        if (!Array.isArray(values) || values.length>PLACE_RELATION_LIMIT || values.some(id=>typeof id!=="string"||!ID_RE.test(id)) || new Set(values).size!==values.length) fail("Ungültige verknüpfte Orte.");
        if (values.length) style.places=values.slice();
    }
    if (Object.hasOwn(itemIn, "dash")) {
        if (!["dashed", "dotted"].includes(itemIn.dash)) fail("Ungültiges Wegmuster.");
        style.dash = itemIn.dash;
    }
    if (Object.hasOwn(itemIn, "color")) style.color = color(itemIn.color, "Wegfarbe");
    const points = itemIn.points.map((point, index) => {
        if (!isPlainObject(point)) fail("Ungültiger Wegpunkt.");
        const result = { x: num(point.x, -2 * w, 2 * w, "Wegpunkt"), y: num(point.y, -2 * h, 2 * h, "Wegpunkt") };
        if (Object.hasOwn(point, "round")) {
            if (!declared.includes("path-nodes")) failGate("capability_inconsistent", globalThis.VTTUi("Die Karte ist widersprüchlich: Angaben einer neueren Version fehlen oder passen nicht zur Versionsnummer."));
            if (index === 0 || index === itemIn.points.length - 1) fail("Ungültiger Wegpunkt.");
            result.round = num(point.round, 0, 1, "Wegpunkt");
        }
        return result;
    });
    if (points[0].x !== 0 || points[0].y !== 0) fail("Der erste Wegpunkt muss bei 0,0 liegen.");
    const name = optionalText(itemIn.name, LIMITS.pathName);
    return {
        id: id(itemIn.id, ids),
        x: num(itemIn.x, -w, 2 * w, "Position"),
        y: num(itemIn.y, -h, 2 * h, "Position"),
        material: itemIn.material,
        ...style,
        width: num(itemIn.width, 2, 80, "Wegbreite"),
        curve: bool(itemIn.curve,false),
        points,
        ...(name ? { name } : {}),
    };
}

function validateLabel(itemIn, ids, knownAssets, w, h, declared) {
    if (!isPlainObject(itemIn)) fail("Ungültige Beschriftung.");
    const text = cleanText(itemIn.text, LIMITS.labelText);
    if (!Object.hasOwn(LABEL_STYLES, itemIn.style)) fail("Unbekannter Beschriftungsstil.");
    let place = null;
    if (itemIn.place !== undefined && itemIn.place !== null) {
        if (!isPlainObject(itemIn.place) || !Object.hasOwn(PLACE_KINDS, itemIn.place.kind)) fail("Unbekannte Ortsart.");
        if (itemIn.place.lore !== undefined && typeof itemIn.place.lore !== "string") fail("Ortsbeschreibung muss Text sein.");
        place = { kind: itemIn.place.kind, lore: cleanText(itemIn.place.lore, LIMITS.lore) };
    }
    let symbol = null;
    if (itemIn.symbol !== undefined && itemIn.symbol !== null) {
        if (!place || !isPlainObject(itemIn.symbol) || typeof itemIn.symbol.asset !== "string"
            || !ASSET_RE.test(itemIn.symbol.asset) || !knownAssets.has(itemIn.symbol.asset)) {
            fail("Ungültiges Ortssymbol.");
        }
        symbol = { asset: itemIn.symbol.asset, size: num(itemIn.symbol.size, 16, 320, "Ortssymbolgröße") };
    }
    if(!text && !symbol && !bool(itemIn.pin,false))fail("Leere Beschriftung braucht ein Symbol oder eine Ortsnadel.");
    const font = choice(itemIn.font, LABEL_FAMILIES, null, "Schriftfamilie");
    const layout = {};
    for (const [key, token, min, max] of [["tracking", "label-tracking", 0, .5], ["arc", "label-arc", -180, 180]]) {
        if (!Object.hasOwn(itemIn, key)) continue;
        if (!declared.includes(token)) failGate("capability_inconsistent", globalThis.VTTUi("Die Karte ist widersprüchlich: Angaben einer neueren Version fehlen oder passen nicht zur Versionsnummer."));
        layout[key] = num(itemIn[key], min, max, "Beschriftung");
        if (key === "arc" && !Number.isInteger(layout[key])) fail("Ungültiger Beschriftungsbogen.");
    }
    return {
        id: id(itemIn.id, ids),
        x: num(itemIn.x, -w, 2 * w, "Position"),
        y: num(itemIn.y, -h, 2 * h, "Position"),
        text,
        style: itemIn.style,
        size: num(itemIn.size, LIMITS.labelSize[0], LIMITS.labelSize[1], "Schriftgröße"),
        rot: itemIn.rot === undefined ? 0 : num(itemIn.rot, -LIMITS.rotation, LIMITS.rotation, "Drehung"),
        color: itemIn.color === undefined ? "#3b2a1a" : color(itemIn.color, "Schriftfarbe"),
        pin: bool(itemIn.pin, false),
        place,
        symbol,
        ...(font ? { font } : {}),
        ...layout,
    };
}

/** Decode validated PNG bytes into runtime canvases. Throws on decode failure. */
export async function materialize(validated) {
    const layers = [];
    for (const layerIn of validated.layers) {
        const layer = { ...layerIn, canvas: null, rev: 0 };
        if (layer.kind === "raster") {
            let bitmap;
            try {
                bitmap = await createImageBitmap(new Blob([layerIn.pngBytes], { type: "image/png" }));
            } catch (_error) {
                throw new ValidationError(`Malebene „${layer.name}“ ließ sich nicht dekodieren.`);
            }
            layer.canvas = createCanvas(validated.size.w, validated.size.h);
            layer.canvas.getContext("2d").drawImage(bitmap, 0, 0);
            if (bitmap.close) bitmap.close();
            delete layer.pngBytes;
        }
        layers.push(layer);
    }
    // Own images keep their immutable PNG bytes; pixels are registered by palette.ensureDocumentImages().
    const assets = (validated.assets || []).map((asset) => ({ ...asset }));
    return { meta: validated.meta, size: validated.size, sea: validated.sea, layers, assets };
}

// ---- serialization -------------------------------------------------------

// Exact 8-bit sRGB RGBA of the snapshot (raster-png.js). The native canvas encoder is not a
// fallback: its straight-alpha rounding changes low-alpha pixels in Firefox (FV18).
async function canvasToBlob(canvas) {
    try {
        return await encodeRasterPng(canvas, { maxSide: LIMITS.maxSide, maxPixels: LIMITS.rasterArea });
    } catch (error) {
        throw new Error(globalThis.VTTUi("PNG-Kodierung fehlgeschlagen"), { cause: error });
    }
}

// layer.canvas → {rev, bytes}; rev is the layer revision the bytes were captured at.
const encodeCache = new WeakMap();

/**
 * Synchronous raster snapshot: cached bytes when the revision is unchanged,
 * otherwise a pixel copy taken now, so later edits cannot leak into an
 * encoding that is still in flight.
 */
function snapshotRaster(layer) {
    const rev = layer.rev;
    const cached = encodeCache.get(layer.canvas);
    if (cached && cached.rev === rev) return { key: layer.canvas, rev, bytes: cached.bytes, copy: null };
    const copy = createCanvas(layer.canvas.width, layer.canvas.height);
    copy.getContext("2d").drawImage(layer.canvas, 0, 0);
    return { key: layer.canvas, rev, bytes: null, copy };
}

/** PNG bytes of a raster layer as it is at call time (later edits never leak in). */
export function layerPngBytes(layer) {
    return rasterBytesOf(snapshotRaster(layer));
}

async function rasterBytesOf(snap) {
    if (snap.bytes) return snap.bytes;
    try {
        const blob = await canvasToBlob(snap.copy);
        const bytes = new Uint8Array(await blob.arrayBuffer());
        const current = encodeCache.get(snap.key);
        if (!current || current.rev < snap.rev) encodeCache.set(snap.key, { rev: snap.rev, bytes });
        return bytes;
    } finally {
        snap.copy.width = 0;
        snap.copy.height = 0;
    }
}

function bytesToBase64(bytes) {
    let binary = "";
    const chunk = 0x8000;
    for (let i = 0; i < bytes.length; i += chunk) {
        binary += String.fromCharCode.apply(null, bytes.subarray(i, i + chunk));
    }
    return btoa(binary);
}

function plainItem(item) {
    if ("points" in item) return { id: item.id, x: round(item.x), y: round(item.y), material: item.material,
        ...pathStyleFields(item), ...(item.mouth ? { mouth:item.mouth } : {}), ...(item.places?.length ? { places:item.places.slice() } : {}), width: round(item.width), curve: !!item.curve, points: item.points.map((p) => ({ x: round(p.x), y: round(p.y), ...(Object.hasOwn(p, "round") ? { round: p.round } : {}) })),
        ...(item.name ? { name: item.name } : {}) };
    if ("asset" in item) {
        return { id: item.id, asset: item.asset, x: round(item.x), y: round(item.y), size: round(item.size), rot: round(item.rot), flip: item.flip, ...(item.crop ? { crop: { ...item.crop } } : {}) };
    }
    return {
        id: item.id, x: round(item.x), y: round(item.y), text: item.text, style: item.style, size: round(item.size),
        rot: round(item.rot), color: item.color, pin: item.pin, place: item.place ? { ...item.place } : null,
        ...(item.symbol ? { symbol: { ...item.symbol } } : {}),
        ...(item.font ? { font: item.font } : {}),
        ...(Object.hasOwn(item, "tracking") ? { tracking: item.tracking } : {}),
        ...(Object.hasOwn(item, "arc") ? { arc: item.arc } : {}),
    };
}

/**
 * Deterministic tile encoding: palette (base asset ids) in first-use order of
 * row-major cells; `transforms` only for nonzero cells, row-major, else absent.
 */
function plainTiles(layer) {
    const palette = [];
    const index = new Map();
    const cells = [];
    const transforms = [];
    for (const key of [...layer.cells.keys()].sort((a, b) => a - b)) {
        const { asset, t } = tileRef(layer.cells.get(key));
        if (!index.has(asset)) {
            index.set(asset, palette.length);
            palette.push(asset);
        }
        const { col, row } = cellOf(key);
        cells.push(col, row, index.get(asset));
        if (t) transforms.push(col, row, t);
    }
    return { grid: { size: layer.grid.size }, palette, cells, ...(transforms.length ? { transforms } : {}) };
}

function round(value) {
    return Math.round(value * 100) / 100;
}

/**
 * Serialize. mode "file" embeds data URLs; mode "binary" keeps PNG bytes (autosave).
 * Everything (meta, layers, items, raster pixels) is captured synchronously
 * when serialize() is called; only PNG encoding happens asynchronously.
 * Project saves keep every embedded own image; `referencedOnly` (portable
 * export) keeps only the own images the map actually shows.
 */
export function serialize(doc, mode = "file", { referencedOnly = false } = {}) {
    const used = referencedOnly ? referencedAssetIds(doc) : null;
    const assets = (doc.assets || []).filter((asset) => !used || used.has(asset.id)).map((asset) => {
        const out = { id: asset.id, label: asset.label, width: asset.width, height: asset.height, style: asset.style,
            perspective: asset.perspective, source: asset.source, license: asset.license };
        if (mode === "binary") out.pngBytes = asset.bytes;
        else out.png = PNG_PREFIX + bytesToBase64(asset.bytes);
        return out;
    });
    const meta = { ...doc.meta, modified: new Date().toISOString() };
    const size = { ...doc.size };
    const sea = { ...doc.sea };
    const layers = doc.layers.map((layer) => {
        const out = { id: layer.id, name: layer.name, kind: layer.kind, visible: layer.visible, opacity: layer.opacity };
        if (layer.kind === "raster") {
            out.effects = { coast: !!layer.effects.coast };
            for (const key of ['coastColor', 'coastWidth']) if (Object.hasOwn(layer.effects, key)) out.effects[key] = layer.effects[key];
            out.snap = snapshotRaster(layer);
        } else if (layer.kind === "tiles") {
            Object.assign(out, plainTiles(layer));
        } else {
            out.items = layer.items.map(plainItem);
        }
        return out;
    });
    return (async () => {
        for (const out of layers) {
            if (!out.snap) continue;
            const bytes = await rasterBytesOf(out.snap);
            delete out.snap;
            if (mode === "binary") out.pngBytes = bytes;
            else out.png = PNG_PREFIX + bytesToBase64(bytes);
        }
        // Minimal version: v2 + requires only for a token whose field is actually emitted.
        const requires = [];
        if (layers.some(out => out.transforms)) requires.push(TILE_TRANSFORM);
        if (layers.some(out => out.kind === "paths" && out.items.some(usesPathStyle))) requires.push(PATH_STYLE);
        if (layers.some(out => out.kind === "paths" && out.items.some(item => item.points.some(p => Object.hasOwn(p, "round"))))) requires.push("path-nodes");
        for (const [key, token] of [["tracking", "label-tracking"], ["arc", "label-arc"]]) {
            if (layers.some(out => out.kind === "labels" && out.items.some(item => Object.hasOwn(item, key)))) requires.push(token);
        }
        for (const [key, token] of [["mouth", "path-mouth"], ["places", "path-places"]]) {
            if (layers.some(out=>out.kind==="paths"&&out.items.some(item=>Object.hasOwn(item,key)))) requires.push(token);
        }
        requires.sort();
        const header = requires.length ? { format: FORMAT, version: 2, requires } : { format: FORMAT, version: VERSION };
        return { ...header, meta, size, sea, layers, ...(assets.length ? { assets } : {}) };
    })();
}
