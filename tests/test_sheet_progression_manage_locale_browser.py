"""FV01 S3/S4 sheet progression and manage: the real /character-sheet panels follow the rules language in place.

Candidate tests for the internal S3/S4 part. Uses the existing disposable sheet origin (temporary SQLite +
in-process Flask, tests.test_srd_sheet.site) and a real finalized SRD wizard character (Magier 5, like
test_feedback_b04_browser) with enough XP for level 6, so the wizard shows the subclass rule-preview island,
spell choices and the hit-point step. English names come from the real compiled overlay through the real
creator-display endpoint. Expected UI texts are read from the page's generated catalog by authored source
(an authored source not yet compiled falls back to the source on both sides).
"""
import json
from pathlib import Path

import pytest

from tests import test_srd_creator_api as creator_api_fixtures
from tests.test_srd_progression_browser import _fill_open_steps

app = creator_api_fixtures.app
client = creator_api_fixtures.client
data = creator_api_fixtures.data
from tests.test_srd_sheet import site  # noqa: F401  (disposable sheet origin)

ROOT = Path(__file__).resolve().parents[1]
DISPLAY = json.loads((ROOT / 'vtt/rules_content/srd-5.2.1-en/generated/creator-display.json').read_text(encoding='utf-8'))
UI = """(args) => { const row = Object.values(window.VTTUiMessages || {}).find((r) => r.source === args[0]);
    return row ? (row[args[1]] || row.de) : args[0]; }"""
IDLE = "() => !window.SheetRulesScroll || window.SheetRulesScroll.state() === 'idle'"
ISLAND = '#srdWizard [data-subclass-preview]'


def _character(site, data, name, xp):  # noqa: F811
    from tests.test_srd_creator_api import wizard_state
    from vtt.extensions import db
    from vtt.models import Character
    from vtt.rules_content.creator_drafts import character_values
    from vtt.rules_content.creator_rules import evaluate
    flask_app, _origin, info = site
    state = wizard_state(data, name)
    with flask_app.app_context():
        character = Character(user_id=info['user_id'], **character_values(data, state, evaluate(data, state), draft_id=1,
                                                                            finalized_at='2026-12-03T10:00:00Z'))
        if xp is not None:
            character.xp = xp
        db.session.add(character)
        db.session.commit()
        return character.id


@pytest.fixture
def sheet(site, data):  # noqa: F811
    from playwright.sync_api import sync_playwright
    _flask_app, origin, info = site
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, args=['--no-sandbox'])
        context = browser.new_context(viewport={'width': 1280, 'height': 900}, reduced_motion='reduce')
        context.add_cookies([{'name': 'access_token_cookie', 'value': info['token'], 'url': origin, 'httpOnly': True}])
        errors, bindings = [], []

        def open_sheet(language='de', content='de', xp=None):
            char_id = _character(site, data, 'Mira Eulenfeder', xp)
            prefs = json.dumps({'language': language, 'contentLanguage': content})
            page = context.new_page()
            page.add_init_script('localStorage.setItem("vtt.display.v1", ' + json.dumps(prefs) + ')')
            page.set_default_timeout(30000)
            page.on('pageerror', lambda error: errors.append(str(error)))
            # Rejected or skipped bindings (double ownership, non-leaf targets) are reported by the binding API.
            page.on('console', lambda message: bindings.append(message.text) if 'VTTI18n.module' in message.text else None)
            page.goto(f'{origin}/character-sheet?id={char_id}&mode=edit')
            page.wait_for_function("() => document.querySelector('#srdProgression .srd-prog-bar') && document.querySelector('#srdManage .srd-man-list')"
                                   " && document.getElementById('sfTab-manage') && window.SrdRulesDisplay && SrdRulesDisplay.state() !== 'loading'")
            page.locator('#sfTab-manage').click()
            if content == 'en':
                page.wait_for_function("() => SrdRulesDisplay.state() === 'ready'")
            page.wait_for_function(IDLE)
            return page, char_id

        yield open_sheet
        browser.close()
        assert errors == [], errors
        assert bindings == [], bindings


