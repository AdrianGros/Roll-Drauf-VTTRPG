"""Normal Maps UI: complete optional-property Undo, local files and actual autosave reload.

Synthetic owned accounts only. No response overrides, publication or private artwork.
"""
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tests"))

from playwright.sync_api import expect, sync_playwright

from tests.test_mapmaker_browser import Editor
from tests.test_fv09_optional_property_undo_browser import by_id, cycle, item, name_path, steps, stored, undo

ROOT = Path(os.environ['PROOF_ROOT'])
PRIVATE = Path(os.environ['FV09_PRIVATE_CREDENTIALS'])
ORIGIN = 'https://vtt.roll-drauf.de'
COMBOS = [('chromium', 'dm', 1440, 'de', 'night'), ('firefox', 'player', 390, 'en', 'paper')]


def show_inspector(page):
    if not page.locator('#pane-tool').is_visible():
        page.locator('#tab-tool').click()


def hide_sheet(page, width):
    if width < 760 and page.locator('#pane-tool').is_visible():
        page.locator('#tab-tool').click()


def run_combo(playwright, fixture, combo):
    engine, role, width, language, theme = combo
    label = f'{role}-{engine}-{width}-{language}-{theme}'
    browser = getattr(playwright, engine).launch(headless=True, **({'args': ['--no-sandbox']} if engine == 'chromium' else {}))
    context = browser.new_context(viewport={'width': width, 'height': 1000}, reduced_motion='reduce', accept_downloads=True)
    auth = fixture['users'][role]
    context.add_cookies([
        {'name': 'access_token_cookie', 'value': auth['token'], 'url': ORIGIN, 'httpOnly': True, 'secure': True},
        {'name': 'csrf_access_token', 'value': auth['csrf'], 'url': ORIGIN, 'secure': True}])
    prefs = {'schema': 1, 'language': language, 'theme': theme, 'accent': 'default'}
    context.add_init_script(f"localStorage.setItem('vtt.display.v1', {json.dumps(json.dumps(prefs))});")
    page = context.new_page()
    page.set_default_timeout(30000)
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    ed = Editor(context, page, errors)
    try:
        page.goto(ORIGIN + '/dashboard')
        page.locator('.book-dashboard-ribbon:visible a[href="/mapmaker"]').click()
        page.wait_for_selector('#app[data-state=ready]')
        page.locator('#newEmpty').click()
        expect(page.locator('#newDialog')).to_be_hidden()
        title = 'FV09 Undo QA'
        page.locator('#mapTitle').fill(title)
        ed.tool('path')
        hide_sheet(page, width)
        ed.drag([(400, 400), (600, 450), (800, 400)])
        (path,) = [entry for entry in ed.summary()['items'] if 'points' in entry]
        assert 'name' not in path and ed.summary()['selection'] == path['id']
        show_inspector(page)
        base = steps(ed)
        name_path(ed, 'QA Route')
        named = item(ed, path['id'])
        assert named == {**path, 'name': 'QA Route'} and steps(ed) == base + 1
        cycle(ed, path, named, base, '#selPathName')
        name_path(ed, 'QA Weg')
        assert item(ed, path['id']) == {**path, 'name': 'QA Weg'} and steps(ed) == base + 2
        undo(ed)
        assert item(ed, path['id']) == named and steps(ed) == base + 1
        undo(ed)
        assert item(ed, path['id']) == path and steps(ed) == base
        expect(page.locator('#selPathName')).to_have_value('')
        page.screenshot(path=str(ROOT / f'path-{label}.png'), full_page=True)

        ed.tool('label')
        hide_sheet(page, width)
        ed.click_doc(1400, 900)
        (label_item,) = [entry for entry in ed.summary()['items'] if 'text' in entry]
        assert 'font' not in label_item and item(ed, path['id']) == path
        show_inspector(page)
        base = steps(ed)
        page.locator('#selFont').select_option('badscript')
        lettered = item(ed, label_item['id'])
        assert lettered == {**label_item, 'font': 'badscript'} and steps(ed) == base + 1
        cycle(ed, label_item, lettered, base, '#selFont')
        page.locator('#selFont').select_option('literata')
        assert item(ed, label_item['id']) == {**label_item, 'font': 'literata'} and steps(ed) == base + 2
        undo(ed)
        assert item(ed, label_item['id']) == lettered and steps(ed) == base + 1
        undo(ed)
        assert item(ed, label_item['id']) == label_item and steps(ed) == base
        final = by_id(ed.summary()['items'])
        assert final == {path['id']: path, label_item['id']: label_item}
        expected = {key: stored(entry) for key, entry in final.items()}
        page.screenshot(path=str(ROOT / f'font-{label}.png'), full_page=True)

        output = ROOT / f'undo-{label}.rdmap.json'
        with page.expect_download() as pending:
            page.locator('#fileMenuBtn').click()
            page.locator('#saveBtn').click()
        pending.value.save_as(output)
        raw = json.loads(output.read_text())
        assert raw['format'] == 'rd-mapmaker' and raw['version'] == 1
        saved = {entry['id']: entry for layer in raw['layers'] for entry in layer.get('items', [])}
        assert saved == {path['id']: stored(path, file=True), label_item['id']: stored(label_item, file=True)}
        assert 'name' not in saved[path['id']] and 'font' not in saved[label_item['id']]
        expect(page.locator('#saveStatus')).to_have_attribute('data-state', 'saved', timeout=30000)
        page.reload()
        page.wait_for_selector('#restoreDialog[open]')
        page.locator('#restoreYes').click()
        page.wait_for_selector('#app[data-state=ready]')
        expect(page.locator('#mapTitle')).to_have_value(title)
        reloaded = by_id(ed.summary()['items'])
        assert set(reloaded) == set(final)
        assert 'name' not in reloaded[path['id']] and 'font' not in reloaded[label_item['id']]
        assert {key: stored(entry) for key, entry in reloaded.items()} == expected
        assert page.evaluate("fetch('/api/auth/check',{credentials:'include'}).then(r=>r.status)") == 200
        expect(page.locator('html')).to_have_attribute('lang', language)
        expect(page.locator('html')).to_have_attribute('data-vtt-accent', 'default')
        assert not errors, errors
        page.screenshot(path=str(ROOT / f'restored-{label}.png'), full_page=True)
        return {'status': 'pass', 'engine': engine, 'role': role, 'width': width, 'language': language,
                'theme': theme, 'accent': 'default', 'normal_maps_entry': True,
                'complete_name_and_font_snapshots': True, 'three_undo_redo_cycles_each': True,
                'ordinary_existing_property_change': True, 'same_ids_selection_and_exact_history_steps': True,
                'v1_file_and_actual_autosave_reload_keep_keys_absent': True,
                'file_sha256': hashlib.sha256(output.read_bytes()).hexdigest(), 'browser_errors': errors}
    except Exception:
        page.screenshot(path=str(ROOT / f'failure-{label}.png'), full_page=True)
        raise
    finally:
        browser.close()


def main():
    expect.set_options(timeout=30000)
    fixture = json.loads(PRIVATE.read_text())
    proof = {'status': 'running', 'origin': ORIGIN, 'journeys': [], 'response_mutation': False, 'remote_projects_created': False}
    with sync_playwright() as playwright:
        for combo in COMBOS:
            proof['journeys'].append(run_combo(playwright, fixture, combo))
            (ROOT / 'live.json').write_text(json.dumps(proof, indent=2) + '\n')
    proof['status'] = 'pass'
    (ROOT / 'live.json').write_text(json.dumps(proof, indent=2) + '\n')
    print(json.dumps({'status': 'pass', 'journeys': len(proof['journeys'])}))


if __name__ == '__main__':
    main()
