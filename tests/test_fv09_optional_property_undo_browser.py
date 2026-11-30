"""FV09: Undo/Redo of an inspector property edit restores the complete item snapshot.

Discover (docs/DADM_DISCOVER_FV09_OPTIONAL_UNDO_2026-11-30.md) showed that undoing a name added to
a path without name, or a font added to a label without font, removed the history step but left the
new key on the item. These journeys use the real Kartenwerkstatt served by the testing Flask app
(production CSP, project API on the disposable test database) in Chromium and Firefox with both
default palettes and DE/EN. They check the in-session item, the inspector controls, the v1 file,
the autosaved draft after a reload and the server copy opened on a second device.
"""
import json
import math
import os
import time

import pytest
from playwright.sync_api import expect, sync_playwright

from tests import test_mapmaker_library_browser as library_browser
from tests.test_mapmaker_browser import _BROWSER_CANDIDATES, _DEFAULT_LIBS, Editor
from vtt.models.mapmaker_project import MapmakerProject

# Module fixture registration: an assignment, so no imported fixture name is shadowed (F811).
site = library_browser.site

CASES = [("chromium", "paper", "de"), ("chromium", "night", "en"), ("firefox", "paper", "de"), ("firefox", "night", "en")]
TITLE = "FV09 Rückgängig"
CYCLES = 3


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


def by_id(entries):
    out = {entry["id"]: entry for entry in entries}
    assert len(out) == len(entries)  # ids stay unique
    return out


def item(ed, item_id):
    (found,) = [entry for entry in ed.summary()["items"] if entry["id"] == item_id]
    return found


def steps(ed):
    return ed.summary()["historySteps"]


def undo(ed):
    ed.page.locator("#mapCanvas").focus()
    ed.page.keyboard.press("Control+z")


def redo(ed):
    ed.page.locator("#mapCanvas").focus()
    ed.page.keyboard.press("Control+Shift+z")


def name_path(ed, value):
    """Type a path name in the inspector and commit it like a user (Enter leaves the field)."""
    field = ed.page.locator("#selPathName")
    field.fill(value)
    field.press("Enter")


def cycle(ed, before, after, base, control):
    """Undo/Redo several times: always the exact item, same id, one step, selection kept."""
    (key,) = set(after) - set(before)
    for _ in range(CYCLES):
        undo(ed)
        restored = item(ed, before["id"])
        assert restored == before and key not in restored
        summary = ed.summary()
        assert summary["historySteps"] == base and summary["selection"] == before["id"]
        expect(ed.page.locator(control)).to_have_value("")
        redo(ed)
        assert item(ed, before["id"]) == after
        summary = ed.summary()
        assert summary["historySteps"] == base + 1 and summary["selection"] == before["id"]
        expect(ed.page.locator(control)).to_have_value(after[key])


def _stored_number(value):
    """document.js round(): Math.round(value * 100) / 100, the precision written to files."""
    return math.floor(value * 100 + 0.5) / 100


def stored(entry, file=False):
    """The item as the v1 file stores it (file=True) or as import reads it back into the editor."""
    r = _stored_number
    if "points" in entry:
        out = {"id": entry["id"], "x": r(entry["x"]), "y": r(entry["y"]), "material": entry["material"],
               "width": r(entry["width"]), "curve": bool(entry["curve"]),
               "points": [{"x": r(point["x"]), "y": r(point["y"])} for point in entry["points"]]}
        if entry.get("name"):
            out["name"] = entry["name"]
    else:
        out = {"id": entry["id"], "x": r(entry["x"]), "y": r(entry["y"]), "text": entry["text"], "style": entry["style"],
               "size": r(entry["size"]), "rot": r(entry["rot"]), "color": entry["color"], "pin": entry["pin"],
               "place": entry.get("place") or None}
        if not file or entry.get("symbol"):
            out["symbol"] = entry.get("symbol")  # import makes an absent symbol explicitly null
        if entry.get("font"):
            out["font"] = entry["font"]
    if not file:
        out["layer"] = entry["layer"]
    return out


def save_v1_file(ed, path):
    page = ed.page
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


