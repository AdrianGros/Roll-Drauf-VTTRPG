"""R0 map-format gate in the real client validator (Chromium and Firefox).

Runs every shared case from tests/fixtures/map_format/compat_cases.json through
document.js validateDocument in the shipped module, served with the production
CSP by the existing static preview server. Accepted rows are re-serialized and
must stay version 1 without requires. Refused gate rows must never reach base64
or image decoding. The client C2 legacy comparison against the archived pre-R0
source is owned and run by Codex separately; it is not claimed here.
"""
import json
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from tests.test_mapmaker_browser import preview_origin  # noqa: E402,F401

FIXTURES = Path(__file__).parent / "fixtures" / "map_format"
SHARED = json.loads((FIXTURES / "compat_cases.json").read_text(encoding="utf-8"))
CAPABILITIES = json.loads((FIXTURES / "capabilities.json").read_text(encoding="utf-8"))
ENGINES = ["chromium", "firefox"]


@pytest.fixture(scope="module", params=ENGINES)
def engine(request):
    with sync_playwright() as p:
        browser = getattr(p, request.param).launch(
            headless=True, **({"args": ["--no-sandbox"]} if request.param == "chromium" else {}))
        yield request.param, browser
        browser.close()


RUN_CASES = """async (shared) => {
    const documentModule = await import('./js/document.js');
    const counts = { atob: 0, bitmap: 0 };
    const originalAtob = globalThis.atob.bind(globalThis);
    globalThis.atob = (...args) => { counts.atob += 1; return originalAtob(...args); };
    const originalBitmap = globalThis.createImageBitmap ? globalThis.createImageBitmap.bind(globalThis) : null;
    globalThis.createImageBitmap = (...args) => { counts.bitmap += 1; return originalBitmap(...args); };
    const probe = Object.freeze(Object.fromEntries(Object.entries(shared.probe_registry)
        .map(([token, rows]) => [token, Object.freeze(rows.map((row) => Object.freeze([...row])))])));
    const build = (c) => {
        const doc = structuredClone(shared.base);
        for (const key of c.unset || []) delete doc[key];
        Object.assign(doc, structuredClone(c.set || {}));
        Object.assign(doc.layers[0].items[0], c.label_extra || {});
        if (c.poison) {
            doc.layers.push(structuredClone(shared.poison.layer));
            doc.assets = [Object.assign(structuredClone(shared.poison.asset), c.asset_extra || {})];
        }
        return doc;
    };
    const results = [];
    for (const c of shared.cases) {
        const doc = build(c);
        const before = JSON.stringify(doc);
        counts.atob = 0;
        counts.bitmap = 0;
        const row = { id: c.id };
        try {
            const validated = documentModule.validateDocument(doc, { knownAssets: new Map(),
                registry: c.registry === 'probe' ? probe : undefined });
            const emitted = await documentModule.serialize(await documentModule.materialize(validated), 'file');
            Object.assign(row, { ok: true, version: emitted.version, requires: Object.hasOwn(emitted, 'requires') });
        } catch (error) {
            Object.assign(row, { ok: false, validation: error instanceof documentModule.ValidationError,
                reason: error.reason, tokens: [...(error.tokens || [])], message: String(error.message) });
        }
        Object.assign(row, { atob: counts.atob, bitmap: counts.bitmap, unchanged: JSON.stringify(doc) === before });
        results.push(row);
    }
    let frozenWrite = 'ignored';
    try { documentModule.CAPABILITIES['x-probe'] = []; } catch (_error) { frozenWrite = 'threw'; }
    return { results, capabilities: { ...documentModule.CAPABILITIES }, frozen: Object.isFrozen(documentModule.CAPABILITIES),
        keys: Object.keys(documentModule.CAPABILITIES), frozenWrite,
        summary: documentModule.tokenSummary(['d', 'b', 'a', 'c']) };
}"""


def test_shared_capability_cases_in_the_client_validator(engine, preview_origin):  # noqa: F811
    name, browser = engine
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(preview_origin + "/mapmaker/credits.html")
    data = page.evaluate(RUN_CASES, SHARED)
    page.close()
    assert data["capabilities"] == CAPABILITIES == {"label-arc": [["label", "arc"]], "label-tracking": [["label", "tracking"]], "path-mouth": [["path", "mouth"]], "path-nodes": [["point", "round"]], "path-places": [["path", "places"]], "path-style": [["path", "dash"], ["path", "color"], ["path", "material", "trail"], ["path", "material", "border"]], "tile-transform": [["tiles", "transforms"]]}, name
    assert sorted(data["keys"]) == ["label-arc", "label-tracking", "path-mouth", "path-nodes", "path-places", "path-style", "tile-transform"] and data["frozen"] is True, name
    assert data["summary"] == "a, b, c +1"
    by_id = {row["id"]: row for row in data["results"]}
    assert set(by_id) == {case["id"] for case in SHARED["cases"]}
    for case in SHARED["cases"]:
        row, expect = by_id[case["id"]], case["expect"]
        assert row["unchanged"] is True, (name, row)
        if expect["ok"]:
            assert row["ok"] is True and row["version"] == 1 and row["requires"] is False, (name, row)
            continue
        assert row["ok"] is False and row["validation"] is True, (name, row)
        assert row["reason"] == expect["reason"], (name, row)
        assert row["tokens"] == expect.get("tokens", []), (name, row)
        if expect["reason"] != "invalid":
            # Refused by the gate: no base64 or image decoding was attempted.
            assert row["atob"] == 0 and row["bitmap"] == 0, (name, row)
        if expect["reason"] == "capability_unsupported":
            # Unknown future token names are shown literally (bounded summary).
            shown = expect["tokens"][:3]
            assert all(token in row["message"] for token in shown), (name, row)
            if len(expect["tokens"]) > 3:
                assert f"+{len(expect['tokens']) - 3}" in row["message"], (name, row)
    assert not errors, errors