def ui(page, source, locale):
    return page.evaluate(UI, [source, locale])


def switch(page, locale):
    page.evaluate('(l) => VTTDisplay.update({contentLanguage: l})', locale)
    page.wait_for_function("(l) => (l === 'de' ? SrdRulesDisplay.state() === 'canonical' : ['ready', 'fallback'].includes(SrdRulesDisplay.state()))", arg=locale)
    page.wait_for_function(IDLE)


def expected_name(rule_id, german, locale):
    pinned = DISPLAY['names'].get(rule_id, {}).get('name')
    if locale == 'de':
        return german, None
    return (pinned, 'en') if pinned else (german, 'de')


def prefix(page, source, locale, placeholder):
    return ui(page, source, locale).split(placeholder)[0]


PROGRESSION = """() => { const q = (s) => document.querySelector(s);
    const live = () => ({wizard: q('#srdWizard'), rolled: q('#srdWizRolled'), note: q('#srdProgXpNote'), amount: q('#srdProgXpAmount'),
        bar: q('#srdProgression .srd-prog-bar'), footer: q('#srdWizFooter'), confirm: q('#srdWizConfirm')});
    const n = window.__prog || (window.__prog = live()), now = live(), active = document.activeElement;
    return {same: Object.keys(n).every((k) => n[k] === now[k]), rolled: n.rolled.value, note: n.note.value, amount: n.amount.value,
        caret: [n.note.selectionStart, n.note.selectionEnd], focus: active === n.note ? 'note' : active?.tagName,
        checked: [...n.wizard.querySelectorAll('.srd-prog-check input:checked')].map((i) => i.value).sort(),
        pressed: [...n.wizard.querySelectorAll('.srd-prog-toggle')].map((b) => b.getAttribute('aria-pressed')),
        confirm: !n.confirm.disabled, scope: n.wizard.closest('[data-rules-locale-scope]')?.lang, site: document.documentElement.lang,
        options: [...n.wizard.querySelectorAll('select')].map((s) => [s.value, [...s.options].map((o) => o.value)]),
        hpTitle: n.wizard.querySelector('.srd-prog-step-title').textContent,
        names: [...n.wizard.querySelectorAll('[data-prog-name]')].map((e) => [e.closest('label').querySelector('input').value, e.textContent, e.getAttribute('lang')]),
        title: [...n.wizard.querySelectorAll('.srd-prog-wizard-title bdi')].map((e) => [e.textContent, e.getAttribute('lang')])}; }"""
ISLAND_STATE = """(sel) => { const island = document.querySelector(sel);
    return {pending: island.hasAttribute('data-rules-preview-pending'), title: island.querySelector('h4')?.textContent || '',
        level: island.dataset.subclassLevel, newOnly: island.dataset.newOnly,
        open: [...island.querySelectorAll('details[data-feature-level]')].map((d) => [d.dataset.featureLevel, d.open]),
        later: island.querySelector('details[data-feature-later]')?.open ?? null}; }"""


