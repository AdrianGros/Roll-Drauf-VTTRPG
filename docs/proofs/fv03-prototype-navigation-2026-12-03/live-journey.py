"""Normal DM/Player navigation on the delivered site; only isolated QA worlds are written."""
import json
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from tests.test_fv03_prototype_navigation_browser import navigation, reachable_header, settings, within_viewport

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
        prefs = {'language': language, 'theme': theme, 'contentLanguage': 'auto', 'unit': 'm'}
        context.add_init_script('if(!localStorage.getItem("vtt.display.v1"))localStorage.setItem("vtt.display.v1",' + json.dumps(json.dumps(prefs)) + ')')
        auth = fixture['users'][role]
        context.add_cookies([{'name': 'access_token_cookie', 'value': auth['token'], 'url': ORIGIN, 'httpOnly': True, 'secure': True},
                            {'name': 'csrf_access_token', 'value': auth['csrf'], 'url': ORIGIN, 'secure': True}])
        page = context.new_page(); page.set_default_timeout(30000)
        page.on('dialog', lambda dialog: dialog.accept())
        errors, navigations = [], []
        page.on('pageerror', lambda error, errors=errors: errors.append(type(error).__name__))
        page.on('framenavigated', lambda frame, navigations=navigations, page=page: navigations.append(frame.url) if frame == page.main_frame else None)
        phase = 'dashboard'
        try:
            page.goto(ORIGIN + '/dashboard')
            expect(page.locator('.vtt-account-name:visible')).to_have_text(auth['username'])
            reachable_header(page)
            expect(page.locator('.book-dashboard-topbar:visible')).to_have_css('background-color', 'rgba(0, 0, 0, 0)')
            page.screenshot(path=str(ROOT / f'dashboard-{engine}-{width}-{theme}.png'))
            phase = 'conversations and history'
            navigation(page).locator('a[href="/conversations"]').click()
            expect(page.locator('#privateConversations h1')).to_be_visible()
            reachable_header(page); within_viewport(page, page.locator('#conversationTitle'))
            page.go_back(); expect(page).to_have_url(ORIGIN + '/dashboard')
            page.go_forward(); expect(page.locator('#privateConversations h1')).to_be_visible()
            page.screenshot(path=str(ROOT / f'conversations-{engine}-{width}-{theme}.png'))
            phase = 'own Atlas create/save/reload/delete'
            navigation(page).locator('a[href="/atlas"]').click()
            title = 'QA_FV03_' + 'Ungetrennt' * 7
            page.locator('#atlasNewTitle').fill(title); page.locator('#atlasCreate').click()
            expect(page.locator('#atlasTitle')).to_have_value(title)
            reachable_header(page); within_viewport(page, page.locator('#atlasRoot h1'))
            page.locator('#atlasSummary').fill('Meine QA-Welt bleibt unverändert')
            settings(page, theme)
            expect(page.locator('#atlasSummary')).to_have_value('Meine QA-Welt bleibt unverändert')
            page.locator('#atlasSave').click()
            expect(page.locator('#atlasAuthorStatus')).to_have_text('Gespeichert.' if language == 'de' else 'Saved.')
            page.reload(); expect(page.locator('#atlasSummary')).to_have_value('Meine QA-Welt bleibt unverändert')
            page.screenshot(path=str(ROOT / f'atlas-{engine}-{width}-{theme}.png'))
            page.locator('#atlasDelete').click(); expect(page.locator('#atlasNewTitle')).to_be_visible()
            phase = 'editor navigation and native choice'
            navigation(page).locator('a[href="/mapmaker"]').click()
            expect(page.locator('#app')).to_have_attribute('data-state', 'ready', timeout=60000)
            if page.locator('#newDialog').is_visible():
                page.locator('#newCancel' if page.locator('#newCancel').is_visible() else '#newEmpty').click()
            reachable_header(page)
            stage, header = page.locator('#mapCanvas').bounding_box(), page.locator('.mm-global-nav').bounding_box()
            assert stage and header and stage['height'] > 100 and stage['y'] >= header['y'] + header['height'] - 1
            controls_bottom = page.locator('.mm-global-nav').evaluate('(n)=>Math.max(...[...n.children].filter(e=>e.getClientRects().length).map(e=>e.getBoundingClientRect().bottom))')
            assert stage['y'] >= controls_bottom - 1
            within_viewport(page, page.locator('#mapCanvas'))
            page.locator('[data-tool="label"]').click(); page.locator('#tab-tool').click()
            select = page.locator('#placeSymbol'); expect(select).to_be_visible()
            choices = select.locator('option').evaluate_all('(nodes)=>nodes.filter(n=>!n.disabled).map(n=>({value:n.value,text:n.textContent}))')
            assert len(choices) > 1
            longest = max(choices, key=lambda row: len(row['text']))
            before = page.locator('#mapCanvas').bounding_box()
            select.select_option(longest['value']); expect(select).to_have_value(longest['value'])
            select.press('Alt+ArrowDown'); select.press('Escape')
            within_viewport(page, select)
            assert page.evaluate('() => document.documentElement.scrollWidth <= innerWidth + 2')
            assert page.locator('#mapCanvas').bounding_box() == before
            if width <= 760:
                page.locator('#tab-tool').click()
            page.screenshot(path=str(ROOT / f'editor-{engine}-{width}-{theme}.png'))
            navigation(page).locator('a[href="/atlas"]').click(); expect(page.locator('#atlasNewTitle')).to_be_visible()
            page.go_back(); expect(page.locator('#app')).to_have_attribute('data-state', 'ready', timeout=60000)
            if page.locator('#newDialog').is_visible():
                page.locator('#newCancel' if page.locator('#newCancel').is_visible() else '#newEmpty').click()
            page.go_forward(); expect(page.locator('#atlasNewTitle')).to_be_visible()
            assert not any('/login.html' in url for url in navigations)
            assert not errors
            proof['journeys'].append({'role': role, 'engine': engine, 'width': width, 'language': language, 'theme': theme,
                                      'normal_navigation_all_routes_and_expanded_group_reachable': True, 'one_header_no_document_overflow': True,
                                      'outer_book_topbar_transparent': True, 'normal_back_forward_no_login_detour': True,
                                      'own_long_title_Atlas_saved_reloaded_deleted': True, 'pending_Atlas_text_preserved_through_settings': True,
                                      'native_choice_text_length': len(longest['text']), 'native_choice_and_canvas_bounds_stable': True,
                                      'editor_below_header': True, 'conversation_live_scope': 'normal empty page; populated message roundtrip covered locally',
                                      'browser_errors': errors})
            save()
        except Exception as error:
            proof.update(status='failed', phase=phase, error_type=type(error).__name__); save()
            page.screenshot(path=str(ROOT / f'failure-{engine}-{width}.png'))
            raise
        finally:
            context.close(); browser.close()
proof['status'] = 'pass'; save()
