"""FV18: raster layers are saved as exact 8-bit sRGB RGBA PNGs of the immutable snapshot.

Apply: docs/DADM_APPLY_FV18_EXACT_RASTER_PNG_2026-11-30.md. The real Kartenwerkstatt is served by the
testing Flask app (production CSP) in Chromium and Firefox. All pixels are synthetic numeric RGBA. PNG
bytes from the shipped encoder are checked independently in Python (chunk framing, CRC-32, IHDR, sRGB,
one zlib datastream over consecutive IDAT chunks, scanlines, IEND) and decoded by Pillow. Each browser
decodes them through the application's own import path (document.js materialize) and must return the
source getImageData values exactly, also after repeated save/open cycles. The document test covers
call-time snapshots, revision cache hits, failure cleanup and the existing failure message. The
maximum-side probe reports elapsed times and sizes as evidence; it sets no time limit.
"""
import base64
import io
import json
import os
import struct
import zlib

import pytest
from PIL import Image
from playwright.sync_api import sync_playwright

from tests import test_mapmaker_library_browser as library_browser
from tests.test_mapmaker_browser import _BROWSER_CANDIDATES, _DEFAULT_LIBS
from vtt.mapmaker_document import normalize_document

# Module fixture registration: an assignment, so no imported fixture name is shadowed (F811).
site = library_browser.site

ENGINES = ["chromium", "firefox"]
MIB = 1 << 20
SIGNATURE = b"\x89PNG\r\n\x1a\n"
ROUNDS = 3
# (name, width, height, synthetic pattern)
CASES = [
    ["varied-64x64", 64, 64, "varied"],
    ["varied-257x5", 257, 5, "varied"],
    ["varied-3x700", 3, 700, "varied"],
    ["noise-1x1", 1, 1, "noise"],
    ["opaque-300x200", 300, 200, "opaque"],
    ["transparent-256x256", 256, 256, "transparent"],
    ["varied-4096x1", 4096, 1, "varied"],
    ["varied-1x4096", 1, 4096, "varied"],
    # 4096 px rows: exactly 1 MiB of RGBA per 64 rows, so 129 rows cross two group boundaries.
    ["varied-4096x129", 4096, 129, "varied"],
    # Odd stride and incompressible bytes: the zlib datastream exceeds 1 MiB.
    ["noise-1031x300", 1031, 300, "noise"],
]


@pytest.fixture(scope="module")
def engines():
    """One Playwright manager per module; Chromium and Firefox are launched on first use."""
    launched = {}
    with sync_playwright() as manager:
        def launch(name):
            if name not in launched:
                if name == "chromium":
                    executable = os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH") or next(
                        (path for path in _BROWSER_CANDIDATES if os.path.exists(path)), None)
                    env = dict(os.environ)
                    libs = os.environ.get("MAPMAKER_BROWSER_LIBS") or (_DEFAULT_LIBS if os.path.isdir(_DEFAULT_LIBS) else "")
                    if libs:
                        env["LD_LIBRARY_PATH"] = libs + (":" + env["LD_LIBRARY_PATH"] if env.get("LD_LIBRARY_PATH") else "")
                    launched[name] = manager.chromium.launch(headless=True, args=["--no-sandbox"], executable_path=executable, env=env)
                else:
                    launched[name] = manager.firefox.launch(headless=True)
            return launched[name]

        yield launch
        for instance in launched.values():
            instance.close()


# ---- independent PNG checks ---------------------------------------------------------------------

def png_chunks(data):
    """Walk the chunks: big-endian lengths, CRC-32 over type + data, nothing after the last chunk."""
    assert data[:8] == SIGNATURE
    chunks, offset = [], 8
    while offset < len(data):
        assert offset + 12 <= len(data), offset
        (length,) = struct.unpack(">I", data[offset:offset + 4])
        assert length < 2 ** 31
        kind = data[offset + 4:offset + 8]
        body = data[offset + 8:offset + 8 + length]
        (crc,) = struct.unpack(">I", data[offset + 8 + length:offset + 12 + length])
        assert len(body) == length, kind
        assert zlib.crc32(kind + body) == crc, kind
        chunks.append((kind.decode("ascii"), body))
        offset += 12 + length
    assert offset == len(data)
    return chunks