def test_mixed_language_wizard_switch_keeps_pending_choices_and_rebuilds_the_preview_island(sheet, data):
    page, char_id = sheet(language='en', content='de', xp=14000)
    wizard_class = next(entry for entry in data['classes'] if entry['classKey'] == 'wizard')
    page.locator('#srdProgression .srd-prog-levelup').click()
    page.wait_for_function(f"() => document.querySelector('{ISLAND} details[data-feature-level]') && document.querySelector('{ISLAND} details[data-feature-later]')")
    with page.expect_response(lambda response: response.url.endswith('/level-up/preview') and response.request.method == 'POST'):
        page.locator('#srdWizard .srd-prog-step').first.locator('.srd-prog-toggle').nth(1).click()
    with page.expect_response(lambda response: response.url.endswith('/level-up/preview') and response.request.method == 'POST'):
        page.fill('#srdWizRolled', '4')
    _fill_open_steps(page)
    page.wait_for_function("() => document.getElementById('srdWizConfirm') && !document.getElementById('srdWizConfirm').disabled")
    page.wait_for_function(f"() => document.querySelector('{ISLAND} details[data-feature-later]')")
    page.fill('#srdProgXpAmount', '250')
    page.fill('#srdProgXpNote', 'Drachenhort im Norden')
    # Close the reached feature, open the later list; focus stays on that summary inside the island.
    page.locator(f'{ISLAND} details[data-feature-level] > summary').first.click()
    page.locator(f'{ISLAND} details[data-feature-later] > summary').click()
    page.evaluate(f"() => {{ window.__island = document.querySelector('{ISLAND}'); window.__later = window.__island.querySelector('details[data-feature-later] > summary'); }}")
    assert page.evaluate('() => document.activeElement === window.__later')
    before = page.evaluate(PROGRESSION)
    island_before = page.evaluate(ISLAND_STATE, ISLAND)
    assert before['same'] and before['rolled'] == '4' and before['checked'] and before['confirm']
    assert before['scope'] == 'de' and before['site'] == 'en' and before['hpTitle'] == ui(page, 'Trefferpunkte', 'de')
    assert island_before['open'][0][1] is False and island_before['later'] is True and island_before['newOnly'] == 'true'
    assert island_before['title'].startswith(prefix(page, 'Unterklasse: {name}', 'de', '{name}'))
    requests = []
    page.on('request', lambda request: requests.append((request.method, request.url, request.post_data)))

    # Deferred: a descendant of the island holds focus, so the ready replacement waits.
    switch(page, 'en')
    page.wait_for_function("() => window.__island.hasAttribute('data-rules-preview-pending')")
    assert page.evaluate('() => window.__island.isConnected && document.activeElement === window.__later')
    state = page.evaluate(PROGRESSION)
    assert state['same'] and state['scope'] == 'en' and state['site'] == 'en'
    for key in ('rolled', 'note', 'amount', 'checked', 'pressed', 'confirm', 'options'):
        assert state[key] == before[key], key
    assert state['hpTitle'] == ui(page, 'Trefferpunkte', 'en')
    class_name = expected_name(wizard_class['id'], wizard_class['name'], 'en')
    assert [class_name[0], class_name[1]] in state['title']
    assert state['names'] and all(lang in ('en', 'de') for _value, _text, lang in state['names'])
    spells = data['spells']
    for value, shown, lang in state['names']:
        if value in spells:
            assert (shown, lang) == expected_name(value, spells[value]['name'], 'en'), value
    # Focus leaves the island: after focus settles the latest replacement is swapped in.
    page.evaluate("() => { const note = document.getElementById('srdProgXpNote'); note.focus(); note.setSelectionRange(2, 9); }")
    page.wait_for_function('() => !window.__island.isConnected')
    island = page.evaluate(ISLAND_STATE, ISLAND)
    assert not island['pending'] and island['title'].startswith(prefix(page, 'Unterklasse: {name}', 'en', '{name}'))
    assert island['open'] == island_before['open'] and island['later'] is True
    assert (island['level'], island['newOnly']) == (island_before['level'], 'true')
    state = page.evaluate(PROGRESSION)
    assert state['same'] and state['focus'] == 'note' and state['caret'] == [2, 9]

    # Immediate: nothing inside the island is focused.
    page.evaluate(f"() => {{ window.__island = document.querySelector('{ISLAND}'); }}")
    switch(page, 'de')
    page.wait_for_function('() => !window.__island.isConnected')
    island = page.evaluate(ISLAND_STATE, ISLAND)
    assert island['title'].startswith(prefix(page, 'Unterklasse: {name}', 'de', '{name}'))
    assert island['open'] == island_before['open'] and island['later'] is True
    state = page.evaluate(PROGRESSION)
    assert state['same'] and state['focus'] == 'note' and state['caret'] == [2, 9] and state['scope'] == 'de'
    for key in ('rolled', 'note', 'amount', 'checked', 'pressed', 'confirm', 'options'):
        assert state[key] == before[key], key
    assert all(lang is None for _value, _text, lang in state['names'])
    # The switches initiated only GETs of the overlay and of rule text.
    assert all(method == 'GET' for method, _url, _body in requests), requests
    assert all('/creator-display' in url or '/compendium' in url for _method, url, _body in requests), requests
    assert not [url for _method, url, _body in requests if f'/characters/{char_id}' in url]

    # The kept pending state is what the normal confirmation sends.
    page.locator('#srdWizConfirm').click()
    page.wait_for_function("() => document.getElementById('charLevel')?.value === '6'")
    posts = [json.loads(body) for method, url, body in requests if method == 'POST' and url.endswith('/level-up')]
    assert len(posts) == 1 and posts[0]['hp'] == 4
    body = json.dumps(posts[0])
    assert all(json.dumps(value) in body for value in before['checked']), (before['checked'], posts[0])


