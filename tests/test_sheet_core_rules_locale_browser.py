"""FV01 S1 sheet core: the real /character-sheet follows the rules language in place.

Uses the existing disposable sheet origin (temporary SQLite + in-process Flask, tests.test_srd_sheet.site)
and a real finalized SRD wizard character (Magier 5) created like test_srd_sheet does. English names come
from the real compiled overlay through the real creator-display endpoint unless a test routes it to prove
fallback, staleness or cancellation. Expected UI texts are read from the page's generated catalog
(window.VTTUiMessages) by authored source, expected rule names from the compiled overlay file. Only this
internal sheet-core part is tested; inventory/progression/manage/preview consumers are later parts.
"""
import json
import re
from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests.test_srd_creator_api import app, client, data  # noqa: F401  (canonical creator data fixture)
from tests.test_srd_sheet import site  # noqa: F401  (disposable sheet origin)

ENGINES = ['chromium', 'firefox']
ROOT = Path(__file__).resolve().parents[1]
DISPLAY = json.loads((ROOT / 'vtt/rules_content/srd-5.2.1-en/generated/creator-display.json').read_text(encoding='utf-8'))
DISPLAY_URL = re.compile(r'/api/srd-creator/creator-display\?')
UI = """(args) => { const row = Object.values(window.VTTUiMessages || {}).find((r) => r.source === args[0]);
    return row ? (row[args[1]] || row.de) : args[0]; }"""
IDLE = "() => window.SheetRulesScroll && window.SheetRulesScroll.state() === 'idle'"
TOKENS = "() => ({load: sheetLoadSeq, render: srdRenderToken, roll: srdRollContextToken, sheet: sheet === window.__sheetRef,"\
         " version: JSON.stringify(sheet.character), mode: document.body.dataset.sheetMode})"


def _character(app, data, name='Mira Eulenfeder'):  # noqa: F811
    from tests.test_srd_creator_api import wizard_state
    from vtt.extensions import db
    from vtt.models import Character
    from vtt.rules_content.creator_drafts import character_values
    from vtt.rules_content.creator_rules import evaluate
    flask_app, _origin, info = app
    state = wizard_state(data, name)
    with flask_app.app_context():
        values = character_values(data, state, evaluate(data, state), draft_id=1, finalized_at='2026-12-01T10:00:00Z')
        character = Character(user_id=info['user_id'], **values)
        db.session.add(character)
        db.session.commit()
        return character.id


@pytest.fixture(params=ENGINES)
def sheet(site, data, request):  # noqa: F811
    from playwright.sync_api import sync_playwright
    _flask_app, origin, info = site
    with sync_playwright() as playwright:
        launcher = getattr(playwright, request.param)
        browser = launcher.launch(headless=True, args=['--no-sandbox']) if request.param == 'chromium' else launcher.launch(headless=True)
        context = browser.new_context(viewport={'width': 1280, 'height': 800}, reduced_motion='reduce')
        context.add_cookies([{'name': 'access_token_cookie', 'value': info['token'], 'url': origin, 'httpOnly': True}])
        errors = []

        def open_sheet(language='de', content='de', name='Mira Eulenfeder', page=None):
            char_id = _character(site, data, name)
            prefs = json.dumps({'language': language, 'contentLanguage': content})
            page = page or context.new_page()
            page.add_init_script('localStorage.setItem("vtt.display.v1", ' + json.dumps(prefs) + ')')
            page.set_default_timeout(30000)
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.goto(f'{origin}/character-sheet?id={char_id}')
            page.wait_for_function("() => document.getElementById('sfTab-play') && document.querySelector('#srdRollBar')"
                                   " && window.SrdRulesDisplay && SrdRulesDisplay.state() !== 'loading'")
            page.evaluate('() => { window.__sheetRef = sheet; }')
            return page, char_id

        open_sheet.context = context
        open_sheet.origin = origin
        yield open_sheet
        browser.close()
        assert errors == [], errors


def ui(page, source, locale):
    return page.evaluate(UI, [source, locale])


