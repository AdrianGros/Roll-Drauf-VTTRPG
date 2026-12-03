"""FV01 S5 diagnostics: candidate browser journeys (Chromium, one width). Not run by the author.

Uses the existing disposable origin (tests.test_srd_sheet.site: temporary SQLite + in-process Flask) with the
real creator and real finalized SRD wizard characters (Magier 5, like the S1-S4 tests). English leads/labels
are read from the page's generated catalog by authored source (window.VTTUiMessages); English rule terms from
the compiled overlay file. Assertions use text_content where CSS may uppercase labels. Switch checks assert
that a rules-language switch initiates no write and keeps pending state; ordinary background GET polling is
independent of the switch and deliberately not asserted.
"""
import json
import re
from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests import test_srd_creator_api as creator_api_fixtures
from tests.test_srd_sheet import site  # noqa: F401  (disposable origin)

app = creator_api_fixtures.app
client = creator_api_fixtures.client
data = creator_api_fixtures.data

ROOT = Path(__file__).resolve().parents[1]
DISPLAY = json.loads((ROOT / 'vtt/rules_content/srd-5.2.1-en/generated/creator-display.json').read_text(encoding='utf-8'))
DISPLAY_URL = re.compile(r'/api/srd-creator/creator-display\?')
UI = """(args) => { const row = Object.values(window.VTTUiMessages || {}).find((r) => r.source === args[0]);
    return row ? (row[args[1]] || row.de) : args[0]; }"""
IDLE = "() => !window.SheetRulesScroll || window.SheetRulesScroll.state() === 'idle'"
REASON = 'Ring des Schutzes · laut Spielleitung'


def ui(page, source, locale):
    return page.evaluate(UI, [source, locale])


def lead_source(page, code):
    return page.evaluate('(c) => SrdRulesDisplay.diagnostic({code: c}).lead', code)


def signed(value):
    return f"{'+' if value > 0 else ''}{value}"


def _character(site, data, name='Mira Eulenfeder', edit=None, xp=None):  # noqa: F811
    from tests.test_srd_creator_api import wizard_state
    from vtt.extensions import db
    from vtt.models import Character
    from vtt.rules_content.creator_drafts import character_values
    from vtt.rules_content.creator_rules import evaluate
    flask_app, _origin, info = site
    state = wizard_state(data, name)
    if edit:
        edit(state)
    evaluation = evaluate(data, state)
    with flask_app.app_context():
        character = Character(user_id=info['user_id'], **character_values(data, state, evaluation, draft_id=1,
                                                                            finalized_at='2026-12-03T12:00:00Z'))
        if xp is not None:
            character.xp = xp
        db.session.add(character)
        db.session.commit()
        return character.id, evaluation


@pytest.fixture
def pages(site):  # noqa: F811
    from playwright.sync_api import sync_playwright
    _flask_app, origin, info = site
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, args=['--no-sandbox'])
        context = browser.new_context(viewport={'width': 1280, 'height': 900}, reduced_motion='reduce')
        context.add_cookies([{'name': 'access_token_cookie', 'value': info['token'], 'url': origin, 'httpOnly': True}])
        errors = []

        def new_page(content='de', language='de'):
            page = context.new_page()
            prefs = json.dumps({'language': language, 'contentLanguage': content})
            page.add_init_script('localStorage.setItem("vtt.display.v1", ' + json.dumps(prefs) + ')')
            page.set_default_timeout(30000)
            page.on('pageerror', lambda error: errors.append(str(error)))
            writes = []
            page.on('request', lambda r: writes.append((r.method, r.url)) if r.method not in ('GET', 'HEAD', 'OPTIONS') else None)
            page.writes = writes
            return page

        new_page.context = context
        new_page.origin = origin
        yield new_page
        browser.close()
        assert errors == [], errors


def open_sheet(pages, char_id, content='de', tab=None):
    page = pages(content=content)
    page.goto(f'{pages.origin}/character-sheet?id={char_id}&mode=edit')
    page.wait_for_function("() => document.getElementById('srdProvenance') && window.SrdRulesDisplay && SrdRulesDisplay.state() !== 'loading'")
    if content == 'en':
        page.wait_for_function("() => ['ready', 'fallback'].includes(SrdRulesDisplay.state())")
    if tab:
        page.locator(tab).click()
    page.wait_for_function(IDLE)
    return page


def switch_sheet(page, locale):
    page.evaluate('(l) => VTTDisplay.update({contentLanguage: l})', locale)
    page.wait_for_function("(l) => (l === 'de' ? SrdRulesDisplay.state() === 'canonical' : ['ready', 'fallback'].includes(SrdRulesDisplay.state()))", arg=locale)
    page.wait_for_function(IDLE)


