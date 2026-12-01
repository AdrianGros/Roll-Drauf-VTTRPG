"""FV12 E05: triangle and seeded random-polygon brush tips with bounded edge roughness.

Apply: docs/DADM_APPLY_FV12_BRUSH_TIPS_2026-11-30.md. The real Kartenwerkstatt is served by the
testing Flask app (production CSP, project API on the disposable test database) in Chromium and
Firefox. The first test reads alpha masks and painted pixels of the shipped brush engine: unchanged
round/square/diamond masks and cache identity at roughness 0, triangle and polygon support,
deterministic seeds, bounded roughness, one shape per stroke, opacity, softness, pressure, clip,
eraser and the unchanged image brush. The journey drives the brush panel with real input at 1440
and 390 px in DE/EN with both default palettes, draws, undoes/redoes one exact step and checks the
v1 file, server normalization, the autosaved draft and the server copy on a second device.
"""
import json
import os
import time

import pytest
from playwright.sync_api import expect, sync_playwright

from tests import test_mapmaker_library_browser as library_browser
from tests.test_mapmaker_browser import _BROWSER_CANDIDATES, _DEFAULT_LIBS, Editor
from vtt.mapmaker_document import normalize_document
from vtt.models.mapmaker_project import MapmakerProject

# Module fixture registration: an assignment, so no imported fixture name is shadowed (F811).
site = library_browser.site

ENGINES = ["chromium", "firefox"]
JOURNEYS = [("chromium", "paper", "de", 1440), ("chromium", "night", "en", 390),
            ("firefox", "paper", "de", 390), ("firefox", "night", "en", 1440)]
TITLE = "FV12 Pinselspitzen"
REGION = (480, 470, 150, 100)
CYCLES = 2
SHAPES = ["round", "square", "diamond", "triangle", "polygon", "image"]
FORBIDDEN = {"roughness", "tipSeed", "shape", "paintBrush", "eraserBrush", "brush"}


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


# ---- engine level: alpha masks and painted pixels -----------------------------------------------

