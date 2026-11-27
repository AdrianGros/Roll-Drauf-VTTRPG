"""Live acceptance: table writes outside /play no longer depend on which request came first.

Normal navigation (dashboard -> Campaigns) for a DM (Chromium 1440, DE) and a Player (Firefox 390,
EN). On the live campaigns page the shipped Auth helper then sends the table requests:
- DM: read combat state first (Player seat), then start and end combat (DM-only writes).
- Player: assign their character to the paused prep session with no prior read ("Zuordnen"), then
  remove it again.
Before the fix the DM write got 403 forbidden and the Player write 403 context_forbidden.
"""
import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

root = Path(os.environ['PROOF_ROOT'])
fixture = json.loads((root / 'private-live-credentials.json').read_text())
origin = 'https://vtt.roll-drauf.de'
REQUEST = '''async ([url, method, body]) => {
    try { return {ok: true, payload: await Auth.makeAuthRequest(url, method, body)}; }
    catch (error) { return {ok: false, error: `${error.status} ${error.apiError}`}; }
}'''
proof = {'origin': origin, 'journeys': [], 'status': 'running'}


def save():
    (root / 'live.json').write_text(json.dumps(proof, indent=2) + '\n')


def call(page, steps, name, url, method='GET', body=None):
    result = page.evaluate(REQUEST, [url, method, body])
    steps.append({'step': name, 'method': method, 'ok': result['ok'], 'error': result.get('error')})
    assert result['ok'], f'{name}: {result.get("error")}'
    return result['payload']


with sync_playwright() as p:
    for engine, role, width, site_language in [('chromium', 'dm', 1440, 'de'), ('firefox', 'player', 390, 'en')]:
        browser = getattr(p, engine).launch(headless=True, **({'args': ['--no-sandbox']} if engine == 'chromium' else {}))
        context = browser.new_context(viewport={'width': width, 'height': 1000}, reduced_motion='reduce')
        prefs = {'language': site_language, 'theme': 'paper', 'accent': 'teal'}
        context.add_init_script("if(!localStorage.getItem('vtt.display.v1'))localStorage.setItem('vtt.display.v1',"
                                + json.dumps(json.dumps(prefs)) + ")")
        auth = fixture['users'][role]
        context.add_cookies([{'name': 'access_token_cookie', 'value': auth['token'], 'url': origin, 'httpOnly': True, 'secure': True},
                             {'name': 'csrf_access_token', 'value': auth['csrf'], 'url': origin, 'secure': True}])
        page = context.new_page()
        page.set_default_timeout(30000)
        errors = []
        page.on('pageerror', lambda error, sink=errors: sink.append(str(error)))
        journey = {'engine': engine, 'role': role, 'width': width, 'site_language': site_language, 'steps': []}
        steps = journey['steps']
        try:
            page.goto(origin + '/dashboard')
            group = page.locator('.book-dashboard-ribbon:visible .vtt-nav-play')
            group.locator('summary').click()
            group.locator('a[href="/campaigns"]').click()
            page.wait_for_url('**/campaigns')
            page.wait_for_function('() => window.Auth && Auth.makeAuthRequest')
            page.wait_for_load_state('networkidle')
            c = fixture['campaign_id']
            if role == 'dm':
                table = f"/api/campaigns/{c}/sessions/{fixture['table_session_id']}/combat"
                call(page, steps, 'read combat state', f'{table}/state')
                call(page, steps, 'start combat (DM only)', f'{table}/start', 'POST', {})
                state = call(page, steps, 'read combat state again', f'{table}/state')
                version = (state.get('encounter') or {}).get('version')
                assert version is not None, 'no active encounter after start'
                call(page, steps, 'end combat (DM only)', f'{table}/end', 'POST', {'base_version': version})
            else:
                prep = f"/api/campaigns/{c}/sessions/{fixture['prep_session_id']}/characters"
                call(page, steps, 'assign own character, no prior read', prep, 'POST',
                     {'character_id': fixture['character_id']})
                call(page, steps, 'remove the assignment', f"{prep}/{fixture['character_id']}", 'DELETE')
            page.screenshot(path=str(root / f'campaigns-{engine}-{width}.png'), full_page=False)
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
