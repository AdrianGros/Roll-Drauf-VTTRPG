"""Normal Dashboard -> Characters -> owned sheet, then settings/reload.

Synthetic accounts only. No response overrides, hidden entry, publication or art changes.
"""
import hashlib
import json
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(os.environ['PROOF_ROOT'])
ORIGIN = 'https://vtt.roll-drauf.de'
COMBOS = [('chromium', 'dm', 1440, 'de', 'night'), ('firefox', 'player', 390, 'en', 'paper')]


def header(page):
    bar = page.locator('.book-dashboard-topbar:visible').first
    expect(bar).to_be_visible()
    expect(bar.locator('.vtt-account-memo')).to_be_visible()
    # Dashboard hydration may replace a previously visible header. Read one connected,
    # laid-out header atomically; the feature assertions and 30s readiness deadline stay unchanged.
    state = page.wait_for_function("""() => {
        const node=[...document.querySelectorAll('.book-dashboard-topbar')]
            .find(n => n.isConnected && n.getClientRects().length && n.getBoundingClientRect().width > 0);
        if (!node) return false;
        const s=getComputedStyle(node), r=node.getBoundingClientRect();
        if (!s.backgroundColor) return false;
        return {background:s.backgroundColor,image:s.backgroundImage,shadow:s.boxShadow,
            position:s.position,backdrop:s.backdropFilter,left:r.left,right:r.right,viewport:innerWidth};
    }""", timeout=30000).json_value()
    assert state['background'] == 'rgba(0, 0, 0, 0)' and state['image'] == 'none', state
    assert state['shadow'] == 'none' and state['backdrop'] == 'none' and state['position'] == 'sticky', state
    assert state['left'] >= -1 and state['right'] <= state['viewport'] + 1, state
    return state


def canonical(page, character_id):
    response = page.request.get(f'{ORIGIN}/api/characters/{character_id}')
    assert response.status == 200, response.status
    return hashlib.sha256(json.dumps(response.json(), sort_keys=True).encode()).hexdigest()


def journey(playwright, fixture, combo):
    engine, role, width, language, theme = combo
    label = f'{role}-{engine}-{width}-{language}-{theme}'
    auth = fixture['users'][role]
    browser = getattr(playwright, engine).launch(headless=True, **({'args': ['--no-sandbox']} if engine == 'chromium' else {}))
    context = browser.new_context(viewport={'width': width, 'height': 1000}, reduced_motion='reduce')
    context.add_cookies([
        {'name': 'access_token_cookie', 'value': auth['token'], 'url': ORIGIN, 'httpOnly': True, 'secure': True},
        {'name': 'csrf_access_token', 'value': auth['csrf'], 'url': ORIGIN, 'secure': True}])
    preferences = json.dumps({'schema': 1, 'language': language, 'theme': theme, 'accent': 'default'})
    context.add_init_script('if (!localStorage.getItem("vtt.display.v1")) localStorage.setItem("vtt.display.v1", ' + json.dumps(preferences) + ');')
    page = context.new_page()
    page.set_default_timeout(30000)
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    states = {}
    try:
        page.goto(ORIGIN + '/dashboard')
        states['dashboard'] = header(page)
        before = canonical(page, auth['character_id'])
        play = page.locator('.book-dashboard-ribbon:visible .vtt-nav-play > summary')
        play.click()
        page.locator('.book-dashboard-ribbon:visible .vtt-nav-play a[href="/characters"]').click()
        page.wait_for_url('**/characters')
        states['archive'] = header(page)
        link = page.locator(f'button[data-dashboard-href="/character-sheet?id={auth["character_id"]}"]:visible').first
        expect(link).to_be_visible()
        link.click()
        page.wait_for_url('**/character-sheet?*')
        expect(page.locator('#srdSheetSection')).to_be_visible()
        expect(page.locator('#charName')).to_have_value(f'Navigation QA {role}')
        states['sheet'] = header(page)
        page.screenshot(path=str(ROOT / f'{label}-sheet.png'))
        settings = page.locator('#vttDisplayOpen')
        settings.focus()
        expect(settings).to_be_focused()
        settings.press('Enter')
        expect(page.locator('#vttDisplayDialog')).to_be_visible()
        page.keyboard.press('Escape')
        expect(page.locator('#vttDisplayDialog')).to_be_hidden()
        page.reload()
        expect(page.locator('#srdSheetSection')).to_be_visible()
        expect(page.locator('html')).to_have_attribute('data-vtt-theme', theme)
        states['reload'] = header(page)
        page.screenshot(path=str(ROOT / f'{label}-reload.png'))
        assert canonical(page, auth['character_id']) == before
        assert not errors, errors
        return {'role': role, 'engine': engine, 'width': width, 'language': language,
                'theme': theme, 'states': states, 'canonical_character_unchanged': True,
                'page_errors': errors, 'status': 'pass'}
    finally:
        context.close()
        browser.close()


fixture = json.loads(Path(os.environ['FV03_NAV_PRIVATE_CREDENTIALS']).read_text())
record = {'status': 'running', 'scope': 'two normal live DM/Player navigation journeys, no response overrides', 'journeys': []}
try:
    with sync_playwright() as playwright:
        for combo in COMBOS:
            record['journeys'].append(journey(playwright, fixture, combo))
            (ROOT / 'live.json').write_text(json.dumps(record, indent=2) + '\n')
    record['status'] = 'pass'
except BaseException as error:
    record['status'] = 'red'
    record['failure'] = str(error)
    raise
finally:
    (ROOT / 'live.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps({'status': record['status'], 'journeys': len(record['journeys'])}))
