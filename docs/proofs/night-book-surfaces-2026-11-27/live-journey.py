"""Live acceptance: the night palette reaches the book itself and its remaining parchment surfaces.

Night, default accent, Chromium and Firefox at 390 px (phones flatten the book onto #book) plus Chromium
at 1440 px. A signed-in QA Player opens the character archive and campaigns; a signed-out visitor opens
login and signup. No checked surface may carry a light (parchment) fill. Screenshots for the owner.
"""
import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

root = Path(os.environ['PROOF_ROOT'])
fixture = json.loads((root / 'private-live-credentials.json').read_text())
origin = 'https://vtt.roll-drauf.de'
auth = fixture['users']['player']
PROBE = r'''
(selectors) => {
  const parse = c => (c.match(/[\d.]+/g) || []).map(Number);
  const light = c => { const v = parse(c); return v.length >= 3 && (v[3] ?? 1) > 0.3 && 0.3 * v[0] + 0.59 * v[1] + 0.11 * v[2] > 140; };
  const found = {};
  for (const [selector, pseudo] of selectors) {
    const element = document.querySelector(selector);
    if (!element) continue;
    const style = getComputedStyle(element, pseudo);
    found[selector + (pseudo || '')] = [style.backgroundColor, ...(style.backgroundImage.match(/rgba?\([^)]*\)/g) || [])].filter(light);
  }
  return found;
}
'''
BOOK = [['#book', None], ['#book', '::before'], ['#book', '::after'], ['.vtt-account-profile', None]]
PAGES = [(True, '/characters', BOOK), (True, '/campaigns', BOOK + [['.sc-day:not(.is-selected):not(.is-outside)', None]]),
         (False, '/login', BOOK + [['.login-discord-community', None]]),
         (False, '/signup', BOOK + [['.book-page-note', None], ['.book-password-item', None]])]
proof = {'origin': origin, 'combos': [], 'status': 'running'}


def save():
    (root / 'live.json').write_text(json.dumps(proof, indent=2) + '\n')


with sync_playwright() as p:
    for engine, width in [('chromium', 390), ('firefox', 390), ('chromium', 1440)]:
        browser = getattr(p, engine).launch(headless=True, **({'args': ['--no-sandbox']} if engine == 'chromium' else {}))
        combo = {'engine': engine, 'width': width, 'pages': {}, 'browser_errors': []}
        for signed_in, path, selectors in PAGES:
            context = browser.new_context(viewport={'width': width, 'height': 900}, reduced_motion='reduce')
            prefs = {'schema': 1, 'theme': 'night', 'language': 'de', 'accent': 'default'}
            context.add_init_script(f"localStorage.setItem('vtt.display.v1', {json.dumps(json.dumps(prefs))});")
            if signed_in:
                context.add_cookies([
                    {'name': 'access_token_cookie', 'value': auth['token'], 'url': origin, 'httpOnly': True, 'secure': True},
                    {'name': 'csrf_access_token', 'value': auth['csrf'], 'url': origin, 'secure': True}])
            page = context.new_page()
            page.set_default_timeout(30000)
            page.on('pageerror', lambda error, sink=combo['browser_errors']: sink.append(str(error)[:300]))
            page.goto(origin + path)
            page.wait_for_load_state('networkidle')
            page.wait_for_timeout(1000)
            found = page.evaluate(PROBE, selectors)
            combo['pages'][path] = {'checked': sorted(found), 'light': {k: v for k, v in found.items() if v},
                                    'theme': page.evaluate('document.documentElement.dataset.vttTheme')}
            page.screenshot(path=str(root / f'night-{path.strip("/")}-{engine}-{width}.png'), full_page=width == 390)
            context.close()
        browser.close()
        combo['status'] = 'pass' if all(not v['light'] and v['theme'] == 'night' for v in combo['pages'].values()) \
            and not combo['browser_errors'] else 'fail'
        proof['combos'].append(combo)
        save()
proof['status'] = 'pass' if all(c['status'] == 'pass' for c in proof['combos']) else 'fail'
save()
print(json.dumps(proof))
assert proof['status'] == 'pass'
