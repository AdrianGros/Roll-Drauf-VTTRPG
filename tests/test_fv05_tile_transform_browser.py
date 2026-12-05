"""FV05 B native tile transforms in the real client (Chromium and Firefox for the module checks).

1. The shared parity cases (tests/fixtures/fv05-tile-transform-cases.json) run through
   document.js validateDocument + serialize: same accept/refuse/normalized result as the
   server test, no decode before a gate refusal, base asset ids in palette/referenced ids.
2. The shared cell renderer is checked geometrically against an independent reference on
   a synthetic asymmetric 2×2 image (no artwork): every orientation, and the world-axis
   rotate/flip composition equals rotating/flipping the drawn cell.
3. One real editor journey: paint with a transient orientation, select a native cell,
   rotate/flip it, delete/Undo/Redo, library save and reload in another page.
"""
import json
import io
import zipfile
from PIL import Image
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import expect, sync_playwright  # noqa: E402

from tests.test_mapmaker_browser import preview_origin  # noqa: E402,F401
from tests import test_mapmaker_library_browser as library
from test_mapmaker_library_browser import clean, save, summary  # noqa: E402

SHARED = json.loads((Path(__file__).parent / "fixtures" / "fv05-tile-transform-cases.json").read_text(encoding="utf-8"))
ENGINES = ["chromium", "firefox"]
GATE_REASONS = {"capability_inconsistent", "capability_unsupported", "version_unsupported", "requires_invalid"}


@pytest.fixture(scope="module", params=ENGINES)
def engine(request):
    with sync_playwright() as p:
        launched = getattr(p, request.param).launch(
            headless=True, **({"args": ["--no-sandbox"]} if request.param == "chromium" else {}))
        yield request.param, launched
        launched.close()


@pytest.fixture
def site(tmp_path, monkeypatch, engine):
    # The module engine stays alive while this shared site closes its contexts.
    yield from library.site.__wrapped__(tmp_path, monkeypatch)


RUN_CASES = """async (shared) => {
    const m = await import('./js/document.js');
    const counts = { atob: 0 };
    const originalAtob = globalThis.atob.bind(globalThis);
    globalThis.atob = (...args) => { counts.atob += 1; return originalAtob(...args); };
    const known = new Map(shared.known_assets.map((id) => [id, { w: 16, h: 16 }]));
    const build = (c) => {
        const doc = structuredClone(shared.base);
        Object.assign(doc, structuredClone(c.set || {}));
        if (Object.hasOwn(c, 'transforms')) doc.layers[0].transforms = structuredClone(c.transforms);
        if (c.poison) doc.assets = [structuredClone(shared.poison_asset)];
        return doc;
    };
    const results = [];
    for (const c of shared.cases) {
        const doc = build(c);
        const before = JSON.stringify(doc);
        counts.atob = 0;
        const row = { id: c.id };
        try {
            const validated = m.validateDocument(doc, { knownAssets: known });
            const runtime = await m.materialize(validated);
            const out = await m.serialize(runtime, 'file');
            Object.assign(row, { ok: true, version: out.version, requires: out.requires ?? null,
                transforms: out.layers[0].transforms ?? null, palette: out.layers[0].palette, cells: out.layers[0].cells,
                referenced: [...m.referencedAssetIds(runtime)].sort(),
                values: [...runtime.layers[0].cells.values()] });
        } catch (error) {
            Object.assign(row, { ok: false, validation: error instanceof m.ValidationError,
                reason: error.reason, tokens: [...(error.tokens || [])], message: String(error.message) });
        }
        Object.assign(row, { atob: counts.atob, unchanged: JSON.stringify(doc) === before });
        results.push(row);
    }
    return { results, registry: JSON.parse(JSON.stringify(m.CAPABILITIES)), frozen: Object.isFrozen(m.CAPABILITIES) };
}"""