def check_png(data, width, height):
    """Structure, zlib datastream and scanlines, then Pillow. Returns (RGBA bytes, IDAT count, zlib bytes)."""
    chunks = png_chunks(data)
    kinds = [kind for kind, _ in chunks]
    assert kinds[:2] == ["IHDR", "sRGB"] and kinds[-1] == "IEND", kinds
    assert len(kinds) > 3 and set(kinds[2:-1]) == {"IDAT"}, kinds  # consecutive IDAT only
    assert struct.unpack(">IIBBBBB", chunks[0][1]) == (width, height, 8, 6, 0, 0, 0)
    assert chunks[1][1] == b"\x00"  # rendering intent 0
    assert chunks[-1][1] == b""
    stream = b"".join(body for kind, body in chunks if kind == "IDAT")
    assert stream[0] & 0x0F == 8 and ((stream[0] << 8) | stream[1]) % 31 == 0  # zlib header, deflate
    inflater = zlib.decompressobj()
    scanlines = inflater.decompress(stream) + inflater.flush()  # also checks the Adler-32 trailer
    assert inflater.eof and inflater.unused_data == b""  # exactly one zlib datastream
    stride = width * 4 + 1
    assert len(scanlines) == height * stride
    assert all(scanlines[row * stride] <= 4 for row in range(height))  # valid filter types
    with Image.open(io.BytesIO(data)) as image:
        image.verify()
    with Image.open(io.BytesIO(data)) as image:
        assert image.format == "PNG" and image.mode == "RGBA" and image.size == (width, height)
        assert image.info.get("srgb") == 0
        pixels = image.tobytes()
    return pixels, len(kinds) - 3, len(stream)


