"""Normal DM/Player UI acceptance; writes and deletes only this manifest's QA projects."""
import io
import json
import os
from pathlib import Path
import zipfile

from PIL import Image
from playwright.sync_api import expect, sync_playwright
from tests.test_fv03_prototype_navigation_browser import navigation

ROOT = Path(os.environ['PROOF_ROOT'])
ORIGIN = 'https://vtt.roll-drauf.de'
fixture = json.loads((ROOT / 'private-live-credentials.json').read_text())
proof = {'status': 'running', 'journeys': [], 'real_oauth_tested': False, 'created_project_ids': [], 'deleted_project_ids': []}


def record():
    (ROOT / 'live.json').write_text(json.dumps(proof, indent=2) + '\n')


def state(page):
    return page.evaluate('rdMapmaker.summary()')


def cells(page):
    layers = [row for row in state(page)['layers'] if row['kind'] == 'tiles']
    assert len(layers) == 1
    return sorted(layers[0]['tiles'], key=lambda row: (row['row'], row['col']))


def click_cell(page, x, y):
    point = page.evaluate('([x,y])=>rdMapmaker.docToClient(x,y)', [x, y])
    assert page.evaluate('p=>document.elementFromPoint(p.x,p.y)?.id', point) == 'mapCanvas', point
    page.mouse.click(point['x'], point['y'])