def switch(page, locale):
    page.evaluate('(l) => VTTDisplay.update({contentLanguage: l})', locale)
    page.wait_for_function("(l) => (l === 'de' ? SrdRulesDisplay.state() === 'canonical' : ['ready', 'fallback'].includes(SrdRulesDisplay.state()))", arg=locale)
    page.wait_for_function(IDLE)


def class_value(page):
    locale = page.evaluate('() => VTTI18n.module().locale()')
    label = re.compile('^' + re.escape(ui(page, 'Klasse', locale)) + '$')
    return page.locator('.srd-sheet-facts .srd-sheet-cell').filter(
        has=page.locator('.srd-sheet-label', has_text=label)).first.locator('.srd-sheet-value bdi').first


def class_ids(page):
    return page.evaluate("() => { const c = srdCreatorData.classes.find((e) => e.name === 'Magier'); return [c.id, c.name]; }")


@pytest.mark.parametrize('site_language,rules', [('de', 'en'), ('en', 'de')])
def test_site_and_rules_language_are_independent_on_the_real_sheet(sheet, site_language, rules):
    page, _ = sheet(language=site_language, content=rules)
    page.wait_for_function("(l) => (l === 'de' ? SrdRulesDisplay.state() === 'canonical' : SrdRulesDisplay.state() === 'ready')", arg=rules)
    for selector in ('.book-shell-frame', '.book-dashboard-titlebar'):
        assert page.locator(selector).get_attribute('lang') == rules, selector
    assert page.locator('.sf-controls').get_attribute('lang') == site_language
    assert page.locator('#sfTab-play').inner_text() == ui(page, 'Spielen', rules)
    menu = page.locator('.book-dashboard-ribbon:visible .vtt-nav-play > summary')
    menu.click()
    assert page.locator('.book-dashboard-ribbon:visible .vtt-nav-play a[href="/characters"]').text_content().strip() == ui(page, 'Charaktere', site_language)
    menu.press('Escape')
    assert page.locator('#sfTheme').evaluate('(n) => n.closest("label").firstChild.data') == ui(page, 'Darstellung', site_language)
    assert page.evaluate('() => document.title') == ui(page, 'Charakterbogen - roll drauf vtt', rules)
    class_id, german = class_ids(page)
    name = class_value(page)
    if rules == 'en':
        assert name.inner_text() == DISPLAY['names'][class_id]['name'] and name.get_attribute('lang') == 'en'
        assert page.locator('#srdRulesNotice').is_visible() and page.locator('#srdRulesFallback').is_hidden()
    else:
        assert name.inner_text() == german and name.get_attribute('lang') is None
        assert page.locator('#srdRulesNotice').is_hidden()