def test_shared_tile_transform_cases_in_the_client_validator(engine, preview_origin):  # noqa: F811
    name, launched = engine
    page = launched.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(preview_origin + "/mapmaker/credits.html")
    data = page.evaluate(RUN_CASES, SHARED)
    page.close()
    assert data["registry"] == {"label-arc": [["label", "arc"]], "label-tracking": [["label", "tracking"]], "path-mouth": [["path", "mouth"]], "path-nodes": [["point", "round"]], "path-places": [["path", "places"]], "path-style": [["path", "dash"], ["path", "color"], ["path", "material", "trail"], ["path", "material", "border"]], "tile-transform": [["tiles", "transforms"]]} and data["frozen"] is True, name
    base = SHARED["base"]["layers"][0]
    by_id = {row["id"]: row for row in data["results"]}
    for case in SHARED["cases"]:
        row, expect_ = by_id[case["id"]], case["expect"]
        assert row["unchanged"] is True, (name, row)
        if expect_["ok"]:
            assert row["ok"] is True, (name, row)
            assert row["version"] == expect_["version"], (name, row)
            assert row["requires"] == ([SHARED["token"]] if expect_["version"] == 2 else None), (name, row)
            assert row["transforms"] == expect_["transforms"], (name, row)
            # Original asset ids and triples are retained; only runtime values carry `#t`.
            assert row["palette"] == base["palette"] and row["cells"] == base["cells"], (name, row)
            assert row["referenced"] == sorted(base["palette"]), (name, row)
            assert all(value.split("#")[0] in base["palette"] for value in row["values"]), (name, row)
            continue
        assert row["ok"] is False and row["validation"] is True, (name, row)
        assert row["reason"] == expect_["reason"] and row["tokens"] == expect_.get("tokens", []), (name, row)
        if expect_["reason"] in GATE_REASONS:
            assert row["atob"] == 0, (name, row)
    assert by_id["all_seven_nonzero_orientations"]["values"][1:8] == [
        f"{base['palette'][base['cells'][3 * i + 2]]}#{i}" for i in range(1, 8)]
    assert not errors, errors


# Independent reference: a 2×2 source with four distinct colours; the expected cell is
# built by mirroring the source grid (t&4) and then turning it clockwise t&3 times.
GEOMETRY = """async () => {
    const render = await import('./js/render.js');
    const doc = await import('./js/document.js');
    const colours = [[255, 0, 0], [0, 255, 0], [0, 0, 255], [255, 255, 0]];  // TL, TR, BL, BR
    const source = document.createElement('canvas'); source.width = 2; source.height = 2;
    const sctx = source.getContext('2d');
    colours.forEach(([r, g, b], i) => { sctx.fillStyle = `rgb(${r},${g},${b})`; sctx.fillRect(i % 2, i >> 1, 1, 1); });
    const CELL = 8;
    const drawn = (t) => {
        const c = document.createElement('canvas'); c.width = CELL * 3; c.height = CELL * 3;
        const ctx = c.getContext('2d'); ctx.imageSmoothingEnabled = false;
        render.drawTileImage(ctx, source, CELL, CELL, CELL, t);  // centre cell of a 3×3 field
        const grid = [];
        for (let y = 0; y < 2; y += 1) for (let x = 0; x < 2; x += 1) {
            const p = ctx.getImageData(CELL + x * CELL / 2 + 2, CELL + y * CELL / 2 + 2, 1, 1).data;
            grid.push(colours.findIndex(([r, g, b]) => p[0] === r && p[1] === g && p[2] === b));
        }
        // Nothing may leak outside the cell.
        const all = ctx.getImageData(0, 0, CELL * 3, CELL * 3).data;
        let outside = 0;
        for (let y = 0; y < CELL * 3; y += 1) for (let x = 0; x < CELL * 3; x += 1) {
            const inside = x >= CELL && x < 2 * CELL && y >= CELL && y < 2 * CELL;
            if (!inside && all[(y * CELL * 3 + x) * 4 + 3] !== 0) outside += 1;
        }
        return { grid, outside };
    };
    const at = (g, x, y) => g[y * 2 + x];
    const mirror = (g) => [at(g, 1, 0), at(g, 0, 0), at(g, 1, 1), at(g, 0, 1)];
    const cw = (g) => [at(g, 0, 1), at(g, 0, 0), at(g, 1, 1), at(g, 1, 0)];
    const flipV = (g) => [at(g, 0, 1), at(g, 1, 1), at(g, 0, 0), at(g, 1, 0)];
    const reference = (t) => { let g = [0, 1, 2, 3]; if (t & 4) g = mirror(g); for (let i = 0; i < (t & 3); i += 1) g = cw(g); return g; };
    const world = { cw, flipH: mirror, flipV };
    const rows = [];
    for (let t = 0; t < 8; t += 1) {
        const d = drawn(t);
        rows.push({ t, grid: d.grid, expected: reference(t), outside: d.outside });
        for (const op of Object.keys(world)) {
            rows.push({ t, op, grid: drawn(doc.composeTileTransform(t, op)).grid, expected: world[op](d.grid) });
        }
    }
    const values = [0, 1, 4, 7].map((t) => doc.tileValue('builtin:pin', t));
    return { rows, values, refs: values.map((v) => doc.tileRef(v)) };
}"""


