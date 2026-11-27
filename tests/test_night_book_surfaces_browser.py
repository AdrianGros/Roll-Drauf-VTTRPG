"""Night palette reaches the book itself, not only menus (owner, 27 November 2026).

Phones flatten the book onto #book; in night it kept its parchment page edges, a purple/gold spine and
a tan right edge. The login's Discord card, the register/signup notes and password rules, the calendar
days, the character sheet's identity cards and the account box's profile button also stayed parchment.
"""
import json

import pytest

from tests.test_srd_sheet import site  # noqa: F401

PROBE = r'''
(selectors) => {
  const parse = c => (c.match(/[\d.]+/g) || []).map(Number);
  const light = c => { const v = parse(c); return v.length >= 3 && (v[3] ?? 1) > 0.3 && 0.3 * v[0] + 0.59 * v[1] + 0.11 * v[2] > 140; };
  const found = {};
  for (const [selector, pseudo] of selectors) {
    const element = document.querySelector(selector);
    if (!element) continue;
    const style = getComputedStyle(element, pseudo);
    const colors = [style.backgroundColor, ...(style.backgroundImage.match(/rgba?\([^)]*\)/g) || [])];
    found[selector + (pseudo || '')] = colors.filter(light);
  }
  return found;
}
'''
BOOK = [['#book', None], ['#book', '::before'], ['#book', '::after'], ['.vtt-account-profile', None]]
PAGES = {'/characters': BOOK, '/campaigns': BOOK + [['.sc-day:not(.is-selected):not(.is-outside)', None]],
         '/login': BOOK + [['.login-discord-community', None]],
         '/signup': BOOK + [['.book-page-note', None], ['.book-password-item', None]]}


@pytest.mark.parametrize('engine', ['chromium', 'firefox'])
def test_night_book_frame_and_surfaces_carry_no_parchment(site, engine):  # noqa: F811
    from playwright.sync_api import sync_playwright
    _, origin, info = site
    light = {}
    with sync_playwright() as p:
        browser = getattr(p, engine).launch(headless=True, **({'args': ['--no-sandbox']} if engine == 'chromium' else {}))
        for path, selectors in PAGES.items():
            context = browser.new_context(viewport={'width': 390, 'height': 900}, reduced_motion='reduce')
            if path in ('/characters', '/campaigns'):
                context.add_cookies([{'name': 'access_token_cookie', 'value': info['token'], 'url': origin, 'httpOnly': True}])
            prefs = {'schema': 1, 'theme': 'night', 'language': 'de', 'accent': 'default'}
            context.add_init_script(f"localStorage.setItem('vtt.display.v1', {json.dumps(json.dumps(prefs))});")
            page = context.new_page()
            page.set_default_timeout(30000)
            page.goto(origin + path)
            page.wait_for_load_state('networkidle')
            page.wait_for_timeout(800)
            found = page.evaluate(PROBE, selectors)
            assert '#book' in found, f'{path}: flattened book not found'
            light.update({f'{path} {key}': colors for key, colors in found.items() if colors})
            context.close()
        browser.close()
    assert light == {}, light
