"""Normal owner navigation and anonymous sharing acceptance; secrets stay in the private manifest."""
import json
import os
import re
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(os.environ['PROOF_ROOT'])
ORIGIN = 'https://vtt.roll-drauf.de'
FIXTURE = json.loads((ROOT / 'private-live-credentials.json').read_text())
PROOF = {'status': 'running', 'journeys': [], 'real_oauth_tested': False}
expect.set_options(timeout=30000)


def save():
    (ROOT / 'live.json').write_text(json.dumps(PROOF, indent=2) + '\n')


def settings(page, locale):
    page.locator('#vttDisplayOpen').click()
    page.locator('#vttDisplay-contentLanguage').select_option(locale)
    page.locator('#vttDisplayApply').click()
    expect(page.locator('#ssMain' if page.locator('#ssMain').count() else '[data-rules-locale-scope]').first).to_have_attribute('lang', locale)


def ui(page, source):
    return page.evaluate('(source) => VTTI18n.module().literal(source)', source)


def characters(page):
    nav = page.locator('.book-dashboard-ribbon:visible .vtt-nav-play')
    nav.locator('summary').click()
    nav.locator('a[href="/characters"]').click()


def reader_contained(page):
    assert page.evaluate('() => document.documentElement.scrollWidth <= innerWidth + 1 && scrollX <= 1')
    assert page.evaluate('() => {const r=document.getElementById("vttDisplayOpen").getBoundingClientRect();return r.left>=0 && r.right<=innerWidth;}')
    assert page.locator('.ss-section').first.bounding_box()['y'] < page.viewport_size['height'] * 0.7


