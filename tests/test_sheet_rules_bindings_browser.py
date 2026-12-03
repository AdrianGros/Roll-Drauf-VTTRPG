"""FV01 foundation: module binding slots and the canonical rule-name adapter in real browsers.

The page under test is a synthetic DOM fixture served on the disposable test origin. It loads the
real ui-catalog.js, display-preferences.js and srd-rules-display.js from the Flask static route;
no existing page mounts the adapter yet. Overlay responses are synthetic unless a test states that
it uses the real compiled overlay through the real endpoints. The two compiled-term tests attach the
real canonical data and hash from the real creator-data endpoint and check every compiled overlay term;
expected German labels come from the canonical data under the builder's term identities.
"""
import json
import re
from pathlib import Path

import pytest

from tests.test_srd_creator_browser import site  # noqa: F401  (disposable Flask + SQLite server)

ENGINES = ['chromium', 'firefox']
FIXTURE_PATH = '/fv01-binding-fixture'
DISPLAY_URL = re.compile(r'/api/srd-creator/creator-display\?')
FIXTURE_HTML = """<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8">
<script src="/static/js/ui-catalog.js"></script>
<script src="/static/js/display-preferences.js"></script>
<script src="/static/js/srd-rules-display.js"></script>
<title>FV01 binding fixture</title></head>
<body>
<main id="module" data-rules-locale-scope>
  <div id="settings" data-site-locale-scope><div id="innerRules" data-rules-locale-scope></div></div>
  <button id="iconButton" type="button"><svg id="icon" aria-hidden="true" width="8" height="8"></svg><span id="iconText"></span></button>
  <select id="picker"><option id="optImplicit">Charaktere</option><option id="optExplicit" value="next">Weiter</option></select>
  <label><span id="nameLabel"></span><input id="nameInput" type="text"></label>
  <input id="upload" type="file">
  <div id="zone"></div>
</main>
<div id="outside"></div>
</body></html>"""

SYN_HASH = '5e' * 32
SYN_DATA = {
    'abilities': [{'id': 'str', 'name': 'Stärke', 'abbreviation': 'Stä.'},
                  {'id': 'cha', 'name': 'Charisma', 'abbreviation': 'Cha.'}],
    'skills': [{'id': 'akrobatik', 'name': 'Akrobatik', 'ability': 'dex'}],
    'alignments': [], 'languages': [], 'species': [], 'backgrounds': [], 'classOptions': [], 'spells': {},
    'classes': [{'id': 'classes.kaempfer', 'classKey': 'kaempfer', 'name': 'Kämpfer',
                 'levels': [{'features': [{'id': 'classes.kaempfer.zweiter-wind', 'name': 'Zweiter Wind'}]}]}],
    'feats': [{'id': 'feats.wachsam', 'name': 'Wachsam'}],
    'equipment': {
        'items': [{'id': 'equipment.synthetic.seil', 'name': 'Seil', 'costCp': 100}], 'weapons': [], 'armor': [],
        'coins': {'GM': {'name': 'Goldmünze', 'valueInCp': 100}, 'SM': {'name': 'Silbermünze', 'valueInCp': 10},
                  'KM': {'name': 'Kupfermünze', 'valueInCp': 1}},
    },
}
SYN_DISPLAY = {
    'schemaVersion': 1, 'locale': 'en', 'canonicalHash': SYN_HASH,
    'names': {'classes.kaempfer': {'name': 'Fighter', 'enEntityId': 'classes.fighter'}},
    'terms': {'abilities:str': {'name': 'Strength', 'abbreviation': 'Str.'},
              'abilities:cha': {'name': 'Charisma', 'abbreviation': 'Cha.'},
              'coins:GM': {'name': 'Gold Piece', 'abbreviation': 'GP'}},
}
CHARACTERS = {'de': 'Charaktere', 'en': 'Characters'}
NEXT = {'de': 'Weiter', 'en': 'Next'}


@pytest.fixture(params=ENGINES)
def bound(site, request):  # noqa: F811
    from playwright.sync_api import sync_playwright

    app, origin, info = site
    with sync_playwright() as playwright:
        launcher = getattr(playwright, request.param)
        browser = (launcher.launch(headless=True, args=['--no-sandbox']) if request.param == 'chromium'
                   else launcher.launch(headless=True))
        context = browser.new_context(viewport={'width': 1280, 'height': 900}, reduced_motion='reduce')
        context.add_cookies([{'name': 'access_token_cookie', 'value': info['token'], 'url': origin, 'httpOnly': True}])
        page = context.new_page()
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.route(re.compile(re.escape(origin + FIXTURE_PATH) + '$'),
                   lambda route: route.fulfill(status=200, content_type='text/html; charset=utf-8', body=FIXTURE_HTML))

        def open_fixture(language='de', content='de'):
            prefs = json.dumps({'language': language, 'contentLanguage': content})
            page.add_init_script('localStorage.setItem("vtt.display.v1", ' + json.dumps(prefs) + ')')
            page.goto(origin + FIXTURE_PATH)
            page.wait_for_function('() => document.readyState === "complete" && !!window.SrdRulesDisplay && !!window.VTTI18n')
            return page

        yield open_fixture
        browser.close()
        assert errors == [], errors


def _serve_display(page, payload=None, status=200, calls=None):
    body = SYN_DISPLAY if payload is None else payload

    def handle(route):
        if calls is not None:
            calls.append(route.request.url)
        route.fulfill(status=status, json=body)

    page.route(DISPLAY_URL, handle)


def _attach(page, data=None, canonical_hash=SYN_HASH, subclasses=None):
    page.evaluate("""(args) => {
        SrdRulesDisplay.attach({data: args.data, canonicalHash: args.hash, subclassNames: args.subclasses});
        VTTI18n.module().useResolver(SrdRulesDisplay.resolve);
    }""", {'data': SYN_DATA if data is None else data, 'hash': canonical_hash, 'subclasses': subclasses})