def first_difference(actual, expected):
    for index, (left, right) in enumerate(zip(actual, expected)):
        if left != right:
            return {"pixel": index // 4, "channel": index % 4, "actual": left, "expected": right}
    return {"lengths": (len(actual), len(expected))}


# ---- browser probes -----------------------------------------------------------------------------

PRELUDE = r"""
const D = await import('/static/mapmaker/js/document.js');
const R = await import('/static/mapmaker/js/raster-png.js');
const LIMITS = {maxSide: D.LIMITS.maxSide, maxPixels: D.LIMITS.rasterArea};
const MIB = 1 << 20;
const stripe = (w) => Math.max(1, Math.floor(MIB / (w * 4)));
// Synthetic numeric RGBA only: every alpha level with varied colour, xorshift noise, opaque ramps.
const fill = (canvas, kind, seed = 1) => {
    if (kind === 'transparent') return;
    const w = canvas.width, h = canvas.height, ctx = canvas.getContext('2d');
    let s = Math.imul(seed, 2654435761) >>> 0 || 1;
    const next = () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s & 255; };
    for (let y0 = 0; y0 < h; y0 += stripe(w)) {
        const n = Math.min(stripe(w), h - y0), image = new ImageData(w, n), d = image.data;
        for (let y = y0, i = 0; y < y0 + n; y++) for (let x = 0; x < w; x++, i += 4) {
            if (kind === 'varied') {
                d[i] = (x * 37 + y * 11) & 255; d[i + 1] = (x * 7 + y * 53 + 91) & 255;
                d[i + 2] = (x ^ (y * 29)) & 255; d[i + 3] = (x + y * w + seed) & 255;
            } else if (kind === 'noise') {
                d[i] = next(); d[i + 1] = next(); d[i + 2] = next(); d[i + 3] = next();
            } else {
                d[i] = (x * 5 + seed) & 255; d[i + 1] = (y * 3) & 255; d[i + 2] = (x + y) & 255; d[i + 3] = 255;
            }
        }
        ctx.putImageData(image, 0, y0);
    }
};
const pixelsOf = (canvas, y = 0, rows = canvas.height) => canvas.getContext('2d').getImageData(0, y, canvas.width, rows).data;
const b64 = (bytes) => {
    let text = '';
    for (let i = 0; i < bytes.length; i += 0x8000) text += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
    return btoa(text);
};
const compare = (a, b) => {
    if (a.length !== b.length) return {changed: -1, max: -1};
    let changed = 0, max = 0;
    for (let i = 0; i < a.length; i++) {
        const d = Math.abs(a[i] - b[i]);
        if (d) { changed++; if (d > max) max = d; }
    }
    return {changed, max};
};
// Exact comparison in bounded stripes, so the maximum side needs no full-map test buffer either.
const compareCanvases = (a, b) => {
    if (a.width !== b.width || a.height !== b.height) return {changed: -1, max: -1};
    let changed = 0, max = 0;
    for (let y = 0; y < a.height; y += stripe(a.width)) {
        const n = Math.min(stripe(a.width), a.height - y), r = compare(pixelsOf(a, y, n), pixelsOf(b, y, n));
        changed += r.changed; max = Math.max(max, r.max);
    }
    return {changed, max};
};
// Native browser decode through the application's own import path.
const decodeLayer = async (bytes, w, h) => (await D.materialize({meta: {}, size: {w, h}, sea: {}, assets: [],
    layers: [{id: 'fv18', name: 'FV18', kind: 'raster', visible: true, opacity: 1, effects: {coast: false}, pngBytes: bytes}]})).layers[0].canvas;
// getImageData sizes requested on `target` (every canvas when null) while `run` is pending.
const recordReads = async (target, run) => {
    const proto = CanvasRenderingContext2D.prototype, original = proto.getImageData, reads = [];
    proto.getImageData = function (...args) {
        const image = original.apply(this, args);
        if (target === null || this.canvas === target) reads.push(image.data.length);
        return image;
    };
    try { return {value: await run(), reads}; } finally { proto.getImageData = original; }
};
const encode = async (canvas) => new Uint8Array(await (await R.encodeRasterPng(canvas, LIMITS)).arrayBuffer());
"""


def probe(body):
    return "async (arg) => {\n" + PRELUDE + body + "\n}"


EXACT_BODY = r"""
const out = [];
for (const [name, w, h, kind] of arg.cases) {
    const source = D.createCanvas(w, h);
    fill(source, kind, 7);
    const expected = pixelsOf(source);
    const {value: first, reads} = await recordReads(source, () => encode(source));
    const pngs = [first], decodes = [];
    let canvas = await decodeLayer(first, w, h);
    decodes.push(compare(pixelsOf(canvas), expected));
    for (let round = 1; round < arg.rounds; round++) {
        const bytes = await encode(canvas);  // save again what was opened, as a reopened map does
        canvas.width = canvas.height = 0;
        pngs.push(bytes);
        canvas = await decodeLayer(bytes, w, h);
        decodes.push(compare(pixelsOf(canvas), expected));
    }
    canvas.width = canvas.height = 0;
    source.width = source.height = 0;
    const levels = new Set();
    let lowAlphaColour = 0;
    for (let i = 0; i < expected.length; i += 4) {
        levels.add(expected[i + 3]);
        if (expected[i + 3] > 0 && expected[i + 3] < 16 && (expected[i] || expected[i + 1] || expected[i + 2])) lowAlphaColour++;
    }
    out.push({name, source: b64(expected), pngs: pngs.map(b64), decodes, reads, alphaLevels: levels.size, lowAlphaColour});
}
return out;
"""


@pytest.mark.parametrize("engine", ENGINES)
def test_exact_rgba_survives_save_and_native_decode(site, engines, engine):
    _app, _ids, _origin, open_page, _cookies = site
    page, errors = open_page(engines(engine))
    results = page.evaluate(probe(EXACT_BODY), {"cases": CASES, "rounds": ROUNDS})
    assert [result["name"] for result in results] == [case[0] for case in CASES]
    streams = {}
    for result, (name, width, height, kind) in zip(results, CASES):
        source = base64.b64decode(result["source"])
        assert len(source) == width * height * 4, name
        # The synthetic source really exercises what the native encoder rounded: all alpha levels, coloured low alpha.
        if kind == "varied" and width * height >= 256:
            assert result["alphaLevels"] == 256 and result["lowAlphaColour"] > 0, name
        if kind == "opaque":
            assert set(source[3::4]) == {255}, name
        if kind == "transparent":
            assert not any(source), name

        # Every saved PNG, also after reopening and saving again, holds exactly the source RGBA.
        assert len(result["pngs"]) == ROUNDS, name
        for index, encoded in enumerate(result["pngs"]):
            pixels, idat_chunks, stream_bytes = check_png(base64.b64decode(encoded), width, height)
            same = pixels == source
            assert same, (name, index, first_difference(pixels, source))
            if stream_bytes > MIB:
                assert idat_chunks >= 2, (name, idat_chunks, stream_bytes)  # one datastream split over IDATs
            streams[name] = stream_bytes

        # The browser's own decode returns the source exactly in every round.
        assert result["decodes"] == [{"changed": 0, "max": 0}] * ROUNDS, (name, result["decodes"])

        # Bounded readback: at most 1 MiB of RGBA per group, every pixel read exactly once.
        assert result["reads"] and max(result["reads"]) <= MIB, (name, result["reads"])
        assert sum(result["reads"]) == width * height * 4, (name, result["reads"])
    assert len(next(r for r in results if r["name"] == "varied-4096x129")["reads"]) >= 3
    assert streams["noise-1031x300"] > MIB  # the multi-IDAT path was exercised
    library_browser.clean(page, errors)


BOUNDARY_BODY = r"""
const attempt = async (canvas, limits) => {
    const {value, reads} = await recordReads(canvas, async () => {
        try {
            const blob = await R.encodeRasterPng(canvas, limits);
            return {ok: true, type: blob.type};
        } catch (error) {
            return {ok: false, error: error instanceof Error};
        }
    });
    return {...value, reads: reads.length};
};
const sized = (w, h) => { const canvas = D.createCanvas(w, h); if (w && h) fill(canvas, 'varied', 3); return canvas; };
const side = D.LIMITS.maxSide, square = sized(64, 64);
const out = {
    zeroWidth: await attempt(sized(0, 5), LIMITS),
    zeroHeight: await attempt(sized(5, 0), LIMITS),
    tooWide: await attempt(sized(side + 1, 1), LIMITS),
    tooTall: await attempt(sized(1, side + 1), LIMITS),
    noLimits: await attempt(square, undefined),
    belowPixels: await attempt(square, {maxSide: side, maxPixels: 64 * 64 - 1}),
    fractional: await attempt({width: 2.5, height: 2, getContext: () => square.getContext('2d')}, LIMITS),
    missing: await attempt(null, LIMITS),
    widest: await attempt(sized(side, 1), LIMITS),
    tallest: await attempt(sized(1, side), LIMITS),
    atPixels: await attempt(square, {maxSide: side, maxPixels: 64 * 64}),
};
// The document wrapper applies the existing map limits and reports the existing message.
const label = globalThis.VTTUi('PNG-Kodierung fehlgeschlagen');
let message = null;
try { await D.layerPngBytes({canvas: sized(side + 1, 1), rev: 1}); } catch (error) { message = error.message; }
out.document = {message, label};
return out;
"""


@pytest.mark.parametrize("engine", ENGINES)
def test_size_and_limit_boundaries_reject_before_reading(site, engines, engine):
    _app, _ids, _origin, open_page, _cookies = site
    page, errors = open_page(engines(engine))
    result = page.evaluate(probe(BOUNDARY_BODY), None)
    for name in ("zeroWidth", "zeroHeight", "tooWide", "tooTall", "noLimits", "belowPixels", "fractional", "missing"):
        assert result[name] == {"ok": False, "error": True, "reads": 0}, (name, result[name])
    for name in ("widest", "tallest", "atPixels"):
        assert result[name]["ok"] and result[name]["type"] == "image/png" and result[name]["reads"] >= 1, (name, result[name])
    assert result["document"]["message"] == result["document"]["label"] and result["document"]["label"]
    library_browser.clean(page, errors)


DOCUMENT_BODY = r"""
const W = 320, H = 256;  // a valid v1 map size, so the real file and binary import paths apply
const label = globalThis.VTTUi('PNG-Kodierung fehlgeschlagen');
const unhandled = [];
const onUnhandled = (event) => unhandled.push(String(event.reason && event.reason.message || event.reason));
window.addEventListener('unhandledrejection', onUnhandled);
const NativeCompression = globalThis.CompressionStream;
const proto = CanvasRenderingContext2D.prototype, nativeRead = proto.getImageData;
const nativeToBlob = HTMLCanvasElement.prototype.toBlob;
let nativeEncodes = 0;
HTMLCanvasElement.prototype.toBlob = function (...args) { nativeEncodes++; return nativeToBlob.apply(this, args); };
const decodedCompare = async (bytes, expected, w, h) => {
    const canvas = await decodeLayer(bytes, w, h), result = compare(pixelsOf(canvas), expected);
    canvas.width = canvas.height = 0;
    return result;
};
const out = {label};
try {
    const layer = {id: 'paint', name: 'FV18', kind: 'raster', visible: true, opacity: 1, effects: {coast: false}, canvas: D.createCanvas(W, H), rev: 1};
    const doc = {meta: {title: 'FV18 exact raster'}, size: {w: W, h: H}, sea: {}, layers: [layer], assets: []};

    // 1. layerPngBytes keeps its call-time snapshot; an edit before the encoding resolves never leaks in.
    fill(layer.canvas, 'noise', 1); const A = pixelsOf(layer.canvas);
    const first = D.layerPngBytes(layer);
    fill(layer.canvas, 'noise', 2); layer.rev = 2; const B = pixelsOf(layer.canvas);
    const second = D.layerPngBytes(layer);
    const [bytesA, bytesB] = await Promise.all([first, second]);
    out.inflight = {differ: compare(A, B).changed > 0, first: await decodedCompare(bytesA, A, W, H), second: await decodedCompare(bytesB, B, W, H)};

    // 2. An unchanged revision is a cache hit: the same valid bytes and no pixel readback.
    const hit = await recordReads(null, () => D.layerPngBytes(layer));
    out.cacheHit = {same: hit.value === bytesB, reads: hit.reads.length};

    // 3. serialize() in file and binary mode: call-time pixels, then the next save has the new revision.
    fill(layer.canvas, 'noise', 3); layer.rev = 3; const C = pixelsOf(layer.canvas);
    const fileSave = D.serialize(doc, 'file');
    fill(layer.canvas, 'noise', 4); layer.rev = 4; const E = pixelsOf(layer.canvas);
    const binarySave = D.serialize(doc, 'binary');
    const [fileDoc, binaryDoc] = await Promise.all([fileSave, binarySave]);
    const fromFile = await D.materialize(D.validateDocument(JSON.parse(JSON.stringify(fileDoc)), {knownAssets: new Map()}));
    const fromBinary = await D.materialize(D.validateDocument(binaryDoc, {knownAssets: new Map(), rasterSource: 'binary'}));
    out.serialize = {file: compare(pixelsOf(fromFile.layers[0].canvas), C), binary: compare(pixelsOf(fromBinary.layers[0].canvas), E),
        cached: (await D.layerPngBytes(layer)) === binaryDoc.layers[0].pngBytes};
    out.fileDoc = fileDoc;
    out.filePixels = b64(C);

    // 4. Failures reject with the existing message, release their snapshot and never poison later saves.
    const big = {id: 'big', name: 'FV18 big', kind: 'raster', visible: true, opacity: 1, effects: {coast: false}, canvas: D.createCanvas(1024, 300), rev: 1};
    const bigDoc = {meta: {title: 'FV18 failure'}, size: {w: 1024, h: 300}, sea: {}, layers: [big], assets: []};
    fill(big.canvas, 'noise', 5);
    const cachedOld = await D.layerPngBytes(big);  // a valid cache entry at revision 1
    fill(big.canvas, 'noise', 6); big.rev = 2; const F = pixelsOf(big.canvas);  // 1.2 MiB: two readback groups

    const failures = {};
    const failing = async (name, install, call) => {
        const created = [];
        const restore = install(created);
        let pending;
        // Only the synchronous part of the call takes the snapshot copy.
        document.createElement = function (...args) {
            const element = Document.prototype.createElement.apply(this, args);
            if (element instanceof HTMLCanvasElement) created.push(element);
            return element;
        };
        try { pending = call(); } finally { delete document.createElement; }
        try { await pending; failures[name] = {rejected: false}; }
        catch (error) { failures[name] = {rejected: true, message: error.message}; }
        finally { restore(); }
        failures[name].snapshots = created.map((canvas) => [canvas.width, canvas.height]);
    };
    const useCompression = (Replacement) => () => {
        globalThis.CompressionStream = Replacement;
        return () => { globalThis.CompressionStream = NativeCompression; };
    };
    class FailingCompressor {
        constructor() {
            let chunks = 0;
            const stream = new TransformStream({transform(_chunk, controller) {
                if (++chunks > 1) throw new Error('synthetic compressor failure');
                controller.enqueue(Uint8Array.of(0x78, 0x9c));
            }});
            this.readable = stream.readable; this.writable = stream.writable;
        }
    }
    class WrongOutput {
        constructor() {
            const stream = new TransformStream({transform(_chunk, controller) { controller.enqueue('not bytes'); }});
            this.readable = stream.readable; this.writable = stream.writable;
        }
    }
    const failingRead = (created) => {
        let calls = 0;
        proto.getImageData = function (...args) {
            if (this.canvas === created[0] && ++calls === 2) throw new DOMException('synthetic readback failure', 'InvalidStateError');
            return nativeRead.apply(this, args);
        };
        return () => { proto.getImageData = nativeRead; };
    };
    const save = () => D.layerPngBytes(big);
    await failing('unsupported', useCompression(undefined), save);
    await failing('compressor', useCompression(FailingCompressor), save);
    await failing('consumer', useCompression(WrongOutput), save);
    await failing('readback', failingRead, save);
    await failing('serialize', useCompression(undefined), () => D.serialize(bigDoc, 'binary'));
    out.failures = failures;

    const recovered = await D.layerPngBytes(big);
    out.recovered = {fresh: recovered !== cachedOld, exact: await decodedCompare(recovered, F, 1024, 300),
        cached: (await D.layerPngBytes(big)) === recovered,
        serialize: (await D.serialize(bigDoc, 'binary')).layers[0].pngBytes === recovered};
} finally {
    globalThis.CompressionStream = NativeCompression;
    proto.getImageData = nativeRead;
    HTMLCanvasElement.prototype.toBlob = nativeToBlob;
    delete document.createElement;
}
await new Promise((resolve) => setTimeout(resolve, 0));
await new Promise((resolve) => setTimeout(resolve, 0));
window.removeEventListener('unhandledrejection', onUnhandled);
out.unhandled = unhandled;
out.nativeEncodes = nativeEncodes;
return out;
"""


@pytest.mark.parametrize("engine", ENGINES)
def test_document_snapshot_cache_and_failure_behavior_is_kept(site, engines, engine):
    _app, _ids, _origin, open_page, _cookies = site
    page, errors = open_page(engines(engine))
    result = page.evaluate(probe(DOCUMENT_BODY), None)
    exact = {"changed": 0, "max": 0}

    inflight = result["inflight"]
    assert inflight["differ"] and inflight["first"] == exact and inflight["second"] == exact
    assert result["cacheHit"] == {"same": True, "reads": 0}
    assert result["serialize"] == {"file": exact, "binary": exact, "cached": True}

    # The v1 file keeps its shape; the server accepts the PNG unchanged; Pillow sees the call-time pixels.
    saved = result["fileDoc"]
    assert saved["format"] == "rd-mapmaker" and saved["version"] == 1
    layer = saved["layers"][0]
    # Only the PNG payload is this slice's contract; other serialized layer fields belong to other slices.
    assert layer["kind"] == "raster" and not {"pngBytes", "snap"} & set(layer)
    assert layer["png"].startswith("data:image/png;base64,")
    normalized, _ = normalize_document(saved)
    assert normalized["layers"][0]["png"] == layer["png"]
    pixels, _chunks, _stream = check_png(base64.b64decode(layer["png"].split(",", 1)[1]), 320, 256)
    expected = base64.b64decode(result["filePixels"])
    same = pixels == expected
    assert same, first_difference(pixels, expected)

    label = result["label"]
    assert label
    for name in ("unsupported", "compressor", "consumer", "readback", "serialize"):
        failure = result["failures"][name]
        assert failure["rejected"] and failure["message"] == label, (name, failure)
        assert failure["snapshots"] == [[0, 0]], (name, failure)  # the snapshot copy was released
    assert result["recovered"] == {"fresh": True, "exact": exact, "cached": True, "serialize": True}
    assert result["unhandled"] == []
    assert result["nativeEncodes"] == 0  # no fallback to the native, rounding encoder
    library_browser.clean(page, errors)


MEASURE_BODY = r"""
const B = await import('/static/mapmaker/js/brush.js');
const side = D.LIMITS.maxSide;
// Soft, partly transparent strokes from the shipped brush engine (flat colours, synthetic paths).
const paintStrokes = (layer, erase) => {
    const size = layer.canvas.width, engine = new B.StrokeEngine(size, size);
    const colours = ['#3f7a3a', '#c9b27c', '#6d6a63', '#2f5d6e', '#8a5a2b'];
    for (let k = 0; k < 10; k++) {
        const settings = {size: [160, 90, 48, 24, 120][k % 5], opacity: 0.55 + 0.04 * k, softness: 70, pressureEnabled: false,
            material: 'forest', colorEnabled: true, color: colours[k % 5], texture: 0,
            shape: k % 2 ? 'polygon' : 'round', roughness: k % 2 ? 40 : 0, ...(erase && k % 3 === 2 ? {erase: true} : {})};
        engine.begin(layer, settings);
        for (let x = 64; x <= size - 64; x += 8) engine.addPoint(x, (size / 11) * (k + 0.5) + Math.sin(x / 300 + k) * size / 14, null);
        engine.end();
        layer.rev += 1;
    }
    for (const canvas of [engine.base, engine.mask, engine.work, engine.clip]) if (canvas) canvas.width = canvas.height = 0;
};
const alphaStats = (canvas) => {
    let partial = 0, transparent = 0;
    for (let y = 0; y < canvas.height; y += stripe(canvas.width)) {
        const d = pixelsOf(canvas, y, Math.min(stripe(canvas.width), canvas.height - y));
        for (let i = 3; i < d.length; i += 4) { if (d[i] === 0) transparent++; else if (d[i] < 255) partial++; }
    }
    return {partial, transparent};
};
const patterns = [
    ['empty-min', D.LIMITS.minSide, () => {}],
    ['empty-max', side, () => {}],
    ['paint-max', side, (layer) => paintStrokes(layer, false)],
    ['land-max', side, (layer) => {
        const ctx = layer.canvas.getContext('2d');
        ctx.fillStyle = '#7d9a55'; ctx.fillRect(0, 0, side, side);
        paintStrokes(layer, true);
    }],
];
const results = [];
for (const [name, size, paint] of patterns) {
    const layer = {canvas: D.createCanvas(size, size), rev: 0};
    paint(layer);
    const alpha = alphaStats(layer.canvas);
    let started = performance.now();
    const {value: blob, reads} = await recordReads(layer.canvas, () => R.encodeRasterPng(layer.canvas, LIMITS));
    const exactMs = performance.now() - started;
    const bytes = new Uint8Array(await blob.arrayBuffer());
    started = performance.now();
    const native = await new Promise((resolve) => layer.canvas.toBlob(resolve, 'image/png'));  // measurement only
    const nativeMs = performance.now() - started;
    started = performance.now();
    const decoded = await decodeLayer(bytes, size, size);
    const decodeMs = performance.now() - started;
    const exact = compareCanvases(decoded, layer.canvas);
    decoded.width = decoded.height = 0;
    layer.canvas.width = layer.canvas.height = 0;
    results.push({name, size, bytes: bytes.length, exactMs: Math.round(exactMs), decodeMs: Math.round(decodeMs),
        nativeBytes: native ? native.size : null, nativeMs: Math.round(nativeMs), exact, alpha,
        reads: {count: reads.length, max: Math.max(0, ...reads), total: reads.reduce((a, b) => a + b, 0)},
        png: bytes.length <= 16 * MIB ? b64(bytes) : null});
}
return {userAgent: navigator.userAgent, results};
"""


@pytest.mark.parametrize("engine", ENGINES)
def test_maximum_side_layers_measured_with_bounded_readback(site, engines, engine, record_property):
    _app, _ids, _origin, open_page, _cookies = site
    page, errors = open_page(engines(engine))
    measured = page.evaluate(probe(MEASURE_BODY), None)
    report = {"engine": engine, "userAgent": measured["userAgent"],
              "results": [{key: value for key, value in result.items() if key != "png"} for result in measured["results"]]}
    # Evidence, not a budget: elapsed times and sizes are reported and never asserted.
    record_property("fv18_raster_png_measurements", json.dumps(report))
    print("FV18 raster PNG measurements:", json.dumps(report, indent=1), flush=True)

    assert [result["name"] for result in measured["results"]] == ["empty-min", "empty-max", "paint-max", "land-max"]
    for result in measured["results"]:
        name, size = result["name"], result["size"]
        assert result["exact"] == {"changed": 0, "max": 0}, (name, result["exact"])
        assert result["reads"]["max"] <= MIB and result["reads"]["total"] == size * size * 4, (name, result["reads"])
        if name.endswith("-max"):
            assert size == 4096 and result["reads"]["count"] >= 64, (name, result["reads"])
        if name.startswith("empty"):
            assert result["alpha"] == {"partial": 0, "transparent": size * size}, name
        else:
            assert result["alpha"]["partial"] > 0, (name, result["alpha"])  # soft edges were really encoded
        if result["png"] is not None:
            pixels, _chunks, _stream = check_png(base64.b64decode(result["png"]), size, size)
            if name.startswith("empty"):
                assert not any(pixels), name
    library_browser.clean(page, errors)