def test_shared_cell_renderer_matches_independent_orientation_reference(engine, preview_origin):  # noqa: F811
    name, launched = engine
    page = launched.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(preview_origin + "/mapmaker/credits.html")
    data = page.evaluate(GEOMETRY)
    page.close()
    for row in data["rows"]:
        assert row["grid"] == row["expected"], (name, row)
        assert row.get("outside", 0) == 0, (name, row)
    assert data["values"] == ["builtin:pin", "builtin:pin#1", "builtin:pin#4", "builtin:pin#7"]
    assert data["refs"] == [{"asset": "builtin:pin", "t": t} for t in (0, 1, 4, 7)]
    assert not errors, errors


def tile_rows(state):
    layers = [layer for layer in state["layers"] if layer["kind"] == "tiles"]
    assert len(layers) == 1, state["layers"]
    return sorted(layers[0]["tiles"], key=lambda cell: (cell["row"], cell["col"]))


def click_doc(page, x, y):
    position = page.evaluate(f"window.rdMapmaker.docToClient({x}, {y})")
    assert page.evaluate("p => document.elementFromPoint(p.x,p.y)?.id", position) == "mapCanvas", position
    page.mouse.click(position["x"], position["y"])


def test_native_paint_select_rotate_flip_undo_and_library_roundtrip(site, engine, tmp_path):
    browser = engine[1]
    page, errors = site[3](browser)
    page.locator("#newEmpty").click()
    page.locator(".mm-tool[data-tool=tile]").click()
    page.locator("#tilePalette .mm-tile-btn").first.click()
    # Transient paint orientation: default untransformed, one clockwise turn, then reset.
    assert summary(page)["tileTurn"] == 0
    page.locator("#tileTurnCw").click()
    expect(page.locator("#tileTurnOut")).to_have_text("90°")
    click_doc(page, 656, 656)
    page.locator("#tileTurnReset").click()
    assert summary(page)["tileTurn"] == 0
    click_doc(page, 688, 656)
    painted = tile_rows(summary(page))
    asset = painted[0]["asset"]
    assert "#" not in asset
    assert painted == [{"col": 20, "row": 20, "asset": asset, "turn": 1}, {"col": 21, "row": 20, "asset": asset}]

    # Explicit selected-cell transform: one undoable command, fixed coordinates, same asset.
    page.locator(".mm-tool[data-tool=select]").click()
    click_doc(page, 688, 656)
    assert summary(page)["selectedTiles"]["keys"] == [20501]
    expect(page.locator("#groupTileTransform")).to_be_visible()
    steps = summary(page)["historySteps"]
    page.locator("#groupTileTransform [data-tile-op=flipH]").click()
    page.locator("#groupTileTransform [data-tile-op=cw]").click()
    state = summary(page)
    assert state["historySteps"] == steps + 2
    assert tile_rows(state)[1] == {"col": 21, "row": 20, "asset": asset, "turn": 5}
    page.locator("#undoBtn").click()
    assert tile_rows(summary(page))[1] == {"col": 21, "row": 20, "asset": asset, "turn": 4}
    page.locator("#redoBtn").click()
    assert tile_rows(summary(page))[1] == {"col": 21, "row": 20, "asset": asset, "turn": 5}

    # Delete and Undo carry the complete opaque value.
    click_doc(page, 688, 656)
    page.locator("#groupDelete").click()
    assert [cell["col"] for cell in tile_rows(summary(page))] == [20]
    page.locator("#undoBtn").click()
    expected = [{"col": 20, "row": 20, "asset": asset, "turn": 1}, {"col": 21, "row": 20, "asset": asset, "turn": 5}]
    assert tile_rows(summary(page)) == expected
    # Moving a native selection carries orientation without changing its base asset.
    click_doc(page, 688, 656)
    start = page.evaluate('rdMapmaker.docToClient(688,656)')
    finish = page.evaluate('rdMapmaker.docToClient(720,688)')
    page.mouse.move(start['x'], start['y']); page.mouse.down()
    page.mouse.move(finish['x'], finish['y'], steps=8); page.mouse.up()
    assert tile_rows(summary(page))[1] == {"col": 22, "row": 21, "asset": asset, "turn": 5}
    page.locator("#undoBtn").click()
    assert tile_rows(summary(page)) == expected
    pixels = page.evaluate("window.rdMapmaker.sampleRegion(640, 640, 64, 32)")

    # Library save (server normalize_document) and reload in another page keep orientation and ids.
    page.locator("#mapTitle").fill("FV05 Kachelausrichtung")
    save(page)
    other, other_errors = site[3](browser)
    expect(other.locator("#libraryList")).to_contain_text("FV05 Kachelausrichtung")
    other.locator("#libraryList .mm-btn-primary").click()
    expect(other.locator("#mapTitle")).to_have_value("FV05 Kachelausrichtung")
    assert tile_rows(summary(other)) == expected
    assert other.evaluate("window.rdMapmaker.sampleRegion(640, 640, 64, 32)") == pixels
    # Editable file and PNG/ZIP use the same transformed document, source ids and pixels.
    page.locator('#fileMenuBtn').click()
    with page.expect_download() as downloaded:
        page.locator('#saveBtn').click()
    project_path = tmp_path / 'transformed.rdmap.json'; downloaded.value.save_as(project_path)
    raw = json.loads(project_path.read_text())
    layer = next(layer for layer in raw['layers'] if layer['kind'] == 'tiles')
    assert raw['version'] == 2 and raw['requires'] == ['tile-transform']
    assert layer['palette'] == [asset] and layer['transforms'] == [20, 20, 1, 21, 20, 5]
    file_page, file_errors = site[3](browser)
    file_page.locator('#fileInput').set_input_files(project_path)
    expect(file_page.locator('#newDialog')).to_be_hidden()
    expect(file_page.locator('#mapTitle')).to_have_value('FV05 Kachelausrichtung')
    assert tile_rows(summary(file_page)) == expected
    assert file_page.evaluate('rdMapmaker.sampleRegion(640,640,64,32)') == pixels
    file_page.locator('#exportActionBtn').click()
    with file_page.expect_download() as downloaded:
        file_page.locator('#exportBundle').click()
    bundle_path = tmp_path / 'transformed.zip'; downloaded.value.save_as(bundle_path)
    with zipfile.ZipFile(bundle_path) as bundle:
        bundled = json.loads(bundle.read(next(name for name in bundle.namelist() if name.endswith('.rdmap.json'))))
        assert next(row for row in bundled['layers'] if row['kind'] == 'tiles') == layer
        png = bundle.read(next(name for name in bundle.namelist() if name.endswith('.png')))
        with Image.open(io.BytesIO(png)) as image:
            assert image.size == (2400, 1600)
            assert list(image.convert('RGBA').crop((640,640,704,672)).tobytes()) == pixels
            assert 'Credits' in image.info
        assert bundle.read('CREDITS.txt').decode().startswith('Künstler-Credits')
    clean(file_page, file_errors)
    clean(page, errors)
    clean(other, other_errors)