def _switch(page, locale):
    """What a later consumer does on a rules-locale change: the preference update, then the adapter load."""
    return page.evaluate("async (locale) => { VTTDisplay.update({contentLanguage: locale}); return SrdRulesDisplay.load(); }",
                         locale)


def _lang(page, selector):
    return page.locator(selector).evaluate("(node) => node.getAttribute('lang')")


def _bound(page, selector):
    return page.locator(selector).evaluate("(node) => node.hasAttribute('data-rules-bound')")


COMPILED_TERM_COUNT = 150


def _compiled():
    root = Path(__file__).resolve().parents[1]
    display = json.loads((root / 'vtt/rules_content/srd-5.2.1-en/generated/creator-display.json').read_text(encoding='utf-8'))
    data = json.loads((root / 'vtt/rules_content/srd-5.2.1-de/generated/creator-data.json').read_text(encoding='utf-8'))
    return display, data


def _canonical_terms(data):
    """Canonical German label per 'kind:id', using the identities tools/build_creator_locale.py pins."""
    labels = {}

    def put(kind, key, name, abbreviation=None):
        row = {'name': name}
        if abbreviation:
            row['abbreviation'] = abbreviation
        labels.setdefault(kind + ':' + key, row)

    for kind in ('abilities', 'skills', 'languages', 'alignments'):
        for entry in data[kind]:
            put(kind, entry['id'], entry['name'], entry.get('abbreviation') if kind in ('abilities', 'alignments') else None)
    for code, coin in data['equipment']['coins'].items():
        put('coins', code, coin['name'], code)
    # The three newly pinned physical types are canonical server identities.
    for value in ('Hieb', 'Stich', 'Wucht'):
        put('damageTypes', value, value)
    for weapon in data['equipment']['weapons']:
        put('weaponMasteries', weapon['mastery'], weapon['mastery'])
        for prop in weapon['properties']:
            put('weaponProperties', prop['name'], prop['name'])
    for species in data['species']:
        put('creatureTypes', species['creatureType'], species['creatureType'])
        for size in species['sizes']:
            put('sizes', size, size)
        for trait in species['traits']:
            put('speciesTraits', species['id'] + '/' + trait, trait)
        for choice in species['choices']:
            if choice['kind'] != 'option':
                continue
            for option in choice['options']:
                put('speciesOptions', f"{species['id']}/{choice['id']}/{option['id']}", option['name'])
                if option.get('damageType'):
                    put('damageTypes', option['damageType'], option['damageType'])
    return labels


def _term_matrix(display, data):
    """Every compiled overlay term (name, plus abbreviation where compiled) as refs with distinct literal
    fallbacks, and the canonical German and pinned English texts each ref must render."""
    terms, canonical = display['terms'], _canonical_terms(data)
    assert len(terms) == COMPILED_TERM_COUNT
    assert set(terms) == set(canonical)
    keys = sorted(terms)
    abbreviated = [key for key in keys if terms[key].get('abbreviation')]
    assert abbreviated and all(canonical[key].get('abbreviation') for key in abbreviated)
    refs = ([{'term': key.split(':', 1), 'fallback': 'literal ' + key} for key in keys] +
            [{'abbr': key.split(':', 1), 'fallback': 'literal abbr ' + key} for key in abbreviated])
    german = [canonical[key]['name'] for key in keys] + [canonical[key]['abbreviation'] for key in abbreviated]
    english = [terms[key]['name'] for key in keys] + [terms[key]['abbreviation'] for key in abbreviated]
    return refs, german, english


def _render_terms(page, refs, group):
    page.evaluate("""(args) => {
        const R = VTTI18n.module(), zone = document.getElementById('zone');
        for (const ref of args.refs) {
            const n = document.createElement('span'); n.dataset.termGroup = args.group;
            R.setText(n, '{name}', {name: ref}); zone.append(n);
        }
    }""", {'refs': refs, 'group': group})


def _read_terms(page, group):
    """[text, lang] per bound term leaf, in render order."""
    return page.evaluate("""(group) => [...document.querySelectorAll('#zone [data-term-group]')]
        .filter(n => n.dataset.termGroup === group).map(n => [n.textContent, n.getAttribute('lang')])""", group)


def _rendered(texts, lang):
    return [[text, lang] for text in texts]