ENGINE_PROBE = """async () => {
    const B = await import('/static/mapmaker/js/brush.js');
    const {createCanvas} = await import('/static/mapmaker/js/document.js');
    const json = JSON.stringify;
    const alphaOf = (canvas, x = 0, y = 0, w = canvas.width, h = canvas.height) =>
        Array.from(canvas.getContext('2d').getImageData(x, y, w, h).data.filter((_, i) => i % 4 === 3));
    const cover = (alpha) => alpha.reduce((sum, value) => sum + value, 0) / 255;
    const differing = (a, b) => a.reduce((n, value, i) => n + (Math.abs(value - b[i]) > 127 ? 1 : 0), 0);
    const beyond = (tip, r, chebyshev = false) => {
        const d = tip.canvas.width, c = d / 2, a = alphaOf(tip.canvas);
        let n = 0;
        for (let y = 0; y < d; y++) for (let x = 0; x < d; x++) {
            const dx = Math.abs(x + .5 - c), dy = Math.abs(y + .5 - c);
            if ((chebyshev ? Math.max(dx, dy) : Math.hypot(dx, dy)) > r + 1 && a[y * d + x]) n++;
        }
        return n;
    };
    // Golden reference: the brush tip exactly as it was drawn before FV12.
    const legacy = (radius, softness, shape) => {
        const r = Math.max(0.5, Math.round(radius * 2) / 2), soft = Math.round(softness);
        const dim = Math.ceil(r * 2) + 2, canvas = createCanvas(dim, dim), ctx = canvas.getContext('2d');
        const c = dim / 2, hardness = 1 - soft / 100;
        if (shape === 'square' || shape === 'diamond') {
            const data = ctx.createImageData(dim, dim);
            for (let y = 0; y < dim; y++) for (let x = 0; x < dim; x++) {
                const dx = Math.abs(x + .5 - c) / r, dy = Math.abs(y + .5 - c) / r;
                const distance = shape === 'square' ? Math.max(dx, dy) : dx + dy;
                const alpha = distance >= 1 ? 0 : distance <= hardness ? 1 : (1 - distance) / Math.max(.001, 1 - hardness);
                const i = (y * dim + x) * 4;
                data.data[i] = data.data[i + 1] = data.data[i + 2] = 255; data.data[i + 3] = Math.round(255 * alpha);
            }
            ctx.putImageData(data, 0, 0);
        } else if (hardness >= 0.99) {
            ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(c, c, r, 0, Math.PI * 2); ctx.fill();
        } else {
            const gradient = ctx.createRadialGradient(c, c, 0, c, c, r);
            gradient.addColorStop(0, 'rgba(255,255,255,1)');
            gradient.addColorStop(Math.max(0, hardness * 0.98), 'rgba(255,255,255,1)');
            gradient.addColorStop(1, 'rgba(255,255,255,0)');
            ctx.fillStyle = gradient; ctx.fillRect(0, 0, dim, dim);
        }
        return alphaOf(canvas);
    };
    const out = {};
    out.legacy = [];
    for (const shape of ['round', 'square', 'diamond']) for (const [radius, softness] of [[20, 0], [20.3, 45], [7.6, 100], [33, 70]]) {
        const tip = B.brushTip(radius, softness, shape, 0, 12345);
        out.legacy.push({shape, radius, softness, same: json(alphaOf(tip.canvas)) === json(legacy(radius, softness, shape)),
            identity: tip === B.brushTip(radius, softness, shape) && tip === B.brushTip(radius, softness, shape, 0, 999)});
    }

    const r = 40, A = 0x1234abcd, S = 0x0badf00d;
    const tri = B.brushTip(r, 0, 'triangle', 0, A), triAlpha = alphaOf(tri.canvas), d = tri.canvas.width, lit = [];
    for (let y = 0; y < d; y++) if (triAlpha.slice(y * d, y * d + d).some(Boolean)) lit.push(y);
    const triSoft = alphaOf(B.brushTip(r, 100, 'triangle', 0, A).canvas);
    out.triangle = {cover: cover(triAlpha), expected: 3 * Math.sqrt(3) / 4 * r * r, top: d / 2 - lit[0], bottom: lit[lit.length - 1] + 1 - d / 2,
        beyond: beyond(tri, r), binary: triAlpha.every((v) => v === 0 || v === 255), seedFree: tri === B.brushTip(r, 0, 'triangle', 0, S),
        vertices: B.tipContour('triangle').points.length, softPartial: triSoft.filter((v) => v > 0 && v < 255).length,
        softMax: Math.max(...triSoft), softCover: cover(triSoft)};

    const poly = B.tipContour('polygon', 0, A), first = json(poly.points);
    for (let s = 1; s <= 20; s++) B.tipContour('polygon', 0, A + s);
    const again = B.tipContour('polygon', 0, A);
    const polyA = alphaOf(B.brushTip(r, 0, 'polygon', 0, A).canvas), polyS = alphaOf(B.brushTip(r, 0, 'polygon', 0, S).canvas);
    const round = alphaOf(B.brushTip(r, 0, 'round').canvas);
    out.polygon = {vertices: poly.points.length, radii: poly.points.map(([x, y]) => Math.hypot(x, y)), regenerated: again !== poly,
        sameSeed: json(again.points) === first, otherSeed: json(B.tipContour('polygon', 0, S).points) !== first,
        seedDiff: differing(polyA, polyS), roundDiff: differing(polyA, round), roundLit: round.filter((v) => v > 127).length,
        beyond: [0, 100].map((soft) => beyond(B.brushTip(r, soft, 'polygon', 0, A), r)),
        keyed: B.brushTip(r, 0, 'polygon', 0, A) !== B.brushTip(r, 0, 'polygon', 0, S)};

    out.rough = {};
    for (const shape of ['round', 'square', 'diamond', 'triangle', 'polygon']) {
        const square = shape === 'square', c60 = B.tipContour(shape, 60, A);
        const reach = c60.points.map(([x, y]) => square ? Math.max(Math.abs(x), Math.abs(y)) : Math.hypot(x, y));
        const m0 = alphaOf(B.brushTip(r, 0, shape, 0, A).canvas), m30 = alphaOf(B.brushTip(r, 0, shape, 30, A).canvas);
        const m100 = alphaOf(B.brushTip(r, 0, shape, 100, A).canvas);
        out.rough[shape] = {samples: c60.points.length, base: B.tipContour(shape, 0, A).points.length, reach: Math.max(...reach),
            covers: [cover(m0), cover(m30), cover(m100)], lit: m0.filter((v) => v > 127).length, changed: differing(m0, m30),
            outside: m30.filter((v, i) => v && !m0[i]).length + m100.filter((v, i) => v && !m0[i]).length,
            beyond: beyond(B.brushTip(r, 0, shape, 100, A), r, square), binary: m100.every((v) => v === 0 || v === 255),
            seeded: differing(m30, alphaOf(B.brushTip(r, 0, shape, 30, S).canvas))};
    }
    out.clamp = [B.tipRoughness(250), B.tipRoughness(-5), B.tipRoughness('x'), B.tipRoughness(33.4)];

    const red = {size: 40, opacity: 1, softness: 0, pressureEnabled: false, material: 'forest', colorEnabled: true, color: '#ff0000', texture: 0};
    const layerOf = (fill) => { const canvas = createCanvas(256, 128); if (fill) fill(canvas.getContext('2d')); return {canvas, rev: 0}; };
    const px = (canvas, x, y) => [...canvas.getContext('2d').getImageData(x, y, 1, 1).data];
    {
        // One stroke: the seed is frozen at the first dab and reused for every later dab and radius.
        const layer = layerOf(), engine = new B.StrokeEngine(256, 128), settings = {...red, shape: 'polygon', roughness: 50};
        engine.begin(layer, settings); settings.shape = 'round'; settings.roughness = 0;
        engine.addPoint(40, 64, null);
        const seed = engine.active.settings.tipSeed;
        engine.dab(120, 64, 20, 1); engine.dab(200, 64, 12, 1);
        const committed = !!engine.end();
        const tip20 = alphaOf(B.brushTip(20, 0, 'polygon', 50, seed).canvas), tip12 = alphaOf(B.brushTip(12, 0, 'polygon', 50, seed).canvas);
        const patch = (x, y, size) => json(alphaOf(engine.mask, x, y, size, size));
        const second = new B.StrokeEngine(256, 128);
        second.begin(layerOf(), {...red, shape: 'polygon', roughness: 50}); second.addPoint(90, 30, null);
        const other = second.active.settings.tipSeed; second.end();
        out.flicker = {derived: seed === B.strokeSeed(40, 64), first: patch(19, 43, 42) === json(tip20), repeat: patch(99, 43, 42) === json(tip20),
            smaller: patch(187, 51, 26) === json(tip12), lit: tip20.filter(Boolean).length, center: px(layer.canvas, 40, 64), committed,
            otherSeed: other !== seed, otherShape: json(B.tipContour('polygon', 50, other).points) !== json(B.tipContour('polygon', 50, seed).points)};
    }
    {
        const layer = layerOf(), engine = new B.StrokeEngine(256, 128);
        engine.begin(layer, {...red, opacity: .5, shape: 'triangle', roughness: 0});
        for (let x = 40; x <= 200; x += 4) engine.addPoint(x, 64, null);
        engine.end();
        out.opacity = px(layer.canvas, 120, 64);
    }
    {
        const clip = createCanvas(256, 128); clip.getContext('2d').fillStyle = '#fff'; clip.getContext('2d').fillRect(0, 0, 128, 128);
        const layer = layerOf((ctx) => { ctx.fillStyle = '#0000ff'; ctx.fillRect(150, 0, 106, 128); }), engine = new B.StrokeEngine(256, 128);
        engine.begin(layer, {...red, shape: 'polygon', roughness: 30}, {canvas: clip});
        for (let x = 40; x <= 220; x += 4) engine.addPoint(x, 64, null);
        engine.end();
        out.clip = {inside: px(layer.canvas, 80, 64), outside: px(layer.canvas, 140, 64), kept: px(layer.canvas, 200, 64)};
    }
    {
        const layer = layerOf(), engine = new B.StrokeEngine(256, 128);
        engine.begin(layer, {...red, pressureEnabled: true, shape: 'triangle', roughness: 40});
        engine.addPoint(60, 64, 0.2);
        const seed = engine.active.settings.tipSeed; engine.end();
        const light = B.brushTip(8, 0, 'triangle', 40, seed), size = light.canvas.width;
        out.pressure = {center: px(layer.canvas, 60, 64), size,
            mask: json(alphaOf(engine.mask, 60 - light.offset, 64 - light.offset, size, size).map((v) => v > 0)) === json(alphaOf(light.canvas).map((v) => v > 0))};
    }
    {
        const source = createCanvas(8, 8); source.getContext('2d').fillStyle = '#00ff00'; source.getContext('2d').fillRect(0, 0, 8, 8);
        const paint = (extra) => {
            // A fresh image brush per stroke: no cached image tip can hide a roughness effect.
            const image = B.imageBrush(source, null, 'Synthetic green');
            const layer = layerOf(), engine = new B.StrokeEngine(256, 128);
            engine.begin(layer, {size: 40, opacity: 1, softness: 30, pressureEnabled: false, material: 'forest', shape: 'image', image, ...extra});
            for (let x = 40; x <= 200; x += 6) engine.addPoint(x, 64, null);
            engine.end();
            return Array.from(layer.canvas.getContext('2d').getImageData(0, 0, 256, 128).data);
        };
        const plain = paint({}), rough = paint({roughness: 80}), seeded = paint({roughness: 100, tipSeed: 7});
        const at = (64 * 256 + 120) * 4;
        out.image = {same: json(plain) === json(rough) && json(plain) === json(seeded), center: plain.slice(at, at + 4),
            painted: plain.filter((v, i) => i % 4 === 3 && v > 0).length};
    }
    {
        const layer = layerOf((ctx) => { ctx.fillStyle = '#0000ff'; ctx.fillRect(0, 0, 256, 128); }), engine = new B.StrokeEngine(256, 128);
        engine.begin(layer, {size: 40, opacity: 1, softness: 0, pressureEnabled: false, shape: 'triangle', roughness: 0, erase: true});
        engine.addPoint(128, 64, null); engine.end();
        out.eraser = {center: px(layer.canvas, 128, 64)[3], apex: px(layer.canvas, 128, 49)[3], belowBase: px(layer.canvas, 128, 79)[3],
            side: px(layer.canvas, 114, 54)[3], far: px(layer.canvas, 20, 20)[3]};
    }
    return out;
}"""