@pytest.mark.parametrize("engine,theme,language", CASES, ids=["-".join(case) for case in CASES])
def test_undo_restores_the_complete_item_and_persists_without_the_added_key(site, engines, tmp_path, engine, theme, language):
    app, _ids, _origin, open_page, _cookies = site
    instance = engines(engine)
    preferences = {"theme": theme, "language": language}
    page, errors = open_page(instance, preferences=preferences)
    expect(page.locator("html")).to_have_attribute("lang", language)
    ed = Editor(page.context, page, errors)
    page.locator("#newEmpty").click()
    expect(page.locator("#newDialog")).to_be_hidden()
    page.locator("#mapTitle").fill(TITLE)

    # ---- path without name → name added in the inspector --------------------------------
    ed.tool("path")
    ed.drag([(400, 400), (600, 450), (800, 400)])
    (path,) = [entry for entry in ed.summary()["items"] if "points" in entry]
    assert "name" not in path and ed.summary()["selection"] == path["id"]
    base = steps(ed)
    name_path(ed, "QA Route")
    named = item(ed, path["id"])
    assert named == {**path, "name": "QA Route"}
    assert steps(ed) == base + 1
    cycle(ed, path, named, base, "#selPathName")

    # an ordinary change of the now existing name still restores the previous value exactly
    name_path(ed, "QA Weg")
    assert item(ed, path["id"]) == {**path, "name": "QA Weg"} and steps(ed) == base + 2
    undo(ed)
    assert item(ed, path["id"]) == named and steps(ed) == base + 1
    undo(ed)
    assert item(ed, path["id"]) == path and steps(ed) == base
    expect(page.locator("#selPathName")).to_have_value("")

    # ---- label without font → font chosen in the inspector ------------------------------
    ed.tool("label")
    ed.click_doc(1400, 900)
    (label,) = [entry for entry in ed.summary()["items"] if "text" in entry]
    assert "font" not in label and ed.summary()["selection"] == label["id"]
    assert item(ed, path["id"]) == path
    base = steps(ed)
    expect(page.locator("#selFont")).to_have_value("")
    page.locator("#selFont").select_option("badscript")
    lettered = item(ed, label["id"])
    assert lettered == {**label, "font": "badscript"}
    assert steps(ed) == base + 1
    cycle(ed, label, lettered, base, "#selFont")
    assert item(ed, path["id"]) == path  # the other object and its geometry never moved

    # an ordinary change of the now existing font
    page.locator("#selFont").select_option("literata")
    assert item(ed, label["id"]) == {**label, "font": "literata"} and steps(ed) == base + 2
    undo(ed)
    assert item(ed, label["id"]) == lettered and steps(ed) == base + 1
    undo(ed)
    assert item(ed, label["id"]) == label and steps(ed) == base
    expect(page.locator("#selFont")).to_have_value("")
    final = by_id(ed.summary()["items"])
    assert final == {path["id"]: path, label["id"]: label}
    expected = {key: stored(entry) for key, entry in final.items()}

    # ---- actual autosave and reload keep both optional keys absent ----------------------
    expect(page.locator("#saveStatus")).to_have_attribute("data-state", "saved", timeout=15000)
    page.reload()
    page.wait_for_selector("#restoreDialog[open]")
    page.locator("#restoreYes").click()
    page.wait_for_selector("#app[data-state=ready]")
    expect(page.locator("#mapTitle")).to_have_value(TITLE)
    reloaded = by_id(ed.summary()["items"])
    assert set(reloaded) == set(final)
    assert "name" not in reloaded[path["id"]] and "font" not in reloaded[label["id"]]
    assert {key: stored(entry) for key, entry in reloaded.items()} == expected

    # ---- saved v1 file ------------------------------------------------------------------
    raw = save_v1_file(ed, tmp_path / "fv09-undo.rdmap.json")
    assert raw["format"] == "rd-mapmaker" and raw["version"] == 1
    saved = {entry["id"]: entry for layer in raw["layers"] for entry in layer.get("items", [])}
    assert set(saved) == {path["id"], label["id"]}
    assert "name" not in saved[path["id"]] and "font" not in saved[label["id"]]
    assert saved[path["id"]] == stored(path, file=True)
    assert saved[label["id"]] == stored(label, file=True)

    # ---- server copy, opened on a second device -----------------------------------------
    page.locator("#cloudSave").click()
    wait_for_library_copy(app, page)
    other, other_errors = open_page(instance, preferences=preferences)
    other.locator("#libraryList .mm-btn-primary").click()
    expect(other.locator("#mapTitle")).to_have_value(TITLE)
    reopened = by_id(other.evaluate("() => window.rdMapmaker.summary()")["items"])
    assert set(reopened) == set(final)
    assert "name" not in reopened[path["id"]] and "font" not in reopened[label["id"]]
    assert {key: stored(entry) for key, entry in reopened.items()} == expected

    library_browser.clean(page, errors)
    library_browser.clean(other, other_errors)
