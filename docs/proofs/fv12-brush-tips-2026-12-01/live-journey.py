"""Normal Maps UI: new manual tips, independent eraser, exact Undo/file/autosave pixels.

Synthetic owned accounts only. No response override, publication or original Ducky artwork.
"""
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'tests'))

from playwright.sync_api import expect, sync_playwright

from tests.test_fv12_brush_tips_browser import (
    FORBIDDEN,
    hide_sheet,
    key_names,
    preview,
    reachable,
    redo,
    save_v1_file,
    show_tools,
    steps,
    undo,
)
from tests.test_mapmaker_browser import Editor

ROOT = Path(os.environ['PROOF_ROOT'])
PRIVATE = Path(os.environ['FV12_PRIVATE_CREDENTIALS'])
ORIGIN = 'https://vtt.roll-drauf.de'
COMBOS = [('chromium', 'dm', 1440, 'de', 'night'), ('firefox', 'player', 390, 'en', 'paper')]
REGION = (450, 450, 300, 180)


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
        page.wait_for_url(ORIGIN + '/static/mapmaker/index.html', wait_until='load')
        page.wait_for_selector('#app[data-state=ready]')
        page.locator('#newEmpty').click()
        expect(page.locator('#newDialog')).to_be_hidden()
        title = 'FV12 Pinsel QA'
        page.locator('#mapTitle').fill(title)
        show_tools(page, width)
        shape = page.locator('#brushShape')
        rough = page.locator('#brushRoughness')
        expect(shape).to_have_value('round')
        expect(rough).to_have_value('0')
        samples = {}
        for choice in ['round', 'triangle', 'polygon']:
            shape.select_option(choice)
            samples[choice] = preview(page)
        assert len(set(samples.values())) == 3
        ed.set_range('#brushOpacity', 55)
        ed.set_range('#brushSoftness', 30)
        for selector in ['#brushShape', '#brushRoughness', '#brushRoughnessOut', '#brushPreview']:
            reachable(page, selector)
        hide_sheet(page, width)
        baseline_path = ROOT / f'before-{label}.rdmap.json'
        baseline = save_v1_file(page, baseline_path)
        final = ed.region(*REGION)
        for choice, amount, points in [
            ('triangle', 40, [(500, 500), (570, 510)]),
            ('polygon', 65, [(600, 560), (680, 570)]),
        ]:
            show_tools(page, width)
            shape.select_option(choice)
            ed.set_range('#brushRoughness', amount)
            expect(page.locator('#brushRoughnessOut')).to_have_text(f'{amount} %')
            hide_sheet(page, width)
            before, base = final, steps(ed)
            ed.drag(points)
            final = ed.region(*REGION)
            assert final != before and steps(ed) == base + 1
            for _ in range(3):
                undo(ed)
                assert ed.region(*REGION) == before and steps(ed) == base
                redo(ed)
                assert ed.region(*REGION) == final and steps(ed) == base + 1
        ed.tool('eraser')
        show_tools(page, width)
        expect(shape).to_have_value('round')
        expect(rough).to_have_value('0')
        shape.select_option('diamond')
        ed.set_range('#brushRoughness', 25)
        ed.tool('brush')
        expect(shape).to_have_value('polygon')
        expect(rough).to_have_value('65')
        ed.tool('eraser')
        expect(shape).to_have_value('diamond')
        expect(rough).to_have_value('25')
        ed.tool('brush')
        expect(shape).to_have_value('polygon')
        expect(rough).to_have_value('65')
        page.screenshot(path=str(ROOT / f'controls-{label}.png'), full_page=True)
        hide_sheet(page, width)
        output = ROOT / f'tips-{label}.rdmap.json'
        saved = save_v1_file(page, output)
        assert saved['format'] == 'rd-mapmaker' and saved['version'] == 1
        assert not FORBIDDEN & key_names(saved)
        assert [(layer['id'], layer['kind']) for layer in saved['layers']] == [(layer['id'], layer['kind']) for layer in baseline['layers']]
        generation = ed.summary()['generation']
        page.locator('#fileInput').set_input_files(output)
        page.wait_for_function('(g) => {const s=rdMapmaker.summary();return s.generation>g&&s.historySteps===0;}', arg=generation)
        assert ed.region(*REGION) == final
        expect(page.locator('#saveStatus')).to_have_attribute('data-state', 'saved', timeout=30000)
        page.reload()
        page.wait_for_selector('#restoreDialog[open]')
        page.locator('#restoreYes').click()
        page.wait_for_selector('#app[data-state=ready]')
        expect(page.locator('#mapTitle')).to_have_value(title)
        assert ed.region(*REGION) == final
        expect(shape).to_have_value('round')
        expect(rough).to_have_value('0')
        assert page.evaluate("fetch('/api/auth/check',{credentials:'include'}).then(r=>r.status)") == 200
        expect(page.locator('html')).to_have_attribute('lang', language)
        expect(page.locator('html')).to_have_attribute('data-vtt-accent', 'default')
        assert not errors, errors
        page.screenshot(path=str(ROOT / f'restored-{label}.png'), full_page=True)
        return {'status': 'pass', 'engine': engine, 'role': role, 'width': width, 'language': language,
                'theme': theme, 'accent': 'default', 'normal_maps_entry': True,
                'three_distinct_previews': True, 'both_new_tips_drawn': True,
                'three_undo_redo_cycles_each_exact_pixels_and_history': True,
                'independent_brush_eraser_settings': True, 'v1_file_and_autosave_reload_exact_pixels': True,
                'transient_settings_absent_in_file_and_reset_on_reload': True,
                'rgba_region_sha256': hashlib.sha256(bytes(final)).hexdigest(),
                'file_sha256': hashlib.sha256(output.read_bytes()).hexdigest(), 'browser_errors': errors}
    except Exception:
        page.screenshot(path=str(ROOT / f'failure-{label}.png'), full_page=True)
        raise
    finally:
        browser.close()


def main():
    expect.set_options(timeout=30000)
    fixture = json.loads(PRIVATE.read_text())
    proof = {'status': 'running', 'origin': ORIGIN, 'journeys': [], 'response_mutation': False,
             'remote_projects_created': False, 'artwork': 'synthetic local marks only, no original Ducky asset'}
    with sync_playwright() as playwright:
        for combo in COMBOS:
            proof['journeys'].append(run_combo(playwright, fixture, combo))
            (ROOT / 'live.json').write_text(json.dumps(proof, indent=2) + '\n')
    proof['status'] = 'pass'
    (ROOT / 'live.json').write_text(json.dumps(proof, indent=2) + '\n')
    print(json.dumps({'status': 'pass', 'journeys': len(proof['journeys'])}))


if __name__ == '__main__':
    main()