@pytest.mark.parametrize("engine", ENGINES)
def test_tip_masks_seeds_roughness_and_stroke_pixels(site, engines, engine):
    _app, _ids, _origin, open_page, _cookies = site
    page, errors = open_page(engines(engine))
    result = page.evaluate(ENGINE_PROBE)

    # Unchanged round/square/diamond masks and cache identity at roughness 0.
    assert len(result["legacy"]) == 12
    for entry in result["legacy"]:
        assert entry["same"], entry
        assert entry["identity"], entry

    # Triangle: upward equilateral contour inside the dab radius, hard edge, seed irrelevant.
    tri, r = result["triangle"], 40
    assert tri["vertices"] == 3
    assert abs(tri["cover"] - tri["expected"]) / tri["expected"] < 0.05
    assert tri["top"] >= 0.9 * r and 0.4 * r <= tri["bottom"] <= 0.5 * r + 1
    assert tri["beyond"] == 0 and tri["binary"] and tri["seedFree"]
    # Softness feathers the same contour.
    assert tri["softPartial"] > 500 and tri["softMax"] >= 240 and tri["softCover"] < tri["cover"]

    # Random polygon: six vertices within the radius, deterministic per seed, visibly not round.
    poly = result["polygon"]
    assert poly["vertices"] == 6
    assert max(poly["radii"]) == pytest.approx(1.0, abs=1e-9) and min(poly["radii"]) >= 0.5
    assert poly["regenerated"] and poly["sameSeed"] and poly["otherSeed"] and poly["keyed"]
    assert poly["seedDiff"] > 0.02 * poly["roundLit"]
    assert poly["roundDiff"] > 0.1 * poly["roundLit"]
    assert poly["beyond"] == [0, 0]

    # Roughness: at most 32 samples, inward only, monotonic, seeded, never beyond the extent.
    for shape, rough in result["rough"].items():
        assert rough["base"] <= rough["samples"] <= 32 and rough["samples"] >= 30, shape
        assert rough["reach"] <= 1 + 1e-9, shape
        assert rough["covers"][0] > rough["covers"][1] > rough["covers"][2], shape
        assert rough["changed"] > 0.01 * rough["lit"], shape
        assert rough["outside"] == 0 and rough["beyond"] == 0 and rough["binary"], shape
        assert rough["seeded"] > 0, shape
    assert result["clamp"] == [100, 0, 0, 33]

    # One stroke keeps one shape for every dab and radius; another stroke gets another polygon.
    flicker = result["flicker"]
    assert flicker["derived"] and flicker["first"] and flicker["repeat"] and flicker["smaller"]
    assert flicker["lit"] > 200 and flicker["committed"]
    assert flicker["center"] == [255, 0, 0, 255]
    assert flicker["otherSeed"] and flicker["otherShape"]

    # Opacity composites once per stroke; the clip keeps pixels outside; pressure scales the dab.
    assert result["opacity"] == [255, 0, 0, 128]
    assert result["clip"] == {"inside": [255, 0, 0, 255], "outside": [0, 0, 0, 0], "kept": [0, 0, 255, 255]}
    pressure = result["pressure"]
    assert pressure["mask"] and pressure["size"] == 18
    assert pressure["center"][0] >= 250 and pressure["center"][1] <= 4 and 116 <= pressure["center"][3] <= 128

    # Image brush pixels and original colours are unchanged; roughness has no effect on them.
    image = result["image"]
    assert image["same"] and image["painted"] > 1000
    assert image["center"] == [0, 255, 0, 255]

    # The eraser removes the triangle contour only.
    assert result["eraser"] == {"center": 0, "apex": 0, "belowBase": 255, "side": 255, "far": 255}
    library_browser.clean(page, errors)


