"""FV01 S2 sheet inventory: the real /character-sheet inventory follows the rules language in place.

Candidate tests for the internal S2 part only (no S3/S4 consumer is asserted). Uses the existing disposable
sheet origin (temporary SQLite + in-process Flask, tests.test_srd_sheet.site) and a real finalized SRD wizard
character created like test_srd_inventory_browser does. Inventory rows:
- canonical owned rows through the server's own catalog insertion (srd_inventory.add_catalog_item);
- K3-shaped imported rows as dnd5e_portable.import_payload stores them (free name/cost/type/effects):
  (a) known itemId with the canonical German name, (b) known itemId with a different name and cost,
  (c) unknown itemId with a canonical-looking name;
- a custom row whose user name equals an authored UI label.
English names come from the real compiled overlay through the real creator-display endpoint. Expected UI texts
are read from the page's generated catalog by authored source; rule names from the compiled overlay file.
"""
import json
from pathlib import Path

import pytest

from tests import test_srd_creator_api as creator_api_fixtures

app = creator_api_fixtures.app
client = creator_api_fixtures.client
data = creator_api_fixtures.data
from tests.test_srd_sheet import site  # noqa: F401  (disposable sheet origin)

ENGINES = ['chromium', 'firefox']
ROOT = Path(__file__).resolve().parents[1]
DISPLAY = json.loads((ROOT / 'vtt/rules_content/srd-5.2.1-en/generated/creator-display.json').read_text(encoding='utf-8'))
UI = """(args) => { const row = Object.values(window.VTTUiMessages || {}).find((r) => r.source === args[0]);
    return row ? (row[args[1]] || row.de) : args[0]; }"""
IDLE = "() => !window.SheetRulesScroll || window.SheetRulesScroll.state() === 'idle'"
DAGGER = 'equipment.coins-and-weapons.weapons-simple-melee.dolch'
LONGSWORD = 'equipment.coins-and-weapons.weapons-martial-melee.langschwert'
LEATHER = 'equipment.armor.armor-light.lederruestung'
CHAIN = 'equipment.armor.armor-heavy.kettenpanzer'
UNKNOWN = 'equipment.fv01-import.not-in-the-catalog'
REFERENCED = ('dagger', 'leather', 'equal', 'renamed')
UNREFERENCED = ('unknown', 'custom')


def _entry(data, item_id):  # noqa: F811
    equipment = data['equipment']
    for entry in equipment['armor'] + equipment['weapons'] + equipment['items']:
        if entry['id'] == item_id:
            return entry
    raise AssertionError(item_id)


def _inventory_character(site, data, name):  # noqa: F811
    from tests.test_srd_creator_api import wizard_state
    from vtt.characters.srd_inventory import add_catalog_item, cost_text
    from vtt.extensions import db
    from vtt.models import Character, InventoryItem
    from vtt.rules_content.creator_drafts import character_values
    from vtt.rules_content.creator_rules import evaluate
    flask_app, _origin, info = site
    state = wizard_state(data, name)
    longsword, leather, chain = _entry(data, LONGSWORD), _entry(data, LEATHER), _entry(data, CHAIN)
    with flask_app.app_context():
        values = character_values(data, state, evaluate(data, state), draft_id=1, finalized_at='2026-12-02T10:00:00Z')
        character = Character(user_id=info['user_id'], **values)
        db.session.add(character)
        db.session.flush()
        rows = {'dagger': add_catalog_item(character, DAGGER)[0], 'leather': add_catalog_item(character, LEATHER)[0]}

        def stored(name, cost, item_id, kind, weight):
            srd = {'kind': kind, 'equipped': False}
            if item_id:
                srd['itemId'] = item_id
            row = InventoryItem(character_id=character.id, name=name, quantity=1, item_type=kind, cost=cost,
                                weight_per_unit=weight, effects={'srd': srd})
            db.session.add(row)
            return row

        rows['equal'] = stored(longsword['name'], cost_text(longsword['costCp']), LONGSWORD, 'weapon', longsword['weightKg'])
        rows['renamed'] = stored('Omas Lederwams', '3 Hühner', LEATHER, 'armor', leather['weightKg'])
        rows['unknown'] = stored(chain['name'], '1 Taler', UNKNOWN, 'armor', 5)
        rows['custom'] = stored('Waffe', '2 GM', None, 'custom', 1)
        db.session.commit()
        return character.id, {key: row.id for key, row in rows.items()}