def test_independent_slots_follow_rules_locale_with_language_in_signature(bound):
    from playwright.sync_api import expect
    page = bound()
    _serve_display(page)
    _attach(page)
    page.evaluate("""() => {
        const R = VTTI18n.module(), zone = document.getElementById('zone');
        const make = (id, source, params) => { const n = document.createElement('span'); n.id = id; R.setText(n, source, params); return n; };
        const chip = make('chip', 'Charaktere');
        chip.dataset.keep = 'own';
        R.setAttr(chip, 'title', 'Weiter');
        R.setAttr(chip, 'aria-label', 'Stufe {level}', {level: {number: 1234.5}});
        zone.append(chip,
            make('ability', '{name}', {name: {term: ['abilities', 'cha'], fallback: 'cha'}}),
            make('className', '{name}', {name: {rule: 'classes.kaempfer', fallback: 'kaempfer'}}),
            make('feat', '{name}', {name: {rule: 'feats.wachsam', fallback: 'wachsam'}}),
            make('costGold', '{price}', {price: {price: 300}}),
            make('costSilver', '{price}', {price: {price: 150}}));
        window.attributeLog = [];
        new MutationObserver(records => {
            for (const r of records) if (r.type === 'attributes') attributeLog.push(r.target.id + ':' + r.attributeName);
        }).observe(zone, {subtree: true, attributes: true});
    }""")
    chip = page.locator('#chip')
    expect(chip).to_have_text('Charaktere')
    expect(chip).to_have_attribute('title', 'Weiter')
    expect(chip).to_have_attribute('aria-label', 'Stufe 1.234,5')
    expect(page.locator('#ability')).to_have_text('Charisma')
    expect(page.locator('#className')).to_have_text('Kämpfer')
    expect(page.locator('#costGold')).to_have_text('3 GM')
    assert [_lang(page, s) for s in ('#chip', '#ability', '#className', '#feat', '#costGold')] == [None] * 5

    assert _switch(page, 'en') is True
    assert page.evaluate('SrdRulesDisplay.state()') == 'ready'
    expect(chip).to_have_text('Characters')
    expect(chip).to_have_attribute('title', 'Next')
    expect(chip).to_have_attribute('aria-label', 'Level 1,234.5')
    expect(chip).to_have_attribute('data-keep', 'own')
    # Equal text in both languages still changes its language claim.
    expect(page.locator('#ability')).to_have_text('Charisma')
    expect(page.locator('#ability')).to_have_attribute('lang', 'en')
    expect(page.locator('#className')).to_have_text('Fighter')
    expect(page.locator('#className')).to_have_attribute('lang', 'en')
    # A proven canonical entry without a pinned English name stays German and says so.
    expect(page.locator('#feat')).to_have_text('Wachsam')
    expect(page.locator('#feat')).to_have_attribute('lang', 'de')
    expect(page.locator('#costGold')).to_have_text('3 GP')
    expect(page.locator('#costGold')).to_have_attribute('lang', 'en')
    expect(page.locator('#costSilver')).to_have_text('15 SM')
    expect(page.locator('#costSilver')).to_have_attribute('lang', 'de')
    assert _lang(page, '#chip') is None
    log = page.evaluate('attributeLog')
    assert log.count('chip:title') == 1 and log.count('chip:aria-label') == 1
    assert [entry for entry in log if entry.startswith('chip:') and entry not in ('chip:title', 'chip:aria-label')] == []

    assert _switch(page, 'de') is True
    expect(chip).to_have_text('Charaktere')
    expect(chip).to_have_attribute('title', 'Weiter')
    expect(page.locator('#className')).to_have_text('Kämpfer')
    assert [_lang(page, s) for s in ('#ability', '#className', '#feat', '#costGold')] == [None] * 4


def test_detached_initial_render_then_attachment_refresh(bound):
    from playwright.sync_api import expect
    page = bound()
    _serve_display(page)
    _attach(page)
    initial = page.evaluate("""() => {
        const R = VTTI18n.module();
        window.detached = document.createElement('div');
        const leaf = document.createElement('span'); leaf.id = 'late'; R.setText(leaf, 'Weiter');
        const sentence = R.label('Kampagne für {name}', {name: {rule: 'classes.kaempfer', fallback: 'kaempfer'}});
        sentence.id = 'lateLabel';
        const option = document.createElement('option'); option.id = 'lateOption'; R.setText(option, 'Abbrechen');
        detached.append(leaf, sentence, option);
        return [leaf.textContent, sentence.textContent, option.textContent, leaf.isConnected];
    }""")
    assert initial == ['Weiter', 'Kampagne für Kämpfer', 'Abbrechen', False]
    assert _switch(page, 'en') is True
    # The document refresh does not reach nodes outside the document.
    assert page.evaluate("() => [...detached.children].map(n => n.textContent)") == ['Weiter', 'Kampagne für Kämpfer', 'Abbrechen']
    page.evaluate("() => document.getElementById('zone').append(detached)")
    expect(page.locator('#late')).to_have_text('Next')
    expect(page.locator('#lateLabel')).to_have_text('Campaign for Fighter')
    expect(page.locator('#lateLabel bdi')).to_have_attribute('lang', 'en')
    expect(page.locator('#lateOption')).to_have_text('Cancel')


def test_literal_user_text_stays_literal_and_only_proven_german_is_marked(bound):
    from playwright.sync_api import expect
    page = bound()
    _serve_display(page)
    _attach(page)
    page.evaluate("""() => {
        const R = VTTI18n.module(), zone = document.getElementById('zone');
        const user = document.createElement('span'); user.id = 'userName'; R.setText(user, '{name}', {name: 'Charaktere'});
        const sentence = R.label('Kampagne für {name}', {name: 'Weiter'}); sentence.id = 'sentence';
        const proven = R.label('Endgültig löschen: {name}', {name: {de: 'Hieb'}}); proven.id = 'proven';
        const unknown = R.label('Endgültig löschen: {name}', {name: {rule: 'homebrew.eigene-klasse', fallback: 'Charaktere'}});
        unknown.id = 'unknown';
        const unpinned = R.label('Endgültig löschen: {name}', {name: {term: ['damageTypes', 'Unbekannter Schaden'], fallback: 'Hieb'}});
        unpinned.id = 'unpinned';
        const markup = R.label('Kampagne für {name}', {name: '<img src="x" onerror="window.injected=1">'}); markup.id = 'markup';
        const own = document.createElement('span'); own.id = 'notInCatalog';
        R.setText(own, 'Völlig eigener Satz {name}', {name: 'Weiter'});
        zone.append(user, sentence, proven, unknown, unpinned, markup, own);
    }""")
    assert _switch(page, 'en') is True
    expect(page.locator('#userName')).to_have_text('Charaktere')
    assert _lang(page, '#userName') is None
    expect(page.locator('#sentence')).to_have_text('Campaign for Weiter')
    assert _lang(page, '#sentence bdi') is None
    expect(page.locator('#proven')).to_have_text('Delete permanently: Hieb')
    expect(page.locator('#proven bdi')).to_have_attribute('lang', 'de')
    expect(page.locator('#unknown')).to_have_text('Delete permanently: Charaktere')
    assert _lang(page, '#unknown bdi') is None
    expect(page.locator('#unpinned')).to_have_text('Delete permanently: Hieb')
    assert _lang(page, '#unpinned bdi') is None
    expect(page.locator('#markup img')).to_have_count(0)
    expect(page.locator('#markup bdi')).to_have_text('<img src="x" onerror="window.injected=1">')
    assert page.evaluate('window.injected') is None
    expect(page.locator('#notInCatalog')).to_have_text('Völlig eigener Satz Weiter')
    assert _switch(page, 'de') is True
    expect(page.locator('#proven')).to_have_text('Endgültig löschen: Hieb')
    assert _lang(page, '#proven bdi') is None
    expect(page.locator('#userName')).to_have_text('Charaktere')