MANAGE = """() => { const q = (s) => document.querySelector(s), card = q('#srdManage .srd-man-card');
    const live = () => ({card: q('#srdManage .srd-man-card'), confirm: q('#srdManageConfirm'), campaign: q('#srdManageCampaign'),
        share: q('#srdManageShareOn'), notes: card.querySelector('[data-field=notes]'), name: card.querySelector('[data-field=name]')});
    const n = window.__man || (window.__man = live()), now = live(), active = document.activeElement;
    return {same: Object.keys(n).every((k) => n[k] === now[k]),
        values: [...card.querySelectorAll('[data-field]')].map((i) => [i.dataset.field, i.value, i.getAttribute('lang')]),
        labels: [...card.querySelectorAll('.srd-man-field-label')].map((e) => e.textContent),
        warn: q('#srdManage .srd-man-warn')?.textContent, yes: n.confirm.textContent,
        cancel: n.confirm.nextElementSibling.textContent, share: n.share?.textContent ?? null,
        campaign: [n.campaign.value, [...n.campaign.options].map((o) => o.value), n.campaign.options[0].textContent],
        focus: active === n.notes ? 'notes' : active?.tagName, caret: [n.notes.selectionStart, n.notes.selectionEnd]}; }"""
LABELS = ['Name', 'Art (z. B. Wolf, Familiar)', 'Bewegung', 'TP aktuell', 'TP max.', 'RK', 'Angriffe', 'Notizen']