def test_live_switch_refreshes_leaves_and_preserves_state_ids_tokens(sheet):
    page, char_id = sheet()
    page.locator('#srdProvenance > summary').click()
    expect(page.locator('#srdProvenance')).to_have_attribute('open', '')
    page.select_option('#srdRollMode', 'advantage')
    page.locator('#sheetIdentityFilePicker').set_input_files({'name': 'portrait.png', 'mimeType': 'image/png', 'buffer': b'\x89PNG'})
    page.locator('#sfTab-inventory').click()
    page.locator('#charName').fill('Mira Eulenfeder')
    page.evaluate("""() => { const input = document.getElementById('charName'); input.focus(); input.setSelectionRange(2, 6);
        window.__nodes = {input, mode: document.getElementById('srdRollMode'), tab: document.getElementById('sfTab-play'),
            ability: document.querySelector('[data-roll-kind="save"][data-roll-key="int"]'), file: document.getElementById('sheetIdentityFilePicker')}; }""")
    assert page.locator('#srdProvenance').evaluate('(node) => node.open') is True
    before = page.evaluate(TOKENS)
    options = page.evaluate("() => [...document.querySelectorAll('select option')].map((o) => [o.parentNode.id, o.value])")
    requests = []
    page.on('request', lambda request: requests.append((request.method, request.url)))
    class_id, german = class_ids(page)
    term = DISPLAY['terms']['abilities:int']
    for locale in ('en', 'de', 'en'):
        switch(page, locale)
        state = page.evaluate("""() => { const n = window.__nodes, input = document.getElementById('charName');
            return {same: input === n.input && document.getElementById('srdRollMode') === n.mode && document.getElementById('sfTab-play') === n.tab
                    && document.querySelector('[data-roll-kind="save"][data-roll-key="int"]') === n.ability && document.getElementById('sheetIdentityFilePicker') === n.file,
                focus: document.activeElement === n.input, value: input.value, caret: [input.selectionStart, input.selectionEnd],
                mode: [n.mode.value, n.mode.selectedIndex, n.mode.options[n.mode.selectedIndex].textContent], file: n.file.files[0]?.name,
                tab: document.getElementById('sfTab-inventory').getAttribute('aria-selected'), details: document.getElementById('srdProvenance').open}; }""")
        assert state['same'] and state['focus'] and state['value'] == 'Mira Eulenfeder' and state['caret'] == [2, 6]
        assert state['mode'][:2] == ['advantage', 1] and state['mode'][2] == ui(page, 'Vorteil', locale)
        assert state['file'] == 'portrait.png' and state['tab'] == 'true' and state['details'] is True
        assert page.locator('#sfTab-play').inner_text() == ui(page, 'Spielen', locale)
        label = page.locator('.srd-sheet-abilities .srd-sheet-cell').nth(3).locator('.srd-sheet-label').first
        assert label.inner_text() == (term['name'] if locale == 'en' else 'Intelligenz')
        assert label.get_attribute('lang') == ('en' if locale == 'en' else None)
        cell = class_value(page)
        assert cell.inner_text() == (DISPLAY['names'][class_id]['name'] if locale == 'en' else german)
        assert page.evaluate("() => [...document.querySelectorAll('select option')].map((o) => [o.parentNode.id, o.value])") == options
        assert page.evaluate(TOKENS) == {**before, 'sheet': True}
    assert all(method == 'GET' for method, _ in requests), requests
    assert all('/creator-display' in url or '/compendium' in url for _, url in requests), requests
    assert not [url for _, url in requests if f'/characters/{char_id}' in url or '/sheet' in url or '/progression' in url]


def test_cross_tab_switch_updates_the_open_sheet_without_reload(sheet):
    page, _ = sheet()
    page.evaluate('() => { window.__marker = 1; }')
    other = sheet.context.new_page()
    other.goto(sheet.origin + '/static/js/ui-catalog.js')
    other.evaluate("() => { const v = JSON.parse(localStorage.getItem('vtt.display.v1')); v.contentLanguage = 'en';"
                   " localStorage.setItem('vtt.display.v1', JSON.stringify(v)); }")
    page.wait_for_function("() => SrdRulesDisplay.state() === 'ready'")
    page.wait_for_function(IDLE)
    assert page.evaluate('() => window.__marker') == 1
    assert page.locator('.book-shell-frame').get_attribute('lang') == 'en'
    assert page.locator('#sfTab-play').inner_text() == ui(page, 'Spielen', 'en')


def test_user_text_equal_to_ui_labels_stays_literal_and_grouping_is_semantic(sheet):
    page, _ = sheet(name='Zauberwirken')
    for locale in ('de', 'en'):
        if locale == 'en':
            switch(page, 'en')
        for selector in ('#summaryName', '#sheetCharacterChip', '.sf-heading h3'):
            node = page.locator(selector)
            assert node.inner_text() == 'Zauberwirken' and node.get_attribute('lang') is None, selector
        assert page.locator('#sfPanel-spells .sf-spell-card').count() > 0
        assert page.locator('#sfPanel-play #srdAbilitiesTitle').count() == 1
        assert page.locator('#sfPanel-play .sf-spell-card').count() == 0
    fresh, _ = sheet(content='en', name='Talente')
    fresh.wait_for_function("() => SrdRulesDisplay.state() === 'ready'")
    assert fresh.locator('#sfPanel-play #srdAbilitiesTitle').count() == 1
    assert fresh.locator('#sfPanel-play .sf-spell-card').count() == 0
    assert fresh.locator('#sfPanel-manage #srdProgression').count() == 1


