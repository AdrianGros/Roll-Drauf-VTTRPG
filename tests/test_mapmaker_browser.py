"""Browser regression suite for the Kartenwerkstatt prototype (vtt/static/mapmaker).

Runs the real editor in headless Chromium, served (a) by a stdlib static server
rooted at vtt/static that sends the app's production CSP header (preview mode,
no Flask needed) and (b) by the Flask app itself when it is importable.
Assertions read rendered pixels from the editor's composite canvas and drive
the UI with real pointer/keyboard input.

Environment knobs: PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH (browser binary),
MAPMAKER_BROWSER_LIBS (extra LD_LIBRARY_PATH for the browser), VTT_PROOF_DIR
(screenshots).
"""

import base64
import io
import functools
import json
import os
import re
import struct
import threading
import time
import zipfile
import zlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import expect, sync_playwright  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "vtt" / "static"
PREVIEW_PATH = "/mapmaker/"
FLASK_PATH = "/static/mapmaker/index.html"

SEA_A = (1500, 290)      # open sea north of the mountains
SEA_B = (1800, 1450)     # open sea south-east
LAND = (1000, 1000)      # plain land without terrain paint
ISLAND = (266, 309)      # small north-western island (meadow on land)

_BROWSER_CANDIDATES = (
    "/home/admin/.cache/ms-playwright/chromium_headless_shell-1234/chrome-headless-shell-linux64/chrome-headless-shell",
    "/home/admin/.cache/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell",
)
_DEFAULT_LIBS = "/tmp/roll-drauf-mapmaker/browser-libs/usr/lib/x86_64-linux-gnu"

CSP_PROBE = """
window.__csp = [];
document.addEventListener('securitypolicyviolation', (e) => window.__csp.push(e.violatedDirective + ' ' + e.blockedURI));
"""


def _app_csp():
    source = (ROOT / "vtt" / "__init__.py").read_text(encoding="utf-8")
    match = re.search(r"Content-Security-Policy'\] = \"([^\"]+)\"", source)
    assert match, "CSP header not found in vtt/__init__.py"
    return match.group(1)


class _PreviewHandler(SimpleHTTPRequestHandler):
    csp = ""

    def do_GET(self):
        # This server intentionally has no Flask API. Supply the public optional
        # branding projection used by the shared display preferences; production
        # behavior is exercised by the Flask/live journeys separately.
        if self.path.split('?', 1)[0] == '/api/theme/settings':
            payload = b'{"theme":null}'
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        return super().do_GET()

    def end_headers(self):
        self.send_header("Content-Security-Policy", self.csp)
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def preview_origin():
    handler = type("Handler", (_PreviewHandler,), {"csp": _app_csp()})
    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(handler, directory=str(STATIC)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()


@pytest.fixture(scope="module")
def browser():
    executable = os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH") or next(
        (path for path in _BROWSER_CANDIDATES if os.path.exists(path)), None)
    env = dict(os.environ)
    libs = os.environ.get("MAPMAKER_BROWSER_LIBS") or (_DEFAULT_LIBS if os.path.isdir(_DEFAULT_LIBS) else "")
    if libs:
        env["LD_LIBRARY_PATH"] = libs + (":" + env["LD_LIBRARY_PATH"] if env.get("LD_LIBRARY_PATH") else "")
    with sync_playwright() as p:
        instance = p.chromium.launch(headless=True, args=["--no-sandbox"], executable_path=executable, env=env)
        yield instance
        instance.close()


class Editor:
    def __init__(self, context, page, errors):
        self.context = context
        self.page = page
        self.errors = errors

    # --- reading state ---
    def summary(self):
        return self.page.evaluate("() => window.rdMapmaker.summary()")

    def region(self, x, y, w=1, h=1):
        return self.page.evaluate("([x, y, w, h]) => window.rdMapmaker.sampleRegion(x, y, w, h)", [x, y, w, h])

    def pixel(self, x, y):
        return self.region(x, y)[:3]

    def client(self, x, y):
        point = self.page.evaluate("([x, y]) => window.rdMapmaker.docToClient(x, y)", [x, y])
        return point["x"], point["y"]

    # --- input ---
    def tool(self, name):
        self.page.locator(f".mm-tool[data-tool={name}]").click()

    def stamp_options(self):
        disclosure = self.page.locator('#stampAdvanced')
        if disclosure.get_attribute('open') is None:
            disclosure.locator('summary').click()

    def tab(self, name):
        self.page.get_by_role("tab", name=name).click()

    def set_range(self, selector, value):
        self.page.locator(selector).evaluate(
            "(el, v) => { el.value = String(v); el.dispatchEvent(new Event('input', {bubbles: true})); el.dispatchEvent(new Event('change', {bubbles: true})); }",
            value)

    def drag(self, points, steps=6):
        mouse = self.page.mouse
        mouse.move(*self.client(*points[0]))
        mouse.down()
        for point in points[1:]:
            mouse.move(*self.client(*point), steps=steps)
        mouse.up()

    def click_doc(self, x, y):
        self.page.mouse.click(*self.client(x, y))

    def pointer(self, events):
        """Dispatch synthetic pointer events (pen pressure, multi-touch) on the canvas."""
        self.page.evaluate(
            """(events) => {
                const canvas = document.getElementById('mapCanvas');
                for (const e of events) {
                    const p = window.rdMapmaker.docToClient(e.x, e.y);
                    canvas.dispatchEvent(new PointerEvent(e.type, {
                        bubbles: true, cancelable: true, composed: true,
                        pointerId: e.id, pointerType: e.kind, isPrimary: !!e.primary,
                        pressure: e.pressure ?? 0.5, clientX: p.x, clientY: p.y,
                        button: e.type === 'pointermove' ? -1 : 0, buttons: e.type === 'pointerup' ? 0 : 1,
                    }));
                }
            }""",
            events)

    def menu(self, item):
        self.page.locator("#fileMenuBtn").click()
        self.page.locator("#fileMenuList").get_by_role("button", name=item).click()

    def assert_clean(self):
        csp = self.page.evaluate("() => window.__csp || []")
        assert not csp, csp
        assert not self.errors, self.errors

    def proof(self, name):
        directory = os.environ.get("VTT_PROOF_DIR")
        if directory:
            self.page.screenshot(path=os.path.join(directory, f"mapmaker-{name}.png"))


@pytest.fixture
def open_editor(browser, preview_origin):
    contexts = []

    def _open(width=1440, origin=None, path=PREVIEW_PATH, init_script=None, route=None, allow_errors=(), choose_template=True):
        context = browser.new_context(viewport={"width": width, "height": 900 if width > 600 else 844},
                                      accept_downloads=True, reduced_motion="reduce")
        contexts.append(context)
        context.add_init_script(CSP_PROBE)
        if init_script:
            context.add_init_script(init_script)
        page = context.new_page()
        page.set_default_timeout(20000)
        if route:
            page.route(*route)
        errors = []
        page.on("pageerror", lambda error: errors.append(f"pageerror: {error}"))

        def on_console(message):
            if message.type == "error" and not any(token in message.text for token in allow_errors):
                errors.append(f"console: {message.text}")

        page.on("console", on_console)
        page.goto((origin or preview_origin) + path)
        page.wait_for_selector("#app[data-state=ready]")
        if choose_template:
            page.locator("#newStarter").click()
            expect(page.locator("#newDialog")).to_be_hidden()
        return Editor(context, page, errors)

    yield _open
    for context in contexts:
        context.close()


def _diff_count(a, b, threshold=12):
    return sum(1 for i in range(0, len(a), 4) if abs(a[i] - b[i]) + abs(a[i + 1] - b[i + 1]) + abs(a[i + 2] - b[i + 2]) > threshold)


def _mean_delta(a, b):
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


def _png_size(data):
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    assert data[12:16] == b"IHDR"
    return struct.unpack(">II", data[16:24])


def _is_sea(rgb):
    return rgb[2] > rgb[0]


def _wait_until(ed, expression, timeout=15.0, arg=None):
    """Poll a JS function (CSP forbids Playwright's string-eval waiters)."""
    deadline = time.monotonic() + timeout
    while True:
        value = ed.page.evaluate(expression, arg)
        if value:
            return value
        if time.monotonic() > deadline:
            raise AssertionError(f"timed out waiting for {expression}")
        ed.page.wait_for_timeout(50)


# Holds native PNG callbacks and streaming PNG results until released (deterministic async encoding).
HOLD_TO_BLOB = """() => {
    const original = HTMLCanvasElement.prototype.toBlob;
    window.__held = [];
    window.__hold = true;
    HTMLCanvasElement.prototype.toBlob = function (callback, ...args) {
        if (!window.__hold) return original.call(this, callback, ...args);
        return original.call(this, (blob) => window.__held.push(() => callback(blob)), ...args);
    };
    // Exact raster PNGs stream through CompressionStream instead of native canvas.toBlob.
    // One gate per encoder keeps the same in-flight persistence barrier and release queue.
    const NativeCompressionStream = globalThis.CompressionStream;
    if (typeof NativeCompressionStream === 'function') {
        globalThis.CompressionStream = class extends NativeCompressionStream {
            constructor(...args) {
                super(...args);
                if (!window.__hold || args[0] !== 'deflate') return;
                const gate = new Promise((resume) => window.__held.push(resume));
                const readable = this.readable.pipeThrough(new TransformStream({
                    async transform(chunk, controller) { await gate; controller.enqueue(chunk); },
                }));
                Object.defineProperty(this, 'readable', { value: readable });
            }
        };
    }
    window.__release = () => {
        window.__hold = false;
        const held = window.__held.splice(0);
        held.forEach((resume) => resume());
        return held.length;
    };
}"""

READ_DRAFT = """() => new Promise((resolve, reject) => {
    const open = indexedDB.open('rd-mapmaker', 1);
    open.onerror = () => reject(open.error);
    open.onsuccess = () => {
        const get = open.result.transaction('drafts').objectStore('drafts').get('autosave');
        get.onerror = () => reject(get.error);
        get.onsuccess = () => {
            const draft = get.result;
            resolve(draft ? { title: draft.doc.meta.title, items: draft.doc.layers.filter((l) => l.items).flatMap((l) => l.items) } : null);
        };
    };
})"""

BEFOREUNLOAD_BLOCKS = """() => {
    const event = new Event('beforeunload', { cancelable: true });
    window.dispatchEvent(event);
    return event.defaultPrevented;
}"""

BLOCK_IDB = "IDBFactory.prototype.open = function () { throw new DOMException('blockiert', 'SecurityError'); };"


def _png_rgba_blank(w, h):
    raw = (b"\x00" + b"\x00" * (w * 4)) * h
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")


# ---------------------------------------------------------------------------


@pytest.mark.parametrize("width", [1440, 390])
def test_starter_map_renders_with_places_and_no_errors(open_editor, width):
    ed = open_editor(width)
    summary = ed.summary()
    assert summary["title"] == "Die Silbermark"
    assert summary["size"] == {"w": 2400, "h": 1600}
    assert len(summary["places"]) >= 6
    assert {"Hohenfurt", "Möwenhafen", "Rabenfels"} <= set(summary["places"])
    assert summary["stamps"] > 30
    assert [layer["name"] for layer in summary["layers"]] == ["Land", "Gelände", "Flüsse & Wege", "Symbole", "Beschriftung"]
    assert _is_sea(ed.pixel(*SEA_A)) and not _is_sea(ed.pixel(*LAND))
    assert any(item.get("asset", "").startswith("kenney:") for item in summary["items"]), "curated stamps are the primary palette"
    expect(ed.page.locator("#saveStatus")).to_have_attribute("data-state", "idle")
    ed.tab("Orte")
    expect(ed.page.locator("#placeList .mm-place")).to_have_count(len(summary["places"]))
    expect(ed.page.locator("#placeList")).to_contain_text("Hohenfurt")
    for tool in ("pan", "brush", "eraser", "stamp", "label", "select"):
        expect(ed.page.locator(f".mm-tool[data-tool={tool}]")).to_be_in_viewport()
    overflow = ed.page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    assert overflow <= 1, overflow
    ed.proof(f"starter-{width}")
    ed.assert_clean()


