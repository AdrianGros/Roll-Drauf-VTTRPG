"""Prototype journeys: usable phone routes, long user text and bounded native editor controls."""
import json

import pytest
from flask_jwt_extended import create_access_token, get_csrf_token
from playwright.sync_api import expect, sync_playwright

from tests.test_personal_actions_browser import action_site  # noqa: F401
from vtt.extensions import db
from vtt.models import User


def navigation(page):
    nav = page.locator('.book-dashboard-ribbon:visible, .vtt-map-nav:visible')
    expect(nav).to_have_count(1)
    return nav


def within_viewport(page, locator):
    rect = locator.bounding_box()
    assert rect and rect['width'] > 0
    assert rect['x'] >= -1 and rect['x'] + rect['width'] <= page.viewport_size['width'] + 1


def reachable_header(page):
    nav = navigation(page)
    assert page.evaluate('() => document.documentElement.scrollWidth <= innerWidth + 2')
    controls = nav.locator(':scope > a:visible, :scope > button:visible, :scope > details > summary:visible, .vtt-nav-reference a:visible')
    assert controls.count() >= 7
    for index in range(controls.count()):
        within_viewport(page, controls.nth(index))
    within_viewport(page, page.locator('#vttDisplayOpen:visible'))
    within_viewport(page, page.locator('.vtt-account-profile:visible'))
    within_viewport(page, page.locator('.vtt-account-action:visible'))
    group = nav.locator('.vtt-nav-play')
    group.locator('summary').click()
    for link in group.locator('a').all():
        within_viewport(page, link)
    assert page.evaluate('() => document.documentElement.scrollWidth <= innerWidth + 2')
    group.locator('summary').press('Escape')
    expect(group).not_to_have_attribute('open', '')
    expect(group.locator('summary')).to_be_focused()


def settings(page, theme):
    page.locator('#vttDisplayOpen').click()
    page.locator('#vttDisplay-theme').select_option(theme)
    page.locator('#vttDisplayApply').click()


@pytest.mark.parametrize('engine,language,theme', [('chromium', 'de', 'night'), ('firefox', 'en', 'paper')])
def test_document_navigation_uses_the_existing_palette(action_site, engine, language, theme):  # noqa: F811
    _app, origin, info = action_site
    with sync_playwright() as playwright:
        browser = getattr(playwright, engine).launch(headless=True, **({'args': ['--no-sandbox']} if engine == 'chromium' else {}))
        context = browser.new_context(viewport={'width': 390, 'height': 1000}, reduced_motion='reduce')
        context.add_cookies([{'name': 'access_token_cookie', 'value': info['dm_auth'], 'url': origin, 'httpOnly': True}])
        context.add_init_script('localStorage.setItem("vtt.display.v1",' + json.dumps(json.dumps({'language': language, 'theme': theme})) + ')')
        page = context.new_page(); page.set_default_timeout(30000)
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        for path, ready in [('/conversations', '#conversationTitle'), ('/atlas', '#atlasNewTitle')]:
            page.goto(origin + path); expect(page.locator(ready)).to_be_visible()
            reachable_header(page)
            idle = navigation(page).locator(':scope > a:not(.is-active)').first
            expect(idle).to_have_css('color', page.locator('body').evaluate('(n)=>getComputedStyle(n).color'))
            expect(idle).to_have_css('border-top-style', 'solid')
            assert idle.evaluate('(n)=>getComputedStyle(n).backgroundColor') != 'rgba(0, 0, 0, 0)'
            if path == '/atlas' and theme == 'night':
                expect(page.locator('#atlasCreate')).to_have_css('color', 'rgb(248, 244, 233)')
        assert not errors, errors
        browser.close()