# ------------------------------------------------------------------------------------------- creator

def test_creator_known_codes_get_english_leads_exact_detail_and_working_corrections(pages):
    page = pages()
    page.goto(pages.origin + '/srd-creator')
    page.locator('#scNewGuided').click()
    expect(page.locator('#scBuilder')).to_be_visible()
    page.evaluate("() => SrdCreator.mutate((s) => { s.abilityMethod = 'point-buy'; s.abilityBase = {str: 15, dex: 15, con: 15, int: 15, wis: 15, cha: 15}; })")
    page.wait_for_function("() => !SrdCreator.app.dirty && (SrdCreator.app.evaluation?.findings || []).some((f) => f.code === 'point-buy-budget')")
    page.locator('#scSteps').get_by_role('button', name=re.compile('^Prüfung')).click()
    expected = {f['code']: f['message'] for f in page.evaluate('() => SrdCreator.allFindings().map((f) => ({code: f.code, message: f.message}))')}
    codes = ('no-class', 'point-buy-budget', 'name-missing')
    assert set(codes) <= set(expected), expected

    def row(code):
        return page.locator(f'.sc-finding[data-diagnostic-code="{code}"]').first

    # German rules: today's message once, no lead, no language claim.
    for code in codes:
        expect(row(code)).to_be_visible()
        detail = row(code).locator('[data-diagnostic-detail]')
        assert row(code).locator('[data-diagnostic-lead]').count() == 0
        assert detail.text_content() == expected[code] and detail.get_attribute('lang') is None
        assert row(code).text_content().count(expected[code]) == 1

    before = page.evaluate('() => JSON.stringify(SrdCreator.app.draft.state)')
    del page.writes[:]
    page.evaluate("() => VTTDisplay.update({contentLanguage: 'en'})")
    page.wait_for_function("() => document.querySelector('.sc-finding[data-diagnostic-code=\"no-class\"] [data-diagnostic-lead]')")
    assert page.writes == [], page.writes
    assert page.evaluate('() => JSON.stringify(SrdCreator.app.draft.state)') == before
    for code in codes:
        source = lead_source(page, code)
        english = ui(page, source, 'en')
        assert english != source, f'catalog not regenerated for {code}'
        assert row(code).locator('[data-diagnostic-lead]').text_content() == english
        detail = row(code).locator('[data-diagnostic-detail]')
        assert detail.text_content() == expected[code] and detail.get_attribute('lang') is None
        assert row(code).text_content().count(expected[code]) == 1
        assert row(code).locator('[lang]').count() == 0 and row(code).get_attribute('lang') is None

    # Unknown and code-less items: exact text once, no lead, no language; pure API, nothing attached or loaded.
    rows = page.evaluate("""() => [...SrdCreator.findingList([{code: 'x-custom', message: 'Mein Text', severity: 'warning', path: 'zzz'},
            {message: 'Ohne Code', severity: 'info'}]).querySelectorAll('.sc-finding')]
        .map((r) => ({code: r.getAttribute('data-diagnostic-code'), lead: r.querySelectorAll('[data-diagnostic-lead]').length,
                      lang: r.querySelectorAll('[lang]').length + (r.hasAttribute('lang') ? 1 : 0), text: r.textContent}))""")
    assert len(rows) == 2
    for entry, text in zip(rows, ('Mein Text', 'Ohne Code')):
        assert entry['code'] is None and entry['lead'] == 0 and entry['lang'] == 0 and entry['text'].count(text) == 1
    assert page.evaluate('() => SrdRulesDisplay.state()') == 'canonical'

    # Correction links still open the owning step.
    row('no-class').locator('.sc-finding-fix').click()
    assert page.evaluate('() => SrdCreator.app.step') == 'klasse'
    page.locator('#scSteps').get_by_role('button', name=re.compile('^' + re.escape(ui(page, 'Prüfung', 'en')))).click()
    row('point-buy-budget').locator('.sc-finding-fix').click()
    assert page.evaluate('() => SrdCreator.app.step') == 'attribute'

    page.locator('#scSteps').get_by_role('button', name=re.compile('^' + re.escape(ui(page, 'Prüfung', 'en')))).click()
    page.evaluate("() => VTTDisplay.update({contentLanguage: 'de'})")
    page.wait_for_function("() => document.querySelector('.sc-finding[data-diagnostic-code=\"no-class\"]') && !document.querySelector('[data-diagnostic-lead]')")
    for code in codes:
        assert row(code).text_content().count(expected[code]) == 1


# ------------------------------------------------------------------------------------------- sheet provenance