def test_brush_stroke_undo_redo_restores_exact_pixels(open_editor):
    ed = open_editor()
    x, y = SEA_A
    box = (x - 160, y - 60, 320, 120)
    before = ed.region(*box)
    ed.tool("brush")
    expect(ed.page.locator("#brushTarget")).to_have_text("Gelände")
    ed.page.locator(".mm-swatch[data-material=forest]").click()
    ed.set_range("#brushSize", 60)
    ed.drag([(x - 120, y), (x, y + 10), (x + 120, y)])
    painted = ed.region(*box)
    assert _diff_count(before, painted) > 2000
    expect(ed.page.locator("#undoBtn")).to_be_enabled()
    ed.page.locator("#undoBtn").click()
    assert ed.region(*box) == before, "undo must restore the exact pixels"
    ed.page.keyboard.press("Control+Shift+Z")
    assert ed.region(*box) == painted, "redo must reapply the stroke"
    ed.page.keyboard.press("Control+z")
    assert ed.region(*box) == before
    ed.page.keyboard.press("Control+y")
    assert ed.region(*box) == painted
    ed.assert_clean()


def test_brush_size_opacity_and_softness_change_the_result(open_editor):
    ed = open_editor()
    ed.tool("brush")
    ed.page.locator(".mm-swatch[data-material=snow]").click()
    ax, ay = SEA_A
    bx, by = SEA_B

    def dab(cx, cy, size, opacity, softness):
        ed.set_range("#brushSize", size)
        ed.set_range("#brushOpacity", opacity)
        ed.set_range("#brushSoftness", softness)
        box = (cx - 70, cy - 70, 140, 140)
        before = ed.region(*box)
        ed.click_doc(cx, cy)
        return before, ed.region(*box)

    small = dab(ax - 120, ay, 20, 100, 0)
    large = dab(ax + 40, ay, 110, 100, 0)
    assert _diff_count(*large) > 4 * _diff_count(*small)

    strong = dab(bx - 100, by, 90, 100, 0)
    faint = dab(bx + 60, by, 90, 25, 0)
    assert _mean_delta(*strong) > 2.5 * _mean_delta(*faint)

    # a feathered tip leaves the outer ring much weaker than a hard tip
    hard_before, hard_after = dab(ax + 200, ay, 100, 100, 0)
    soft_before, soft_after = dab(ax + 380, ay, 100, 100, 100)
    ring = lambda before, after: _mean_delta(before[4 * (70 * 140 + 112): 4 * (70 * 140 + 116)], after[4 * (70 * 140 + 112): 4 * (70 * 140 + 116)])  # noqa: E731
    assert ring(hard_before, hard_after) > 2 * ring(soft_before, soft_after)
    ed.assert_clean()


def test_pen_pressure_scales_the_dab(open_editor):
    ed = open_editor()
    ed.tool("brush")
    ed.page.locator(".mm-swatch[data-material=snow]").click()
    ed.set_range("#brushSize", 100)
    ed.set_range("#brushSoftness", 0)
    expect(ed.page.locator("#pressureRow")).to_be_hidden()
    results = []
    for offset, pressure in ((-90, 0.2), (90, 1.0)):
        cx, cy = SEA_A[0] + offset, SEA_A[1]
        box = (cx - 60, cy - 60, 120, 120)
        before = ed.region(*box)
        ed.pointer([
            {"type": "pointerdown", "id": 7, "kind": "pen", "primary": True, "pressure": pressure, "x": cx, "y": cy},
            {"type": "pointerup", "id": 7, "kind": "pen", "primary": True, "pressure": 0, "x": cx, "y": cy},
        ])
        results.append(_diff_count(before, ed.region(*box)))
    expect(ed.page.locator("#pressureRow")).to_be_visible()
    low, high = results
    assert low > 0 and high > 3 * low, results
    ed.assert_clean()


def test_second_finger_cancels_the_stroke_and_pinch_zooms(open_editor):
    ed = open_editor()
    ed.tool("brush")
    x, y = SEA_A
    box = (x - 200, y - 80, 400, 160)
    before = ed.region(*box)
    zoom_before = ed.summary()["zoom"]
    ed.pointer([
        {"type": "pointerdown", "id": 21, "kind": "touch", "primary": True, "x": x - 150, "y": y},
        {"type": "pointermove", "id": 21, "kind": "touch", "primary": True, "x": x - 60, "y": y},
        {"type": "pointermove", "id": 21, "kind": "touch", "primary": True, "x": x, "y": y},
    ])
    assert _diff_count(before, ed.region(*box)) > 500, "first finger paints live"
    ed.pointer([
        {"type": "pointerdown", "id": 22, "kind": "touch", "primary": False, "x": x + 150, "y": y},
        {"type": "pointermove", "id": 21, "kind": "touch", "primary": True, "x": x - 250, "y": y},
        {"type": "pointermove", "id": 22, "kind": "touch", "primary": False, "x": x + 250, "y": y},
        {"type": "pointerup", "id": 22, "kind": "touch", "primary": False, "x": x + 250, "y": y},
        {"type": "pointerup", "id": 21, "kind": "touch", "primary": True, "x": x - 250, "y": y},
    ])
    assert ed.region(*box) == before, "the partial stroke must be reverted"
    summary = ed.summary()
    assert summary["historySteps"] == 0
    assert summary["zoom"] > zoom_before * 1.3
    ed.assert_clean()


def test_eraser_on_land_layer_reveals_the_sea(open_editor):
    ed = open_editor()
    assert not _is_sea(ed.pixel(*ISLAND))
    ed.tab("Ebenen")
    ed.page.get_by_role("button", name="Gelände ausblenden").click()
    ed.page.locator(".mm-layer[data-layer=land] .mm-layer-name").click()
    ed.tool("eraser")
    expect(ed.page.locator("#brushTarget")).to_have_text("Land")
    ed.set_range("#brushSize", 160)
    ed.set_range("#brushOpacity", 100)
    ed.drag([(ISLAND[0] - 40, ISLAND[1]), (ISLAND[0] + 40, ISLAND[1])])
    assert _is_sea(ed.pixel(*ISLAND))
    ed.page.keyboard.press("Control+z")
    assert not _is_sea(ed.pixel(*ISLAND))
    ed.assert_clean()


def test_stamp_place_move_delete_and_undo(open_editor):
    ed = open_editor()
    count = ed.summary()["stamps"]
    ed.tool("stamp")
    ed.page.get_by_role("radio", name="Burg", exact=True).click()
    box = (SEA_B[0] - 60, SEA_B[1] - 60, 120, 120)
    before = ed.region(*box)
    ed.click_doc(*SEA_B)
    summary = ed.summary()
    assert summary["stamps"] == count + 1
    placed = [i for i in summary["items"] if i.get("asset") == "kenney:castle" and abs(i["x"] - SEA_B[0]) < 3]
    assert len(placed) == 1
    assert _diff_count(before, ed.region(*box)) > 100
    stamp_id = placed[0]["id"]

    ed.tool("select")
    ed.drag([SEA_B, (SEA_B[0] + 200, SEA_B[1] - 40)])
    moved = next(i for i in ed.summary()["items"] if i["id"] == stamp_id)
    assert abs(moved["x"] - (SEA_B[0] + 200)) < 4 and abs(moved["y"] - (SEA_B[1] - 40)) < 4
    expect(ed.page.locator("#inspector")).to_be_visible()
    expect(ed.page.locator("#selStampName")).to_have_text("Burg")

    ed.page.locator("#mapCanvas").focus()
    ed.page.keyboard.press("Delete")
    assert ed.summary()["stamps"] == count
    ed.page.keyboard.press("Control+z")
    restored = next(i for i in ed.summary()["items"] if i["id"] == stamp_id)
    assert restored["x"] == moved["x"]
    ed.page.keyboard.press("Control+z")
    back = next(i for i in ed.summary()["items"] if i["id"] == stamp_id)
    assert abs(back["x"] - SEA_B[0]) < 3
    ed.assert_clean()


def test_scatter_places_several_stamps_as_one_undo_step(open_editor):
    ed = open_editor()
    count = ed.summary()["stamps"]
    ed.tool("stamp")
    ed.page.get_by_role("radio", name="Tanne", exact=True).click()
    ed.stamp_options()
    ed.page.locator("#stampScatter").check()
    ed.drag([(SEA_A[0] - 200, SEA_A[1]), (SEA_A[0] + 200, SEA_A[1])], steps=20)
    added = ed.summary()["stamps"] - count
    assert added >= 4
    ed.page.locator("#undoBtn").click()
    assert ed.summary()["stamps"] == count
    ed.assert_clean()


def test_layers_hide_reorder_rename_delete_with_undo(open_editor):
    ed = open_editor()
    ed.tab("Ebenen")
    assert not _is_sea(ed.pixel(*LAND))
    ed.page.get_by_role("button", name="Land ausblenden").click()
    assert _is_sea(ed.pixel(*LAND))
    assert ed.summary()["layers"][0]["visible"] is False
    ed.page.get_by_role("button", name="Land einblenden").click()
    assert not _is_sea(ed.pixel(*LAND))

    ed.page.get_by_role("button", name="Symbole nach unten").click()
    names = [layer["name"] for layer in ed.summary()["layers"]]
    assert names.index("Symbole") < names.index("Flüsse & Wege")
    expect(ed.page.locator(".mm-layer .mm-layer-title").nth(1)).to_have_text("Flüsse & Wege")

    ed.page.get_by_role("button", name="Gelände umbenennen").click()
    field = ed.page.get_by_role("textbox", name="Neuer Ebenenname")
    field.fill("Wälder <b>und</b> Wiesen")
    field.press("Enter")
    assert "Wälder <b>und</b> Wiesen" in [layer["name"] for layer in ed.summary()["layers"]]
    expect(ed.page.locator(".mm-layer-title", has_text="Wälder <b>und</b> Wiesen")).to_have_count(1)

    ed.page.get_by_role("button", name="Beschriftung löschen").click()
    assert ed.summary()["places"] == []
    ed.page.keyboard.press("Control+z")
    assert len(ed.summary()["places"]) >= 6
    ed.page.locator("#addRaster").click()
    assert [layer["kind"] for layer in ed.summary()["layers"]].count("raster") == 4
    ed.assert_clean()


def test_place_with_lore_is_rendered_as_literal_text(open_editor):
    ed = open_editor()
    ed.tool("label")
    ed.click_doc(*SEA_B)
    name = ed.page.locator("#selText")
    expect(ed.page.locator("#mapCanvas")).to_be_focused()
    ed.page.locator("#editPlacedLabel").click()
    expect(name).to_be_focused()
    ed.page.keyboard.press("Space")  # typing in a field must not switch to panning
    assert ed.summary()["tool"] == "label"
    name.fill("Eulenruh")
    name.press("Enter")
    payload = '<img src=x onerror="window.__pwned=1">'
    lore = ed.page.locator("#selLore")
    lore.fill(payload)
    lore.blur()
    ed.page.locator("#selKind").select_option("ruin")
    item = next(i for i in ed.summary()["items"] if i.get("text") == "Eulenruh")
    assert item["place"] == {"kind": "ruin", "lore": payload}
    ed.tab("Orte")
    entry = ed.page.locator(".mm-place", has_text="Eulenruh")
    expect(entry).to_contain_text(payload)
    assert ed.page.locator("#placeList img").count() == 0
    assert ed.page.evaluate("() => window.__pwned") is None
    # editing again through the list
    entry.click()
    expect(ed.page.locator("#selText")).to_have_value("Eulenruh")
    ed.page.locator("#selText").fill("Eulenruh am Meer")
    ed.page.locator("#selText").press("Enter")
    assert "Eulenruh am Meer" in ed.summary()["places"]
    ed.page.keyboard.press("Control+z")
    assert "Eulenruh" in ed.summary()["places"]
    ed.assert_clean()


def test_space_and_tool_keys_are_ignored_while_typing_in_the_title(open_editor):
    ed = open_editor()
    title = ed.page.locator("#mapTitle")
    title.click()
    title.press("End")
    ed.page.keyboard.type(" bei Nacht")
    assert ed.summary()["tool"] == "brush"
    assert ed.summary()["title"] == "Die Silbermark bei Nacht"
    ed.assert_clean()


