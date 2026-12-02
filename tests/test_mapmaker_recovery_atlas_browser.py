"""R0 Atlas boundary: no personal recovery, including a stored future-map refusal."""
import json

import pytest
from playwright.sync_api import expect, sync_playwright

from tests import test_personal_actions_browser as personal_browser
from tests.test_atlas import png
from tests.test_mapmaker_library import document
from tests.test_presentation_browser import preferences
from vtt.atlas import adapter, read_object
from vtt.atlas_domain import encoded
from vtt.extensions import db
from vtt.models import User
from vtt.models.atlas import AtlasMap

action_site = personal_browser.action_site


@pytest.mark.parametrize('engine,width,theme', [('chromium', 1440, 'paper'), ('firefox', 390, 'night')])
def test_atlas_uses_no_personal_draft_keys_and_keeps_refused_future_source(action_site, tmp_path, engine, width, theme):
    app, origin, info = action_site
    with app.app_context():
        app.config.update(LOCAL_STORAGE_PATH=str(tmp_path / 'atlas-storage'), STORAGE_PROVIDER='local')
        owner = User.query.filter_by(username='action-dm').one()
        owner.storage_quota_gb = 1
        db.session.commit()
        client = app.test_client()
        client.set_cookie('access_token_cookie', info['dm_auth'])
        result = client.post('/api/assets/mapmaker/projects', json={'document': document()},
                             headers={'X-Mapmaker-Account': str(owner.id)})
        assert result.status_code == 201, result.json
        project = result.json['project']
        result = client.post('/api/atlas/worlds', json={'title': 'R0 Atlas isolation'})
        assert result.status_code == 201, result.json
        world, maps = result.json, []
        for _ in range(2):
            result = client.post(f'/api/atlas/worlds/{world["id"]}/maps', json={
                'revision': world['revision'], 'project_id': project['id'], 'project_revision': project['revision'],
                'png': png(), 'credits': 'Synthetic test swatch'})
            assert result.status_code == 201, result.json
            world = result.json['world']
            maps.append(result.json['map_id'])
        # Seed an opaque future document in this disposable fixture's existing private blob.
        # This bypasses only the current server's admission gate, never permissions or client validation.
        future_row = db.session.get(AtlasMap, maps[1])
        future = read_object(future_row)
        future['document']['version'] = 2
        future['document']['requires'] = ['zz-future']
        payload = encoded(future)
        adapter(future_row.storage_provider).upload(future_row.storage_key, payload)
        future_row.size_bytes = len(payload)
        db.session.commit()
        frozen = json.dumps(read_object(future_row), sort_keys=True)

    with sync_playwright() as playwright:
        browser = getattr(playwright, engine).launch(headless=True, **({'args': ['--no-sandbox']} if engine == 'chromium' else {}))
        try:
            for index, map_id in enumerate(maps):
                context = browser.new_context(viewport={'width': width, 'height': 1000}, reduced_motion='reduce')
                preferences(context, language='de', theme=theme)
                context.add_cookies([{'name': 'access_token_cookie', 'value': info['dm_auth'], 'url': origin, 'httpOnly': True}])
                page = context.new_page()
                errors = []
                page.on('pageerror', lambda error, captured=errors: captured.append(str(error)))
                page.set_default_timeout(30000)
                try:
                    page.goto(f'{origin}/atlas?world={world["id"]}')
                    page.locator('#atlasAuthorMap').select_option(map_id)
                    page.locator('#atlasEditMap').click()
                    if index == 0:
                        expect(page.locator('#app')).to_have_attribute('data-state', 'ready', timeout=60000)
                        page.locator('#fileMenuBtn').click()
                        expect(page.locator('#fileMenuList')).to_be_visible()
                        expect(page.locator('#heldDraftBtn')).to_be_hidden()
                        expect(page.locator('#libraryBtn')).to_be_hidden()
                    else:
                        expect(page.locator('#app')).to_have_attribute('data-state', 'error', timeout=60000)
                        expect(page.locator('#loadingText')).to_contain_text('zz-future')
                        expect(page.locator('#restoreDialog')).to_be_hidden()
                        expect(page.locator('#heldDraftBtn')).to_be_hidden()
                    assert page.evaluate("async () => (await indexedDB.databases()).every(d => d.name !== 'rd-mapmaker')") is True
                    if index == 0:
                        assert errors == [], errors
                    else:
                        # The existing bootstrap displays a fatal refusal and rethrows it.
                        # Require exactly that typed refusal, with no unrelated page errors.
                        assert errors == [
                            ('Diese Karte nutzt Funktionen einer neueren Kartenwerkstatt (zz-future). '
                             'Sie wurde nicht geöffnet und bleibt unverändert gespeichert.')
                        ], errors
                finally:
                    context.close()
        finally:
            browser.close()
    with app.app_context():
        assert json.dumps(read_object(db.session.get(AtlasMap, maps[1])), sort_keys=True) == frozen