@pytest.fixture(params=ENGINES)
def sheet(site, data, request):  # noqa: F811
    from playwright.sync_api import sync_playwright
    _flask_app, origin, info = site
    with sync_playwright() as playwright:
        launcher = getattr(playwright, request.param)
        browser = launcher.launch(headless=True, args=['--no-sandbox']) if request.param == 'chromium' else launcher.launch(headless=True)
        context = browser.new_context(viewport={'width': 1280, 'height': 800}, reduced_motion='reduce')
        context.add_cookies([{'name': 'access_token_cookie', 'value': info['token'], 'url': origin, 'httpOnly': True}])
        errors, bindings = [], []

        def open_sheet(language='de', content='de', name='Mira Eulenfeder'):
            char_id, rows = _inventory_character(site, data, name)
            prefs = json.dumps({'language': language, 'contentLanguage': content})
            page = context.new_page()
            page.add_init_script('localStorage.setItem("vtt.display.v1", ' + json.dumps(prefs) + ')')
            page.set_default_timeout(30000)
            page.on('pageerror', lambda error: errors.append(str(error)))
            # Rejected or skipped bindings (double ownership, non-leaf targets) are reported by the binding API.
            page.on('console', lambda message: bindings.append(message.text) if 'VTTI18n.module' in message.text else None)
            page.goto(f'{origin}/character-sheet?id={char_id}&mode=edit')
            page.wait_for_function("() => document.querySelector('#srdInventory .srd-inv-items') && document.getElementById('sfTab-inventory')"
                                   " && window.SrdRulesDisplay && SrdRulesDisplay.state() !== 'loading'")
            page.locator('#sfTab-inventory').click()
            if content == 'en':
                page.wait_for_function("() => SrdRulesDisplay.state() === 'ready'")
            page.wait_for_function(IDLE)
            return page, char_id, rows

        open_sheet.context = context
        open_sheet.origin = origin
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


def expected_name(item_id, german, locale):
    pinned = DISPLAY['names'].get(item_id, {}).get('name')
    if locale == 'de':
        return german, None
    return (pinned, 'en') if pinned else (german, 'de')


def expected_term(kind, key, german, locale, field='name'):
    pinned = DISPLAY['terms'].get(f'{kind}:{key}', {}).get(field)
    if locale == 'de':
        return german, None
    return (pinned, 'en') if pinned else (german, 'de')


def expected_price(cp, locale):
    code, unit = ('GM', 100) if cp % 100 == 0 else ('SM', 10) if cp % 10 == 0 else ('KM', 1)
    amount = cp // unit
    assert amount < 1000, 'grouping-free fixture price expected'
    abbreviation, lang = expected_term('coins', code, code, locale, 'abbreviation')
    return f'{amount} {abbreviation}', lang


def number(value, locale):
    text = ('%.2f' % value).rstrip('0').rstrip('.')
    return text.replace('.', ',') if locale == 'de' else text


def item(page, row_id):
    return page.locator(f'#srdInventory .srd-inv-item[data-inventory-id="{row_id}"]')


def langs(locator):
    return locator.evaluate("(n) => [...n.querySelectorAll('[lang]')].map((e) => [e.textContent, e.getAttribute('lang')])")