def test_space_drag_pans_from_focused_toolbar_button(open_editor):
    ed = open_editor()
    ed.tool("brush")
    box = (SEA_A[0] - 150, SEA_A[1] - 50, 300, 100)
    before = ed.region(*box)
    first = ed.client(*SEA_A)
    ed.page.locator("#zoomFit").focus()
    ed.page.keyboard.down("Space")
    ed.drag([(SEA_A[0] - 90, SEA_A[1]), (SEA_A[0] + 90, SEA_A[1])])
    ed.page.keyboard.up("Space")
    assert ed.region(*box) == before
    assert ed.client(*SEA_A) != first
    zoom = ed.summary()["zoom"]
    ed.page.locator("#zoomIn").focus()
    ed.page.keyboard.press("Space")
    assert ed.summary()["zoom"] > zoom
    ed.assert_clean()


def test_right_drag_keeps_brush_document_and_undo_unchanged(open_editor):
    ed = open_editor()
    ed.tool('brush')
    before = ed.summary()
    start = ed.client(650, 450)
    ed.page.mouse.move(*start)
    ed.page.mouse.down(button='right')
    ed.page.mouse.move(start[0] + 90, start[1] + 40, steps=8)
    ed.page.mouse.up(button='right')
    after = ed.summary()
    assert after['tool'] == 'brush'
    assert after['generation'] == before['generation']
    assert after['historySteps'] == before['historySteps']
    moved = ed.client(650, 450)
    assert abs(moved[0] - start[0] - 90) < 2
    assert abs(moved[1] - start[1] - 40) < 2
    ed.drag([(1500, 290), (1530, 290)])
    assert ed.summary()['generation'] > after['generation']
    assert ed.summary()['historySteps'] == after['historySteps'] + 1
    ed.page.locator('#activeLayerJump').click()
    expect(ed.page.get_by_role('tab', name='Ebenen', exact=True)).to_have_attribute('aria-selected','true')
    ed.assert_clean()


def test_wheel_zoom_and_fit(open_editor):
    ed = open_editor()
    fit = ed.summary()["fitZoom"]
    zoom_label = ed.page.locator("#zoomLevel")
    initial = zoom_label.text_content()
    ed.page.mouse.move(*ed.client(*LAND))
    ed.page.mouse.wheel(0, -400)
    expect(zoom_label).not_to_have_text(initial)
    assert ed.summary()["zoom"] > fit * 1.3
    ed.page.locator("#zoomFit").click()
    expect(zoom_label).to_have_text(initial)
    assert abs(ed.summary()["zoom"] - fit) < 1e-6
    ed.page.locator("#zoomIn").click()
    assert ed.summary()["zoom"] > fit
    ed.assert_clean()


def test_json_round_trip_and_rejected_imports_keep_the_current_map(open_editor, tmp_path):
    ed = open_editor()
    with ed.page.expect_download() as info:
        ed.menu("Als Datei speichern")
    saved = tmp_path / "karte.rdmap.json"
    info.value.save_as(saved)
    assert info.value.suggested_filename == "die-silbermark.rdmap.json"
    data = json.loads(saved.read_text(encoding="utf-8"))
    assert data["format"] == "rd-mapmaker" and data["version"] == 1
    assert data["size"] == {"w": 2400, "h": 1600}
    rasters = [layer for layer in data["layers"] if layer["kind"] == "raster"]
    assert len(rasters) == 3 and all(layer["png"].startswith("data:image/png;base64,") for layer in rasters)
    original_places = ed.summary()["places"]
    reference = ed.region(LAND[0] - 40, LAND[1] - 40, 80, 80)

    # change the map, then load the saved file back
    ed.tool("label")
    ed.click_doc(*SEA_B)
    ed.page.locator("#selText").fill("Vergänglich")
    ed.page.locator("#selText").press("Enter")
    ed.page.locator("#mapTitle").fill("Anderer Titel")
    assert "Vergänglich" in ed.summary()["places"]
    ed.page.locator("#fileInput").set_input_files(str(saved))
    expect(ed.page.locator("#replaceDialog")).to_be_visible()
    ed.page.locator("#replaceDiscard").click()
    expect(ed.page.locator("#toast")).to_contain_text("geladen")
    summary = ed.summary()
    assert summary["places"] == original_places and summary["title"] == "Die Silbermark"
    assert ed.region(LAND[0] - 40, LAND[1] - 40, 80, 80) == reference

    def variant(mutate):
        doc = json.loads(saved.read_text(encoding="utf-8"))
        mutate(doc)
        return json.dumps(doc).encode()

    def first_raster(doc):
        return next(layer for layer in doc["layers"] if layer["kind"] == "raster")

    def stamps_layer(doc):
        return next(layer for layer in doc["layers"] if layer["kind"] == "stamps")

    def too_many(doc):
        layer = stamps_layer(doc)
        template = layer["items"][0]
        layer["items"] = [dict(template, id=f"x{i}") for i in range(2001)]

    def duplicate_id(doc):
        layer = stamps_layer(doc)
        layer["items"][1]["id"] = layer["items"][0]["id"]

    def infinite(doc):
        stamps_layer(doc)["items"][0]["x"] = 1e309  # serialised as Infinity by json.dumps

    bad_files = {
        "kein JSON": b"{not json",
        "falsches Format": json.dumps({"format": "other", "version": 1}).encode(),
        "externes Bild": variant(lambda d: first_raster(d).update(png="https://example.invalid/land.png")),
        "falsche Größe": variant(lambda d: d["size"].update(w=2000)),
        "unbekanntes Symbol": variant(lambda d: stamps_layer(d)["items"][0].update(asset="kenney:dragon")),
        "unbekanntes Künstlersymbol": variant(lambda d: stamps_layer(d)["items"][0].update(asset="kma:missing")),
        "unbekanntes Ortssymbol": variant(lambda d: next(l for l in d["layers"] if l["kind"] == "labels")["items"][0].update(symbol={"asset": "kenney:dragon", "size": 56})),
        "zu viele Elemente": variant(too_many),
        "doppelte Kennung": variant(duplicate_id),
        "unendliche Zahl": variant(infinite),
        "zu große Schrift": variant(lambda d: next(l for l in d["layers"] if l["kind"] == "labels")["items"][0].update(size=5000)),
        "Farbe": variant(lambda d: next(l for l in d["layers"] if l["kind"] == "labels")["items"][0].update(color="red;}")),
        "zu viele Malebenen": variant(lambda d: d["layers"].extend([dict(first_raster(d), id=f"extra{i}") for i in range(6)])),
    }
    ed.page.locator("#mapTitle").fill("Behalten")
    for label, payload in bad_files.items():
        ed.page.locator("#fileInput").set_input_files({"name": "kaputt.rdmap.json", "mimeType": "application/json", "buffer": payload})
        dialog = ed.page.locator("#errorDialog")
        expect(dialog).to_be_visible()
        assert ed.page.locator("#errorText").text_content().strip(), label
        ed.page.locator("#errorClose").click()
        expect(dialog).to_be_hidden()
        summary = ed.summary()
        assert summary["title"] == "Behalten", label
        assert summary["places"] == original_places, label
    assert ed.region(LAND[0] - 40, LAND[1] - 40, 80, 80) == reference
    ed.assert_clean()


def test_png_export_at_1x_and_2x(open_editor, tmp_path):
    ed = open_editor()
    expect(ed.page.locator("#exportDialog")).to_be_hidden()
    sizes = {}
    for scale in ("1", "2"):
        ed.menu("Als PNG exportieren …")
        dialog = ed.page.locator("#exportDialog")
        expect(dialog).to_be_visible()
        expect(dialog).to_contain_text("Karte hinzufügen")
        dialog.locator(f"input[name=exportScale][value='{scale}']").check()
        with ed.page.expect_download(timeout=60000) as info:
            dialog.get_by_role("button", name="Exportieren").click()
        target = tmp_path / f"export-{scale}.png"
        info.value.save_as(target)
        sizes[scale] = _png_size(target.read_bytes())
        expect(dialog).to_be_hidden()
    assert sizes == {"1": (2400, 1600), "2": (4800, 3200)}
    ed.assert_clean()


def test_autosave_restores_the_draft_after_reload(open_editor):
    ed = open_editor()
    ed.page.locator("#mapTitle").fill("Mein Entwurf")
    ed.tool("brush")
    ed.drag([(SEA_A[0] - 100, SEA_A[1]), (SEA_A[0] + 100, SEA_A[1])])
    painted = ed.region(SEA_A[0] - 120, SEA_A[1] - 40, 240, 80)
    status = ed.page.locator("#saveStatus")
    expect(status).to_have_attribute("data-state", "saved", timeout=15000)
    expect(status).to_contain_text("Lokal gespeichert")

    ed.page.reload()
    dialog = ed.page.locator("#restoreDialog")
    ed.page.wait_for_selector("#restoreDialog[open]")
    expect(dialog).to_be_visible()
    expect(dialog).to_contain_text("Mein Entwurf")
    expect(dialog.get_by_role("button", name="Entwurf wiederherstellen")).to_be_focused()
    dialog.get_by_role("button", name="Entwurf wiederherstellen").click()
    ed.page.wait_for_selector("#app[data-state=ready]")
    assert ed.summary()["title"] == "Mein Entwurf"
    assert ed.region(SEA_A[0] - 120, SEA_A[1] - 40, 240, 80) == painted
    assert ed.summary()["canUndo"] is False

    ed.page.reload()
    ed.page.locator("#restoreDialog").get_by_role("button", name="Zur Kartenauswahl").click()
    ed.page.wait_for_selector("#app[data-state=ready]")
    ed.page.locator("#newStarter").click()
    assert ed.summary()["title"] == "Die Silbermark"
    ed.assert_clean()


def test_dirty_replacement_can_cancel_or_save_before_open(open_editor, tmp_path):
    ed = open_editor()
    with ed.page.expect_download() as info:
        ed.menu("Als Datei speichern")
    original = tmp_path / "original.rdmap.json"
    info.value.save_as(original)

    ed.page.locator("#mapTitle").fill("Turtonia in Arbeit")
    ed.page.locator("#fileInput").set_input_files(str(original))
    dialog = ed.page.locator("#replaceDialog")
    expect(dialog).to_be_visible()
    expect(dialog.locator("#replaceCancel")).to_be_focused()
    dialog.locator("#replaceCancel").click()
    expect(dialog).to_be_hidden()
    assert ed.summary()["title"] == "Turtonia in Arbeit"

    ed.menu("Neue Karte …")
    ed.page.locator("#newEmpty").click()
    expect(dialog).to_be_visible()
    dialog.locator("#replaceCancel").click()
    assert ed.summary()["title"] == "Turtonia in Arbeit"

    ed.page.locator("#fileInput").set_input_files(str(original))
    expect(dialog).to_be_visible()
    with ed.page.expect_download() as saved_info:
        dialog.locator("#replaceSave").click()
    saved = tmp_path / "work.rdmap.json"
    saved_info.value.save_as(saved)
    expect(dialog).to_be_hidden()
    expect(ed.page.locator("#toast")).to_contain_text("geladen")
    assert json.loads(saved.read_text(encoding="utf-8"))["meta"]["title"] == "Turtonia in Arbeit"
    assert ed.summary()["title"] == "Die Silbermark"
    ed.assert_clean()


def test_material_targets_and_exact_size_fields(open_editor):
    ed = open_editor()
    ed.tool("brush")
    ed.page.locator("#brushSizeNumber").fill("183")
    ed.page.locator("#brushSizeNumber").press("Tab")
    expect(ed.page.locator("#brushSize")).to_have_value("183")
    ed.page.locator(".mm-swatch[data-material=land]").click()
    assert ed.summary()["activeLayer"] == "land"
    ed.page.locator(".mm-swatch[data-material=forest]").click()
    assert ed.summary()["activeLayer"] == "terrain"
    ed.page.locator(".mm-swatch[data-material=river]").click()
    assert ed.summary()["activeLayer"] == "rivers"
    ed.tool("stamp")
    ed.page.locator("#stampSizeNumber").fill("73")
    ed.page.locator("#stampSizeNumber").press("Tab")
    expect(ed.page.locator("#stampSize")).to_have_value("73")
    ed.assert_clean()