with sync_playwright() as playwright:
    for engine, role, width, site, theme in [('chromium', 'dm', 1440, 'de', 'night'), ('firefox', 'player', 390, 'en', 'paper')]:
        browser = getattr(playwright, engine).launch(headless=True, **({'args': ['--no-sandbox']} if engine == 'chromium' else {}))
        owner = browser.new_context(viewport={'width': width, 'height': 1000}, reduced_motion='reduce')
        prefs = {'language': site, 'contentLanguage': 'en', 'theme': theme, 'unit': 'm'}
        owner.add_init_script('if(!localStorage.getItem("vtt.display.v1"))localStorage.setItem("vtt.display.v1",' + json.dumps(json.dumps(prefs)) + ')')
        auth = FIXTURE['users'][role]
        owner.add_cookies([{'name': 'access_token_cookie', 'value': auth['token'], 'url': ORIGIN, 'httpOnly': True, 'secure': True},
                          {'name': 'csrf_access_token', 'value': auth['csrf'], 'url': ORIGIN, 'secure': True}])
        page = owner.new_page(); page.set_default_timeout(30000)
        errors = []
        page.on('pageerror', lambda error, errors=errors: errors.append(type(error).__name__))
        phase = 'dashboard navigation'
        reader = None
        try:
            page.goto(ORIGIN + '/dashboard')
            characters(page)
            if role == 'dm':
                phase = 'creator diagnostics'
                page.get_by_role('button', name='Held anlegen', exact=True).click()
                page.locator('#scNewGuided').click()
                expect(page.locator('#scBuilder')).to_be_visible()
                page.locator('#scSteps').get_by_role('button', name=re.compile('^' + re.escape(ui(page, 'Prüfung')))).click()
                finding = page.locator('.sc-finding[data-diagnostic-code="no-class"]').first
                expect(finding.locator('[data-diagnostic-lead]')).to_be_visible()
                detail = finding.locator('[data-diagnostic-detail]').inner_text()
                expect(finding.locator('[data-diagnostic-lead]')).to_contain_text('class')
                finding.locator('.sc-finding-fix').click()
                expect(page.locator('#scSteps [aria-current="step"]')).to_contain_text(ui(page, 'Klasse'))
                # The shared header replaces the creator's hidden legacy navigation.
                characters(page)
            phase = 'owner sheet and inventory'
            page.get_by_role('button', name='Bogen öffnen' if site == 'de' else 'Open sheet', exact=True).click()
            expect(page.locator('#sfTab-play')).to_be_visible()
            if page.locator('#charName').is_disabled():
                page.locator('#sheetLockBtn').click()
            page.wait_for_function('() => SrdRulesDisplay.state() === "ready"')
            provenance = page.locator('[data-provenance-key="armorClass"] > summary')
            expect(provenance).to_contain_text('Armor Class')
            totals = page.evaluate('() => [...document.querySelectorAll("[data-provenance-key] > summary")].map(n => n.textContent.split(": ").pop())')
            page.locator('#sfTab-inventory').click()
            attack = page.locator('.srd-inv-attack').filter(has=page.locator('.srd-inv-attack-head > strong', has_text='Dolch')).first
            expect(attack).to_contain_text('Piercing')
            expect(attack.locator('.srd-inv-property').filter(has_text='Thrown')).to_contain_text('(6/18 m)')
            expect(page.locator('.srd-inv-item').filter(has=page.locator('strong', has_text='Omas Lederwams'))).to_contain_text('3 Hühner')
            page.locator('#srdInvCustomName').fill('Waffe')
            writes = []
            page.on('request', lambda request, writes=writes: writes.append(request.method) if request.method not in ('GET', 'HEAD', 'OPTIONS') else None)
            settings(page, 'de')
            expect(attack).to_contain_text('Stich')
            expect(page.locator('#srdInvCustomName')).to_have_value('Waffe')
            settings(page, 'en')
            expect(attack).to_contain_text('Piercing')
            assert not writes
            assert page.evaluate('() => [...document.querySelectorAll("[data-provenance-key] > summary")].map(n => n.textContent.split(": ").pop())') == totals
            with page.expect_response(lambda response: response.request.method == 'POST' and response.url.endswith('/inventory')) as saved:
                page.get_by_role('button', name=ui(page, 'Eigenen anlegen'), exact=True).click()
            assert saved.value.status == 200
            page.reload(); page.locator('#sfTab-inventory').click()
            expect(page.locator('.srd-inv-item-title > strong', has_text='Waffe')).to_have_count(1)
            phase = 'share through owner management'
            if page.locator('#charName').is_disabled():
                page.locator('#sheetLockBtn').click()
            page.locator('#sfTab-manage').click()
            page.locator('#srdManageShareOn').click()
            share = page.locator('#srdManageShareUrl').input_value()
            assert share.startswith(ORIGIN + '/shared-sheet#')
            reader = browser.new_context(viewport={'width': width, 'height': 1000}, reduced_motion='reduce')
            reader.add_init_script('if(!localStorage.getItem("vtt.display.v1"))localStorage.setItem("vtt.display.v1",' + json.dumps(json.dumps(prefs)) + ')')
            anonymous = reader.new_page(); anonymous.set_default_timeout(30000)
            anonymous.on('pageerror', lambda error, errors=errors: errors.append(type(error).__name__))
            requests = []
            anonymous.on('request', lambda request, requests=requests: requests.append((request.method, request.url.split('?')[0])))
            phase = 'anonymous reader'
            anonymous.goto(share)
            expect(anonymous.locator('#ssSheet')).to_be_visible()
            reader_contained(anonymous)
            expect(anonymous.locator('#ssIdentity')).to_contain_text('Wizard')
            expect(anonymous.locator('h1')).to_have_text(auth['username'])
            expect(anonymous.locator('#ssSheet')).to_contain_text('Omas Lederwams')
            expect(anonymous.locator('#ssSheet')).to_contain_text('Dagger')
            assert '3 Hühner' not in anonymous.locator('#ssSheet').inner_text()
            assert 'Fand eine Eule.' not in anonymous.locator('#ssSheet').inner_text()
            anonymous.evaluate('() => window.__sharedRoot = document.getElementById("ssSheet")')
            settings(anonymous, 'de')
            expect(anonymous.locator('#ssIdentity')).to_contain_text('Magier')
            settings(anonymous, 'en')
            expect(anonymous.locator('#ssIdentity')).to_contain_text('Wizard')
            reader_contained(anonymous)
            assert anonymous.url == share
            assert anonymous.evaluate('() => window.__sharedRoot === document.getElementById("ssSheet")')
            assert all(method == 'GET' for method, _url in requests)
            assert not any('/creator-data' in url or '/creator-display' in url for _method, url in requests)
            anonymous.screenshot(path=str(ROOT / f'anonymous-{engine}-{width}-{theme}.png'))
            anonymous.reload(); expect(anonymous.locator('#ssIdentity')).to_contain_text('Wizard')
            phase = 'owner revocation'
            page.locator('#srdManageShareOff').click()
            page.locator('#srdManageShareConfirm').click()
            expect(page.locator('#srdManageShareOn')).to_be_visible()
            anonymous.reload(); expect(anonymous.locator('#ssSheet')).to_be_hidden()
            expect(anonymous.locator('#ssStatus')).to_be_visible()
            assert not errors
            PROOF['journeys'].append({'role': role, 'engine': engine, 'width': width, 'site_language': site, 'theme': theme,
                                      'normal_dashboard_characters_sheet_navigation': True, 'creator_diagnostic_and_correction': role == 'dm',
                                      'inventory_damage_property_terms_and_literal_values': True, 'single_click_save_and_reload': True,
                                      'provenance_totals_and_pending_input_preserved': True, 'language_switch_performs_no_write': True,
                                      'owner_share_anonymous_reader_and_revocation': True, 'reader_private_fields_absent': True,
                                      'reader_no_protected_catalog_fetch': True, 'reader_root_and_token_preserved': True, 'browser_errors': errors})
            PROOF['journeys'][-1]['long_name_header_and_sheet_within_viewport'] = True
            save()
        except Exception as error:
            PROOF.update(status='failed', phase=phase, error_type=type(error).__name__)
            page.screenshot(path=str(ROOT / f'failure-owner-{engine}.png'))
            if reader:
                anonymous.screenshot(path=str(ROOT / f'failure-reader-{engine}.png'))
            save()
            raise
        finally:
            if reader:
                reader.close()
            owner.close(); browser.close()
PROOF['status'] = 'pass'
save()
