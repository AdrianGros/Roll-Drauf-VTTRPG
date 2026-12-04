"""Real map chooser: strict dimensions, exact field counts and editable persistence."""
import json

import pytest
from playwright.sync_api import expect, sync_playwright

from tests import test_mapmaker_library_browser as library
from vtt.mapmaker_document import normalize_document

@pytest.fixture
def playwright_runtime():
    with sync_playwright() as runtime:
        yield runtime


@pytest.fixture
def site(tmp_path, monkeypatch, playwright_runtime):
    # Keep Playwright alive until the shared site has closed its contexts.
    yield from library.site.__wrapped__(tmp_path, monkeypatch)


def document_state(page):
    return page.evaluate('() => {const s=rdMapmaker.summary();return {size:s.size,layers:s.layers,title:s.title,generation:s.generation,history:s.historySteps};}')


@pytest.mark.parametrize('engine,width,language,theme', [('chromium', 1440, 'de', 'night'), ('firefox', 390, 'en', 'paper')])
def test_field_count_chooser_refuses_bad_sizes_and_roundtrips_an_editable_map(site, tmp_path, playwright_runtime, engine, width, language, theme):
    browser = getattr(playwright_runtime, engine).launch(headless=True, **({'args': ['--no-sandbox']} if engine == 'chromium' else {}))
    page, errors = site[3](browser, width=width, preferences={'language': language, 'theme': theme})
    expect(page.locator('#newMapSizeMode')).to_have_value('pixels')
    expect(page.locator('#newMapWidth')).to_have_value('2400')
    expect(page.locator('#newMapHeight')).to_have_value('1600')
    before = document_state(page)
    assert before['size'] == {'w': 2400, 'h': 1600}
    assert len(before['layers']) == 5 and not any(row['kind'] == 'tiles' for row in before['layers'])
    for width_value, height_value in [('4097', '1600'), ('4096', '4096'), ('256.5', '1600'), ('', '1600')]:
        page.locator('#newMapWidth').fill(width_value); page.locator('#newMapHeight').fill(height_value)
        expect(page.locator('#newEmpty')).to_be_disabled()
        assert document_state(page) == before
    page.locator('#newMapSizeMode').select_option('fields')
    page.locator('#newMapColumns').fill('50'); page.locator('#newMapRows').fill('70'); page.locator('#newMapGrid').fill('70')
    expect(page.locator('#newEmpty')).to_be_disabled()
    assert document_state(page) == before
    page.locator('#newMapColumns').fill('30'); page.locator('#newMapRows').fill('30')
    expect(page.locator('#newMapSizePreview')).to_contain_text('2100 × 2100 px')
    expect(page.locator('#newEmpty')).to_be_enabled()
    page.locator('#newMapColumns').fill('50'); page.locator('#newMapRows').fill('70'); page.locator('#newMapGrid').fill('32')
    expect(page.locator('#newMapSizePreview')).to_contain_text('1600 × 2240 px')
    page.locator('#newEmpty').click(); expect(page.locator('#newDialog')).to_be_hidden()
    page.wait_for_function('() => rdMapmaker.summary().size.w===1600 && rdMapmaker.summary().size.h===2240')
    tile = next(row for row in document_state(page)['layers'] if row['kind'] == 'tiles')
    assert tile['grid'] == 32 and tile['tiles'] == []
    page.locator('[data-tool="tile"]').click()
    if width <= 760:
        page.locator('#tab-tool').click()
    expect(page.locator('#tileSizeNumber')).to_have_value('32')
    page.locator('.mm-tile-btn').first.click()
    if width <= 760:
        page.locator('#tab-tool').click()
    point = page.evaluate('() => rdMapmaker.docToClient(656, 656)')
    page.mouse.click(point['x'], point['y'])
    page.wait_for_function('() => rdMapmaker.summary().layers.some(l=>l.kind==="tiles" && l.tiles.length===1)')
    painted = next(row for row in document_state(page)['layers'] if row['kind'] == 'tiles')
    assert painted['grid'] == 32 and len(painted['tiles']) == 1
    page.locator('#undoBtn').click()
    assert next(row for row in document_state(page)['layers'] if row['kind'] == 'tiles')['tiles'] == []
    page.locator('#redoBtn').click()
    assert next(row for row in document_state(page)['layers'] if row['kind'] == 'tiles')['tiles'] == painted['tiles']
    page.locator('#mapTitle').fill('FV05 50 by 70 fields')
    with page.expect_response(lambda response: response.request.method == 'POST' and response.url.endswith('/api/assets/mapmaker/projects')) as saved:
        page.locator('#cloudSave').click()
    assert saved.value.status == 201
    page.locator('#fileMenuBtn').click()
    with page.expect_download() as downloaded:
        page.locator('#saveBtn').click()
    path = tmp_path / 'fields.rdmap.json'; downloaded.value.save_as(path)
    raw = json.loads(path.read_text())
    normalized, _ = normalize_document(raw)
    assert normalized['size'] == raw['size'] == {'w': 1600, 'h': 2240}
    assert raw['version'] == 1 and 'requires' not in raw
    wire = next(row for row in normalized['layers'] if row['kind'] == 'tiles')
    assert wire['grid'] == {'size': 32} and len(wire['cells']) == 3
    other, other_errors = site[3](browser, width=width, preferences={'language': language, 'theme': theme})
    expect(other.locator('#libraryList')).to_contain_text('FV05 50 by 70 fields')
    other.locator('#libraryList .mm-btn-primary').click()
    other.wait_for_function('() => rdMapmaker.summary().size.w===1600 && rdMapmaker.summary().layers.some(l=>l.kind==="tiles" && l.tiles.length===1)')
    restored = document_state(other)
    assert restored['size'] == {'w': 1600, 'h': 2240}
    assert next(row for row in restored['layers'] if row['kind'] == 'tiles') == painted
    # Choosing replacement dimensions still respects the existing unsaved-map Cancel gate.
    other.locator('#mapTitle').fill('Unsaved FV05 map remains')
    pending = document_state(other)
    other.locator('#libraryBtn').click()
    other.locator('#newMapWidth').fill('1000'); other.locator('#newMapHeight').fill('800')
    other.locator('#newEmpty').click()
    expect(other.locator('#replaceDialog')).to_be_visible()
    other.locator('#replaceCancel').click()
    expect(other.locator('#replaceDialog')).to_be_hidden()
    assert document_state(other) == pending
    assert not errors and not other_errors
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 2')
    browser.close()