def test_label_tool_creates_over_existing_label_and_warns_about_overlap(open_editor):
    ed = open_editor()
    ed.tool("label")
    ed.click_doc(*SEA_A)
    ed.page.locator("#selText").fill("DIE ASCHENMARK")
    ed.page.locator("#selText").press("Enter")
    original = next(i for i in ed.summary()["items"] if i.get("text") == "DIE ASCHENMARK")
    before = ed.summary()["labels"]
    ed.click_doc(*SEA_A)
    assert ed.summary()["labels"] == before + 1
    assert next(i for i in ed.summary()["items"] if i["id"] == original["id"])["text"] == "DIE ASCHENMARK"
    expect(ed.page.locator("#collisionHint")).to_be_visible()
    ed.page.locator("#selText").fill("Dorum")
    ed.page.locator("#selText").press("Enter")
    assert "Dorum" in ed.summary()["places"]
    ed.assert_clean()


def test_vector_path_nodes_undo_and_project_roundtrip(open_editor, tmp_path):
    ed = open_editor()
    ed.tool("path")
    ed.page.locator("#pathMaterial").select_option("river")
    ed.page.locator("#pathWidthNumber").fill("19")
    ed.page.locator("#pathWidthNumber").press("Tab")
    ed.drag([(1510, 260), (1590, 360), (1710, 310)])
    paths = [i for i in ed.summary()["items"] if "points" in i]
    assert len(paths) == 1
    item = paths[0]
    assert item["material"] == "river" and item["width"] == 19 and len(item["points"]) >= 2
    assert [l["kind"] for l in ed.summary()["layers"]].count("paths") == 1
    ed.tool("select")
    point = item["points"][1]
    start = (item["x"] + point["x"], item["y"] + point["y"])
    ed.page.keyboard.down("Shift")
    ed.drag([start, (start[0] + 35, start[1] + 25)])
    ed.page.keyboard.up("Shift")
    moved = next(i for i in ed.summary()["items"] if i["id"] == item["id"])
    assert moved["points"][1] != point
    ed.page.keyboard.press("Control+z")
    assert next(i for i in ed.summary()["items"] if i["id"] == item["id"])["points"][1] == point
    ed.page.keyboard.press("Control+Shift+z")
    assert next(i for i in ed.summary()["items"] if i["id"] == item["id"])["points"][1] == moved["points"][1]
    current = next(i for i in ed.summary()["items"] if i["id"] == item["id"])
    center = (current["x"] + current["points"][1]["x"], current["y"] + current["points"][1]["y"])
    ed.drag([center, (center[0] + 40, center[1] + 20)])
    shifted = next(i for i in ed.summary()["items"] if i["id"] == item["id"])
    assert (shifted["x"], shifted["y"]) == (current["x"] + 40, current["y"] + 20)
    ed.proof("vector-path")
    ed.page.locator("#selPathMaterial").select_option("road")
    with ed.page.expect_download() as info:
        ed.menu("Als Datei speichern")
    saved = tmp_path / "path.rdmap.json"
    info.value.save_as(saved)
    data = json.loads(saved.read_text())
    path_layer = next(l for l in data["layers"] if l["kind"] == "paths")
    assert path_layer["items"][0]["material"] == "road"
    ed.page.locator("#fileInput").set_input_files(str(saved))
    assert next(i for i in ed.summary()["items"] if "points" in i)["points"] == path_layer["items"][0]["points"]
    bad = json.loads(saved.read_text())
    next(l for l in bad["layers"] if l["kind"] == "paths")["items"][0]["points"] = [{"x": 0, "y": 0}]
    ed.page.locator("#fileInput").set_input_files({"name": "bad.rdmap.json", "mimeType": "application/json", "buffer": json.dumps(bad).encode()})
    expect(ed.page.locator("#errorDialog")).to_be_visible()
    ed.page.locator("#errorClose").click()
    assert len([i for i in ed.summary()["items"] if "points" in i]) == 1
    ed.assert_clean()


def test_terrain_style_and_combined_export(open_editor, tmp_path):
    ed = open_editor()
    expect(ed.page.locator("#stampVary")).not_to_be_checked()
    ed.tool("brush")
    ed.page.locator("#brushSizeNumber").fill("800")
    ed.page.locator("#brushSizeNumber").press("Tab")
    expect(ed.page.locator("#brushSize")).to_have_value("800")
    for material in ("ash", "basalt", "lava"):
        ed.page.locator(f".mm-swatch[data-material={material}]").click()
    ed.page.locator("#mapTitle").fill("Turtonia")
    before = ed.region(1180, 120, 40, 40)
    ed.tab("Ebenen")
    ed.page.locator("#showTitle").check()
    assert ed.region(1180, 120, 40, 40) != before
    ed.page.locator("#showTitle").uncheck()
    assert ed.region(1180, 120, 40, 40) == before
    ed.page.locator("#showTitle").check()
    ed.page.locator("#seaTop").fill("#172631")
    ed.page.locator("#seaTop").dispatch_event("change")
    ed.page.locator("#seaBottom").fill("#35424b")
    ed.page.locator("#seaBottom").dispatch_event("change")
    assert ed.region(1180, 120, 40, 40) != before
    ed.proof("map-style")
    ed.menu("Als PNG exportieren …")
    with ed.page.expect_download(timeout=60000) as info:
        ed.page.locator("#exportBundle").click()
    target = tmp_path / "turtonia.zip"
    info.value.save_as(target)
    with zipfile.ZipFile(io.BytesIO(target.read_bytes())) as archive:
        names = archive.namelist()
        assert len(names) == 3 and "CREDITS.txt" in names and any(n.endswith(".png") for n in names) and any(n.endswith(".rdmap.json") for n in names)
        assert _png_size(archive.read(next(n for n in names if n.endswith(".png")))) == (2400, 1600)
        project = json.loads(archive.read(next(n for n in names if n.endswith(".rdmap.json"))))
    assert project["meta"]["showTitle"] is True
    assert project["sea"] == {"top": "#172631", "bottom": "#35424b"}
    ed.assert_clean()


def test_place_symbol_and_overlap_selection_survive_roundtrip(open_editor, tmp_path):
    ed = open_editor()
    ed.tool("label")
    ed.page.locator("#placeSymbol").select_option("kenney:castle")
    ed.click_doc(*SEA_A)
    ed.page.locator("#selText").fill("Turtonia")
    ed.page.locator("#selText").press("Enter")
    place = next(i for i in ed.summary()["items"] if i.get("text") == "Turtonia")
    assert place["symbol"] == {"asset": "kenney:castle", "size": 56}

    ed.tool("stamp")
    ed.page.get_by_role("radio", name="Burg", exact=True).click()
    ed.click_doc(*SEA_A)
    stamp = next(i for i in ed.summary()["items"] if i.get("asset") == "kenney:castle" and abs(i["x"] - SEA_A[0]) < 1)
    ed.tool("select")
    ed.click_doc(*SEA_A)
    assert ed.summary()["selection"] == place["id"]
    ed.page.keyboard.down("Alt")
    ed.page.mouse.click(*ed.client(*SEA_A))
    assert ed.summary()["selection"] == stamp["id"]
    ed.page.mouse.click(*ed.client(*SEA_A))
    ed.page.keyboard.up("Alt")
    assert ed.summary()["selection"] == place["id"]
    ed.drag([SEA_A, (SEA_A[0] + 140, SEA_A[1] + 80)])
    moved = next(i for i in ed.summary()["items"] if i["id"] == place["id"])
    assert (moved["x"], moved["y"]) == (SEA_A[0] + 140, SEA_A[1] + 80)
    assert moved["symbol"] == place["symbol"]

    with ed.page.expect_download() as info:
        ed.menu("Als Datei speichern")
    saved = tmp_path / "turtonia.rdmap.json"
    info.value.save_as(saved)
    ed.page.locator("#fileInput").set_input_files(str(saved))
    expect(ed.page.locator("#toast")).to_contain_text("geladen")
    restored = next(i for i in ed.summary()["items"] if i.get("text") == "Turtonia")
    assert restored["symbol"] == {"asset": "kenney:castle", "size": 56}
    assert (restored["x"], restored["y"]) == (SEA_A[0] + 140, SEA_A[1] + 80)
    ed.assert_clean()


def test_mobile_place_selection_stays_above_sheet(open_editor):
    ed = open_editor(390)
    ed.tab("Orte")
    ed.page.locator(".mm-place").first.click()
    summary = ed.summary()
    selected = next(i for i in summary["items"] if i["id"] == summary["selection"])
    point = ed.client(selected["x"], selected["y"])
    panel = ed.page.locator("#panel").bounding_box()
    assert point[1] < panel["y"], (point, panel)
    ed.page.locator("#showMapBtn").click()
    expect(ed.page.locator("#app")).to_have_attribute("data-sheet", "closed")
    ed.assert_clean()


def test_autosave_unavailable_and_failed_states_are_visible(open_editor):
    blocked = open_editor(init_script="IDBFactory.prototype.open = function () { throw new DOMException('blockiert', 'SecurityError'); };")
    status = blocked.page.locator("#saveStatus")
    expect(status).to_have_attribute("data-state", "unavailable")
    blocked.tool("brush")
    blocked.drag([(SEA_A[0] - 80, SEA_A[1]), (SEA_A[0] + 80, SEA_A[1])])
    expect(status).to_have_attribute("data-state", "unavailable")
    expect(status).to_contain_text("Autosave nicht verfügbar")
    blocked.assert_clean()

    full = open_editor(init_script="IDBObjectStore.prototype.put = function () { throw new DOMException('voll', 'QuotaExceededError'); };")
    status = full.page.locator("#saveStatus")
    full.tool("brush")
    full.drag([(SEA_A[0] - 80, SEA_A[1]), (SEA_A[0] + 80, SEA_A[1])])
    expect(status).to_have_attribute("data-state", "failed", timeout=15000)
    expect(status).to_contain_text("Autosave fehlgeschlagen")
    full.assert_clean()


def test_missing_asset_pack_falls_back_to_simple_stamps(open_editor):
    ed = open_editor(route=("**/kenney-cartography/manifest.json", lambda route: route.fulfill(status=404, body="missing")),
                     allow_errors=("404", "Failed to load resource"))
    summary = ed.summary()
    assert summary["stamps"] > 20
    assert all(item["asset"].startswith("builtin:") for item in summary["items"] if "asset" in item)
    ed.tool("stamp")
    expect(ed.page.locator("#packNote")).to_be_visible()
    # Supplemental artist packs remain available independently of Kenney.
    ed.page.locator("#stampPack").select_option("builtin")
    expect(ed.page.locator(".mm-palette-group h3")).to_have_text(["Einfache Symbole"])
    ed.assert_clean()


def test_narrow_viewport_sheet_and_tools(open_editor):
    ed = open_editor(390)
    pane = ed.page.locator("#pane-tool")
    expect(pane).to_be_hidden()
    ed.tab("Werkzeug")
    expect(pane).to_be_visible()
    ed.page.locator("#brushSize").scroll_into_view_if_needed()
    expect(ed.page.locator("#brushSize")).to_be_in_viewport()
    ed.tab("Werkzeug")
    expect(pane).to_be_hidden()
    ed.tab("Ebenen")
    expect(ed.page.locator("#layerList .mm-layer")).to_have_count(5)
    ed.proof("narrow-layers")
    ed.tab("Ebenen")
    ed.tool("brush")
    box = (SEA_A[0] - 150, SEA_A[1] - 60, 300, 120)
    before = ed.region(*box)
    ed.drag([(SEA_A[0] - 120, SEA_A[1]), (SEA_A[0] + 120, SEA_A[1])])
    assert _diff_count(before, ed.region(*box)) > 300
    overflow = ed.page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    assert overflow <= 1, overflow
    ed.assert_clean()


# --- Codex review repairs R1–R5 -----------------------------------------------