def test_roll_history_keeps_descriptors_and_errors_follow_codes(sheet):
    page, _ = sheet()
    result = page.locator('#srdRollResult')
    page.locator('[data-roll-kind="skill"][data-roll-key="arkane-kunde"]').click()
    page.wait_for_function("() => document.getElementById('srdRollResult').textContent.includes('Arkane Kunde:')")
    page.select_option('#srdRollMode', 'advantage')
    page.locator('[data-roll-kind="save"][data-roll-key="int"]').click()
    page.wait_for_function("() => document.getElementById('srdRollResult').textContent.includes('Intelligenz-Rettungswurf (Vorteil):')")
    switch(page, 'en')
    arcana, intelligence = DISPLAY['terms']['skills:arkane-kunde']['name'], DISPLAY['terms']['abilities:int']['name']
    saving = ui(page, '{ability}-Rettungswurf', 'en').replace('{ability}', intelligence)
    assert f"{saving} ({ui(page, 'Vorteil', 'en')}):" in result.inner_text()
    assert page.locator('#srdRollHistory li').first.inner_text().startswith(f'{arcana}:')
    switch(page, 'de')
    assert page.locator('#srdRollHistory li').first.inner_text().startswith('Arkane Kunde:')

    def fail(code, message):
        page.route('**/roll', lambda route: route.fulfill(status=409, json={'error': code, 'message': message})
                   if route.request.method == 'POST' else route.continue_(), times=1)
        page.locator('[data-roll-kind="initiative"]').click()

    fail('forbidden', 'Serverseitig: verboten')
    page.wait_for_function("() => document.querySelector('#srdRollResult [data-sheet-error=\"forbidden\"]')")
    assert result.inner_text() == ui(page, 'Dafür fehlt dir die Berechtigung.', 'de')
    switch(page, 'en')
    assert result.inner_text() == ui(page, 'Dafür fehlt dir die Berechtigung.', 'en')
    for message in ('Zustand ungültig: bitte prüfen', 'Server state is invalid'):
        fail('fv01_unknown_code', message)
        page.wait_for_function("(m) => document.querySelector('#srdRollResult [data-sheet-server-message]')?.textContent === m", arg=message)
        server = page.locator('#srdRollResult [data-sheet-server-message]')
        assert server.get_attribute('lang') is None
        assert result.inner_text() == f"{ui(page, 'Der Wurf ist fehlgeschlagen.', 'en')} {message}"
        switch(page, 'de')
        assert result.inner_text() == message
        switch(page, 'en')


def test_overlay_failure_falls_back_without_blocking_and_stale_overlay_is_ignored(sheet):
    sheet.context.route(DISPLAY_URL, lambda route: route.fulfill(status=503, json={'error': 'creator_display_unavailable'}))
    page, _ = sheet(content='en')
    page.wait_for_function("() => SrdRulesDisplay.state() === 'fallback'")
    _class_id, german = class_ids(page)
    name = class_value(page)
    assert name.inner_text() == german and name.get_attribute('lang') == 'de'
    assert page.locator('#srdRulesFallback').is_visible() and page.locator('#srdRulesNotice').is_visible()
    assert page.locator('[data-roll-kind="skill"]').count() >= 18
    sheet.context.unroute(DISPLAY_URL)

    stale, _ = sheet()
    stale.evaluate(HOLD)
    stale.evaluate("() => VTTDisplay.update({contentLanguage: 'en'})")
    stale.wait_for_function("() => SrdRulesDisplay.state() === 'loading' && window.__held.length === 1")
    switch(stale, 'de')
    stale.evaluate(RELEASE)
    stale.wait_for_function(IDLE)
    assert stale.evaluate("() => SrdRulesDisplay.state()") == 'canonical'
    name = class_value(stale)
    assert name.inner_text() == german and name.get_attribute('lang') is None
    assert stale.evaluate('() => window.__displayCalls') <= 1