@pytest.mark.parametrize('site_language,rules', [('de', 'de'), ('de', 'en'), ('en', 'de'), ('en', 'en')])
def test_stored_names_and_costs_stay_literal_beside_a_separate_canonical_reference(sheet, data, site_language, rules):
    page, _char_id, rows = sheet(language=site_language, content=rules)
    root = page.locator('#srdInventory')
    assert root.evaluate("(n) => { const s = n.closest('[data-rules-locale-scope],[data-site-locale-scope]');"
                         " return s && s.hasAttribute('data-rules-locale-scope') ? s.lang : null; }") == rules
    # Check the authored localized source; existing CSS renders this heading in uppercase.
    assert root.locator('.srd-sheet-subtitle').first.text_content() == ui(page, 'Inventar und Angriffe', rules)
    from vtt.characters.srd_inventory import cost_text
    canonical = {key: _entry(data, item_id) for key, item_id in (('dagger', DAGGER), ('leather', LEATHER), ('equal', LONGSWORD))}
    stored = {**{key: (entry['name'], cost_text(entry['costCp'])) for key, entry in canonical.items()}, 'renamed': ('Omas Lederwams', '3 Hühner'),
              'unknown': (_entry(data, CHAIN)['name'], '1 Taler'), 'custom': ('Waffe', '2 GM')}
    identity = {'dagger': DAGGER, 'leather': LEATHER, 'equal': LONGSWORD, 'renamed': LEATHER}
    for key, (name, cost) in stored.items():
        row = item(page, rows[key])
        title = row.locator('.srd-inv-item-title > strong')
        assert title.inner_text() == name and title.get_attribute('lang') is None, key
        meta = row.locator('.srd-inv-item-main > .srd-inv-meta:not(.srd-inv-reference)').first
        if cost:
            assert meta.inner_text().endswith(ui(page, 'Wert {cost}', rules).replace('{cost}', cost)), key
        # Only the canonical German summary may carry a language; stored cost and user text never do.
        tagged = [text for text, _lang in langs(meta)]
        assert all(cost not in text for text in tagged if cost), key
        reference = row.locator('.srd-inv-reference')
        if key in UNREFERENCED:
            assert reference.count() == 0, key
            continue
        entry = _entry(data, identity[key])
        assert reference.get_attribute('data-reference-id') == entry['id']
        assert reference.get_attribute('tabindex') is None
        ref_name, name_lang = expected_name(entry['id'], entry['name'], rules)
        price, price_lang = expected_price(entry['costCp'], rules)
        assert reference.inner_text() == ui(page, 'Regelwerk: {name} · {price}', rules).replace('{name}', ref_name).replace('{price}', price), key
        parts = reference.locator('bdi')
        assert [parts.nth(0).inner_text(), parts.nth(0).get_attribute('lang')] == [ref_name, name_lang], key
        assert [parts.nth(1).inner_text(), parts.nth(1).get_attribute('lang')] == [price, price_lang], key
    # The custom row literally named like an authored label stays literal; its kind tag is the authored label.
    custom = item(page, rows['custom'])
    assert custom.locator('.srd-sheet-tag').first.inner_text() == ui(page, 'Eigener Gegenstand', rules)
    dagger = _entry(data, DAGGER)
    meta = item(page, rows['dagger']).locator('.srd-inv-item-main > .srd-inv-meta:not(.srd-inv-reference)').first
    weight = ui(page, '{weight} kg je Stück', rules).replace('{weight}', number(dagger['weightKg'], rules))
    assert weight in meta.inner_text()
    # The canonical German summary is the only language-tagged part, and only in English rules.
    tagged = langs(meta)
    if rules == 'de':
        assert tagged == []
    else:
        assert len(tagged) == 1 and tagged[0][1] == 'de' and tagged[0][0] and tagged[0][0] in meta.inner_text()