def test_r1_serialize_snapshots_synchronously_and_cache_tracks_revisions(open_editor):
    ed = open_editor()
    result = ed.page.evaluate("""async () => {
        const d = await import('./js/document.js');
        const layer = d.createLayer('raster', 'R', { w: 256, h: 256 });
        const ctx = layer.canvas.getContext('2d');
        ctx.fillStyle = '#ff0000'; ctx.fillRect(0, 0, 256, 256);
        const doc = {
            meta: { title: 'A', seed: 0, created: '', modified: '' }, size: { w: 256, h: 256 },
            sea: { top: '#2f5d6e', bottom: '#7fa9a8' },
            layers: [layer, { id: 'sym', name: 'S', kind: 'stamps', visible: true, opacity: 1, effects: { coast: false },
                              items: [{ id: 'i1', asset: 'builtin:pin', x: 10, y: 10, size: 40, rot: 0, flip: false }] }],
        };
        const pending = d.serialize(doc, 'binary');
        // everything below happens after the call returned, while encoding is in flight
        ctx.fillStyle = '#0000ff'; ctx.fillRect(0, 0, 256, 256); layer.rev += 1;
        doc.meta.title = 'B';
        doc.layers[1].items[0].x = 99;
        doc.layers[1].items.push({ id: 'i2', asset: 'builtin:pin', x: 20, y: 20, size: 40, rot: 0, flip: false });
        const first = await pending;
        const second = await d.serialize(doc, 'binary');
        const pixel = async (bytes) => {
            const bitmap = await createImageBitmap(new Blob([bytes], { type: 'image/png' }));
            const canvas = d.createCanvas(256, 256);
            canvas.getContext('2d').drawImage(bitmap, 0, 0);
            return Array.from(canvas.getContext('2d').getImageData(5, 5, 1, 1).data);
        };
        const view = (out) => ({ title: out.meta.title, items: out.layers[1].items.map((i) => [i.id, i.x]) });
        return { first: { ...view(first), pixel: await pixel(first.layers[0].pngBytes) },
                 second: { ...view(second), pixel: await pixel(second.layers[0].pngBytes) },
                 legacy: Array.from(await pixel(await d.layerPngBytes(layer))) };
    }""")
    assert result["first"] == {"title": "A", "items": [["i1", 10]], "pixel": [255, 0, 0, 255]}
    assert result["second"] == {"title": "B", "items": [["i1", 99], ["i2", 20]], "pixel": [0, 0, 255, 255]}
    assert result["legacy"] == [0, 0, 255, 255]
    ed.assert_clean()


def test_r1_r4_async_file_save_keeps_newer_edits_unsaved(open_editor, tmp_path):
    ed = open_editor(init_script=BLOCK_IDB)
    expect(ed.page.locator("#saveStatus")).to_have_attribute("data-state", "unavailable")
    ed.tool("brush")
    a_box = (SEA_A[0] - 140, SEA_A[1] - 50, 280, 100)
    b_box = (SEA_B[0] - 140, SEA_B[1] - 50, 280, 100)
    ed.drag([(SEA_A[0] - 110, SEA_A[1]), (SEA_A[0] + 110, SEA_A[1])])
    after_a = ed.region(*a_box)
    before_b = ed.region(*b_box)
    assert ed.summary()["unsavedFile"] is True
    assert ed.page.evaluate(BEFOREUNLOAD_BLOCKS) is True

    ed.page.evaluate(HOLD_TO_BLOB)
    ed.menu("Als Datei speichern")
    _wait_until(ed, "() => window.__held.length > 0")
    # edits while the file snapshot is still encoding
    ed.drag([(SEA_B[0] - 110, SEA_B[1]), (SEA_B[0] + 110, SEA_B[1])])
    after_b = ed.region(*b_box)
    ed.page.locator("#mapTitle").fill("Während des Speicherns")
    with ed.page.expect_download() as first_info:
        ed.page.evaluate("() => window.__release()")
    first = tmp_path / "first.rdmap.json"
    first_info.value.save_as(first)
    summary = ed.summary()
    assert summary["unsavedFile"] is True, "edits made during the save must stay unsaved"
    assert ed.page.evaluate(BEFOREUNLOAD_BLOCKS) is True

    with ed.page.expect_download() as second_info:
        ed.menu("Als Datei speichern")
    second = tmp_path / "second.rdmap.json"
    second_info.value.save_as(second)
    assert ed.summary()["unsavedFile"] is False
    assert ed.page.evaluate(BEFOREUNLOAD_BLOCKS) is False

    assert json.loads(first.read_text(encoding="utf-8"))["meta"]["title"] == "Die Silbermark"
    ed.page.locator("#fileInput").set_input_files(str(first))
    expect(ed.page.locator("#toast")).to_contain_text("geladen")
    assert ed.region(*a_box) == after_a
    assert ed.region(*b_box) == before_b, "the first file is the snapshot from before stroke B"
    ed.page.locator("#fileInput").set_input_files(str(second))
    expect(ed.page.locator("#toast")).to_contain_text("Während des Speicherns")
    assert ed.region(*b_box) == after_b, "a later save must not reuse stale cached raster bytes"
    ed.assert_clean()


def test_r4_autosave_does_not_claim_saved_when_edits_arrive_during_encoding(open_editor):
    ed = open_editor()
    ed.page.evaluate(HOLD_TO_BLOB)
    ed.page.locator("#mapTitle").fill("Erster Stand")
    _wait_until(ed, "() => window.__held.length > 0")
    ed.tool("brush")
    box = (SEA_A[0] - 140, SEA_A[1] - 50, 280, 100)
    ed.drag([(SEA_A[0] - 110, SEA_A[1]), (SEA_A[0] + 110, SEA_A[1])])
    painted = ed.region(*box)
    ed.page.evaluate("""() => {
        window.__states = [];
        new MutationObserver(() => window.__states.push(document.getElementById('saveStatus').dataset.state))
            .observe(document.getElementById('saveStatus'), { attributes: true, attributeFilter: ['data-state'] });
    }""")
    ed.page.evaluate("() => window.__release()")
    expect(ed.page.locator("#saveStatus")).to_have_attribute("data-state", "saved", timeout=15000)
    states = ed.page.evaluate("() => window.__states")
    first_saved = states.index("saved")
    assert "saving" in states[:first_saved], f"saved claimed for an outdated snapshot: {states}"
    ed.page.reload()
    ed.page.locator("#restoreDialog").get_by_role("button", name="Entwurf wiederherstellen").click()
    ed.page.wait_for_selector("#app[data-state=ready]")
    assert ed.summary()["title"] == "Erster Stand"
    assert ed.region(*box) == painted
    ed.assert_clean()


def _ship(ed):
    return next(i for i in ed.summary()["items"] if i.get("asset") == "kenney:ship" and i["x"] < 1000)


def test_r2_cancelled_drag_is_never_autosaved(open_editor):
    ed = open_editor()
    ship = _ship(ed)
    ed.tool("select")
    ed.page.locator("#mapTitle").fill("Zugbrücke")  # starts the autosave timer
    ed.pointer([
        {"type": "pointerdown", "id": 41, "kind": "mouse", "primary": True, "x": ship["x"], "y": ship["y"]},
        {"type": "pointermove", "id": 41, "kind": "mouse", "primary": True, "x": ship["x"] + 60, "y": ship["y"]},
        {"type": "pointermove", "id": 41, "kind": "mouse", "primary": True, "x": ship["x"] + 150, "y": ship["y"]},
    ])
    moved = next(i for i in ed.summary()["items"] if i["id"] == ship["id"])
    assert moved["x"] == ship["x"] + 150
    ed.page.wait_for_timeout(2300)  # the pending autosave timer fires during the drag
    summary = ed.summary()
    assert summary["mutating"] is True
    assert summary["autosave"] == "pending"
    ed.pointer([{"type": "pointercancel", "id": 41, "kind": "mouse", "primary": True, "x": ship["x"] + 150, "y": ship["y"]}])
    assert next(i for i in ed.summary()["items"] if i["id"] == ship["id"])["x"] == ship["x"]
    expect(ed.page.locator("#saveStatus")).to_have_attribute("data-state", "saved", timeout=15000)
    draft = ed.page.evaluate(READ_DRAFT)
    assert draft["title"] == "Zugbrücke"
    assert next(i for i in draft["items"] if i["id"] == ship["id"])["x"] == ship["x"]
    assert ed.summary()["historySteps"] == 0
    ed.assert_clean()


def test_r2_scatter_cancelled_by_second_touch_is_never_autosaved(open_editor):
    ed = open_editor()
    count = ed.summary()["stamps"]
    ed.tool("stamp")
    ed.page.get_by_role("radio", name="Tanne", exact=True).click()
    ed.stamp_options()
    ed.page.locator("#stampScatter").check()
    ed.page.locator("#mapTitle").fill("Streuwald")
    x, y = SEA_A
    ed.pointer([{"type": "pointerdown", "id": 51, "kind": "touch", "primary": True, "x": x - 200, "y": y}]
               + [{"type": "pointermove", "id": 51, "kind": "touch", "primary": True, "x": x - 200 + step * 40, "y": y} for step in range(1, 11)])
    assert ed.summary()["stamps"] >= count + 4
    ed.page.wait_for_timeout(2300)
    assert ed.summary()["autosave"] == "pending"
    ed.pointer([
        {"type": "pointerdown", "id": 52, "kind": "touch", "primary": False, "x": x + 300, "y": y + 100},
        {"type": "pointerup", "id": 52, "kind": "touch", "primary": False, "x": x + 300, "y": y + 100},
        {"type": "pointerup", "id": 51, "kind": "touch", "primary": True, "x": x + 200, "y": y},
    ])
    assert ed.summary()["stamps"] == count
    expect(ed.page.locator("#saveStatus")).to_have_attribute("data-state", "saved", timeout=15000)
    draft = ed.page.evaluate(READ_DRAFT)
    assert draft["title"] == "Streuwald"
    assert sum(1 for item in draft["items"] if "asset" in item) == count
    assert ed.summary()["historySteps"] == 0
    ed.assert_clean()


def test_r3_raster_area_limit_and_2x_export_limit_on_a_4096_map(open_editor, tmp_path):
    ed = open_editor()
    png = "data:image/png;base64," + base64.b64encode(_png_rgba_blank(4096, 4096)).decode()
    big = {
        "format": "rd-mapmaker", "version": 1,
        "meta": {"title": "Großkarte", "seed": 0, "created": "", "modified": ""},
        "size": {"w": 4096, "h": 4096}, "sea": {"top": "#2f5d6e", "bottom": "#7fa9a8"},
        "layers": [
            {"id": "land", "name": "Land", "kind": "raster", "visible": True, "opacity": 1, "effects": {"coast": True}, "png": png},
            {"id": "sym", "name": "Symbole", "kind": "stamps", "visible": True, "opacity": 1,
             "items": [{"id": "s1", "asset": "kenney:castle", "x": 2048, "y": 2048, "size": 120, "rot": 0, "flip": False}]},
            {"id": "txt", "name": "Beschriftung", "kind": "labels", "visible": True, "opacity": 1, "items": []},
        ],
    }
    ed.page.locator("#fileInput").set_input_files({"name": "gross.rdmap.json", "mimeType": "application/json", "buffer": json.dumps(big).encode()})
    expect(ed.page.locator("#toast")).to_contain_text("„Großkarte“ geladen")
    assert ed.summary()["size"] == {"w": 4096, "h": 4096}
    steps = ed.summary()["historySteps"]

    ed.tab("Ebenen")
    add_raster = ed.page.locator("#addRaster")
    expect(add_raster).to_be_disabled()
    assert ed.page.evaluate("() => { document.getElementById('addRaster').disabled = false; document.getElementById('addRaster').click(); return true; }")
    summary = ed.summary()
    assert [layer["kind"] for layer in summary["layers"]] == ["raster", "stamps", "labels"]
    assert summary["historySteps"] == steps
    expect(ed.page.locator("#toast")).to_contain_text("zu groß")
    ed.page.locator("#addStamps").click()
    assert len(ed.summary()["layers"]) == 4
    ed.page.locator("#mapTitle").fill("Großkarte zwei")

    with ed.page.expect_download() as info:
        ed.menu("Als Datei speichern")
    saved = tmp_path / "gross.rdmap.json"
    info.value.save_as(saved)
    ed.page.locator("#fileInput").set_input_files(str(saved))
    expect(ed.page.locator("#toast")).to_contain_text("„Großkarte zwei“ geladen")
    expect(ed.page.locator("#errorDialog")).to_be_hidden()
    assert len(ed.summary()["layers"]) == 4

    ed.menu("Als PNG exportieren …")
    dialog = ed.page.locator("#exportDialog")
    two = dialog.locator("input[name=exportScale][value='2']")
    expect(two).to_be_disabled()
    expect(dialog.locator("#exportLabel2")).to_contain_text("zu groß")
    expect(dialog.locator("#exportLabel1")).to_contain_text("4096 × 4096")
    # the export path itself refuses oversized output even if the UI is bypassed
    two.evaluate("(el) => { el.disabled = false; el.checked = true; }")
    dialog.get_by_role("button", name="Exportieren").click()
    expect(dialog.locator("#exportError")).to_contain_text("zu groß")
    dialog.get_by_role("button", name="Abbrechen").click()
    ed.assert_clean()