# ---- UI journey ----------------------------------------------------------------------------------

def steps(ed):
    return ed.summary()["historySteps"]


def undo(ed):
    ed.page.locator("#mapCanvas").focus()
    ed.page.keyboard.press("Control+z")


def redo(ed):
    ed.page.locator("#mapCanvas").focus()
    ed.page.keyboard.press("Control+Shift+z")


def show_tools(page, width):
    """On narrow screens the tool controls live in the bottom sheet (clicking the open tab closes it)."""
    if width >= 600:
        return
    if page.locator("#app").get_attribute("data-sheet") == "open" and page.locator("#tab-tool").get_attribute("aria-selected") == "true":
        return
    page.locator("#tab-tool").click()
    expect(page.locator("#app")).to_have_attribute("data-sheet", "open")


def hide_sheet(page, width):
    if width >= 600:
        return
    show_tools(page, width)
    page.locator("#tab-tool").click()
    expect(page.locator("#app")).not_to_have_attribute("data-sheet", "open")


def reachable(page, selector):
    control = page.locator(selector)
    control.scroll_into_view_if_needed()
    expect(control).to_be_visible()
    box, viewport = control.bounding_box(), page.viewport_size
    assert box and box["width"] > 0 and box["height"] > 0, selector
    assert box["x"] >= 0 and box["x"] + box["width"] <= viewport["width"] + 0.5, (selector, box)
    assert box["y"] >= 0 and box["y"] + box["height"] <= viewport["height"] + 0.5, (selector, box)