def test_icon_controls_and_marker_owned_nodes_are_never_overwritten(bound):
    from playwright.sync_api import expect
    page = bound()
    page.evaluate("""() => {
        const R = VTTI18n.module(), zone = document.getElementById('zone'), button = document.getElementById('iconButton');
        window.iconBefore = document.getElementById('icon');
        R.setText(document.getElementById('iconText'), 'Weiter');
        R.setText(button, 'Abbrechen');
        const key = Object.keys(VTTUiMessages).find(k => VTTUiMessages[k].source === 'Charaktere');
        const owned = document.createElement('span'); owned.id = 'uiOwned'; owned.dataset.uiKey = key;
        const ownedTitle = document.createElement('span'); ownedTitle.id = 'uiOwnedTitle'; ownedTitle.setAttribute('data-ui-title', key);
        zone.append(owned, ownedTitle);
        R.setText(owned, 'Abbrechen');
        R.setAttr(ownedTitle, 'title', 'Abbrechen');
        const grows = document.createElement('span'); grows.id = 'grows'; R.setText(grows, 'Weiter');
        grows.append(document.createElement('i'));
        const hostile = R.label('Kampagne für {name}', {name: 'Charaktere'}); hostile.id = 'hostile';
        const intruder = document.createElement('button'); intruder.id = 'intruder'; intruder.type = 'button'; hostile.append(intruder);
        zone.append(grows, hostile);
        button.focus();
    }""")
    expect(page.locator('#uiOwned')).to_have_text('Charaktere')
    assert _switch(page, 'en') is True
    expect(page.locator('#iconText')).to_have_text('Next')
    assert page.evaluate("() => document.getElementById('icon') === iconBefore && iconBefore.parentNode.id === 'iconButton'")
    expect(page.locator('#iconButton')).to_be_focused()
    assert _bound(page, '#iconButton') is False
    expect(page.locator('#uiOwned')).to_have_text('Characters')
    expect(page.locator('#uiOwnedTitle')).to_have_attribute('title', 'Characters')
    assert _bound(page, '#uiOwned') is False and _bound(page, '#uiOwnedTitle') is False
    expect(page.locator('#grows')).to_have_text('Weiter')
    expect(page.locator('#grows i')).to_have_count(1)
    expect(page.locator('#hostile #intruder')).to_have_count(1)
    expect(page.locator('#hostile')).to_have_text('Kampagne für Charaktere')


def test_options_keep_identity_value_and_selection(bound):
    from playwright.sync_api import expect
    page = bound()
    page.evaluate("""() => {
        const R = VTTI18n.module();
        window.implicitOption = document.getElementById('optImplicit');
        R.setText(implicitOption, 'Charaktere');
        R.setText(document.getElementById('optExplicit'), 'Weiter');
    }""")
    picker = page.locator('#picker')
    picker.focus()
    expect(picker).to_have_value('Charaktere')
    assert _switch(page, 'en') is True
    expect(page.locator('#picker option:checked')).to_have_text('Characters')
    expect(picker).to_have_value('Charaktere')
    expect(picker).to_be_focused()
    assert page.evaluate("""() => {
        const s = document.getElementById('picker');
        return s.selectedIndex === 0 && s.options[0] === implicitOption && implicitOption.getAttribute('value') === 'Charaktere'
            && s.options[1].value === 'next';
    }""")
    picker.select_option('next')
    picker.focus()
    assert _switch(page, 'de') is True
    expect(picker).to_have_value('next')
    expect(page.locator('#picker option:checked')).to_have_text('Weiter')
    expect(page.locator('#optImplicit')).to_have_text('Charaktere')
    expect(picker).to_be_focused()


def test_focus_caret_and_selected_file_survive_locale_update(bound):
    from playwright.sync_api import expect
    page = bound()
    page.evaluate("""() => {
        const R = VTTI18n.module(), input = document.getElementById('nameInput');
        R.setText(document.getElementById('nameLabel'), 'Suchen');
        R.setAttr(input, 'placeholder', 'Suchen');
        R.setAttr(input, 'aria-label', 'Weiter');
        R.setAttr(document.getElementById('upload'), 'title', 'Abbrechen');
    }""")
    page.locator('#upload').set_input_files({'name': 'user.json', 'mimeType': 'application/json', 'buffer': b'{"name":"Charaktere"}'})
    page.locator('#nameInput').fill('Charaktere')
    page.locator('#nameInput').evaluate('(n) => { n.focus(); n.setSelectionRange(2, 5); }')
    for locale, search, next_label, cancel in (('en', 'Search', 'Next', 'Cancel'), ('de', 'Suchen', 'Weiter', 'Abbrechen')):
        assert _switch(page, locale) is True
        expect(page.locator('#nameLabel')).to_have_text(search)
        expect(page.locator('#nameInput')).to_have_attribute('placeholder', search)
        expect(page.locator('#nameInput')).to_have_attribute('aria-label', next_label)
        expect(page.locator('#upload')).to_have_attribute('title', cancel)
        expect(page.locator('#nameInput')).to_be_focused()
        expect(page.locator('#nameInput')).to_have_value('Charaktere')
        assert page.locator('#nameInput').evaluate('(n) => [n.selectionStart, n.selectionEnd]') == [2, 5]
        assert page.locator('#upload').evaluate('(n) => [n.files.length, n.files[0].name]') == [1, 'user.json']