def test_native_transform_heading_is_not_rewritten_as_stacking_order(site, engine):
    name, browser = engine
    language = 'de' if name == 'chromium' else 'en'
    page, errors = site[3](browser, width=1440 if language == 'de' else 390,
                           preferences={'language': language, 'theme': 'night' if language == 'de' else 'paper'})
    expect(page.locator('#groupTileTransformLabel')).to_have_text(
        'Ausgewählte Kacheln drehen oder spiegeln' if language == 'de' else 'Rotate or flip selected tiles')
    clean(page, errors)


def test_native_paint_orientation_controls_are_reachable_in_the_tool_panel(site, engine):
    name, browser = engine
    narrow = name == 'firefox'
    page, errors = site[3](browser, width=390 if narrow else 1440,
                           preferences={'language': 'en' if narrow else 'de', 'theme': 'paper' if narrow else 'night'})
    page.locator('#newEmpty').click(); page.locator('[data-tool="tile"]').click()
    if narrow: page.locator('#tab-tool').click()
    for selector, turn in [('#tileTurnCw', 1), ('#tileTurnFlipH', 7), ('#tileTurnFlipV', 3), ('#tileTurnReset', 0)]:
        page.locator(selector).click()
        assert summary(page)['tileTurn'] == turn
    clean(page, errors)