@pytest.mark.parametrize('engine,width,language,theme', [('chromium', 390, 'de', 'night'), ('firefox', 390, 'en', 'paper'), ('chromium', 1440, 'en', 'night')])
def test_phone_navigation_populated_pages_history_and_native_editor_choice(action_site, tmp_path, engine, width, language, theme):  # noqa: F811
    app, origin, info = action_site
    with app.app_context():
        app.config.update(LOCAL_STORAGE_PATH=str(tmp_path / 'storage'), STORAGE_PROVIDER='local')
        owner = User.query.filter_by(username='action-dm').one()
        owner.storage_quota_gb = 1
        player = db.session.get(User, info['player_id'])
        player.username = 'Spieler_' + 'Ungetrennt' * 6
        db.session.commit()
        # This shared fixture normally disables CSRF. Exercise the real cookie pair: the editor
        # deliberately treats a static URL without the CSRF cookie as an anonymous preview.
        app.config['JWT_COOKIE_CSRF_PROTECT'] = True
        token = create_access_token(identity=str(owner.id))
        csrf = get_csrf_token(token)
    with sync_playwright() as playwright:
        browser = getattr(playwright, engine).launch(headless=True, **({'args': ['--no-sandbox']} if engine == 'chromium' else {}))
        context = browser.new_context(viewport={'width': width, 'height': 1000}, reduced_motion='reduce')
        context.add_cookies([{'name': 'access_token_cookie', 'value': token, 'url': origin, 'httpOnly': True},
                            {'name': 'csrf_access_token', 'value': csrf, 'url': origin}])
        context.add_init_script('if(!localStorage.getItem("vtt.display.v1"))localStorage.setItem("vtt.display.v1",' + json.dumps(json.dumps({'language': language, 'theme': theme})) + ')')
        page = context.new_page(); page.set_default_timeout(30000)
        errors, navigations = [], []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.on('framenavigated', lambda frame: navigations.append(frame.url) if frame == page.main_frame else None)
        page.goto(origin + '/dashboard')
        expect(page.locator('.vtt-account-name:visible')).to_have_text('action-dm')
        reachable_header(page)
        expect(page.locator('.book-dashboard-topbar:visible')).to_have_css('background-color', 'rgba(0, 0, 0, 0)')

        group = navigation(page).locator('.vtt-nav-play'); group.locator('summary').click()
        group.locator('a[href="/campaigns"]').click()
        page.get_by_test_id('campaign-ledger-item').locator('button[data-dashboard-detail]').first.click()
        page.locator(f'[data-campaign-member="{info["player_id"]}"] [data-member-chat]').click()
        expect(page.locator('#privateMessage')).to_be_visible()
        reachable_header(page)
        within_viewport(page, page.locator('#conversationTitle'))
        literal = 'Meine Nachricht_' + 'Ungetrennt' * 20
        page.locator('#privateMessage').fill(literal)
        settings(page, theme)
        expect(page.locator('#privateMessage')).to_have_value(literal)
        page.locator('#privateSend').click()
        expect(page.locator('#conversationHistory p')).to_have_text([literal])
        within_viewport(page, page.locator('#conversationHistory'))

        navigation(page).locator('a[href="/atlas"]').click()
        title = 'Atlas_' + 'Ungetrennt' * 7
        page.locator('#atlasNewTitle').fill(title); page.locator('#atlasCreate').click()
        expect(page.locator('#atlasTitle')).to_have_value(title)
        expect(page.locator('#atlasRoot h1')).to_have_text(title)
        reachable_header(page)
        within_viewport(page, page.locator('#atlasRoot h1'))
        assert page.evaluate('() => document.documentElement.scrollWidth <= innerWidth + 2')
        panel = page.locator('.atlas-panel').first
        # Existing Atlas uses the approved night soft surface and its established paper card.
        expect(panel).to_have_css('background-color', 'rgb(41, 37, 50)' if theme == 'night' else 'rgb(244, 234, 214)')
        summary = 'Eine unveränderte Weltbeschreibung'
        page.locator('#atlasSummary').fill(summary); settings(page, theme)
        expect(page.locator('#atlasSummary')).to_have_value(summary)
        page.locator('#atlasSave').click()
        expect(page.locator('#atlasAuthorStatus')).to_have_text('Gespeichert.' if language == 'de' else 'Saved.')
        page.reload(); expect(page.locator('#atlasSummary')).to_have_value(summary)

        navigation(page).locator('a[href="/mapmaker"]').click()
        expect(page.locator('#app')).to_have_attribute('data-state', 'ready', timeout=60000)
        if page.locator('#newDialog').is_visible():
            page.locator('#newCancel' if page.locator('#newCancel').is_visible() else '#newEmpty').click()
        reachable_header(page)
        stage = page.locator('#mapCanvas').bounding_box()
        header = page.locator('.mm-global-nav').bounding_box()
        assert stage and header and stage['height'] > 100
        assert stage['y'] >= header['y'] + header['height'] - 1
        controls_bottom = page.locator('.mm-global-nav').evaluate('(n)=>Math.max(...[...n.children].filter(e=>e.getClientRects().length).map(e=>e.getBoundingClientRect().bottom))')
        assert stage['y'] >= controls_bottom - 1
        within_viewport(page, page.locator('#mapCanvas'))
        page.locator('[data-tool="label"]').click(); page.locator('#tab-tool').click()
        select = page.locator('#placeSymbol')
        expect(select).to_be_visible()
        choices = select.locator('option').evaluate_all('(nodes) => nodes.filter(n=>!n.disabled).map(n=>({value:n.value,text:n.textContent}))')
        assert len(choices) > 1
        longest = max(choices, key=lambda row: len(row['text']))
        before = page.locator('#mapCanvas').bounding_box()
        select.select_option(longest['value']); expect(select).to_have_value(longest['value'])
        within_viewport(page, select)
        select.press('Alt+ArrowDown'); select.press('Escape')
        assert page.evaluate('() => document.documentElement.scrollWidth <= innerWidth + 2')
        assert page.locator('#mapCanvas').bounding_box() == before
        page.locator('#tab-tool').click()
        navigation(page).locator('a[href="/atlas"]').click()
        expect(page.locator('#atlasNewTitle')).to_be_visible()
        page.go_back(); expect(page.locator('#app')).to_have_attribute('data-state', 'ready', timeout=60000)
        if page.locator('#newDialog').is_visible():
            page.locator('#newCancel' if page.locator('#newCancel').is_visible() else '#newEmpty').click()
        page.go_forward(); expect(page.locator('#atlasNewTitle')).to_be_visible()
        assert not any('/login.html' in url for url in navigations)
        assert not errors, errors
        browser.close()