record()
with sync_playwright() as runtime:
    for engine, role, width, language, theme in [('chromium', 'dm', 1440, 'de', 'night'), ('firefox', 'player', 390, 'en', 'paper')]:
        browser = getattr(runtime, engine).launch(headless=True, **({'args': ['--no-sandbox']} if engine == 'chromium' else {}))
        auth = fixture['users'][role]
        contexts, errors = [], []
        phase = 'dashboard navigation'

        def new_page(browser=browser, width=width, contexts=contexts, language=language, theme=theme, auth=auth, errors=errors):
            context = browser.new_context(viewport={'width': width, 'height': 1000}, accept_downloads=True, reduced_motion='reduce')
            contexts.append(context)
            prefs = {'language': language, 'theme': theme, 'contentLanguage': 'auto', 'unit': 'm'}
            context.add_init_script('localStorage.setItem("vtt.display.v1",' + json.dumps(json.dumps(prefs)) + ')')
            context.add_cookies([{'name': 'access_token_cookie', 'value': auth['token'], 'url': ORIGIN, 'httpOnly': True, 'secure': True},
                                {'name': 'csrf_access_token', 'value': auth['csrf'], 'url': ORIGIN, 'secure': True}])
            page = context.new_page(); page.set_default_timeout(30000)
            page.on('pageerror', lambda error, errors=errors: errors.append(type(error).__name__))
            return page

        try:
            page = new_page()
            page.goto(ORIGIN + '/dashboard')
            expect(page.locator('.vtt-account-name:visible')).to_have_text(auth['username'])
            navigation(page).locator('a[href="/mapmaker"]').click()
            expect(page.locator('#app')).to_have_attribute('data-state', 'ready', timeout=60000)
            expect(page.locator('#newDialog')).to_be_visible()
            phase = 'new-map field count'
            page.locator('#newMapSizeMode').select_option('fields')
            page.locator('#newMapColumns').fill('50'); page.locator('#newMapRows').fill('70'); page.locator('#newMapGrid').fill('32')
            expect(page.locator('#newMapSizePreview')).to_contain_text('1600 × 2240 px')
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 2')
            page.screenshot(path=str(ROOT / f'chooser-{engine}-{width}-{theme}.png'))
            page.locator('#newEmpty').click()
            page.wait_for_function('rdMapmaker.summary().size.w===1600 && rdMapmaker.summary().size.h===2240')
            assert next(row for row in state(page)['layers'] if row['kind'] == 'tiles')['grid'] == 32
            phase = 'paint orientation'
            page.locator('[data-tool="tile"]').click()
            if width <= 760: page.locator('#tab-tool').click()
            page.locator('.mm-tile-btn').first.click(); page.locator('#tileTurnCw').click()
            expect(page.locator('#tileTurnOut')).to_have_text('90°')
            if width <= 760: page.locator('#tab-tool').click()
            click_cell(page, 656, 656)
            if width <= 760: page.locator('#tab-tool').click()
            page.locator('#tileTurnReset').click()
            if width <= 760: page.locator('#tab-tool').click()
            click_cell(page, 688, 656)
            asset = cells(page)[0]['asset']
            assert cells(page) == [{'col': 20, 'row': 20, 'asset': asset, 'turn': 1}, {'col': 21, 'row': 20, 'asset': asset}]
            phase = 'selected-cell transform and Undo'
            page.locator('[data-tool="select"]').click(); click_cell(page, 688, 656)
            if width <= 760: page.locator('#tab-tool').click()
            expect(page.locator('#groupTileTransform')).to_be_visible()
            expect(page.locator('#groupTileTransformLabel')).to_have_text('Ausgewählte Kacheln drehen oder spiegeln' if language == 'de' else 'Rotate or flip selected tiles')
            page.locator('#groupTileTransform [data-tile-op="flipH"]').click()
            page.locator('#groupTileTransform [data-tile-op="cw"]').click()
            page.locator('#undoBtn').click(); assert cells(page)[1]['turn'] == 4
            page.locator('#redoBtn').click(); assert cells(page)[1]['turn'] == 5
            expected = cells(page)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 2')
            page.screenshot(path=str(ROOT / f'transform-{engine}-{width}-{theme}.png'))
            phase = 'library save'
            page.locator('#mapTitle').fill('QA_FV05_' + role)
            with page.expect_response(lambda response: response.request.method == 'POST' and response.url.endswith('/api/assets/mapmaker/projects')) as response:
                page.locator('#cloudSave').click()
            assert response.value.status == 201
            project_id = response.value.json()['project']['id']
            proof['created_project_ids'].append(project_id); record()
            phase = 'editable file and PNG/ZIP'
            page.locator('#fileMenuBtn').click()
            with page.expect_download() as downloaded: page.locator('#saveBtn').click()
            path = ROOT / f'qa-{role}.rdmap.json'; downloaded.value.save_as(path)
            raw = json.loads(path.read_text()); layer = next(row for row in raw['layers'] if row['kind'] == 'tiles')
            assert raw['version'] == 2 and raw['requires'] == ['tile-transform']
            assert layer['palette'] == [asset] and layer['transforms'] == [20, 20, 1, 21, 20, 5]
            pixels = page.evaluate('rdMapmaker.sampleRegion(640,640,64,32)')
            page.locator('#exportActionBtn').click()
            with page.expect_download() as downloaded: page.locator('#exportBundle').click()
            bundle_path = ROOT / f'qa-{role}.zip'; downloaded.value.save_as(bundle_path)
            with zipfile.ZipFile(bundle_path) as bundle:
                bundled = json.loads(bundle.read(next(name for name in bundle.namelist() if name.endswith('.rdmap.json'))))
                assert next(row for row in bundled['layers'] if row['kind'] == 'tiles') == layer
                with Image.open(io.BytesIO(bundle.read(next(name for name in bundle.namelist() if name.endswith('.png'))))) as image:
                    image.load()  # iTXt follows IDAT and is available after Pillow reads the image.
                    assert image.size == (1600, 2240) and 'Credits' in image.info
                    assert list(image.convert('RGBA').crop((640,640,704,672)).tobytes()) == pixels
                assert bundle.read('CREDITS.txt')
            phase = 'editable file reopen'
            imported = new_page(); imported.goto(ORIGIN + '/mapmaker')
            expect(imported.locator('#app')).to_have_attribute('data-state', 'ready', timeout=60000)
            imported.locator('#fileInput').set_input_files(path)
            expect(imported.locator('#newDialog')).to_be_hidden()
            expect(imported.locator('#mapTitle')).to_have_value('QA_FV05_' + role)
            assert cells(imported) == expected and state(imported)['size'] == {'w': 1600, 'h': 2240}
            assert imported.evaluate('rdMapmaker.sampleRegion(640,640,64,32)') == pixels
            phase = 'library reopen on another browser context'
            other = new_page(); other.goto(ORIGIN + '/mapmaker')
            expect(other.locator('#app')).to_have_attribute('data-state', 'ready', timeout=60000)
            row = other.locator(f'#libraryList li[data-project-id="{project_id}"]')
            expect(row).to_contain_text('QA_FV05_' + role); row.locator('.mm-btn-primary').click()
            expect(other.locator('#mapTitle')).to_have_value('QA_FV05_' + role)
            assert state(other)['size'] == {'w': 1600, 'h': 2240} and cells(other) == expected
            assert other.evaluate('rdMapmaker.sampleRegion(640,640,64,32)') == pixels
            phase = 'scoped project cleanup'
            other.locator('#libraryBtn').click()
            other.locator(f'#libraryList li[data-project-id="{project_id}"] .mm-btn-small').click()
            with other.expect_response(lambda response, project_id=project_id: response.request.method == 'DELETE' and response.url.endswith('/api/assets/mapmaker/projects/' + str(project_id))) as deleted:
                other.locator('#deleteMapConfirm').click()
            assert deleted.value.status == 200
            expect(other.locator(f'#libraryList li[data-project-id="{project_id}"]')).to_have_count(0)
            proof['deleted_project_ids'].append(project_id)
            storage = deleted.value.json()['storage']; assert storage['usedBytes'] == 0
            assert not errors
            proof['journeys'].append({'role': role, 'engine': engine, 'width': width, 'language': language, 'theme': theme,
                'normal_dashboard_navigation': True, 'field_count': [50,70,32], 'size': [1600,2240],
                'native_rotate_flip_undo_redo': True, 'library_and_file_transform_roundtrip': True,
                'PNG_ZIP_pixels_match': True, 'original_asset_ids_preserved': True, 'no_document_overflow': True,
                'own_QA_project_deleted': True, 'storage_used_after_delete': 0, 'browser_errors': errors})
            record()
        except Exception as error:
            proof.update(status='failed', phase=phase, error_type=type(error).__name__); record()
            page.screenshot(path=str(ROOT / f'failure-{engine}-{width}.png'))
            raise
        finally:
            for context in contexts: context.close()
            browser.close()
proof['status'] = 'pass'; record()
