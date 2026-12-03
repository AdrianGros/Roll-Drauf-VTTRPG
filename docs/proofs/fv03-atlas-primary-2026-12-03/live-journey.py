"""Normal role navigation for the document-ribbon style follow-up; no server writes."""
import json
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from tests.test_fv03_prototype_navigation_browser import navigation, reachable_header

ROOT = Path(os.environ['PROOF_ROOT'])
ORIGIN = 'https://vtt.roll-drauf.de'
fixture = json.loads((ROOT / 'private-live-credentials.json').read_text())
proof = {'status': 'running', 'journeys': [], 'real_oauth_tested': False}


def save():
    (ROOT / 'live.json').write_text(json.dumps(proof, indent=2) + '\n')


save()
with sync_playwright() as playwright:
    for engine, role, width, language, theme in [('chromium', 'dm', 1440, 'de', 'night'), ('firefox', 'player', 390, 'en', 'paper')]:
        browser = getattr(playwright, engine).launch(headless=True, **({'args': ['--no-sandbox']} if engine == 'chromium' else {}))
        context = browser.new_context(viewport={'width': width, 'height': 1000}, reduced_motion='reduce')
        prefs = {'language': language, 'theme': theme, 'contentLanguage': 'auto'}
        context.add_init_script('localStorage.setItem("vtt.display.v1",' + json.dumps(json.dumps(prefs)) + ')')
        auth = fixture['users'][role]
        context.add_cookies([{'name': 'access_token_cookie', 'value': auth['token'], 'url': ORIGIN, 'httpOnly': True, 'secure': True},
                            {'name': 'csrf_access_token', 'value': auth['csrf'], 'url': ORIGIN, 'secure': True}])
        page = context.new_page(); page.set_default_timeout(30000)
        errors, writes = [], []
        page.on('pageerror', lambda error, errors=errors: errors.append(type(error).__name__))
        page.on('request', lambda request, writes=writes: writes.append(request.method) if request.method not in ('GET', 'HEAD', 'OPTIONS') else None)
        try:
            page.goto(ORIGIN + '/dashboard')
            expect(page.locator('.vtt-account-name:visible')).to_have_text(auth['username'])
            reachable_header(page)
            for path, ready in [('/conversations', '#conversationTitle'), ('/atlas', '#atlasNewTitle')]:
                navigation(page).locator(f'a[href="{path}"]').click()
                expect(page.locator(ready)).to_be_visible(); reachable_header(page)
                idle = navigation(page).locator(':scope > a:not(.is-active)').first
                expect(idle).to_have_css('color', page.locator('body').evaluate('(n)=>getComputedStyle(n).color'))
                expect(idle).to_have_css('border-top-style', 'solid')
                assert idle.evaluate('(n)=>getComputedStyle(n).backgroundColor') != 'rgba(0, 0, 0, 0)'
                if path == '/atlas' and theme == 'night':
                    expect(page.locator('#atlasCreate')).to_have_css('color', 'rgb(248, 244, 233)')
                page.screenshot(path=str(ROOT / f'{path[1:]}-{engine}-{width}-{theme}.png'))
            page.go_back(); expect(page.locator('#conversationTitle')).to_be_visible()
            page.go_forward(); expect(page.locator('#atlasNewTitle')).to_be_visible()
            page.reload(); expect(page.locator('#atlasNewTitle')).to_be_visible(); reachable_header(page)
            assert not writes and not errors
            proof['journeys'].append({'role': role, 'engine': engine, 'width': width, 'language': language, 'theme': theme,
                                      'normal_dashboard_conversations_atlas_history_reload': True,
                                      'one_header_all_routes_and_group_links_within_viewport': True,
                                      'document_controls_use_existing_palette_and_borders': True,
                                      'server_writes': writes, 'browser_errors': errors})
            save()
        except Exception as error:
            proof.update(status='failed', error_type=type(error).__name__); save()
            page.screenshot(path=str(ROOT / f'failure-{engine}.png'))
            raise
        finally:
            context.close(); browser.close()
proof['status'] = 'pass'; save()