def test_r5_off_map_placement_is_rejected_and_drags_stay_in_contract(open_editor, tmp_path):
    ed = open_editor()
    for _ in range(10):
        ed.page.locator("#zoomOut").click()
    assert abs(ed.summary()["zoom"] - 0.1) < 1e-9
    box = ed.page.locator("#mapCanvas").bounding_box()
    outside = (box["x"] + 20, box["y"] + box["height"] / 2)
    before = ed.summary()
    ed.tool("stamp")
    ed.page.mouse.click(*outside)
    expect(ed.page.locator("#toast")).to_contain_text("nur auf der Karte")
    ed.tool("label")
    ed.page.mouse.click(*outside)
    expect(ed.page.locator("#toast")).to_contain_text("nur auf der Karte")
    after = ed.summary()
    assert (after["stamps"], after["labels"], after["historySteps"]) == (before["stamps"], before["labels"], 0)

    # a stamp placed at the very edge, then dragged far off the map
    ed.tool("stamp")
    ed.page.get_by_role("radio", name="Burg", exact=True).click()
    ed.click_doc(5, 800)
    edge = next(i for i in ed.summary()["items"] if i.get("asset") == "kenney:castle" and i["x"] < 50)
    ed.tool("select")
    ed.page.mouse.move(*ed.client(edge["x"], edge["y"]))
    ed.page.mouse.down()
    ed.page.mouse.move(box["x"] + 4, box["y"] + 4, steps=8)
    ed.page.mouse.up()
    dragged = next(i for i in ed.summary()["items"] if i["id"] == edge["id"])
    assert (dragged["x"], dragged["y"]) == (0, 0)

    label = next(i for i in ed.summary()["items"] if i.get("text") == "Glutinsel")
    ed.page.mouse.move(*ed.client(label["x"], label["y"]))
    ed.page.mouse.down()
    ed.page.mouse.move(box["x"] + box["width"] - 4, box["y"] + box["height"] - 4, steps=8)
    ed.page.mouse.up()
    moved = next(i for i in ed.summary()["items"] if i["id"] == label["id"])
    assert (moved["x"], moved["y"]) == (2400, 1600)

    with ed.page.expect_download() as info:
        ed.menu("Als Datei speichern")
    saved = tmp_path / "rand.rdmap.json"
    info.value.save_as(saved)
    for layer in json.loads(saved.read_text(encoding="utf-8"))["layers"]:
        for item in layer.get("items", []):
            assert 0 <= item["x"] <= 2400 and 0 <= item["y"] <= 1600, item
    ed.page.locator("#fileInput").set_input_files(str(saved))
    expect(ed.page.locator("#toast")).to_contain_text("geladen")
    expect(ed.page.locator("#errorDialog")).to_be_hidden()
    assert next(i for i in ed.summary()["items"] if i["id"] == label["id"])["x"] == 2400
    ed.assert_clean()


# --- real Flask serving (skipped when the app cannot be imported) -------------


@pytest.fixture(scope="module")
def flask_origin(tmp_path_factory):
    try:
        from werkzeug.serving import make_server

        from vtt import create_app
        from vtt.config import TestingConfig
    except Exception as error:  # pragma: no cover - depends on the local venv
        pytest.skip(f"Flask app not importable here: {error}")
    db_path = tmp_path_factory.mktemp("mapmaker") / "app.db"
    original = TestingConfig.SQLALCHEMY_DATABASE_URI
    TestingConfig.SQLALCHEMY_DATABASE_URI = f"sqlite:///{db_path}"
    try:
        app = create_app("testing")
    finally:
        TestingConfig.SQLALCHEMY_DATABASE_URI = original
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}", app
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()


def test_flask_serves_entry_redirect_and_static_app(flask_origin, open_editor):
    origin, app = flask_origin
    client = app.test_client()
    stub = client.get("/mapmaker")
    assert stub.status_code == 200
    assert 'url=/static/mapmaker/index.html' in stub.get_data(as_text=True)
    page = client.get(FLASK_PATH)
    assert page.status_code == 200 and "Content-Security-Policy" in page.headers
    assert client.get("/static/mapmaker/js/app.js").status_code == 200
    assert client.get("/static/mapmaker/assets/kenney-cartography/manifest.json").status_code == 200

    ed = open_editor(origin=origin, path="/mapmaker")
    assert ed.page.url.endswith(FLASK_PATH)
    assert ed.summary()["title"] == "Die Silbermark"
    assert _is_sea(ed.pixel(*SEA_A)) and not _is_sea(ed.pixel(*LAND))
    ed.proof("flask")
    ed.assert_clean()


@pytest.mark.parametrize('width', [1440, 390])
def test_map_account_action_fits_its_navigation_row(flask_origin, open_editor, width):
    origin, _ = flask_origin
    ed = open_editor(width=width, origin=origin, path='/mapmaker')
    # Guest previews hide the session counter. Exercise the full three-row
    # account memo too, without introducing authentication into this fixture.
    ed.page.locator('.vtt-account-count').evaluate("node => { node.hidden = false; node.textContent = '0 Sessions gespielt'; }")
    action = ed.page.locator('.vtt-account-action')
    expect(action).to_be_visible()
    box = action.bounding_box()
    nav = ed.page.locator('.mm-global-nav').bounding_box()
    assert box['height'] >= 32
    assert box['y'] >= nav['y']
    assert box['y'] + box['height'] <= nav['y'] + nav['height'] + 1
    ed.assert_clean()


def test_artist_catalogue_filters_pagination_and_lazy_images(open_editor):
    ed = open_editor()
    loaded = ed.page.evaluate("performance.getEntriesByType('resource').map(e => e.name)")
    assert sum('/assets/kma-' in url and url.endswith('.png') for url in loaded) < 70
    assert not any('api.polyhaven.com' in url or 'kmalexander.com' in url for url in loaded)
    ed.tool("stamp")
    assert ed.page.locator(".mm-stamp").count() == 64
    first = ed.page.locator(".mm-stamp").first.get_attribute("data-asset")
    ed.page.locator("#stampNext").click()
    assert ed.page.locator(".mm-stamp").first.get_attribute("data-asset") != first
    ed.page.locator("#stampPack").select_option("kma-blaeu")
    ed.page.locator("#stampCategory").select_option("Gebirge & Felsen")
    ed.page.locator("#stampSearch").fill("Berg")
    assert 0 < ed.page.locator(".mm-stamp").count() <= 64
    for button in ed.page.locator(".mm-stamp").all():
        assert button.get_attribute("data-asset").startswith("kma:blaeu_")
    ed.page.locator("#stampSearch").fill("keine-symbole-123456")
    expect(ed.page.locator("#stampResults")).to_contain_text("Keine Symbole gefunden")
    assert ed.page.locator(".mm-stamp").count() == 0
    ed.proof("artist-search")
    ed.assert_clean()


