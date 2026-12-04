globalThis.VTTUi ||= (source,parameters={}) => globalThis.VTTI18n?.literal(source,parameters) ?? source.replace(/\{([a-zA-Z0-9_]+)\}/g,(m,k)=>Object.prototype.hasOwnProperty.call(parameters,k)?String(parameters[k]):m);
globalThis.VTTUiHTML ||= source => globalThis.VTTUi(source).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
// Stamp palette: curated Kenney Cartography Pack (CC0) as the primary set,
// plus a tiny built-in set (compass, pin; simple fallbacks if the pack is missing).
// Own images embedded in a project are registered on demand (content-addressed
// custom:<sha256> ids, so one palette can serve several documents safely).
import { ValidationError, tileAsset } from "./document.js";

export const CUSTOM_PACK = "custom";
const FILE_RE = /^[a-z0-9_]{1,40}\.png$/;
const ASSET_ID_RE = /^(kenney|kma|color):[a-z0-9_-]{1,40}$/;
const PACK_ID_RE = /^[a-z0-9][a-z0-9-]{0,50}$/;
const INK = "#3b2a1a";

function loadImage(src) {
    return new Promise((resolve, reject) => {
        const img = new Image();
        img.decoding = "async";
        img.onload = () => resolve(img);
        img.onerror = () => reject(new Error(globalThis.VTTUi("Bild fehlt: {p0}",{p0:(src)})));
        img.src = src;
    });
}

function drawBuiltin(kind) {
    const canvas = document.createElement("canvas");
    canvas.width = 128;
    canvas.height = 128;
    const ctx = canvas.getContext("2d");
    ctx.strokeStyle = INK;
    ctx.fillStyle = INK;
    ctx.lineWidth = 5;
    ctx.lineJoin = "round";
    ctx.lineCap = "round";
    if (kind === "compass") {
        ctx.beginPath();
        ctx.arc(64, 64, 40, 0, Math.PI * 2);
        ctx.stroke();
        for (let i = 0; i < 4; i += 1) {
            const a = (Math.PI / 2) * i - Math.PI / 2;
            ctx.beginPath();
            ctx.moveTo(64 + Math.cos(a) * 60, 64 + Math.sin(a) * 60);
            ctx.lineTo(64 + Math.cos(a + 0.5) * 12, 64 + Math.sin(a + 0.5) * 12);
            ctx.lineTo(64 + Math.cos(a - 0.5) * 12, 64 + Math.sin(a - 0.5) * 12);
            ctx.closePath();
            if (i === 0) ctx.fill();
            else ctx.stroke();
        }
        ctx.font = "700 22px Cinzel, serif";
        ctx.textAlign = "center";
        ctx.fillText("N", 64, 18);
    } else if (kind === "pin") {
        ctx.fillStyle = "#9c3b2a";
        ctx.beginPath();
        ctx.arc(64, 46, 24, Math.PI, 0);
        ctx.quadraticCurveTo(88, 70, 64, 116);
        ctx.quadraticCurveTo(40, 70, 40, 46);
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = "#efe2c0";
        ctx.beginPath();
        ctx.arc(64, 46, 9, 0, Math.PI * 2);
        ctx.fill();
    } else if (kind === "mountain") {
        ctx.beginPath();
        ctx.moveTo(10, 110);
        ctx.lineTo(52, 26);
        ctx.lineTo(74, 70);
        ctx.lineTo(88, 50);
        ctx.lineTo(118, 110);
        ctx.stroke();
        ctx.beginPath();
        ctx.moveTo(52, 26);
        ctx.lineTo(44, 80);
        ctx.stroke();
    } else if (kind === "tree") {
        ctx.beginPath();
        ctx.moveTo(64, 14);
        ctx.lineTo(96, 90);
        ctx.lineTo(32, 90);
        ctx.closePath();
        ctx.stroke();
        ctx.beginPath();
        ctx.moveTo(64, 90);
        ctx.lineTo(64, 116);
        ctx.stroke();
    } else if (kind === "house") {
        ctx.strokeRect(34, 60, 60, 48);
        ctx.beginPath();
        ctx.moveTo(26, 64);
        ctx.lineTo(64, 28);
        ctx.lineTo(102, 64);
        ctx.stroke();
    } else if (kind === "castle") {
        ctx.strokeRect(30, 50, 68, 62);
        for (let x = 30; x < 98; x += 17) ctx.strokeRect(x, 36, 10, 14);
        ctx.strokeRect(56, 82, 16, 30);
    }
    return canvas;
}