@pytest.mark.parametrize('rules', ['de', 'en'])
def test_attacks_coins_and_terms_use_identities_and_proven_german_only(sheet, data, rules):
    page, _char_id, rows = sheet(content=rules)
    weapon = _entry(data, DAGGER)
    attack = page.locator(f'#srdInventory .srd-inv-attack[data-attack-key="{rows["dagger"]}"]')
    name = attack.locator('.srd-inv-attack-head > strong')
    assert name.inner_text() == weapon['name'] and name.get_attribute('lang') is None
    equal = page.locator(f'#srdInventory .srd-inv-attack[data-attack-key="{rows["equal"]}"] .srd-inv-attack-head > strong')
    assert equal.inner_text() == _entry(data, LONGSWORD)['name'] and equal.get_attribute('lang') is None
    mastery = attack.locator('.srd-inv-attack-head .srd-sheet-tag bdi').first
    assert [mastery.inner_text(), mastery.get_attribute('lang')] == list(expected_term('weaponMasteries', weapon['mastery'], weapon['mastery'], rules))
    for row_key, item_id in [('dagger', DAGGER), ('equal', LONGSWORD)]:
        properties = page.locator(f'#srdInventory .srd-inv-attack[data-attack-key="{rows[row_key]}"] > .srd-inv-meta .srd-inv-property')
        canonical = _entry(data, item_id)['properties']
        assert properties.count() == len(canonical)
        for index, prop in enumerate(canonical):
            part = properties.nth(index)
            label, language = expected_term('weaponProperties', prop['name'], prop['name'], rules)
            assert [part.locator('bdi').first.inner_text(), part.locator('bdi').first.get_attribute('lang')] == [label, language]
            if prop.get('range'):
                assert part.inner_text() == f"{label} ({number(prop['range']['normal'], rules)}/{number(prop['range']['long'], rules)} m)"
            elif prop.get('versatile'):
                dice = prop['versatile']
                assert part.inner_text() == f"{label} ({dice['dice']}{'W' if rules == 'de' else 'd'}{dice['sides']})"
            else:
                assert part.inner_text() == label
    damage = attack.locator('button[data-roll-kind="weapon_damage"]:not(.is-crit-btn)').first
    assert damage.inner_text().startswith(ui(page, 'Schaden {damage} {type}', rules).split('{damage}')[0])
    physical_type = damage.locator('bdi').last
    assert physical_type.count() == 1
    assert [physical_type.inner_text(), physical_type.get_attribute('lang')] == list(expected_term('damageTypes', 'Stich', 'Stich', rules))
    coin = page.locator('#srdCoinGM').locator('xpath=..').locator('.srd-inv-field-label')
    german_coin = data['equipment']['coins']['GM']['name']
    abbreviation, _ = expected_term('coins', 'GM', 'GM', rules, 'abbreviation')
    coin_name, coin_lang = expected_term('coins', 'GM', german_coin, rules)
    # The existing field-label CSS deliberately uppercases rendered text. Check the exact catalog
    # value as well as that rendered form; innerText alone cannot test the source's letter case.
    assert coin.text_content() == f'{abbreviation} · {coin_name}'
    assert coin.inner_text() == f'{abbreviation} · {coin_name}'.upper()
    assert coin.locator('bdi').nth(1).get_attribute('lang') == coin_lang


SNAPSHOT = """(ids) => { const q = (s) => document.querySelector(s), inv = q('#srdInventory');
    const n = window.__inv || (window.__inv = {list: inv.querySelector('.srd-inv-items'), status: q('#srdInvStatus'), search: q('#srdInvSearch'),
        results: q('#srdInvResults'), seed: inv.querySelector('.srd-inv-seed select'), custom: q('#srdInvCustomName'), qty: q('#srdInvAddQty'),
        equip: inv.querySelector(`.srd-inv-item[data-inventory-id="${ids.leather}"] .srd-inv-item-controls .srd-inv-btn:not(.srd-inv-danger)`),
        reference: inv.querySelector(`.srd-inv-item[data-inventory-id="${ids.renamed}"] .srd-inv-reference`),
        details: inv.querySelector(`.srd-inv-attack[data-attack-key="${ids.dagger}"] details.srd-inv-provenance`)});
    const now = {list: inv.querySelector('.srd-inv-items'), status: q('#srdInvStatus'), search: q('#srdInvSearch'), results: q('#srdInvResults'),
        seed: inv.querySelector('.srd-inv-seed select'), custom: q('#srdInvCustomName'), qty: q('#srdInvAddQty'), equip: n.equip.isConnected ? n.equip : null,
        reference: n.reference.isConnected ? n.reference : null, details: n.details.isConnected ? n.details : null};
    const active = document.activeElement;
    return {same: Object.keys(n).every((k) => n[k] === now[k]), focus: active === n.custom ? 'custom' : active === n.results ? 'results' : active?.id || active?.tagName,
        value: n.custom.value, caret: [n.custom.selectionStart, n.custom.selectionEnd], search: n.search.value, qty: n.qty.value,
        results: [n.results.value, n.results.selectedIndex], seed: [n.seed.value, n.seed.selectedIndex, n.seed.options[0].value, n.seed.options[0].textContent],
        options: [...inv.querySelectorAll('select')].map((s) => [...s.options].map((o) => o.value)), details: n.details.open,
        tab: q('#sfTab-inventory').getAttribute('aria-selected'), equip: n.equip.textContent, reference: n.reference.textContent,
        stored: inv.querySelector(`.srd-inv-item[data-inventory-id="${ids.renamed}"] .srd-inv-item-title > strong`).textContent}; }"""


