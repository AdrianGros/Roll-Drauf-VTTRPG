"""Live FV03 acceptance: book pages fit phone screens without horizontal scrolling.

For each browser/width/language/palette, the signed-in QA Player opens the dashboard, character archive
and campaigns; a signed-out visitor opens login, register and signup. Each page's
document width must not exceed the viewport. Before the fix, 320-390 px screens scrolled sideways on the
archive (German), login, register and signup. Desktop widths are checked for regressions.
"""
import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

root = Path(os.environ['PROOF_ROOT'])
fixture = json.loads((root / 'private-live-credentials.json').read_text())
origin = 'https://vtt.roll-drauf.de'
COMBOS = [('chromium', 320, 'de', 'paper'), ('firefox', 360, 'de', 'night'), ('chromium', 390, 'en', 'night'),
          ('firefox', 390, 'de', 'paper'), ('chromium', 1440, 'de', 'paper'), ('firefox', 1440, 'en', 'night')]
proof = {'origin': origin, 'combos': [], 'status': 'running'}
auth = fixture['users']['player']


def save():
    (root / 'live.json').write_text(json.dumps(proof, indent=2) + '\n')


with sync_playwright() as p:
    for engine, width, language, theme in COMBOS:
        browser = getattr(p, engine).launch(headless=True, **({'args': ['--no-sandbox']} if engine == 'chromium' else {}))
        combo = {'engine': engine, 'width': width, 'language': language, 'theme': theme, 'pages': {}, 'browser_errors': []}
        for signed_in in (True, False):
            context = browser.new_context(viewport={'width': width, 'height': 900}, reduced_motion='reduce')
            prefs = {'schema': 1, 'theme': theme, 'language': language, 'accent': 'default'}
            context.add_init_script(f"localStorage.setItem('vtt.display.v1', {json.dumps(json.dumps(prefs))});")
            if signed_in:
                context.add_cookies([
                    {'name': 'access_token_cookie', 'value': auth['token'], 'url': origin, 'httpOnly': True, 'secure': True},
                    {'name': 'csrf_access_token', 'value': auth['csrf'], 'url': origin, 'secure': True}])
            page = context.new_page()
            page.set_default_timeout(30000)
            page.on('pageerror', lambda error, sink=combo['browser_errors']: sink.append(str(error)[:300]))
            paths = ['/dashboard', '/characters', '/campaigns'] if signed_in else ['/login', '/register', '/signup']
            for path in paths:
                page.goto(origin + path)
                page.wait_for_load_state('networkidle')
                page.wait_for_timeout(1000)
                combo['pages'][path] = page.evaluate('document.documentElement.scrollWidth')
                if width <= 390 and path in ('/characters', '/login'):
                    page.screenshot(path=str(root / f'{path.strip("/")}-{engine}-{width}-{language}-{theme}.png'), full_page=True)
            context.close()
        browser.close()
        combo['too_wide'] = {path: w for path, w in combo['pages'].items() if w > width}
        combo['status'] = 'pass' if not combo['too_wide'] and not combo['browser_errors'] else 'fail'
        proof['combos'].append(combo)
        save()
proof['status'] = 'pass' if all(c['status'] == 'pass' for c in proof['combos']) else 'fail'
save()
print(json.dumps(proof))
assert proof['status'] == 'pass'