def test_clear_releases_one_slot_then_the_marker(bound):
    from playwright.sync_api import expect
    page = bound()
    _serve_display(page)
    _attach(page)
    page.evaluate("""() => {
        const R = VTTI18n.module(), el = document.createElement('span'); el.id = 'clearable';
        R.setText(el, '{name}', {name: {term: ['abilities', 'str'], fallback: 'str'}});
        R.setAttr(el, 'title', 'Weiter');
        document.getElementById('zone').append(el);
    }""")
    node = page.locator('#clearable')
    assert _switch(page, 'en') is True
    expect(node).to_have_text('Strength')
    expect(node).to_have_attribute('lang', 'en')
    expect(node).to_have_attribute('title', 'Next')
    page.evaluate("""() => {
        const R = VTTI18n.module(), el = document.getElementById('clearable');
        R.clear(el, 'text'); el.textContent = 'Eigener Text'; R.clear(el, 'attr:alt');
    }""")
    assert _lang(page, '#clearable') is None
    assert _bound(page, '#clearable') is True
    assert _switch(page, 'de') is True
    expect(node).to_have_text('Eigener Text')
    expect(node).to_have_attribute('title', 'Weiter')
    page.evaluate("""() => { const el = document.getElementById('clearable'); VTTI18n.module().clear(el); el.title = 'Benutzertitel'; }""")
    assert _bound(page, '#clearable') is False
    assert _switch(page, 'en') is True
    expect(node).to_have_text('Eigener Text')
    expect(node).to_have_attribute('title', 'Benutzertitel')
    assert _lang(page, '#clearable') is None
    # A released element can be bound again.
    page.evaluate("() => VTTI18n.module().setText(document.getElementById('clearable'), 'Weiter')")
    expect(node).to_have_text('Next')
    assert _bound(page, '#clearable') is True


@pytest.mark.parametrize(('site_language', 'target'), [('de', 'en'), ('en', 'de')])
def test_nearest_site_opt_out_and_pre_switch_event(bound, site_language, target):
    from playwright.sync_api import expect
    page = bound(language=site_language, content=site_language)
    page.evaluate("""() => {
        const key = Object.keys(VTTUiMessages).find(k => VTTUiMessages[k].source === 'Charaktere');
        const probe = (id, parent) => { const n = document.createElement('span'); n.id = id; n.dataset.uiKey = key; document.getElementById(parent).append(n); };
        probe('rulesProbe', 'zone'); probe('siteProbe', 'settings'); probe('innerProbe', 'innerRules'); probe('plainProbe', 'outside');
        const leaf = document.createElement('span'); leaf.id = 'eventLeaf'; VTTI18n.module().setText(leaf, 'Weiter');
        document.getElementById('zone').append(leaf);
        window.events = [];
        addEventListener('vtt:ruleslocalewillchange', e => events.push({type: 'will', from: e.detail.from, to: e.detail.to,
            leaf: document.getElementById('eventLeaf').textContent, scope: document.getElementById('module').lang,
            probe: document.getElementById('rulesProbe').textContent, theme: document.documentElement.dataset.vttTheme}));
        addEventListener('vtt:displaychange', () => events.push({type: 'display'}));
    }""")
    for probe in ('#rulesProbe', '#siteProbe', '#innerProbe', '#plainProbe'):
        expect(page.locator(probe)).to_have_text(CHARACTERS[site_language])
    page.evaluate("(target) => { VTTDisplay.update({theme: 'night', contentLanguage: target}); }", target)
    assert page.evaluate('events') == [
        {'type': 'will', 'from': site_language, 'to': target, 'leaf': NEXT[site_language], 'scope': site_language,
         'probe': CHARACTERS[site_language], 'theme': 'paper'},
        {'type': 'display'}]
    expect(page.locator('#rulesProbe')).to_have_text(CHARACTERS[target])
    expect(page.locator('#innerProbe')).to_have_text(CHARACTERS[target])
    expect(page.locator('#siteProbe')).to_have_text(CHARACTERS[site_language])
    expect(page.locator('#plainProbe')).to_have_text(CHARACTERS[site_language])
    expect(page.locator('#eventLeaf')).to_have_text(NEXT[target])
    expect(page.locator('#module')).to_have_attribute('lang', target)
    expect(page.locator('#innerRules')).to_have_attribute('lang', target)
    expect(page.locator('#settings')).to_have_attribute('lang', site_language)
    expect(page.locator('html')).to_have_attribute('lang', site_language)
    # No pre-switch signal when the resolved rules locale stays the same.
    page.evaluate("(target) => { events.length = 0; VTTDisplay.update({theme: 'paper'}); VTTDisplay.update({contentLanguage: target}); }", target)
    assert page.evaluate('events') == [{'type': 'display'}, {'type': 'display'}]
    # 'auto' resolves to the site language, which is an actual change here.
    page.evaluate("() => { events.length = 0; VTTDisplay.update({contentLanguage: 'auto'}); }")
    assert page.evaluate('events') == [
        {'type': 'will', 'from': target, 'to': site_language, 'leaf': NEXT[target], 'scope': target,
         'probe': CHARACTERS[target], 'theme': 'paper'},
        {'type': 'display'}]
    expect(page.locator('#rulesProbe')).to_have_text(CHARACTERS[site_language])