def preview(page):
    """Digest of the shared brush preview canvas."""
    return page.evaluate("""() => {
        const canvas = document.getElementById('brushPreview');
        const data = canvas.getContext('2d').getImageData(0, 0, canvas.width, canvas.height).data;
        let hash = 2166136261;
        for (let i = 0; i < data.length; i++) { hash ^= data[i]; hash = Math.imul(hash, 16777619); }
        return `${hash >>> 0}:${data.length}`;
    }""")


def key_names(value):
    if isinstance(value, dict):
        return set(value).union(*(key_names(entry) for entry in value.values()))
    if isinstance(value, list):
        return set().union(*(key_names(entry) for entry in value))
    return set()


def assert_raster_only_change(before, after, exact_keys=True):
    """Same project structure and no brush setting; only raster pixel payloads changed."""
    assert set(after) == set(before)
    assert not FORBIDDEN & key_names(after), FORBIDDEN & key_names(after)
    if exact_keys:
        assert key_names(after) == key_names(before)
    assert [(layer["id"], layer["kind"]) for layer in after["layers"]] == [(layer["id"], layer["kind"]) for layer in before["layers"]]
    old = {layer["id"]: layer for layer in before["layers"]}
    changed = [layer for layer in after["layers"] if layer != old[layer["id"]]]
    assert changed and all(layer["kind"] == "raster" for layer in changed)
    if exact_keys:
        for layer in changed:
            assert {key for key in layer if layer[key] != old[layer["id"]][key]} == {"png"}
    return [layer["id"] for layer in changed]


