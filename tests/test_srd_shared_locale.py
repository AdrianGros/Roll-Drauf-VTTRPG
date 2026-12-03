"""Selected shared-sheet presentation stays token-scoped, literal for user text and read-only."""
import json

import pytest

from tests import test_srd_creator_api as creator
from tests import test_srd_sheet as sheet_fixtures

app = creator.app
client = creator.client
data = creator.data
site = sheet_fixtures.site
BASE = '/api/srd-creator'
DAGGER = 'equipment.coins-and-weapons.weapons-simple-melee.dolch'


def _shared(client, data, name='Waffe'):  # noqa: F811
    char = creator.finalized(client, data, name=name)
    url = f'{BASE}/characters/{char["id"]}'
    assert client.post(url + '/inventory', json={'itemId': DAGGER, 'quantity': 1}).status_code == 200
    assert client.post(url + '/inventory', json={'custom': {'name': 'Waffe', 'weightKg': 0, 'quantity': 1}}).status_code == 200
    token = client.put(url + '/sharing', json={'enabled': True}).get_json()['token']
    return char, token


def test_shared_presentation_contains_only_selected_canonical_names_and_needed_terms(client, data):  # noqa: F811
    from vtt.rules_content.creator_locale import load_creator_display
    char, token = _shared(client, data)
    response = client.application.test_client().get(f'{BASE}/shared/{token}')
    assert response.status_code == 200 and response.headers['Cache-Control'] == 'no-store'
    body = response.get_json(); display = body['display']
    assert set(display) == {'schemaVersion', 'canonicalHash', 'locale', 'names', 'terms'}
    assert display['canonicalHash'] == load_creator_display()['canonicalHash']
    slots = {'species', 'background'} | {f'class:{i}' for i in range(len(body['classes']))}
    slots |= {f'spell:{i}' for i in range(len(body['spells']))} | {f'feat:{i}' for i in range(len(body['feats']))} | {'equipment:0'}
    assert set(display['names']) <= slots
    assert display['names']['class:0']['en'] == 'Wizard'
    assert display['names']['equipment:0'] == {'de': 'Dolch', 'en': 'Dagger'}
    assert 'equipment:1' not in display['names']
    assert [row['name'] for row in body['equipment']] == ['Dolch', 'Waffe']
    assert all(set(row) == {'name', 'quantity', 'equipped'} for row in body['equipment'])
    assert body['name'] == 'Waffe'
    assert all(key.startswith(('abilities:', 'skills:', 'coins:')) for key in display['terms'])
    flat = json.dumps(body)
    for private in [token, 'Fand eine Eule.', 'srd_owner', 'sourceHashes', 'speciesOptionDescriptions', 'user_id', 'campaign_id', 'backstory']:
        assert private not in flat
    assert '"id"' not in json.dumps(display)
    fighter = load_creator_display()['names'][next(row['id'] for row in data['classes'] if row['classKey'] == 'fighter')]['name']
    assert fighter not in json.dumps(display['names'])
    assert client.get(f'{BASE}/characters/{char["id"]}/sharing').get_json()['token'] == token


def test_shared_view_survives_unavailable_overlay_without_changing_numbers(client, data, monkeypatch):  # noqa: F811
    from vtt.rules_content import creator_locale
    _char, token = _shared(client, data)
    anonymous = client.application.test_client()
    before = anonymous.get(f'{BASE}/shared/{token}').get_json()

    def unavailable():
        raise creator_locale.DisplayUnavailable('source pin mismatch')

    monkeypatch.setattr(creator_locale, 'load_creator_display', unavailable)
    response = anonymous.get(f'{BASE}/shared/{token}')
    assert response.status_code == 200
    after = response.get_json()
    assert {k: v for k, v in after.items() if k != 'display'} == {k: v for k, v in before.items() if k != 'display'}
    assert after['display']['names']['class:0'] == {'de': 'Magier', 'en': None}
    assert all(row['en'] is None for row in after['display']['terms'].values())