# The overlay GET is held in the page (a blocking Playwright route handler would stall the sync driver).
HOLD = """() => { const original = window.fetch.bind(window); window.__held = []; window.__displayCalls = 0;
    window.fetch = (url, options) => { if (!String(url).startsWith('/api/srd-creator/creator-display')) return original(url, options);
        window.__displayCalls += 1;
        return new Promise((resolve, reject) => window.__held.push(() => original(url, options).then(resolve, reject))); }; }"""
RELEASE = """() => new Promise((resolve) => { window.__held.splice(0).forEach((go) => go());
    setTimeout(() => requestAnimationFrame(() => requestAnimationFrame(resolve)), 50); })"""
FRAMES = '() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))'


NESTED = """(top) => { const panel = document.getElementById('sfPanel-play');
    panel.style.maxHeight = '240px'; panel.style.overflow = 'auto'; panel.style.overflowAnchor = 'auto';
    window.scrollTo(0, 300); panel.scrollTop = top; return [Math.round(window.scrollY), Math.round(panel.scrollTop)]; }"""
OFFSETS = """() => { const panel = document.getElementById('sfPanel-play');
    return {x: Math.round(window.scrollY), top: Math.round(panel.scrollTop), maxTop: panel.scrollHeight - panel.clientHeight,
            maxY: document.documentElement.scrollHeight - window.innerHeight,
            anchor: [document.documentElement.style.overflowAnchor, panel.style.overflowAnchor]}; }"""


def test_window_and_nested_offsets_are_exact_or_clamped_and_styles_restore(sheet):
    page, _ = sheet()
    window_y, top = page.evaluate(NESTED, 120)
    for locale in ('en', 'de'):
        switch(page, locale)
        after = page.evaluate(OFFSETS)
        assert after['x'] == min(window_y, after['maxY']) and after['top'] == min(top, after['maxTop'])
        assert after['anchor'] == ['', 'auto']
    # Clamp: the scroller grows during the switch, so its old bottom offset no longer exists.
    page.evaluate("""() => { const panel = document.getElementById('sfPanel-play'); panel.scrollTop = panel.scrollHeight;
        window.addEventListener('vtt:ruleslocalewillchange', () => { panel.style.maxHeight = '400px'; }, {once: true}); }""")
    switch(page, 'en')
    after = page.evaluate(OFFSETS)
    assert after['top'] == after['maxTop'] and after['anchor'] == ['', 'auto']


def test_user_scroll_cancels_and_a_newer_switch_supersedes_the_window(sheet):
    page, _ = sheet()
    page.evaluate(HOLD)
    page.evaluate(NESTED, 80)
    page.evaluate("() => VTTDisplay.update({contentLanguage: 'en'})")
    assert page.evaluate("() => SheetRulesScroll.state()") == 'open'
    assert page.evaluate("() => document.documentElement.style.overflowAnchor") == 'none'
    page.mouse.move(640, 120)
    page.mouse.wheel(0, 200)
    page.wait_for_function(IDLE)
    page.evaluate(FRAMES)
    moved = page.evaluate(OFFSETS)
    assert moved['anchor'] == ['', 'auto']
    page.evaluate(RELEASE)
    page.wait_for_function("() => SrdRulesDisplay.state() === 'ready'")
    page.evaluate(FRAMES)
    after = page.evaluate(OFFSETS)
    # The user's position wins: the late overlay never restores the old baseline.
    assert (after['x'], after['top']) == (moved['x'], moved['top']) and after['anchor'] == ['', 'auto']

    other, _ = sheet()
    other.evaluate(HOLD)
    other.evaluate(NESTED, 60)
    other.evaluate("() => VTTDisplay.update({contentLanguage: 'en'})")
    other.evaluate('() => { window.scrollTo(0, 120); }')
    switch(other, 'de')
    other.evaluate(RELEASE)
    other.evaluate(FRAMES)
    final = other.evaluate(OFFSETS)
    assert other.evaluate("() => SheetRulesScroll.state()") == 'idle'
    assert final['x'] == min(120, final['maxY']) and final['anchor'] == ['', 'auto']