def test_live_switch_updates_bound_leaves_only_and_preserves_pending_state(sheet, data):
    page, char_id, rows = sheet()
    page.fill('#srdInvSearch', 'Lang')
    assert page.locator('#srdInvResults option').count() > 1
    page.locator('#srdInvResults').select_option(index=1)
    page.fill('#srdInvAddQty', '3')
    seed = page.locator('#srdInventory .srd-inv-seed select').first
    seed.select_option(index=1)
    page.locator(f'#srdInventory .srd-inv-attack[data-attack-key="{rows["dagger"]}"] details.srd-inv-provenance > summary').click()
    page.fill('#srdInvCustomName', 'Amboss der Ahnen')
    page.evaluate("() => { const input = document.getElementById('srdInvCustomName'); input.focus(); input.setSelectionRange(2, 7); }")
    before = page.evaluate(SNAPSHOT, rows)
    assert before['details'] is True and before['tab'] == 'true' and before['results'][1] == 1 and before['seed'][1] == 1
    requests = []
    page.on('request', lambda request: requests.append((request.method, request.url)))
    leather = _entry(data, LEATHER)
    for locale in ('en', 'de', 'en'):
        switch(page, locale)
        state = page.evaluate(SNAPSHOT, rows)
        assert state['same'] and state['focus'] == 'custom' and state['value'] == 'Amboss der Ahnen' and state['caret'] == [2, 7]
        for key in ('search', 'qty', 'results', 'options', 'details', 'tab', 'stored'):
            assert state[key] == before[key], key
        assert state['seed'][:3] == before['seed'][:3] and state['seed'][3] == ui(page, 'Bitte wählen', locale)
        assert state['equip'] == ui(page, 'Anlegen', locale)
        ref_name, _ = expected_name(LEATHER, leather['name'], locale)
        price, _ = expected_price(leather['costCp'], locale)
        assert state['reference'] == ui(page, 'Regelwerk: {name} · {price}', locale).replace('{name}', ref_name).replace('{price}', price)
        assert state['stored'] == 'Omas Lederwams'
    page.evaluate("() => document.getElementById('srdInvResults').focus()")
    for locale in ('de', 'en'):
        switch(page, locale)
        state = page.evaluate(SNAPSHOT, rows)
        assert state['same'] and state['focus'] == 'results' and state['results'] == before['results'] and state['options'] == before['options']
    assert all(method == 'GET' for method, _ in requests), requests
    assert all('/creator-display' in url or '/compendium' in url for _, url in requests), requests
    assert not [url for _, url in requests if f'/characters/{char_id}' in url or '/sheet' in url or '/progression' in url]


def test_cross_tab_switch_updates_the_open_inventory_without_reload(sheet):
    page, _char_id, rows = sheet()
    page.fill('#srdInvCustomName', 'Laterne der Oma')
    page.evaluate('() => { window.__marker = 1; window.__list = document.querySelector("#srdInventory .srd-inv-items"); }')
    other = sheet.context.new_page()
    other.goto(sheet.origin + '/static/js/ui-catalog.js')
    other.evaluate("() => { const v = JSON.parse(localStorage.getItem('vtt.display.v1')); v.contentLanguage = 'en';"
                   " localStorage.setItem('vtt.display.v1', JSON.stringify(v)); }")
    page.wait_for_function("() => SrdRulesDisplay.state() === 'ready'")
    page.wait_for_function(IDLE)
    assert page.evaluate('() => window.__marker === 1 && window.__list === document.querySelector("#srdInventory .srd-inv-items")')
    assert page.locator('#srdInvCustomName').input_value() == 'Laterne der Oma'
    assert page.locator('#srdInventory .srd-sheet-subtitle').first.inner_text() == ui(page, 'Inventar und Angriffe', 'en')
    leather = item(page, rows['leather'])
    assert leather.locator('.srd-inv-item-controls .srd-inv-btn').first.inner_text() == ui(page, 'Anlegen', 'en')
    assert leather.locator('.srd-inv-reference bdi').first.get_attribute('lang') in ('en', 'de')


