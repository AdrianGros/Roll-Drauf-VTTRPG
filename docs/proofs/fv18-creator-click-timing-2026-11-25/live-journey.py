"""Live FV18 acceptance: a press during an autosave still selects the card and opens the rule text.

Normal navigation (dashboard -> Characters -> create) for a DM (Chromium 1440, DE) and a Player
(Firefox 390, EN site). The browser holds its own autosave PUT so the response lands between a
real pointerdown and pointerup, the timing that lost clicks live on 2026-11-24.
"""
import json
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

root = Path(os.environ['PROOF_ROOT'])
fixture = json.loads((root / 'private-live-credentials.json').read_text())
origin = 'https://vtt.roll-drauf.de'
DRAFTS = '**/api/srd-creator/drafts/*'
SETTLED = '() => !SrdCreator.app.dirty && !SrdCreator.app.saving'
proof = {'origin': origin, 'journeys': [], 'status': 'running'}
expect.set_options(timeout=30000)


def save():
    (root / 'live.json').write_text(json.dumps(proof, indent=2) + '\n')


def press_while_a_save_lands(page, target):
    held = []

    def hold(route):
        if route.request.method == 'PUT':
            held.append(route)
        else:
            route.continue_()

    page.route(DRAFTS, hold)
    page.locator('#scSpc-giant-ancestry').select_option('frost')
    page.wait_for_function('() => SrdCreator.app.saving')
    for _ in range(200):
        if held:
            break
        page.wait_for_timeout(50)
    assert len(held) == 1, 'autosave request was not held'
    target.scroll_into_view_if_needed()
    box = target.bounding_box()
    page.mouse.move(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
    page.mouse.down()
    held[0].continue_()
    page.wait_for_function('() => !SrdCreator.app.saving')
    page.wait_for_timeout(100)
    page.mouse.up()
    page.unroute(DRAFTS, hold)


with sync_playwright() as p:
    for engine, role, width, site_language in [('chromium', 'dm', 1440, 'de'), ('firefox', 'player', 390, 'en')]:
        browser = getattr(p, engine).launch(headless=True, **({'args': ['--no-sandbox']} if engine == 'chromium' else {}))
        context = browser.new_context(viewport={'width': width, 'height': 1000}, reduced_motion='reduce')
        prefs = {'language': site_language, 'contentLanguage': 'de', 'unit': 'm', 'theme': 'paper', 'accent': 'teal'}
        context.add_init_script("if(!localStorage.getItem('vtt.display.v1'))localStorage.setItem('vtt.display.v1',"
                                + json.dumps(json.dumps(prefs)) + ")")
        auth = fixture['users'][role]
        context.add_cookies([{'name': 'access_token_cookie', 'value': auth['token'], 'url': origin, 'httpOnly': True, 'secure': True},
                             {'name': 'csrf_access_token', 'value': auth['csrf'], 'url': origin, 'secure': True}])
        page = context.new_page()
        page.set_default_timeout(30000)
        errors = []
        page.on('pageerror', lambda error, sink=errors: sink.append(str(error)))
        journey = {'engine': engine, 'role': role, 'width': width, 'site_language': site_language, 'rules_language': 'de'}
        try:
            page.goto(origin + '/dashboard')
            group = page.locator('.book-dashboard-ribbon:visible .vtt-nav-play')
            group.locator('summary').click()
            group.locator('a[href="/characters"]').click()
            page.get_by_role('button', name='Held anlegen' if site_language == 'de' else 'Create character', exact=True).click()
            page.locator('#scNewGuided').click()
            page.get_by_role('button', name='Kämpfer', exact=False).first.click()
            page.wait_for_function(SETTLED)
            page.locator('#scSteps button').nth(1).click()
            page.wait_for_function(SETTLED)
            page.get_by_role('button', name='Goliath', exact=False).first.click()
            page.wait_for_function(SETTLED)
            page.locator('#scSpc-giant-ancestry').select_option('stone')
            page.wait_for_function(SETTLED)

            source = page.get_by_role('button', name='Spezies-Text lesen', exact=True)
            press_while_a_save_lands(page, source)
            expect(page.locator('#scDialog')).to_be_visible()
            expect(page.locator('#scDialogTitle')).to_have_text('Goliath')
            page.locator('#scDialogClose').click()
            page.wait_for_function(SETTLED)
            journey['rule_text_opened_during_save'] = True

            card = page.get_by_role('button', name='Drachenblütiger', exact=False).first
            press_while_a_save_lands(page, card)
            expect(page.get_by_role('button', name='Drachenblütiger', exact=False).first).to_have_attribute('aria-pressed', 'true')
            page.wait_for_function(SETTLED)
            draft = page.evaluate('() => ({id: SrdCreator.app.draft.id, version: SrdCreator.app.draft.version, '
                                  'species: SrdCreator.app.draft.state.species.id})')
            assert draft['species'] == 'character-origins.species.dragonborn'
            page.reload()
            page.wait_for_function('() => SrdCreator.app.draft && SrdCreator.app.draft.id === ' + json.dumps(draft['id']))
            assert page.evaluate('SrdCreator.app.draft.state.species.id') == draft['species'], 'selection not persisted'
            journey.update(card_selected_during_save=True, persisted_after_reload=True, draft_version=draft['version'])
            page.screenshot(path=str(root / f'creator-{engine}-{width}.png'), full_page=False)
            journey['browser_errors'] = errors
            assert not errors, errors
            journey['status'] = 'pass'
        except Exception as error:
            journey.update(status='fail', error=str(error)[:2000], browser_errors=errors)
            page.screenshot(path=str(root / f'failure-{engine}-{width}.png'), full_page=False)
            proof['journeys'].append(journey)
            proof['status'] = 'fail'
            save()
            raise
        finally:
            browser.close()
        proof['journeys'].append(journey)
        save()
proof['status'] = 'pass'
save()
print(json.dumps(proof))