def test_every_artist_set_places_pixels_and_survives_import_export(open_editor, tmp_path):
    ed = open_editor()
    ed.tool("stamp")
    catalog = json.loads((STATIC / "mapmaker/assets/packs.json").read_text())
    selected = []
    for index, pack in enumerate(p for p in catalog["packs"] if p["id"].startswith("kma-")):
        ed.page.locator("#stampPack").select_option(pack["id"])
        button = ed.page.locator(".mm-stamp").first
        asset = button.get_attribute("data-asset")
        button.click()
        expect(button).to_have_attribute("aria-checked", "true")
        x, y = 1550 + (index % 4) * 130, 1050 + (index // 4) * 130
        before = ed.region(x - 50, y - 50, 100, 100)
        ed.click_doc(x, y)
        assert _diff_count(before, ed.region(x - 50, y - 50, 100, 100), threshold=4) > 5, asset
        selected.append(asset)
    assert len(selected) == 12
    assert set(selected) <= {i.get("asset") for i in ed.summary()["items"]}
    # Exercise the independently loaded symbol-on-place path as well.
    pack = json.loads((STATIC / "mapmaker/assets/kma-blaeu/manifest.json").read_text())
    place_asset = pack["stamps"][-1]["id"]
    ed.page.locator("#stampPack").select_option("kma-blaeu")
    ed.page.locator("#stampSearch").fill(pack["stamps"][-1]["label"])
    ed.tool("label")
    ed.page.locator("#placeSymbol").select_option(place_asset)
    ed.click_doc(2000, 600)
    ed.page.wait_for_timeout(300)
    assert any(i.get("symbol", {}).get("asset") == place_asset for i in ed.summary()["items"])
    with ed.page.expect_download() as info:
        ed.menu("Als Datei speichern")
    saved = tmp_path / "artist-roundtrip.rdmap.json"
    info.value.save_as(saved)
    expect(ed.page.locator("#saveStatus")).to_have_attribute("data-state", "saved", timeout=15000)
    ed.page.reload()
    ed.page.wait_for_selector("#restoreDialog[open]")
    ed.page.locator("#restoreNo").click()
    ed.page.wait_for_selector("#app[data-state=ready]")
    ed.page.locator("#fileInput").set_input_files(saved)
    expect(ed.page.locator("#toast")).to_contain_text("geladen")
    assert set(selected) <= {i.get("asset") for i in ed.summary()["items"]}
    ed.menu("Als PNG exportieren")
    with ed.page.expect_download() as image:
        ed.page.locator("#exportGo").click()
    assert image.value.suggested_filename.endswith(".png")
    ed.proof("artist-roundtrip")
    ed.assert_clean()


def test_photographic_materials_paint_with_undo_and_credits_are_reachable(open_editor):
    ed = open_editor()
    ed.tool("brush")
    materials = ed.page.locator('.mm-swatch[data-material^="ph_"]')
    assert materials.count() == 8
    for button in materials.all():
        button.click()
        x, y = SEA_A
        before = ed.region(x - 25, y - 25, 50, 50)
        ed.click_doc(x, y)
        assert _diff_count(before, ed.region(x - 25, y - 25, 50, 50)) > 100
        ed.page.keyboard.press("Control+z")
        assert ed.region(x - 25, y - 25, 50, 50) == before
    with ed.page.expect_popup() as popup:
        ed.page.get_by_role("link", name="Künstler & Credits", exact=True).click()
    credits = popup.value
    credits.wait_for_load_state()
    expect(credits.get_by_role("heading", name="Künstler & Credits", exact=True)).to_be_visible()
    catalog=json.loads((STATIC / "mapmaker/assets/packs.json").read_text())
    assert credits.locator("article").count() == len(catalog["packs"])+1
    credits.get_by_role("link", name="Zurück zur Kartenwerkstatt", exact=True).scroll_into_view_if_needed()
    expect(credits.get_by_role("link", name="Zurück zur Kartenwerkstatt", exact=True)).to_be_in_viewport()
    expect(credits.locator("body")).to_contain_text("Rob Tuytel")
    ed.assert_clean()


def test_missing_supplemental_pack_is_visible_and_kenney_still_works(open_editor):
    ed = open_editor(route=("**/kma-blaeu/manifest.json", lambda route: route.fulfill(status=404, body="missing")),
                     allow_errors=("404", "Failed to load resource"))
    ed.tool("stamp")
    expect(ed.page.locator("#packNote")).to_contain_text("Blaeu")
    ed.page.locator("#stampPack").select_option("kenney-cartography")
    ed.page.locator('[data-asset="kenney:castle"]').click()
    before = ed.summary()["stamps"]
    ed.click_doc(*SEA_B)
    assert ed.summary()["stamps"] == before + 1
    ed.assert_clean()


def test_artist_filters_and_credits_on_phone(open_editor):
    ed = open_editor(390)
    ed.tool("stamp")
    ed.tab("Werkzeug")
    ed.page.locator("#stampPack").select_option("kma-kensett")
    ed.page.locator("#stampSearch").fill("Haus")
    assert 0 < ed.page.locator(".mm-stamp").count() <= 64
    button = ed.page.locator(".mm-stamp").first
    button.click()
    expect(button).to_have_attribute("aria-checked", "true")
    assert ed.page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    with ed.page.expect_popup() as popup:
        ed.page.get_by_role("link", name="Künstler, Quellen & Lizenzen").click()
    credits = popup.value
    credits.wait_for_load_state()
    assert credits.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    ed.proof("artist-phone")
    ed.assert_clean()


def test_missing_used_artist_image_blocks_export_visibly(open_editor):
    pack = json.loads((STATIC / "mapmaker/assets/kma-blaeu/manifest.json").read_text())
    entry = pack["stamps"][-1]
    ed = open_editor(route=("**/kma-blaeu/" + entry["file"], lambda route: route.fulfill(status=404, body="missing")),
                     allow_errors=("404", "Failed to load resource"))
    ed.tool("stamp")
    ed.page.locator("#stampPack").select_option("kma-blaeu")
    ed.page.locator("#stampSearch").fill(entry["label"])
    ed.tool("label")
    ed.page.locator("#placeSymbol").select_option(entry["id"])
    ed.click_doc(1900, 900)
    ed.menu("Als PNG exportieren")
    ed.page.locator("#exportGo").click()
    expect(ed.page.locator("#exportError")).to_be_visible()
    expect(ed.page.locator("#exportError")).to_contain_text("Export fehlgeschlagen")
    ed.assert_clean()


@pytest.mark.parametrize('width', [1440, 390])
def test_color_sheet_crop_roundtrip_and_credit_export(open_editor, tmp_path, width):
    from PIL import Image
    ed = open_editor(width=width)
    ed.tool('stamp')
    ed.tab('Werkzeug')
    ed.page.locator('#stampPack').select_option('kenney-rpg')
    manifest = json.loads((STATIC/'mapmaker/assets/kenney-rpg/manifest.json').read_text())
    entry = next(e for e in manifest['stamps'] if e['sheet'] and 'transparent' in e['originalPath'].lower())
    # The whole sheet sits under references behind the sliced stamps; find it like a user would.
    ed.page.locator('#stampSearch').fill('roguelikeSheet_transparent')
    ed.page.locator(f'.mm-stamp[data-asset="{entry["id"]}"]').click()
    expect(ed.page.locator('#sheetDialog')).to_be_visible()
    ed.page.locator('#sheetZoom').select_option('2')
    assert ed.page.locator('#sheetCanvas').evaluate('(c)=>Math.round(c.getBoundingClientRect().width)')==entry['w']*2
    ed.page.locator('#sheetZoom').select_option('fit')
    for key, value in {'X':0,'Y':0,'W':16,'H':32}.items():
        ed.page.locator('#sheet'+key).fill(str(value))
    ed.page.locator('#sheetW').fill(str(entry['w']+1))
    expect(ed.page.locator('#sheetUse')).to_be_disabled()
    ed.page.locator('#sheetW').fill('16')
    ed.proof('color-sheet-'+str(width))
    ed.page.locator('#sheetUse').click()
    pixels_before=ed.region(SEA_A[0]-30,SEA_A[1]-30,60,60)
    ed.click_doc(*SEA_A)
    assert _diff_count(pixels_before,ed.region(SEA_A[0]-30,SEA_A[1]-30,60,60),threshold=4)>5
    placed = next(i for i in ed.summary()['items'] if i.get('asset') == entry['id'])
    assert placed['crop'] == dict(x=0,y=0,w=16,h=32)
    ed.page.keyboard.press('Control+z')
    assert not any(i.get('id') == placed['id'] for i in ed.summary()['items'])
    ed.page.keyboard.press('Control+Shift+z')
    assert next(i for i in ed.summary()['items'] if i.get('id') == placed['id'])['crop'] == placed['crop']
    with ed.page.expect_download() as download:
        ed.menu('Als Datei speichern')
    project=tmp_path/'crop.rdmap.json';download.value.save_as(project)
    raw=json.loads(project.read_text())
    assert next(i for l in raw['layers'] for i in l.get('items',[]) if i.get('id')==placed['id'])['crop']==placed['crop']
    ed.page.locator('#fileInput').set_input_files(project)
    expect(ed.page.locator('#toast')).to_contain_text('geladen')
    assert next(i for i in ed.summary()['items'] if i.get('id')==placed['id'])['crop']==placed['crop']
    ed.menu('Als PNG exportieren')
    with ed.page.expect_download(timeout=60000) as download:
        ed.page.locator('#exportBundle').click()
    target=tmp_path/'crop.zip';download.value.save_as(target)
    with zipfile.ZipFile(target) as z:
        credits=z.read('CREDITS.txt').decode()
        assert 'Kenney' in credits and 'Lynn Evers' in credits and 'CC0-1.0' in credits
        png=z.read(next(n for n in z.namelist() if n.endswith('.png')))
        with Image.open(io.BytesIO(png)) as image:
            image.load()
            assert image.info['Credits']==credits
    assert ed.page.locator('#placeSymbol option').count() < 100
    ed.proof('color-crop-'+str(width))
    ed.assert_clean()


def test_color_crop_validation_and_geometry(open_editor):
    ed=open_editor()
    result=ed.page.evaluate('''async () => {
        const { validateDocument, serialize } = await import('./js/document.js');
        const { stampBounds } = await import('./js/render.js');
        const { loadPalette } = await import('./js/stamps.js');
        const palette=await loadPalette();
        const stamp=[...palette.stamps.values()].find(s=>s.pack==='kenney-rpg' && s.sheet);
        const item={id:'cropTest',asset:stamp.id,x:300,y:300,size:100,rot:0,flip:false,crop:{x:0,y:0,w:16,h:32}};
        const raw={format:'rd-mapmaker',version:1,size:{w:512,h:512},meta:{title:'Crop'},layers:[{id:'layer',kind:'stamps',name:'Stempel',visible:true,opacity:1,items:[item]}]};
        const valid=validateDocument(raw,{knownAssets:palette.stamps});
        const bounds=stampBounds(valid.layers[0].items[0],palette);
        const failures=[];
        for(const crop of [{x:-1,y:0,w:16,h:16},{x:0,y:0,w:0,h:16},{x:0,y:0,w:1.5,h:16},{x:stamp.w,y:0,w:16,h:16},{x:0,y:stamp.h,w:16,h:16}]) {
            raw.layers[0].items[0]={...item,crop};
            try {validateDocument(raw,{knownAssets:palette.stamps});failures.push(crop);}catch(e){}
        }
        return {bounds,failures,count:palette.stamps.size};
    }''')
    assert result['bounds']==dict(x=275,y=250,w=50,h=100)
    assert not result['failures']
    assert result['count'] > 7000
    ed.assert_clean()


def test_every_catalogued_asset_accepts_placement_and_edge_crops(open_editor):
    ed=open_editor()
    result=ed.page.evaluate('''async () => {
        const { validateDocument } = await import('./js/document.js');
        const { loadPalette } = await import('./js/stamps.js');
        const palette=await loadPalette();
        const entries=[...palette.stamps.values()];
        let placed=0, cropped=0;
        for(let offset=0;offset<entries.length;offset+=1000) {
            const items=[];
            for(const [index,stamp] of entries.slice(offset,offset+1000).entries()) {
                const base={asset:stamp.id,x:128,y:128,size:32,rot:0,flip:false};
                items.push({...base,id:'whole'+index});
                items.push({...base,id:'edge'+index,crop:{x:stamp.w-1,y:stamp.h-1,w:1,h:1}});
            }
            const raw={format:'rd-mapmaker',version:1,size:{w:256,h:256},meta:{title:'Catalogue coverage'},layers:[{id:'layer',kind:'stamps',name:'Stempel',visible:true,opacity:1,items}]};
            const doc=validateDocument(raw,{knownAssets:palette.stamps});
            placed+=doc.layers[0].items.length/2;
            cropped+=doc.layers[0].items.filter(i=>i.crop).length;
        }
        return {placed,cropped,errors:palette.packError,stats:window.rdMapmaker.catalogue()};
    }''')
    catalog=json.loads((STATIC/'mapmaker/assets/packs.json').read_text())
    expected=sum(len(json.loads((STATIC/'mapmaker/assets'/p['manifest']).read_text())['stamps']) for p in catalog['packs'])+6
    assert result['placed']==result['cropped']==expected
    assert result['stats']['total']==expected and not result['errors']
    ed.assert_clean()


@pytest.mark.parametrize('pack_id', ['2dpixx-village', '2dpixx-mountain'])
def test_sheet_initial_selection_contains_visible_art(open_editor, pack_id):
    from PIL import Image
    ed=open_editor();ed.tool('stamp')
    ed.page.locator('#stampPack').select_option(pack_id)
    # The whole sheet stays available (under references) for custom crops next to its sliced stamps.
    entry=next(e for e in json.loads((STATIC/'mapmaker/assets'/pack_id/'manifest.json').read_text())['stamps'] if e['sheet'])
    ed.page.locator(f'.mm-stamp[data-asset="{entry["id"]}"]').click()
    expect(ed.page.locator('#sheetDialog')).to_be_visible()
    crop={k:int(ed.page.locator('#sheet'+k.upper()).input_value()) for k in ('x','y','w','h')}
    with Image.open(STATIC/'mapmaker/assets'/pack_id/entry['file']) as im:
        assert im.convert('RGBA').getchannel('A').crop((crop['x'],crop['y'],crop['x']+crop['w'],crop['y']+crop['h'])).getbbox()
    if entry['grid']==1:
        assert crop==dict(x=0,y=0,w=entry['w'],h=entry['h'])
    ed.page.locator('#sheetUse').click()
    before=ed.region(SEA_A[0]-130,SEA_A[1]-130,260,260)
    ed.click_doc(*SEA_A)
    assert _diff_count(before,ed.region(SEA_A[0]-130,SEA_A[1]-130,260,260),threshold=4)>5
    ed.assert_clean()


def _import_project(ed, path):
    """Open a project file; restored drafts count as unsaved work, so the editor may ask first."""
    ed.page.locator('#fileInput').set_input_files(path)
    _wait_until(ed, "() => document.getElementById('replaceDialog').open || document.getElementById('toast').textContent.includes('geladen')", timeout=20.0)
    if ed.page.locator('#replaceDialog').is_visible():
        ed.page.locator('#replaceDiscard').click()
    expect(ed.page.locator('#toast')).to_contain_text('geladen', timeout=15000)


def test_tiny_town_slices_offer_whole_objects_and_still_load_hidden_parts(open_editor, tmp_path):
    manifest = json.loads((STATIC/'mapmaker/assets/kenney-tiny/manifest.json').read_text())
    by_label = {s['label']: s for s in manifest['stamps']}
    tree, crown = by_label['Hoher Laubbaum'], by_label['Hoher Laubbaum · Krone']
    ed = open_editor()
    ed.tool('stamp')
    ed.page.locator('#stampPack').select_option('kenney-tiny')
    # Grid tiles moved to the tile tool; the stamp palette keeps objects, composites and references.
    expect(ed.page.locator('#stampResults')).to_contain_text('44 Symbole')
    ed.page.locator('#stampSearch').fill('Hoher Laubbaum')
    expect(ed.page.locator(f'.mm-stamp[data-asset="{tree["id"]}"]')).to_have_count(1)
    assert ed.page.locator(f'.mm-stamp[data-asset="{crown["id"]}"]').count() == 0
    ed.page.locator('#stampSearch').fill('Krone')
    expect(ed.page.locator('#stampResults')).to_contain_text('Keine Symbole gefunden')
    ed.page.locator('#stampSearch').fill('Haus mit')
    assert ed.page.locator('.mm-stamp').count() == 4
    ed.page.locator('#stampSearch').fill('Hoher Laubbaum')
    ed.page.locator(f'.mm-stamp[data-asset="{tree["id"]}"]').click()
    expect(ed.page.locator('#stampSelected')).to_contain_text('Hoher Laubbaum')
    assert not ed.page.locator('#sheetDialog').is_visible()
    before = ed.region(SEA_A[0]-40, SEA_A[1]-40, 80, 80)
    ed.click_doc(*SEA_A)
    assert _diff_count(before, ed.region(SEA_A[0]-40, SEA_A[1]-40, 80, 80), threshold=4) > 5
    placed = next(i for i in ed.summary()['items'] if i.get('asset') == tree['id'])
    assert placed['size'] == 32 and not placed.get('crop')
    with ed.page.expect_download() as download:
        ed.menu('Als Datei speichern')
    project = tmp_path/'tiny.rdmap.json'
    download.value.save_as(project)
    raw = json.loads(project.read_text())
    layer = next(l for l in raw['layers'] if any(i.get('asset') == tree['id'] for i in l.get('items', [])))
    # A map saved before slicing references the half tile; it must keep loading.
    layer['items'].append({'id': 'legacyCrown', 'asset': crown['id'], 'x': SEA_B[0], 'y': SEA_B[1], 'size': 64, 'rot': 0, 'flip': False})
    project.write_text(json.dumps(raw))
    before = ed.region(SEA_B[0]-40, SEA_B[1]-40, 80, 80)
    _import_project(ed, project)
    assets = {i.get('asset') for i in ed.summary()['items']}
    assert {tree['id'], crown['id']} <= assets
    assert _diff_count(before, ed.region(SEA_B[0]-40, SEA_B[1]-40, 80, 80), threshold=4) > 5
    ed.proof('tiny-town-slices')
    ed.assert_clean()


GRASS = 'color:kenney-tiny_33382ddbb14436e9'
WALL = 'color:kenney-tiny_1a2fdb62b6610bca'


def test_tile_tool_paints_grid_cells_with_undo_size_and_file_roundtrip(open_editor, tmp_path):
    ed = open_editor()
    ed.tool('tile')
    catalog = json.loads((STATIC / 'mapmaker/assets/packs.json').read_text())['packs']
    offered = sum(1 for p in catalog for s in json.loads((STATIC / 'mapmaker/assets' / p['manifest']).read_text())['stamps']
                  if s.get('tile') and not s.get('hidden'))
    expect(ed.page.locator('#tileResults')).to_contain_text(f'{offered:,} Kacheln'.replace(',', '.'))
    assert ed.page.locator('.mm-tile-btn').count() == 64
    ed.page.locator('#tilePack').select_option('kenney-tiny')
    expect(ed.page.locator('#tileResults')).to_contain_text('97 Kacheln')
    expect(ed.page.locator('#tileTarget')).to_contain_text('Neue Kachelebene')
    ed.page.locator('#tileSearch').fill('Gras')
    ed.page.locator(f'.mm-tile-btn[data-tile="{GRASS}"]').click()
    expect(ed.page.locator('#tileSelected')).to_contain_text('Gras')
    before = ed.region(992, 992, 224, 64)
    # One quick drag across six cells: interpolation must not leave gaps.
    ed.drag([(1000, 1010), (1190, 1010)], steps=2)
    tiles = next(l for l in ed.summary()['layers'] if l['kind'] == 'tiles')
    assert tiles['name'] == 'Kacheln 1' and tiles['grid'] == 32
    assert sorted((t['col'], t['row']) for t in tiles['tiles']) == [(c, 31) for c in range(31, 38)]
    assert {t['asset'] for t in tiles['tiles']} == {GRASS}
    # Tile pixels appear once the lazily loaded image has decoded.
    deadline = time.monotonic() + 10
    while _diff_count(before, ed.region(992, 992, 224, 64), threshold=4) <= 500:
        assert time.monotonic() < deadline, 'painted tiles never appeared'
        ed.page.wait_for_timeout(100)
    # Cells are filled edge to edge with the tile's own pixels (16 px art scaled 2x, no smoothing).
    from PIL import Image
    with Image.open(STATIC / 'mapmaker/assets/kenney-tiny' / next(s for s in json.loads((STATIC / 'mapmaker/assets/kenney-tiny/manifest.json').read_text())['stamps'] if s['id'] == GRASS)['file']) as png:
        source = png.convert('RGB').getpixel((0, 0))
    sample = ed.region(32 * 33 + 0, 32 * 31 + 0, 2, 2)
    assert max(abs(sample[i] - source[i]) for i in range(3)) <= 40  # parchment/vignette tint only
    # The tile layer sits above painted land and below symbols.
    kinds = [l['kind'] for l in ed.summary()['layers']]
    assert kinds.index('tiles') < kinds.index('stamps')
    ed.page.keyboard.press('Control+z')
    assert not any(l['kind'] == 'tiles' for l in ed.summary()['layers'])
    ed.page.keyboard.press('Control+Shift+z')
    tiles = next(l for l in ed.summary()['layers'] if l['kind'] == 'tiles')
    assert len(tiles['tiles']) == 7
    # Second tile kind and erase mode in the same layer.
    ed.page.locator('#tileSearch').fill('Steinmauer')
    ed.page.locator(f'.mm-tile-btn[data-tile="{WALL}"]').click()
    ed.click_doc(32 * 31 + 5, 32 * 33 + 5)
    ed.page.locator('#tileMode').select_option('erase')
    ed.click_doc(32 * 37 + 5, 32 * 31 + 5)
    tiles = next(l for l in ed.summary()['layers'] if l['kind'] == 'tiles')
    assert len(tiles['tiles']) == 7 and (37, 31) not in {(t['col'], t['row']) for t in tiles['tiles']}
    # FV05 refuses silent movement of occupied cells; a new empty layer is explicit and undoable.
    steps = ed.summary()['historySteps']
    ed.page.locator('#tileSize').select_option('48')
    assert next(l for l in ed.summary()['layers'] if l['id'] == tiles['id']) == tiles
    assert ed.summary()['historySteps'] == steps
    expect(ed.page.locator('#tileSize')).to_have_value('32')
    ed.page.locator('#tileNewLayer').click()
    new_layer = next(l for l in ed.summary()['layers'] if l['kind'] == 'tiles' and l['id'] != tiles['id'])
    assert new_layer['grid'] == 48 and not new_layer['tiles']
    ed.page.keyboard.press('Control+z')
    assert [l for l in ed.summary()['layers'] if l['kind'] == 'tiles'] == [tiles]
    with ed.page.expect_download() as download:
        ed.menu('Als Datei speichern')
    project = tmp_path / 'tiles.rdmap.json'
    download.value.save_as(project)
    raw = json.loads(project.read_text())
    layer = next(l for l in raw['layers'] if l['kind'] == 'tiles')
    assert layer['grid'] == {'size': 32} and layer['palette'] == [GRASS, WALL]
    assert layer['cells'] == [31, 31, 0, 32, 31, 0, 33, 31, 0, 34, 31, 0, 35, 31, 0, 36, 31, 0, 31, 33, 1]
    assert 'items' not in layer
    expected = sorted([(c, 31, GRASS) for c in range(31, 37)] + [(31, 33, WALL)])
    expect(ed.page.locator('#saveStatus')).to_have_attribute('data-state', 'saved', timeout=15000)
    ed.page.reload()
    ed.page.wait_for_selector('#restoreDialog[open]')
    ed.page.locator('#restoreYes').click()
    ed.page.wait_for_selector('#app[data-state=ready]')
    _wait_until(ed, "() => window.rdMapmaker.summary().layers.some((l) => l.kind === 'tiles')")
    restored = next(l for l in ed.summary()['layers'] if l['kind'] == 'tiles')
    assert sorted((t['col'], t['row'], t['asset']) for t in restored['tiles']) == expected
    _import_project(ed, project)
    reloaded = next(l for l in ed.summary()['layers'] if l['kind'] == 'tiles')
    assert sorted((t['col'], t['row'], t['asset']) for t in reloaded['tiles']) == expected
    ed.menu('Als PNG exportieren')
    with ed.page.expect_download(timeout=60000) as download:
        ed.page.locator('#exportBundle').click()
    target = tmp_path / 'tiles.zip'
    download.value.save_as(target)
    with zipfile.ZipFile(target) as z:
        assert 'Kenney · Tiny Town' in z.read('CREDITS.txt').decode()
    ed.proof('tile-layer')
    ed.assert_clean()


def test_tile_layer_import_contract(open_editor):
    ed = open_editor()
    result = ed.page.evaluate("""async ([grass, wall]) => {
        const { validateDocument } = await import('./js/document.js');
        const { loadPalette } = await import('./js/stamps.js');
        const palette = await loadPalette();
        const doc = (tiles) => ({format: 'rd-mapmaker', version: 1, size: {w: 512, h: 256}, meta: {title: 'Kacheln'},
            layers: [{id: 'k1', kind: 'tiles', name: 'Boden', visible: true, opacity: 1, ...tiles}]});
        const ok = validateDocument(doc({grid: {size: 32}, palette: [grass, wall], cells: [0, 0, 0, 15, 7, 1]}), {knownAssets: palette.stamps});
        const bad = [
            {grid: {size: 4}, palette: [grass], cells: []},
            {grid: {size: 32}, palette: [grass], cells: [16, 0, 0]},
            {grid: {size: 32}, palette: [grass], cells: [0, 8, 0]},
            {grid: {size: 32}, palette: [grass], cells: [0, 0, 1]},
            {grid: {size: 32}, palette: [grass], cells: [0, 0, 0, 0, 0, 0]},
            {grid: {size: 32}, palette: [grass, grass], cells: []},
            {grid: {size: 32}, palette: ['color:kenney-tiny_0000000000000000'], cells: []},
            {grid: {size: 32}, palette: [grass], cells: [0, 0]},
            {grid: {size: 32}, palette: [grass], cells: [0.5, 0, 0]},
        ];
        const accepted = [];
        for (const tiles of bad) {
            try { validateDocument(doc(tiles), {knownAssets: palette.stamps}); accepted.push(tiles); } catch (e) {}
        }
        return {cells: [...ok.layers[0].cells.entries()], accepted, tileGroups: palette.tileGroups.map((g) => g.name),
            stampHasTiles: palette.groups.some((g) => g.ids.some((id) => palette.stamps.get(id).tile))};
    }""", [GRASS, WALL])
    assert result['cells'] == [[0, GRASS], [7 * 1024 + 15, WALL]]
    assert result['accepted'] == []
    assert 'Gelände & Tiles' in result['tileGroups'] and not result['stampHasTiles']
    ed.assert_clean()


@pytest.mark.parametrize('pack_id, stamp_label, tile_label', [
    ('castle-rpg', 'Laternenpfahl', 'Pflaster 1'),
    ('lpc-castle', 'Banner rot', 'Steinmauer 1'),
    ('2dpixx-forest', 'Großer Laubbaum', 'Erdfläche 5'),
    ('2dpixx-mountain', 'Hängebrücke', 'Felsboden 1'),
    ('2dpixx-village', 'Ziehbrunnen', None),
    ('kenney-rpg', 'Hohe Tanne (grün)', 'Gelände 1'),
    ('kenney-rts', 'Burg', 'Sand'),
    ('lpc-revised', 'Standuhr 1', 'Holzdielen A 1'),
])
def test_sliced_sheets_offer_whole_stamps_and_grid_tiles(open_editor, pack_id, stamp_label, tile_label):
    stamps = json.loads((STATIC / 'mapmaker/assets' / pack_id / 'manifest.json').read_text())['stamps']
    stamp = next(s for s in stamps if s['label'] == stamp_label and not s.get('hidden'))
    ed = open_editor()
    ed.tool('stamp')
    ed.page.locator('#stampPack').select_option(pack_id)
    ed.page.locator('#stampSearch').fill(stamp_label)
    ed.page.locator(f'.mm-stamp[data-asset="{stamp["id"]}"]').click()
    expect(ed.page.locator('#stampSelected')).to_contain_text(stamp_label)
    assert not ed.page.locator('#sheetDialog').is_visible()
    before = ed.region(LAND[0] - 60, LAND[1] - 60, 120, 120)
    ed.click_doc(*LAND)
    placed = next(i for i in ed.summary()['items'] if i.get('asset') == stamp['id'])
    assert not placed.get('crop') and placed['size'] == stamp['defaultSize']
    deadline = time.monotonic() + 10
    while _diff_count(before, ed.region(LAND[0] - 60, LAND[1] - 60, 120, 120), threshold=4) <= 5:
        assert time.monotonic() < deadline, 'placed stamp never appeared'
        ed.page.wait_for_timeout(100)
    if tile_label:
        tile = next(s for s in stamps if s['label'] == tile_label and s.get('tile'))
        ed.tool('tile')
        ed.page.locator('#tilePack').select_option(pack_id)
        ed.page.locator('#tileSearch').fill(tile_label)
        ed.page.locator(f'.mm-tile-btn[data-tile="{tile["id"]}"]').click()
        ed.click_doc(32 * 20 + 5, 32 * 40 + 5)
        layer = next(l for l in ed.summary()['layers'] if l['kind'] == 'tiles')
        assert layer['tiles'] == [{'col': 20, 'row': 40, 'asset': tile['id']}]
    else:
        assert not any(s.get('tile') for s in stamps)
    ed.assert_clean()
