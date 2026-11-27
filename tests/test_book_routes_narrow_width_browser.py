"""FV03: book pages fit a phone screen without horizontal scrolling.

On 27 November the character archive (German), the login, register and signup pages were 2-128 px
wider than a 320-390 px screen: grid and flex frames grew to their widest unbreakable content.
"""
import json

import pytest

from tests.test_srd_sheet import site  # noqa: F401


@pytest.mark.parametrize('engine,width,language,theme', [
    ('chromium', 320, 'de', 'paper'), ('firefox', 360, 'de', 'night'), ('chromium', 390, 'en', 'night')])
def test_book_routes_fit_a_phone_screen(site, engine, width, language, theme):  # noqa: F811
    from playwright.sync_api import sync_playwright
    from tests.test_srd_creator_api import wizard_state
    from vtt.extensions import db
    from vtt.models import Character
    from vtt.rules_content.creator_drafts import character_values
    from vtt.rules_content.creator_rules import evaluate, load_creator_data

    app, origin, info = site
    data = load_creator_data()
    with app.app_context():
        state = wizard_state(data, 'Borin Steinfaust mit einem sehr langen Beinamen aus dem Norden')
        character = Character(user_id=info['user_id'], **character_values(
            data, state, evaluate(data, state), draft_id=1, finalized_at='2026-11-20T10:00:00Z'))
        db.session.add(character)
        db.session.commit()
        character_id = character.id
    widths = {}
    with sync_playwright() as p:
        browser = getattr(p, engine).launch(headless=True, **({'args': ['--no-sandbox']} if engine == 'chromium' else {}))
        for signed_in, paths in [(True, ['/dashboard', '/characters', '/campaigns', f'/character-sheet?id={character_id}']),
                                 (False, ['/login', '/register', '/signup'])]:
            context = browser.new_context(viewport={'width': width, 'height': 900}, reduced_motion='reduce')
            if signed_in:
                context.add_cookies([{'name': 'access_token_cookie', 'value': info['token'], 'url': origin, 'httpOnly': True}])
            prefs = {'schema': 1, 'theme': theme, 'language': language, 'accent': 'default'}
            context.add_init_script(f"localStorage.setItem('vtt.display.v1', {json.dumps(json.dumps(prefs))});")
            page = context.new_page()
            page.set_default_timeout(30000)
            for path in paths:
                page.goto(origin + path)
                page.wait_for_load_state('networkidle')
                page.wait_for_timeout(800)
                widths[path.split('?')[0]] = page.evaluate('document.documentElement.scrollWidth')
            context.close()
        browser.close()
    assert {path: w for path, w in widths.items() if w > width} == {}, widths