/** Own asset URLs resolve against this module, never against the embedding page (editor or table). */
const ASSET_ROOT = new URL("../assets/", import.meta.url);
export function assetUrl(path) {
    return new URL(path, ASSET_ROOT).href;
}

const BUILTINS = [
    { id: "builtin:compass", label: globalThis.VTTUi("Windrose (einfach)"), always: true, kind: "compass", defaultSize: 160 },
    { id: "builtin:pin", label: globalThis.VTTUi("Ortsnadel"), always: true, kind: "pin", defaultSize: 48 },
    { id: "builtin:mountain", label: globalThis.VTTUi("Berg (einfach)"), kind: "mountain", defaultSize: 88 },
    { id: "builtin:tree", label: globalThis.VTTUi("Baum (einfach)"), kind: "tree", defaultSize: 56 },
    { id: "builtin:house", label: globalThis.VTTUi("Haus (einfach)"), kind: "house", defaultSize: 72 },
    { id: "builtin:castle", label: globalThis.VTTUi("Burg (einfach)"), kind: "castle", defaultSize: 88 },
];

/** Local reviewed manifests; only Kenney and brush textures decode at startup.
 * Additional stamp pixels are loaded on use, never all at once.
 */
export async function loadPalette(onImageReady = () => {}, onImageError = () => {}) {
    const stamps = new Map();
    const groups = [];
    const tileGroups = []; // grid tiles are painted with the tile tool, not stamped
    const packs = [];
    const materialTextures = [];
    const errors = [];
    const pending = new Map();
    let texture = null;
    let packLoaded = false;

    const loadStamp = (id) => {
        const stamp = stamps.get(id);
        if (!stamp) return Promise.reject(new Error(globalThis.VTTUi("Unbekanntes Symbol.")));
        if (stamp.image) return Promise.resolve(stamp.image);
        if (!pending.has(id)) {
            const promise = loadImage(stamp.src).then((image) => {
                stamp.image = image;
                onImageReady();
                return image;
            }).catch((error) => {
                onImageError(`„${stamp.label}“ konnte nicht geladen werden.`);
                throw error;
            });
            pending.set(id, promise);
        }
        return pending.get(id);
    };
    const customName = globalThis.VTTUi("Eigene Bilder");
    const customGroup = { name: customName, ids: [], custom: true };
    const customTileGroup = { name: customName, ids: [], custom: true };
    /** Decode embedded own PNG bytes once; the declared size must match the decoded image. */
    const registerCustomAssets = async (entries) => {
        for (const entry of entries || []) {
            if (stamps.get(entry.id)?.image) continue;
            let image;
            try {
                image = await createImageBitmap(new Blob([entry.bytes], { type: "image/png" }));
            } catch (_error) {
                throw new ValidationError(globalThis.VTTUi("Eigenes Bild „{label}“ ließ sich nicht dekodieren.", { label: entry.label }));
            }
            if (image.width !== entry.width || image.height !== entry.height) {
                if (image.close) image.close();
                throw new ValidationError(globalThis.VTTUi("Eigenes Bild „{label}“ hat nicht die angegebene Größe.", { label: entry.label }));
            }
            if (stamps.get(entry.id)?.image) { if (image.close) image.close(); continue; }
            const search = `${entry.label} ${entry.source || ""} ${entry.license || ""}`.slice(0, 500);
            stamps.set(entry.id, {
                id: entry.id, label: entry.label, group: customName, pack: CUSTOM_PACK, packName: customName,
                search, searchText: `${entry.label} ${customName} ${search}`.toLocaleLowerCase("de").normalize("NFD").replace(/[̀-ͯ]/g, ""),
                src: null, image, w: entry.width, h: entry.height, defaultSize: clampSize(Math.max(entry.width, entry.height)),
                pixelArt: entry.style === "pixel", tile: entry.width === entry.height, custom: true,
                style: entry.style, perspective: entry.perspective, source: entry.source, license: entry.license,
            });
        }
    };
    /** The palette lists only the current document's own images (others stay resolvable by id). */
    const showDocumentAssets = (doc) => {
        const ids = (doc && doc.assets ? doc.assets : []).map((asset) => asset.id).filter((id) => stamps.has(id));
        customGroup.ids = ids;
        customTileGroup.ids = ids.filter((id) => stamps.get(id).tile);
    };
    const ensureDocumentImages = async (doc) => {
        await registerCustomAssets(doc.assets);
        const ids = new Set();
        for (const layer of doc.layers) {
            for (const item of layer.items || []) {
                if (item.asset) ids.add(item.asset);
                if (item.symbol) ids.add(item.symbol.asset);
            }
            for (const value of layer.cells ? layer.cells.values() : []) ids.add(tileAsset(value));
        }
        return Promise.all([...ids].map(loadStamp));
    };
    const addStamp = (stamp, listed = true) => {
        if (stamps.has(stamp.id)) return;
        stamp.searchText = `${stamp.label} ${stamp.group} ${stamp.packName} ${stamp.search}`.toLocaleLowerCase("de").normalize("NFD").replace(/[\u0300-\u036f]/g, "");
        stamps.set(stamp.id, stamp);
        if (!listed) return; // parts of an assembled object: resolvable for saved maps, not offered
        const list = stamp.tile ? tileGroups : groups;
        let group = list.find((g) => g.name === stamp.group);
        if (!group) {
            group = { name: stamp.group, ids: [] };
            list.push(group);
        }
        group.ids.push(stamp.id);
    };
    const readPack = async (pack) => {
        try {
            const response = await fetch(assetUrl(pack.palette || `${pack.id}/manifest.json`), { cache: "no-cache" });
            if (!response.ok) throw new Error(`HTTP ${response.status}`);
            const manifest = await response.json();
            const entries = manifest.schemaVersion === 2 && Array.isArray(manifest.rows)
                ? manifest.rows.map((row) => {
                    if (!Array.isArray(row) || row.length !== 10) throw new Error(globalThis.VTTUi("Ungültiger Paletteneintrag."));
                    const [id, file, label, w, h, group, sheet, grid, pixelArt, defaultSize] = row;
                    return { id, file, label, w, h, group, sheet, grid, pixelArt, defaultSize };
                }) : Array.isArray(manifest.stamps) ? manifest.stamps : [];
            const accepted = [];
            for (const entry of entries) {
                if (!entry || !ASSET_ID_RE.test(entry.id) || !FILE_RE.test(entry.file)) continue;
                if (!(entry.w > 0 && entry.w <= 4096 && entry.h > 0 && entry.h <= 4096)) continue;
                if (!(pack.id === "kenney-cartography" ? entry.id.startsWith("kenney:") : pack.id.startsWith("kma-") ? entry.id.startsWith("kma:") : entry.id.startsWith(`color:${pack.id}_`))) continue;
                accepted.push({
                    id: entry.id, label: String(entry.label || entry.id).slice(0, 500),
                    group: String(entry.group || "Symbole").slice(0, 50),
                    pack: pack.id, packName: pack.name,
                    search: String(entry.search || entry.label || "").slice(0, 500),
                    src: assetUrl(`${pack.id}/${entry.file}`), image: null,
                    sheet: entry.sheet === true, grid: Number.isInteger(entry.grid) ? Math.max(1, Math.min(128, entry.grid)) : 1, pixelArt: entry.pixelArt === true,
                    w: entry.w, h: entry.h, defaultSize: clampSize(entry.defaultSize),
                });
            }
            if (accepted.length !== entries.length) throw new Error(globalThis.VTTUi("Unvollständiger Palettenkatalog."));
            const hidden = new Set(Array.isArray(manifest.hidden) ? manifest.hidden : entries.filter((entry) => entry.hidden === true).map((entry) => entry.id));
            const tiles = new Set(Array.isArray(manifest.tiles) ? manifest.tiles : entries.filter((entry) => entry.tile === true).map((entry) => entry.id));
            for (const stamp of accepted) stamp.tile = tiles.has(stamp.id) && stamp.w === stamp.h;
            if (pack.id === "kenney-cartography") {
                const loaded = await Promise.all(accepted.map(async (stamp) => {
                    stamp.image = await loadImage(stamp.src).catch(() => null);
                    return stamp;
                }));
                for (const stamp of loaded) if (stamp.image) addStamp(stamp);
                packLoaded = loaded.some((stamp) => stamp.image);
                if (loaded.some((stamp) => !stamp.image)) errors.push("Einige Kenney-Symbole fehlen.");
            } else for (const stamp of accepted) addStamp(stamp, !hidden.has(stamp.id));
            for (const entry of manifest.textures || []) {
                if (!entry || !FILE_RE.test(entry.file)) continue;
                const image = await loadImage(assetUrl(`${pack.id}/${entry.file}`)).catch(() => null);
                if (!image) {
                    errors.push(`Textur „${entry.label || entry.id}“ fehlt.`);
                    continue;
                }
                if (entry.id === "kenney:parchment") texture = image;
                if (entry.purpose === "material" && /^ph_[a-z0-9_]{1,35}$/.test(entry.id)) {
                    materialTextures.push({ id: entry.id, name: String(entry.label).slice(0, 50), image });
                }
            }
            packs.push({ ...pack, credit: manifest.exportCredit || `${manifest.name || pack.name}\n${manifest.author}\n${manifest.source}\n${manifest.license}\n${manifest.licenseUrl}` });
        } catch (_error) {
            errors.push(`Paket „${pack.name}“ konnte nicht geladen werden.`);
        }
    };
    await readPack({ id: "kenney-cartography", name: "Kenney · Cartography" });
    try {
        const response = await fetch(assetUrl("packs.json"), { cache: "no-cache" });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        const catalog = await response.json();
        // Sequential insertion keeps catalogue ordering stable across connections.
        for (const pack of (catalog.packs || [])) {
            if (!pack || !PACK_ID_RE.test(pack.id) || pack.id === "kenney-cartography") continue;
            if (pack.manifest !== `${pack.id}/manifest.json`) continue;
            await readPack({ id: pack.id, name: String(pack.name || pack.id).slice(0, 80), palette: pack.palette === `${pack.id}/palette.json` ? pack.palette : null });
        }
    } catch (_error) {
        errors.push("Die Zusatzbibliothek konnte nicht geladen werden.");
    }
    const builtinGroup = { name: packLoaded ? "Extras" : "Einfache Symbole", ids: [] };
    for (const def of BUILTINS) {
        const canvas = drawBuiltin(def.kind);
        stamps.set(def.id, { id: def.id, label: def.label, group: builtinGroup.name, pack: "builtin", packName: "Roll Drauf · Einfache Symbole", search: def.label, image: canvas, w: 128, h: 128, defaultSize: def.defaultSize });
        if (def.always || !packLoaded) builtinGroup.ids.push(def.id);
    }
    packs.push({ id: "builtin", name: "Roll Drauf · Einfache Symbole" });
    groups.push(builtinGroup);
    groups.unshift(customGroup);
    tileGroups.unshift(customTileGroup);
    if (!packLoaded) errors.unshift("Das Kenney-Paket fehlt – einfache Ersatzsymbole stehen bereit.");
    return { stamps, groups, tileGroups, packs, packLoaded, packError: errors.join(" "), texture, materialTextures, loadStamp, ensureDocumentImages,
        registerCustomAssets, showDocumentAssets, customGroupName: customName };
}

function clampSize(value) {
    const n = Number(value);
    return Number.isFinite(n) ? Math.min(256, Math.max(16, n)) : 88;
}

/** Draw width/height for a stamp item (size = longest side in map pixels). */
export function stampExtent(stamp, size, crop = null) {
    const w = crop ? crop.w : stamp.w, h = crop ? crop.h : stamp.h;
    const longest = Math.max(w, h) || 1;
    return { w: (size * w) / longest, h: (size * h) / longest };
}

export function drawStampImage(ctx, stamp, crop, x, y, w, h) {
    ctx.imageSmoothingEnabled = !stamp.pixelArt;
    if (crop) ctx.drawImage(stamp.image, crop.x, crop.y, crop.w, crop.h, x, y, w, h);
    else ctx.drawImage(stamp.image, x, y, w, h);
}