def test_fixed_known_errors_follow_the_rules_language_and_server_text_stays_literal(sheet):
    page, _char_id, _rows = sheet()
    status = page.locator('#srdInvStatus')
    save = page.locator('#srdInventory .srd-inv-coins > button')

    def fail(code, message):
        page.route('**/inventory/coins', lambda route: route.fulfill(status=409, json={'error': code, 'message': message})
                   if route.request.method == 'PUT' else route.continue_(), times=1)
        save.click()

    fail('not_enough_coins', 'Serverseitig: zu wenig Münzen')
    page.wait_for_function("() => document.querySelector('#srdInvStatus [data-inv-error=\"not_enough_coins\"]')")
    for locale in ('de', 'en', 'de'):
        if page.evaluate('() => VTTI18n.module().locale()') != locale:
            switch(page, locale)
        assert status.inner_text() == ui(page, 'Du hast nicht genug Münzen dafür.', locale)
        assert 'Serverseitig' not in status.inner_text()
    fail('version_conflict', 'Version 7 != 8')
    page.wait_for_function("() => document.querySelector('#srdInvStatus [data-inv-error=\"version_conflict\"]')")
    assert status.inner_text() == ui(page, 'Der Eintrag wurde inzwischen geändert. Bitte neu laden.', 'de')
    for message in ('Zustand ungültig: bitte prüfen', 'Server state is invalid'):
        fail('fv01_unknown_inventory_code', message)
        page.wait_for_function("(m) => document.querySelector('#srdInvStatus [data-inv-server-message]')?.textContent === m", arg=message)
        server = page.locator('#srdInvStatus [data-inv-server-message]')
        assert server.get_attribute('lang') is None
        assert status.inner_text() == message
        switch(page, 'en')
        assert status.inner_text() == f"{ui(page, 'Die Änderung ist fehlgeschlagen.', 'en')} {message}"
        assert server.text_content() == message and server.get_attribute('lang') is None
        switch(page, 'de')
        assert status.inner_text() == message


HOLD_PATCH = """() => { const original = window.fetch.bind(window); window.__held = []; window.__patches = [];
    window.fetch = (url, options = {}) => { if (String(options.method || 'GET').toUpperCase() !== 'PATCH') return original(url, options);
        window.__patches.push({url: String(url), body: options.body ?? null});
        return new Promise((resolve) => window.__held.push(resolve)).then(() => original(url, options)); }; }"""


def test_a_held_pre_switch_patch_completes_once_and_the_switch_initiates_no_write(sheet):
    page, char_id, rows = sheet()
    page.evaluate(HOLD_PATCH)
    requests = []
    page.on('request', lambda request: requests.append((request.method, request.url)))
    page.evaluate("""(id) => { const input = document.querySelector(`#srdInventory .srd-inv-item[data-inventory-id="${id}"] .srd-inv-qty`);
        input.value = '2'; input.dispatchEvent(new Event('change', {bubbles: true})); }""", rows['dagger'])
    page.wait_for_function('() => window.__held.length === 1')
    switch(page, 'en')
    during = list(requests)
    assert all(method == 'GET' for method, _ in during), during
    assert all('/creator-display' in url or '/compendium' in url for _, url in during), during
    assert not [url for _, url in during if f'/characters/{char_id}' in url or '/sheet' in url or '/progression' in url]
    # Nothing was redrawn by the switch; the held write's own completion is the first redraw.
    assert page.evaluate("() => { window.__oldList = document.querySelector('#srdInventory .srd-inv-items'); return window.__patches.length; }") == 1
    page.evaluate("() => { window.__held.splice(0).forEach((go) => go()); }")
    page.wait_for_function("() => document.querySelector('#srdInventory .srd-inv-items') !== window.__oldList")
    assert item(page, rows['dagger']).locator('.srd-inv-qty').input_value() == '2'
    patches = page.evaluate('() => window.__patches')
    assert len(patches) == 1 and patches[0]['url'].endswith(f'/inventory/{rows["dagger"]}')
    assert json.loads(patches[0]['body']) == {'quantity': 2}
    assert [method for method, _ in requests if method != 'GET'] == ['PATCH']
    # The normal mutation redraw is unchanged and renders in the then-current rules language.
    assert item(page, rows['leather']).locator('.srd-inv-item-controls .srd-inv-btn').first.inner_text() == ui(page, 'Anlegen', 'en')
    assert item(page, rows['renamed']).locator('.srd-inv-item-title > strong').inner_text() == 'Omas Lederwams'