def test_sheet_provenance_reads_identities_keeps_totals_reasons_and_literal_fallbacks(pages, site, data):  # noqa: F811
    char_id, evaluation = _character(site, data, edit=lambda s: s.__setitem__('overrides', {'armorClass': {'set': 17, 'reason': REASON}}))
    provenance = evaluation['provenance']['armorClass']
    parts = {p['source']['id']: p for p in provenance['contributions'] if isinstance(p.get('source'), dict) and p['source'].get('id')}
    assert 'modifier.dex' in parts and 'overrides.armorClass' in parts
    armor_ids = {a['id'] for a in data['equipment']['armor']}
    first_id = (provenance['contributions'][0].get('source') or {}).get('id')

    page = open_sheet(pages, char_id, content='en')
    assert page.evaluate('() => SrdRulesDisplay.state()') == 'ready'
    root = page.locator('#srdProvenance')
    row = page.locator('[data-provenance-key="armorClass"]')
    totals = "() => [...document.querySelectorAll('[data-provenance-key] > summary')].map((s) => [s.parentNode.dataset.provenanceKey, s.textContent.split(': ').pop()])"
    english_totals = page.evaluate(totals)
    assert row.locator(':scope > summary').text_content() == f"{ui(page, 'Rüstungsklasse', 'en')}: 17"

    abbr = DISPLAY['terms']['abilities:dex']['abbreviation']
    dex_label = ui(page, '{abbr} (nach Rüstungslimit)', 'en').replace('{abbr}', abbr) if first_id in armor_ids else abbr
    dex = row.locator('li[data-source-id="modifier.dex"] > span').first
    assert dex.text_content() == f"{dex_label}: {signed(parts['modifier.dex']['value'])}"
    assert dex.locator('bdi[lang="en"]').first.text_content() == abbr
    if 'armor.unarmored' in parts:
        assert row.locator('li[data-source-id="armor.unarmored"] > span').first.text_content() == \
            f"{ui(page, 'Ungerüstete Basis', 'en')}: {signed(parts['armor.unarmored']['value'])}"
    override = row.locator('li[data-source-id="overrides.armorClass"] > span').first
    manual = ui(page, 'Manuell: {reason}', 'en')
    assert manual != 'Manuell: {reason}', 'catalog not regenerated'
    assert override.text_content() == f"{manual.replace('{reason}', REASON)}: {signed(parts['overrides.armorClass']['value'])}"
    text = root.text_content()
    for raw in ('modifier.dex', 'armor.unarmored', 'abilityBase.', 'levels.proficiencyBonus', 'overrides.armorClass'):
        assert raw not in text, raw
    # A contribution without a source id stays the literal server label.
    basis = page.locator('[data-provenance-key="passivePerception"] li:not([data-source-id])').first
    assert basis.text_content() == 'Basis: +10'
    # Unknown or malformed identities are not labelled (consumer keeps the literal).
    assert page.evaluate("""() => [SrdRulesDisplay.provenanceLabel('custom.key', {label: 'Eigenes'}, {}),
        SrdRulesDisplay.partLabel({label: 'X', source: {id: 'modifier.xyz'}}, 'armorClass', {}),
        SrdRulesDisplay.partLabel({label: 'Manuell: a', source: {id: 'overrides.speed'}}, 'speed', {overrides: []}),
        SrdRulesDisplay.partLabel({label: 'Homebrew', source: {id: 'feat.eigenes'}}, 'initiative', {})]""") == [
        None, {'label': None, 'internal': False}, {'label': None, 'internal': False}, {'label': None, 'internal': False}]

    page.evaluate("() => { window.__prov = document.getElementById('srdProvenance'); }")
    del page.writes[:]
    switch_sheet(page, 'de')
    assert page.writes == [], page.writes
    assert page.evaluate("() => window.__prov === document.getElementById('srdProvenance')")
    assert page.evaluate(totals) == english_totals
    assert row.locator(':scope > summary').text_content() == 'Rüstungsklasse: 17'
    assert override.text_content() == f"Manuell: {REASON}: {signed(parts['overrides.armorClass']['value'])}"

    # Overlay failure: canonical German names marked lang="de"; totals unchanged.
    pages.context.route(DISPLAY_URL, lambda route: route.fulfill(status=503, json={'error': 'creator_display_unavailable'}))
    failed = open_sheet(pages, char_id, content='en')
    assert failed.evaluate('() => SrdRulesDisplay.state()') == 'fallback'
    german = next(a['name'] for a in data['abilities'] if a['id'] == 'dex')
    name = failed.locator('[data-provenance-key="ability.dex"] > summary bdi').first
    assert name.text_content() == german and name.get_attribute('lang') == 'de'
    assert failed.evaluate(totals) == english_totals
    pages.context.unroute(DISPLAY_URL)


# ------------------------------------------------------------------------------------------- progression

