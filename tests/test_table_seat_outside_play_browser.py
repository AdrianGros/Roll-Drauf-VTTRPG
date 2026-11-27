"""Outside the table page, a table request must not depend on which request came first.

The campaigns page reads and writes table data (combat panel, character assignment) without a
seat choice. Each tab keeps one table context: a DM whose first request was a read held a
Player seat, so the next DM write was refused; a Player whose first request was a write asked
for the DM seat, was refused, and the write failed.
"""
from playwright.sync_api import sync_playwright

from tests.test_personal_actions_browser import action_site  # noqa: F401
from tests.test_table_seat_memory_browser import modes
from vtt.extensions import db
from vtt.models import GameSession

REQUEST = '''async ([url, method, body]) => {
    try { await Auth.makeAuthRequest(url, method, body); return 'ok'; }
    catch (error) { return `${error.status} ${error.apiError}`; }
}'''


def campaigns_page(p, origin, auth):
    browser = p.chromium.launch(headless=True, args=['--no-sandbox'])
    ctx = browser.new_context(viewport={'width': 1440, 'height': 1000})
    ctx.add_cookies([{'name': 'access_token_cookie', 'value': auth, 'url': origin, 'httpOnly': True}])
    page = ctx.new_page()
    page.set_default_timeout(30000)
    page.goto(f'{origin}/campaigns')
    page.wait_for_function('() => window.Auth && Auth.makeAuthRequest')
    return browser, page


def test_dm_write_after_a_read_takes_the_dm_seat(action_site):  # noqa: F811
    app, origin, info = action_site
    with app.app_context():
        from vtt.models import Campaign
        owner_id = db.session.get(Campaign, info['campaign']).owner_id
    table = f"/api/campaigns/{info['campaign']}/sessions/{info['session']}"
    with sync_playwright() as p:
        browser, page = campaigns_page(p, origin, info['dm_auth'])
        assert page.evaluate(REQUEST, [f'{table}/combat/state', 'GET', None]) == 'ok'
        assert page.evaluate(REQUEST, [f'{table}/combat/start', 'POST', {}]) == 'ok'
        assert page.evaluate(REQUEST, [f'{table}/combat/state', 'GET', None]) == 'ok'
        assert modes(app, owner_id) == ['player', 'dm']
        browser.close()


def test_player_write_without_a_prior_read_sits_as_player(action_site):  # noqa: F811
    app, origin, info = action_site
    with app.app_context():
        db.session.get(GameSession, info['other_session']).status = 'paused'
        db.session.commit()
    table = f"/api/campaigns/{info['campaign']}/sessions/{info['other_session']}"
    with sync_playwright() as p:
        browser, page = campaigns_page(p, origin, info['player_auth'])
        body = {'character_id': info['character']}
        assert page.evaluate(REQUEST, [f'{table}/characters', 'POST', body]) == 'ok'
        assert page.evaluate(REQUEST, [f"{table}/characters/{info['character']}", 'DELETE', None]) == 'ok'
        # One refused DM request per page, not one per write.
        assert modes(app, info['player_id']) == ['player']
        browser.close()
