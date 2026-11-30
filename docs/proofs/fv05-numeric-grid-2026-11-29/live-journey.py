"""Normal Maps UI acceptance on synthetic accounts; local files/autosave only.

No response injection, private asset uploads, remote map publication or artwork generation.
Credentials are read from the protected release directory and never written to this proof.
"""
import hashlib
import json
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from tests.test_mapmaker_browser import Editor
from tests.test_fv05_numeric_grid_browser import (
    assert_controls, commit_number, redo, select_layer, show, steps, tiles, undo,
)


ROOT = Path(os.environ["PROOF_ROOT"])
PRIVATE = Path(os.environ["FV05_PRIVATE_CREDENTIALS"])
ORIGIN = "https://vtt.roll-drauf.de"
COMBOS = [("chromium", "dm", 1440, "de", "night"),
          ("firefox", "player", 390, "en", "paper"),
          ("firefox", "dm", 1440, "en", "paper"),
          ("chromium", "player", 390, "de", "night")]


def run_combo(playwright, fixture, combo):
    engine, role, width, language, theme = combo
    label = f"{role}-{engine}-{width}-{language}-{theme}"
    browser = getattr(playwright, engine).launch(
        headless=True, **({"args": ["--no-sandbox"]} if engine == "chromium" else {}))
    context = browser.new_context(viewport={"width": width, "height": 1000},
                                  reduced_motion="reduce", accept_downloads=True)
    auth = fixture["users"][role]
    context.add_cookies([
        {"name": "access_token_cookie", "value": auth["token"], "url": ORIGIN, "httpOnly": True, "secure": True},
        {"name": "csrf_access_token", "value": auth["csrf"], "url": ORIGIN, "secure": True}])
    prefs = {"schema": 1, "language": language, "theme": theme, "accent": "default"}
    context.add_init_script(f"localStorage.setItem('vtt.display.v1', {json.dumps(json.dumps(prefs))});")
    page = context.new_page()
    page.set_default_timeout(30000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    ed = Editor(context, page, errors)
    try:
        page.goto(ORIGIN + "/dashboard")
        page.locator('.book-dashboard-ribbon:visible a[href="/mapmaker"]').click()
        page.wait_for_selector("#app[data-state=ready]")
        page.locator("#newEmpty").click()
        expect(page.locator("#newDialog")).to_be_hidden()
        ed.tool("tile")
        initial = ed.summary()
        commit_number(ed, "tool", "40")
        assert_controls(ed, "tool", 40)
        assert ed.summary()["layers"] == initial["layers"] and steps(ed) == initial["historySteps"]
        if width < 760 and page.locator("#pane-tool").is_visible():
            page.locator("#tab-tool").click()
        # The cell centre avoids CSS-pixel quantization at mobile zoom (recorded boundary probe).
        ed.click_doc(660, 660)
        (original,) = tiles(ed)
        assert original["grid"] == 40 and len(original["tiles"]) == 1
        assert [(t["col"], t["row"]) for t in original["tiles"]] == [(16, 16)]
        start = steps(ed)
        commit_number(ed, "layer", "70")
        assert tiles(ed) == [original] and steps(ed) == start
        for entry in ("tool", "layer"):
            show(ed, entry)
            assert_controls(ed, entry, 40)
        offer = page.locator("#layerNewGrid")
        expect(offer).to_be_visible()
        expect(offer).to_contain_text("70")
        page.screenshot(path=str(ROOT / f"refused-{label}.png"), full_page=True)
        offer.click()
        assert steps(ed) == start + 1 and len(tiles(ed)) == 2
        created = next(layer for layer in tiles(ed) if layer["id"] != original["id"])
        assert created["grid"] == 70 and not created["tiles"]
        assert next(layer for layer in tiles(ed) if layer["id"] == original["id"]) == original
        undo(ed)
        assert tiles(ed) == [original] and steps(ed) == start
        redo(ed)
        assert len(tiles(ed)) == 2 and steps(ed) == start + 1
        select_layer(ed, created["id"])
        state = tiles(ed)
        commit_number(ed, "layer", "70.5")
        assert tiles(ed) == state and steps(ed) == start + 1
        assert_controls(ed, "layer", 70)
        expect(page.locator("#toast")).to_be_visible()
        show(ed, "tool")
        assert_controls(ed, "tool", 70)
        path = ROOT / f"grid-{label}.rdmap.json"
        with page.expect_download() as pending:
            page.locator("#fileMenuBtn").click()
            page.locator("#saveBtn").click()
        pending.value.save_as(path)
        raw = json.loads(path.read_text())
        assert raw["format"] == "rd-mapmaker" and raw["version"] == 1
        saved = [layer for layer in raw["layers"] if layer["kind"] == "tiles"]
        assert [layer["grid"] for layer in saved] == [{"size": 40}, {"size": 70}]
        assert saved[0]["cells"][:2] == [16, 16] and len(saved[0]["cells"]) == 3
        assert saved[1]["cells"] == []
        expect(page.locator("#saveStatus")).to_have_attribute("data-state", "saved", timeout=30000)
        page.reload()
        page.wait_for_selector("#restoreDialog[open]")
        page.locator("#restoreYes").click()
        page.wait_for_selector("#app[data-state=ready]")
        assert tiles(ed) == state
        select_layer(ed, created["id"])
        for entry in ("tool", "layer"):
            show(ed, entry)
            assert_controls(ed, entry, 70)
            field = page.locator("#tileSizeNumber" if entry == "tool" else "#layerGridNumber")
            box = field.bounding_box()
            assert box["width"] >= 40 and box["x"] >= 0 and box["x"] + box["width"] <= width + 1
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        assert page.evaluate("fetch('/api/auth/check',{credentials:'include'}).then(r=>r.status)") == 200
        assert not errors, errors
        page.screenshot(path=str(ROOT / f"restored-{label}.png"), full_page=True)
        return {"status": "pass", "engine": engine, "role": role, "width": width,
                "language": language, "theme": theme, "accent": "default",
                "normal_maps_entry": True, "numeric_nonpreset_40_and_70": True,
                "occupied_cells_unchanged": True, "explicit_new_layer_undo_redo": True,
                "fraction_refused": True, "file_v1_triples": True,
                "autosave_reload_exact_layers": True, "controls_fit": True,
                "file_sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "browser_errors": errors}
    except Exception:
        page.screenshot(path=str(ROOT / f"failure-{label}.png"), full_page=True)
        raise
    finally:
        browser.close()


def main():
    expect.set_options(timeout=30000)
    fixture = json.loads(PRIVATE.read_text())
    proof = {"status": "running", "origin": ORIGIN, "journeys": [],
             "response_mutation": False, "remote_projects_created": False}
    with sync_playwright() as playwright:
        for combo in COMBOS:
            proof["journeys"].append(run_combo(playwright, fixture, combo))
            (ROOT / "live.json").write_text(json.dumps(proof, indent=2) + "\n")
    proof["status"] = "pass"
    (ROOT / "live.json").write_text(json.dumps(proof, indent=2) + "\n")
    print(json.dumps({"status": "pass", "journeys": len(proof["journeys"])}))


if __name__ == "__main__":
    main()