def test_shared_unknown_identity_stays_literal_and_revocation_exposes_no_display(client, data):  # noqa: F811
    from sqlalchemy.orm.attributes import flag_modified
    from vtt.extensions import db
    from vtt.models import Character
    char, token = _shared(client, data)
    stored = db.session.get(Character, char['id'])
    stored.race = 'Meine eigene Spezies'
    stored.character_data['srd']['state']['species'] = {'id': 'private-origin-do-not-expose'}
    flag_modified(stored, 'character_data'); db.session.commit()
    anonymous = client.application.test_client()
    body = anonymous.get(f'{BASE}/shared/{token}').get_json()
    assert body['species'] == 'Meine eigene Spezies' and 'species' not in body['display']['names']
    assert 'private-origin-do-not-expose' not in json.dumps(body)
    assert anonymous.get(f'{BASE}/shared/{char["id"]}-invalid-secret').status_code == 404
    client.put(f'{BASE}/characters/{char["id"]}/sharing', json={'enabled': False})
    denied = anonymous.get(f'{BASE}/shared/{token}')
    assert denied.status_code == 404 and 'display' not in denied.get_json()


@pytest.mark.parametrize('engine', ['chromium', 'firefox'])
def test_anonymous_reader_switches_rules_language_without_translating_user_text_or_writing(site, data, engine):  # noqa: F811
    from playwright.sync_api import expect, sync_playwright
    _app, origin, _info = site
    # Seed through the served app, rather than the separate API-test app fixture.
    client = creator._client(_app, 'shared-link-owner')
    literal_name = 'Waffe_' + 'LangerName' * 6
    char, token = _shared(client, data, name=literal_name)
    with sync_playwright() as playwright:
        browser = getattr(playwright, engine).launch(headless=True, **({'args': ['--no-sandbox']} if engine == 'chromium' else {}))
        context = browser.new_context(viewport={'width': 390, 'height': 900}, reduced_motion='reduce')
        context.add_init_script('localStorage.setItem("vtt.display.v1", JSON.stringify({language:"en",contentLanguage:"de",theme:"paper"}))')
        page = context.new_page(); page.set_default_timeout(30000)
        errors, requests = [], []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.on('console', lambda message: print('Shared browser console:', message.text) if message.type == 'error' else None)
        page.on('request', lambda request: requests.append((request.method, request.url)))
        page.goto(origin + '/shared-sheet#' + token)
        expect(page.locator('#ssSheet')).to_be_visible()
        expect(page.locator('#ssIdentity')).to_contain_text('Magier')
        expect(page.get_by_role('heading', level=1)).to_have_text(literal_name)
        def contained():
            assert page.evaluate('() => document.documentElement.scrollWidth <= innerWidth + 1')
            assert page.evaluate('() => {const r=document.getElementById("vttDisplayOpen").getBoundingClientRect();return r.left>=0 && r.right<=innerWidth;}')
            assert page.locator('.ss-section').first.bounding_box()['y'] < page.viewport_size['height'] * 0.7
        contained()
        page.evaluate('() => {window.__sharedRoot = document.getElementById("ssSheet");window.__sharedHash=location.hash;}')
        page.locator('#vttDisplayOpen').click()
        page.locator('#vttDisplay-contentLanguage').select_option('en')
        page.locator('#vttDisplayApply').click()
        expect(page.locator('#ssIdentity')).to_contain_text('Wizard')
        expect(page.locator('html')).to_have_attribute('lang', 'en')
        expect(page.locator('#ssMain')).to_have_attribute('lang', 'en')
        expect(page.get_by_role('heading', level=1)).to_have_text(literal_name)
        contained()
        gear = page.locator('.ss-section').filter(has=page.get_by_role('heading', name='Equipment', exact=True))
        expect(gear).to_contain_text('Dolch'); expect(gear).to_contain_text('Dagger')
        expect(gear.locator('bdi').filter(has_text='Waffe')).to_have_count(1)
        assert gear.locator('bdi').filter(has_text='Waffe').get_attribute('lang') is None
        assert page.evaluate('() => window.__sharedRoot === document.getElementById("ssSheet") && window.__sharedHash === location.hash')
        assert all(method == 'GET' for method, _url in requests)
        assert not any('/creator-data' in url or '/creator-display' in url for _method, url in requests)
        assert client.get(f'{BASE}/characters/{char["id"]}/sharing').get_json()['token'] == token
        assert not errors, errors
        browser.close()