def test_refresh_makes_no_repeated_writes_and_no_observer_loop(bound):
    page = bound()
    _serve_display(page)
    _attach(page)
    page.evaluate("""() => {
        const R = VTTI18n.module(), zone = document.getElementById('zone');
        const leaf = document.createElement('span'); R.setText(leaf, '{name}', {name: {term: ['abilities', 'str'], fallback: 'str'}});
        R.setAttr(leaf, 'title', 'Stufe {level}', {level: {number: 3}});
        zone.append(leaf, R.label('Kampagne für {name}', {name: {rule: 'classes.kaempfer', fallback: 'kaempfer'}}),
            R.label('Endgültig löschen: {name}', {name: 'Charaktere'}));
    }""")
    assert _switch(page, 'en') is True
    result = page.evaluate("""async () => {
        const zone = document.getElementById('zone'), records = [], R = VTTI18n.module();
        const observer = new MutationObserver(list => records.push(...list));
        observer.observe(zone, {subtree: true, childList: true, characterData: true, attributes: true});
        const settle = async () => { await new Promise(r => setTimeout(r, 0)); await new Promise(r => requestAnimationFrame(() => r())); };
        await settle();
        const idle = records.length;
        R.refresh(); R.refresh(zone); R.translate(); VTTI18n.translate();
        VTTDisplay.update({theme: 'night'}); VTTDisplay.update({unit: 'ft'}); VTTDisplay.update({contentLanguage: 'en'});
        await SrdRulesDisplay.load();
        await settle();
        const repeated = records.length - idle;
        zone.append(R.label('Kampagne für {name}', {name: {rule: 'classes.kaempfer', fallback: 'kaempfer'}}));
        await settle();
        const afterInsert = records.slice(idle + repeated).map(r => r.type + ':' + (r.attributeName || ''));
        observer.disconnect();
        VTTDisplay.update({theme: 'paper', unit: 'm'});
        return {idle, repeated, afterInsert};
    }""")
    assert result == {'idle': 0, 'repeated': 0, 'afterInsert': ['childList:']}


@pytest.mark.parametrize('case', ['unavailable', 'schema', 'locale', 'hash', 'shape', 'missing-hash'])
def test_overlay_failure_falls_back_to_marked_canonical_german(bound, case):
    from playwright.sync_api import expect
    page = bound()
    payload, status = dict(SYN_DISPLAY), 200
    if case == 'unavailable':
        payload, status = {'error': 'creator_display_unavailable'}, 503
    elif case == 'schema':
        payload['schemaVersion'] = 2
    elif case == 'locale':
        payload['locale'] = 'de'
    elif case == 'hash':
        payload['canonicalHash'] = 'f' * 64
    elif case == 'shape':
        payload['names'] = []
    calls = []
    _serve_display(page, payload, status, calls)
    _attach(page, canonical_hash='' if case == 'missing-hash' else SYN_HASH)
    page.evaluate("""() => {
        const R = VTTI18n.module(), zone = document.getElementById('zone');
        const make = (id, params) => { const n = document.createElement('span'); n.id = id; R.setText(n, '{name}', {name: params}); return n; };
        zone.append(make('className', {rule: 'classes.kaempfer', fallback: 'kaempfer'}),
            make('ability', {term: ['abilities', 'str'], fallback: 'str'}),
            make('cost', {price: 300}),
            make('unknown', {rule: 'homebrew.eigene-klasse', fallback: 'Eigenes'}));
    }""")
    assert _switch(page, 'en') is True
    assert page.evaluate('SrdRulesDisplay.state()') == 'fallback'
    assert len(calls) == (0 if case == 'missing-hash' else 1)
    for selector, text in (('#className', 'Kämpfer'), ('#ability', 'Stärke'), ('#cost', '3 GM')):
        expect(page.locator(selector)).to_have_text(text)
        expect(page.locator(selector)).to_have_attribute('lang', 'de')
    expect(page.locator('#unknown')).to_have_text('Eigenes')
    assert _lang(page, '#unknown') is None
    assert page.evaluate("SrdRulesDisplay.entrySource('classes.kaempfer')") == {'id': 'classes.kaempfer', 'locale': 'de', 'fallback': True}
    assert _switch(page, 'de') is True
    assert page.evaluate('SrdRulesDisplay.state()') == 'canonical'
    assert _lang(page, '#className') is None


def test_overlay_requests_are_deduped_and_stale_responses_ignored(bound):
    from playwright.sync_api import expect
    page = bound()
    _attach(page)
    # Synthetic network fixture: overlay responses are held until the test releases them.
    page.evaluate("""() => {
        window.overlayCalls = 0; window.overlayReplies = [];
        const realFetch = window.fetch.bind(window);
        window.fetch = (url, options) => {
            if (String(url).startsWith('/api/srd-creator/creator-display')) {
                overlayCalls++;
                return new Promise(resolve => overlayReplies.push(resolve));
            }
            return realFetch(url, options);
        };
        const R = VTTI18n.module(), zone = document.getElementById('zone');
        const ability = document.createElement('span'); ability.id = 'ability';
        R.setText(ability, '{name}', {name: {term: ['abilities', 'str'], fallback: 'str'}});
        zone.append(ability, R.label('Kampagne für {name}', {name: {rule: 'classes.kaempfer', fallback: 'kaempfer'}}));
        zone.lastChild.id = 'sentence';
    }""")
    state = page.evaluate("""() => {
        VTTDisplay.update({contentLanguage: 'en'});
        window.firstLoad = SrdRulesDisplay.load(); window.secondLoad = SrdRulesDisplay.load();
        return [overlayCalls, SrdRulesDisplay.state()];
    }""")
    assert state == [1, 'loading']
    # While loading in EN, canonical German is shown and marked as German.
    expect(page.locator('#ability')).to_have_text('Stärke')
    expect(page.locator('#ability')).to_have_attribute('lang', 'de')
    assert _switch(page, 'de') is True
    assert page.evaluate('SrdRulesDisplay.state()') == 'canonical'
    late = page.evaluate("""async (display) => {
        for (const reply of overlayReplies) reply(new Response(JSON.stringify(display), {status: 200, headers: {'Content-Type': 'application/json'}}));
        return Promise.all([firstLoad, secondLoad]);
    }""", SYN_DISPLAY)
    assert late == [False, False]
    assert page.evaluate('SrdRulesDisplay.state()') == 'canonical'
    expect(page.locator('#ability')).to_have_text('Stärke')
    assert _lang(page, '#ability') is None
    expect(page.locator('#sentence')).to_have_text('Kampagne für Kämpfer')
    # The validated late response is reused for the same hash: no second request.
    assert _switch(page, 'en') is True
    assert page.evaluate('[overlayCalls, SrdRulesDisplay.state()]') == [1, 'ready']
    expect(page.locator('#ability')).to_have_text('Strength')
    expect(page.locator('#ability')).to_have_attribute('lang', 'en')
    expect(page.locator('#sentence')).to_have_text('Campaign for Fighter')
    assert _switch(page, 'de') is True
    assert _switch(page, 'en') is True
    assert page.evaluate('overlayCalls') == 1