def test_progression_blockers_switch_language_without_writes_or_pending_loss(pages, site, data):  # noqa: F811
    char_id, _evaluation = _character(site, data, xp=14000)
    page = open_sheet(pages, char_id, content='en', tab='#sfTab-manage')
    page.locator('#srdProgression .srd-prog-levelup').click()
    page.wait_for_function("() => document.querySelector('#srdWizard .srd-prog-step .srd-prog-toggle')")
    with page.expect_response(lambda r: r.url.endswith('/level-up/preview') and r.request.method == 'POST'):
        page.locator('#srdWizard .srd-prog-step').first.locator('.srd-prog-toggle').nth(1).click()
    with page.expect_response(lambda r: r.url.endswith('/level-up/preview') and r.request.method == 'POST') as info:
        page.fill('#srdWizRolled', '4')
    blockers = {b['code']: b['message'] for b in info.value.json().get('blockers', [])}
    known = [code for code in blockers if lead_source(page, code)]
    assert known, blockers
    page.wait_for_function("() => document.querySelector('#srdWizFooter [data-diagnostic-code]')")
    page.evaluate("() => { window.__wiz = document.getElementById('srdWizard'); }")

    def check(locale):
        for code in known:
            row = page.locator(f'#srdWizFooter [data-diagnostic-code="{code}"]').first
            detail = row.locator('[data-diagnostic-detail]')
            assert detail.text_content() == blockers[code] and detail.get_attribute('lang') is None
            lead = row.locator('[data-sheet-locale-only="en"]')
            if locale == 'en':
                assert lead.is_visible() and lead.text_content().strip() == ui(page, lead_source(page, code), 'en')
            else:
                assert lead.is_hidden() and row.inner_text().strip() == blockers[code]

    check('en')
    del page.writes[:]
    for locale in ('de', 'en'):
        switch_sheet(page, locale)
        check(locale)
        assert page.evaluate("() => window.__wiz === document.getElementById('srdWizard')")
        assert page.input_value('#srdWizRolled') == '4'
    assert page.writes == [], page.writes

    # Ineligible multiclass option: generic lead plus the exact server reason; owned/eligible ones unchanged.
    reason = 'Mehrklassigkeit verlangt Hauptattribut mindestens Stärke 13'
    assert page.evaluate("(r) => SrdRulesDisplay.multiclassReason({classKey: 'fighter', owned: false, eligible: false, reason: r})", reason) == {
        'known': True, 'lead': ui(page, 'Mehrklassigkeit verlangt Mindestwerte in den Hauptattributen.', 'de'), 'detail': reason}
    assert page.evaluate("() => SrdRulesDisplay.multiclassReason({classKey: 'wizard', owned: true, eligible: true, reason: null}).known") is False


# ------------------------------------------------------------------------------------------- inventory

def test_inventory_armor_strength_finding_keeps_name_and_number_across_switches(pages, site, data):  # noqa: F811
    from tests.test_srd_creator_api import wizard_state
    from vtt.rules_content.creator_rules import evaluate
    probe = evaluate(data, wizard_state(data, 'Probe'))
    strength = probe['abilities']['str']['score']
    armor = max((a for a in data['equipment']['armor'] if a.get('strengthRequirement')), key=lambda a: a['strengthRequirement'])
    assert strength < armor['strengthRequirement']
    char_id, evaluation = _character(site, data, edit=lambda s: s.setdefault('equipment', {}).__setitem__('armor', armor['id']))
    message = next(f['message'] for f in evaluation['findings'] if f['code'] == 'armor-strength')
    assert armor['name'] in message and str(armor['strengthRequirement']) in message

    page = open_sheet(pages, char_id, content='de', tab='#sfTab-inventory')
    row = page.locator('#srdInventory [data-diagnostic-code="armor-strength"]').first
    expect(row).to_be_visible()
    lead = row.locator('[data-inv-locale-only="en"]')
    detail = row.locator('[data-diagnostic-detail]')
    assert lead.is_hidden() and row.inner_text().strip() == message
    page.evaluate("() => { window.__inv = document.querySelector('#srdInventory [data-diagnostic-code=\"armor-strength\"]'); }")
    del page.writes[:]
    for locale in ('en', 'de', 'en'):
        switch_sheet(page, locale)
        assert page.evaluate("() => window.__inv === document.querySelector('#srdInventory [data-diagnostic-code=\"armor-strength\"]')")
        assert detail.text_content() == message and detail.get_attribute('lang') is None
        if locale == 'en':
            source = lead_source(page, 'armor-strength')
            assert ui(page, source, 'en') != source, 'catalog not regenerated'
            assert lead.is_visible() and lead.text_content().strip() == ui(page, source, 'en')
        else:
            assert lead.is_hidden()
    assert page.writes == [], page.writes