def test_manage_switch_keeps_literal_companion_values_and_confirmation_without_writes(sheet):
    page, char_id = sheet()
    page.locator('#srdManageAddCompanion').click()
    card = page.locator('#srdManage .srd-man-card').first
    typed = {'name': 'Rex der Wächter', 'kind': 'Abbrechen', 'speed': '12 m', 'attacks': 'Biss +4', 'notes': 'Folgt Mira überall hin.'}
    for field, value in typed.items():
        card.locator(f'[data-field={field}]').fill(value)
    card.locator('[data-field=hpMax]').fill('11')
    page.locator('#srdManageArchive').click()
    page.wait_for_selector('#srdManageConfirm')
    page.evaluate("() => { const notes = document.querySelector('#srdManage .srd-man-card [data-field=notes]'); notes.focus(); notes.setSelectionRange(3, 8); }")
    before = page.evaluate(MANAGE)
    assert before['same'] and before['focus'] == 'notes'
    assert dict((field, value) for field, value, _lang in before['values'])['kind'] == 'Abbrechen'
    requests = []
    page.on('request', lambda request: requests.append((request.method, request.url)))
    for locale in ('en', 'de', 'en'):
        switch(page, locale)
        state = page.evaluate(MANAGE)
        assert state['same'] and state['focus'] == 'notes' and state['caret'] == [3, 8]
        # User values stay literal (also one equal to an authored label) and never gain a language claim.
        assert state['values'] == before['values'] and all(lang is None for _f, _v, lang in state['values'])
        assert state['labels'] == [ui(page, source, locale) for source in LABELS]
        assert state['warn'] == ui(page, 'Den Charakter archivieren? Er verschwindet aus der Liste und bleibt im Archiv der Charakterseite erhalten.', locale)
        assert state['yes'] == ui(page, 'Ja, archivieren', locale) and state['cancel'] == ui(page, 'Abbrechen', locale)
        assert state['campaign'][:2] == before['campaign'][:2] and state['campaign'][2] == ui(page, 'Keine Kampagne', locale)
        if before['share'] is not None:
            assert state['share'] == ui(page, 'Link zur Ansicht freigeben', locale)
    assert all(method == 'GET' for method, _url in requests), requests
    assert all('/creator-display' in url or '/compendium' in url for _method, url in requests), requests
    assert not [url for _method, url in requests if f'/characters/{char_id}' in url]
    # Normal actions afterwards: cancel keeps the unsaved companion; saving sends the literal values.
    page.locator('#srdManageConfirm + button').click()
    assert page.locator('#srdManage .srd-man-card [data-field=kind]').input_value() == 'Abbrechen'
    with page.expect_request(lambda request: request.method == 'PUT' and request.url.endswith('/companions')) as put:
        page.locator('#srdManageSaveCompanions').click()
    sent = json.loads(put.value.post_data)['companions'][0]
    assert {key: sent[key] for key in typed} == typed
    page.wait_for_function("(t) => document.getElementById('srdManageStatus').textContent === t", arg=ui(page, 'Begleiter gespeichert.', 'en'))


def test_errors_are_descriptors_and_unknown_server_text_stays_literal(sheet):
    page, _char_id = sheet()
    status = page.locator('#srdManageStatus')

    def fail(code, message):
        page.route('**/companions', lambda route: route.fulfill(status=409, json={'error': code, 'message': message})
                   if route.request.method == 'PUT' else route.continue_(), times=1)
        page.locator('#srdManageSaveCompanions').click()

    fail('too_many_companions', 'Serverseitig: zu viele')
    page.wait_for_function("() => document.querySelector('#srdManageStatus [data-man-error=\"too_many_companions\"]')")
    for locale in ('de', 'en', 'de'):
        if page.evaluate('() => VTTI18n.module().locale()') != locale:
            switch(page, locale)
        assert status.inner_text() == ui(page, 'Höchstens 20 Begleiter.', locale)
    for message in ('Begleiterdaten ungültig', 'Companion payload rejected'):
        fail('fv01_unknown_manage_code', message)
        page.wait_for_function("(m) => document.querySelector('#srdManageStatus [data-man-server-message]')?.textContent === m", arg=message)
        server = page.locator('#srdManageStatus [data-man-server-message]')
        assert status.inner_text() == message and server.get_attribute('lang') is None
        switch(page, 'en')
        assert status.inner_text() == f"{ui(page, 'Die Aktion ist fehlgeschlagen.', 'en')} {message}"
        assert server.text_content() == message and server.get_attribute('lang') is None
        switch(page, 'de')
        assert status.inner_text() == message
    # A local progression validation error is an authored descriptor too.
    page.fill('#srdProgXpAmount', '1.5')
    page.locator('#srdProgression .srd-prog-manage .srd-prog-primary').first.click()
    prog = page.locator('#srdProgStatus')
    page.wait_for_function("() => document.querySelector('#srdProgStatus [data-prog-error=\"local\"]')")
    for locale in ('de', 'en'):
        if page.evaluate('() => VTTI18n.module().locale()') != locale:
            switch(page, locale)
        assert prog.inner_text() == ui(page, 'Gib eine ganze Zahl ein.', locale)
        assert page.locator('#srdProgXpAmount').input_value() == '1.5'