def test_compiled_overlay_parity_through_real_endpoints(bound):
    from playwright.sync_api import expect
    root = Path(__file__).resolve().parents[1]
    display = json.loads((root / 'vtt/rules_content/srd-5.2.1-en/generated/creator-display.json').read_text(encoding='utf-8'))
    data = json.loads((root / 'vtt/rules_content/srd-5.2.1-de/generated/creator-data.json').read_text(encoding='utf-8'))
    names, terms = display['names'], display['terms']
    klass = next(c for c in data['classes'] if isinstance(names.get(c['id']), dict) and names[c['id']].get('name'))
    weapon = next(w for w in data['equipment']['weapons']
                  if w.get('mastery') and (terms.get('weaponMasteries:' + w['mastery']) or {}).get('name'))
    item = next(i for i in data['equipment']['items'] if i.get('costCp') and i['costCp'] % 100 == 0 and i['costCp'] // 100 < 1000)
    unpinned = next((f for f in data['feats'] if f['id'] not in names), None)
    cha = next(a for a in data['abilities'] if a['id'] == 'cha')
    term_refs, german_terms, english_terms = _term_matrix(display, data)
    page = bound()
    assert page.evaluate("""async () => {
        const response = await fetch('/api/srd-creator/creator-data?displaySchema=1', {credentials: 'same-origin'});
        const data = await response.json();
        SrdRulesDisplay.attach({data, canonicalHash: response.headers.get('X-Creator-Data-SHA256')});
        VTTI18n.module().useResolver(SrdRulesDisplay.resolve);
        return response.ok;
    }""") is True
    # All compiled terms, attached from the real canonical data: canonical German without a language claim in DE.
    _render_terms(page, term_refs, 'compiled')
    assert _read_terms(page, 'compiled') == _rendered(german_terms, None)
    page.evaluate("""(ids) => {
        const R = VTTI18n.module(), zone = document.getElementById('zone');
        const make = (id, params) => { const n = document.createElement('span'); n.id = id; R.setText(n, '{name}', {name: params}); return n; };
        zone.append(make('realClass', {rule: ids.klass, fallback: ids.klass}),
            make('realAbility', {term: ['abilities', 'cha'], fallback: 'cha'}),
            make('realMastery', {term: ['weaponMasteries', ids.mastery], fallback: ids.mastery}),
            make('realPrice', {price: ids.cost}),
            make('realUnpinned', {rule: ids.unpinned || 'homebrew.none', fallback: 'none'}));
    }""", {'klass': klass['id'], 'mastery': weapon['mastery'], 'cost': item['costCp'],
           'unpinned': unpinned['id'] if unpinned else None})
    assert _switch(page, 'en') is True
    assert page.evaluate('SrdRulesDisplay.state()') == 'ready'
    expect(page.locator('#realClass')).to_have_text(names[klass['id']]['name'])
    expect(page.locator('#realClass')).to_have_attribute('lang', 'en')
    expect(page.locator('#realAbility')).to_have_text(terms['abilities:cha']['name'])
    expect(page.locator('#realAbility')).to_have_attribute('lang', 'en')
    expect(page.locator('#realMastery')).to_have_text(terms['weaponMasteries:' + weapon['mastery']]['name'])
    expect(page.locator('#realPrice')).to_have_text(f"{item['costCp'] // 100} {terms['coins:GM']['abbreviation']}")
    expect(page.locator('#realPrice')).to_have_attribute('lang', 'en')
    if unpinned:
        expect(page.locator('#realUnpinned')).to_have_text(unpinned['name'])
        expect(page.locator('#realUnpinned')).to_have_attribute('lang', 'de')
    entry = page.evaluate('(id) => SrdRulesDisplay.entrySource(id)', klass['id'])
    assert entry['locale'] == 'en' and entry['id'] == names[klass['id']].get('enEntityId')
    # Every compiled term, including sizes, creature types, species traits/options and damage types,
    # shows its pinned English text through the real creator-display endpoint and claims English.
    assert _read_terms(page, 'compiled') == _rendered(english_terms, 'en')
    assert _switch(page, 'de') is True
    expect(page.locator('#realClass')).to_have_text(klass['name'])
    expect(page.locator('#realAbility')).to_have_text(cha['name'])
    expect(page.locator('#realPrice')).to_have_text(f"{item['costCp'] // 100} GM")
    assert [_lang(page, s) for s in ('#realClass', '#realAbility', '#realMastery', '#realPrice')] == [None] * 4
    assert _read_terms(page, 'compiled') == _rendered(german_terms, None)


def test_compiled_terms_fall_back_and_unproven_keys_stay_literal_with_forged_overlay(bound):
    """Real canonical data and hash from the real creator-data endpoint, plus one homebrew and one malformed
    species. The display response is routed: first unavailable, then the real compiled overlay extended with
    forged terms for keys that no canonical identity proves."""
    display, data = _compiled()
    term_refs, german_terms, english_terms = _term_matrix(display, data)
    species = data['species'][0]
    choice = next(c for c in species['choices'] if c['kind'] == 'option')
    size = species['sizes'][0]
    homebrew = {'id': 'homebrew.species.eigene', 'name': 'Eigene Spezies', 'homebrew': True, 'sizes': ['Riesig'],
                'creatureType': 'Feenwesen', 'traits': ['Eigenes Merkmal'],
                'choices': [{'id': 'erbe', 'kind': 'option', 'options': [{'id': 'funken', 'name': 'Funken', 'damageType': 'Donner'}]}]}
    broken = 'character-origins.species.fehlerhaft'
    malformed = {'id': broken, 'name': 'Fehlerhaft', 'sizes': [None, 7, ''], 'creatureType': {'name': 'Untote'},
                 'traits': [None, 5, {'name': 'Merkmal'}],
                 'choices': [None, 'option', {'id': 'kaputt', 'kind': 'option', 'options': 'kaputt'},
                             {'id': 3, 'kind': 'option', 'options': [{'id': 'x', 'name': 'X'}]},
                             {'id': 'groesse', 'kind': 'size', 'options': [{'id': 'riesig', 'name': 'Riesig'}]},
                             {'id': 'ok', 'kind': 'option', 'options': [None, {'id': 9, 'name': 'Neun'}, {'id': 'leer', 'name': ''},
                                                                         {'id': 'zahl', 'name': 42, 'damageType': 42}]}]}
    unproven = [
        # Homebrew species values, even in the canonical structure.
        ('term', 'sizes', 'Riesig'), ('term', 'creatureTypes', 'Feenwesen'),
        ('term', 'speciesTraits', 'homebrew.species.eigene/Eigenes Merkmal'),
        ('term', 'speciesOptions', 'homebrew.species.eigene/erbe/funken'), ('term', 'damageTypes', 'Donner'),
        # User or imported values, also when scoped to a canonical species.
        ('term', 'speciesTraits', species['id'] + '/Eigenes Merkmal'),
        ('term', 'speciesOptions', f"{species['id']}/{choice['id']}/importiert"),
        ('term', 'damageTypes', 'Eigener Schaden'), ('term', 'sizes', 'Groß'), ('term', 'creatureTypes', 'Untote'),
        # No identity guessed from an unscoped label or a case variant.
        ('term', 'speciesTraits', species['traits'][0]), ('term', 'speciesOptions', choice['options'][0]['name']),
        ('term', 'sizes', size.lower()),
        # A kind that exists only in the overlay.
        ('term', 'conditions', 'vergiftet'),
        # Malformed species values.
        ('term', 'sizes', '7'), ('term', 'speciesTraits', broken + '/5'), ('term', 'speciesOptions', broken + '/3/x'),
        ('term', 'speciesOptions', broken + '/groesse/riesig'), ('term', 'speciesOptions', broken + '/ok/9'),
        ('term', 'speciesOptions', broken + '/ok/leer'), ('term', 'speciesOptions', broken + '/ok/zahl'),
        ('term', 'damageTypes', '42'),
        # No abbreviation for a canonical term that has none, even if the overlay offers one.
        ('abbr', 'sizes', size),
    ]
    forged_terms = dict(display['terms'])
    for index, (field, kind, key) in enumerate(unproven):
        if field == 'term':
            assert kind + ':' + key not in display['terms']
            forged_terms[kind + ':' + key] = {'name': f'Forged {index}', 'abbreviation': f'F{index}'}
        else:
            forged_terms[kind + ':' + key] = {**display['terms'][kind + ':' + key], 'abbreviation': f'F{index}'}
    forged = {**display, 'terms': forged_terms}
    unproven_refs = [{field: [kind, key], 'fallback': f'user {index}'} for index, (field, kind, key) in enumerate(unproven)]
    literal = _rendered([f'user {index}' for index in range(len(unproven))], None)

    replies, calls = [(503, {'error': 'creator_display_unavailable'}), (200, forged)], []

    def handle(route):
        calls.append(route.request.url)
        status, body = replies[min(len(calls), len(replies)) - 1]
        route.fulfill(status=status, json=body)

    page = bound()
    page.route(DISPLAY_URL, handle)
    attached_hash = page.evaluate("""async (extra) => {
        const response = await fetch('/api/srd-creator/creator-data?displaySchema=1', {credentials: 'same-origin'});
        const data = await response.json();
        data.species.push(...extra);
        const hash = response.headers.get('X-Creator-Data-SHA256');
        SrdRulesDisplay.attach({data, canonicalHash: hash});
        VTTI18n.module().useResolver(SrdRulesDisplay.resolve);
        return response.ok ? hash : null;
    }""", [homebrew, malformed])
    assert attached_hash == display['canonicalHash']
    _render_terms(page, term_refs, 'compiled')
    _render_terms(page, unproven_refs, 'unproven')
    assert _read_terms(page, 'compiled') == _rendered(german_terms, None)
    assert _read_terms(page, 'unproven') == literal

    # Overlay unavailable: every compiled term shows canonical German and says so; unproven keys stay literal.
    assert _switch(page, 'en') is True
    assert page.evaluate('SrdRulesDisplay.state()') == 'fallback'
    assert len(calls) == 1
    assert _read_terms(page, 'compiled') == _rendered(german_terms, 'de')
    assert _read_terms(page, 'unproven') == literal

    # A later explicit load succeeds: pinned English for every compiled term; forged keys still literal.
    assert page.evaluate('SrdRulesDisplay.load()') is True
    assert page.evaluate('SrdRulesDisplay.state()') == 'ready'
    assert len(calls) == 2
    assert _read_terms(page, 'compiled') == _rendered(english_terms, 'en')
    assert _read_terms(page, 'unproven') == literal

    assert _switch(page, 'de') is True
    assert page.evaluate('SrdRulesDisplay.state()') == 'canonical'
    assert _read_terms(page, 'compiled') == _rendered(german_terms, None)
    assert _read_terms(page, 'unproven') == literal
    assert len(calls) == 2