def save_v1_file(page, path):
    page.locator("#fileMenuBtn").click()
    with page.expect_download() as pending:
        page.locator("#saveBtn").click()
    pending.value.save_as(path)
    return json.loads(path.read_text())


def wait_for_library_copy(app, page, timeout=20.0):
    """Language-neutral: the project row exists and the save button is enabled again (not busy)."""
    deadline = time.monotonic() + timeout
    while True:
        with app.app_context():
            count = MapmakerProject.query.count()
        if count == 1 and page.locator("#cloudSave").is_enabled():
            return
        if time.monotonic() > deadline:
            raise AssertionError("library copy was not saved")
        page.wait_for_timeout(50)


@pytest.mark.parametrize("engine,theme,language,width", JOURNEYS, ids=[f"{e}-{t}-{lang}-{w}" for e, t, lang, w in JOURNEYS])
def test_tip_choices_draw_undo_redo_and_persist_as_raster_pixels(site, engines, tmp_path, engine, theme, language, width):
    app, _ids, _origin, open_page, _cookies = site
    instance = engines(engine)
    preferences = {"theme": theme, "language": language}
    page, errors = open_page(instance, width=width, preferences=preferences)
    expect(page.locator("html")).to_have_attribute("lang", language)
    ed = Editor(page.context, page, errors)
    page.locator("#newEmpty").click()
    expect(page.locator("#newDialog")).to_be_hidden()
    page.locator("#mapTitle").fill(TITLE)
    shape, rough, out = page.locator("#brushShape"), page.locator("#brushRoughness"), page.locator("#brushRoughnessOut")

    # ---- the existing tip select gains two choices, plus a linked roughness range ---------------
    show_tools(page, width)
    assert shape.locator("option").evaluate_all("(options) => options.map((option) => option.value)") == SHAPES
    expect(shape).to_have_value("round")
    expect(rough).to_have_value("0")
    expect(rough).to_be_enabled()
    expect(out).to_have_text("0 %")
    expect(page.locator("#brushRoughnessLabel")).not_to_be_empty()
    for selector in ("#brushShape", "#brushRoughness", "#brushRoughnessOut", "#brushPreview"):
        reachable(page, selector)

    # The shared preview shows each contour with its fixed seed: deterministic when re-chosen.
    previews = {}
    for choice in ("triangle", "round", "polygon"):
        shape.select_option(choice)
        expect(shape).to_have_value(choice)
        previews[choice] = preview(page)
    assert len(set(previews.values())) == 3
    shape.select_option("round")
    assert preview(page) == previews["round"]
    shape.select_option("polygon")
    assert preview(page) == previews["polygon"]

    rough.focus()
    page.keyboard.press("End")
    expect(rough).to_have_value("100")
    expect(out).to_have_text("100 %")
    roughest = preview(page)
    assert roughest != previews["polygon"]
    page.keyboard.press("Home")
    expect(rough).to_have_value("0")
    assert preview(page) == previews["polygon"]
    for _ in range(40):
        page.keyboard.press("ArrowRight")
    expect(rough).to_have_value("40")
    expect(out).to_have_text("40 %")
    brush_preview = preview(page)
    assert brush_preview not in (previews["polygon"], roughest)

    # ---- the eraser keeps its own tip and roughness ---------------------------------------------
    ed.tool("eraser")
    show_tools(page, width)
    expect(shape).to_have_value("round")
    expect(rough).to_have_value("0")
    expect(rough).to_be_enabled()
    shape.select_option("diamond")
    ed.set_range("#brushRoughness", 25)
    expect(out).to_have_text("25 %")
    ed.tool("brush")
    show_tools(page, width)
    expect(shape).to_have_value("polygon")
    expect(rough).to_have_value("40")
    expect(out).to_have_text("40 %")
    assert preview(page) == brush_preview
    ed.tool("eraser")
    expect(shape).to_have_value("diamond")
    expect(rough).to_have_value("25")
    ed.tool("brush")
    expect(rough).to_have_value("40")

    # ---- roughness is disabled for the image brush and returns with a material ------------------
    ed.tool("stamp")
    show_tools(page, width)
    page.locator(".mm-stamp").first.click()
    page.locator("#stampAsBrush").click()
    expect(shape).to_have_value("image")
    expect(rough).to_be_disabled()
    expect(rough).to_have_value("40")
    show_tools(page, width)
    page.locator('.mm-swatch[data-material="forest"]').click()
    expect(shape).to_have_value("round")
    expect(rough).to_be_enabled()
    expect(rough).to_have_value("40")
    shape.select_option("polygon")
    ed.set_range("#brushSoftness", 0)
    ed.set_range("#brushOpacity", 100)

    # ---- draw through the canvas, then Undo/Redo exactly one step -------------------------------
    hide_sheet(page, width)
    baseline = save_v1_file(page, tmp_path / "fv12-before.rdmap.json")
    before = ed.region(*REGION)
    base = steps(ed)
    ed.drag([(500, 500), (600, 520)])
    after = ed.region(*REGION)
    assert sum(1 for i in range(0, len(after), 4) if after[i:i + 3] != before[i:i + 3]) > 500
    assert steps(ed) == base + 1
    for _ in range(CYCLES):
        undo(ed)
        assert ed.region(*REGION) == before and steps(ed) == base
        redo(ed)
        assert ed.region(*REGION) == after and steps(ed) == base + 1

    # ---- v1 file and server normalization: raster pixels only, no brush settings ----------------
    saved_path = tmp_path / "fv12-after.rdmap.json"
    saved = save_v1_file(page, saved_path)
    assert saved["format"] == "rd-mapmaker" and saved["version"] == 1
    changed = assert_raster_only_change(baseline, saved)
    normalized_before, _ = normalize_document(baseline)
    normalized_after, _ = normalize_document(saved)
    assert assert_raster_only_change(normalized_before, normalized_after, exact_keys=False) == changed

    generation = ed.summary()["generation"]
    page.locator("#fileInput").set_input_files(saved_path)
    page.wait_for_function("(g) => { const s = window.rdMapmaker.summary(); return s.generation > g && s.historySteps === 0; }", arg=generation)
    assert ed.region(*REGION) == after

    # ---- autosaved draft after reload; transient brush settings return to their defaults --------
    expect(page.locator("#saveStatus")).to_have_attribute("data-state", "saved", timeout=15000)
    page.reload()
    page.wait_for_selector("#restoreDialog[open]")
    page.locator("#restoreYes").click()
    page.wait_for_selector("#app[data-state=ready]")
    expect(page.locator("#mapTitle")).to_have_value(TITLE)
    assert ed.region(*REGION) == after
    expect(shape).to_have_value("round")
    expect(rough).to_have_value("0")

    # ---- server copy, opened on a second device -------------------------------------------------
    page.locator("#fileMenuBtn").click()
    page.locator("#cloudSaveMenu").click()
    wait_for_library_copy(app, page)
    other, other_errors = open_page(instance, width=width, preferences=preferences)
    other.locator("#libraryList .mm-btn-primary").click()
    expect(other.locator("#mapTitle")).to_have_value(TITLE)
    assert Editor(other.context, other, other_errors).region(*REGION) == after

    library_browser.clean(page, errors)
    library_browser.clean(other, other_errors)
