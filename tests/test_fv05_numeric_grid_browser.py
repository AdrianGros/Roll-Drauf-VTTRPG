"""FV05 numeric tile-grid sizes through real editor input.

Static preview server and disposable browser contexts only (no Flask, no live or lane
database). Synthetic projects are produced by the editor itself and edited as JSON. The
normal editor fixtures display the existing catalogue tiles and render blank maps as usual;
no AI artwork is generated and no Ducky material or archives are used. Both entries are
covered: the tile-tool panel (#tileSize/#tileSizeNumber) and the tile-layer properties
(#layerGrid/#layerGridNumber).

Status: written source only, not run.
"""

import json

import pytest
from playwright.sync_api import expect

import tests.test_mapmaker_browser as mapmaker
import tests.test_review_maps_browser as review_maps

# Shared fixtures registered by assignment (no unused-import shadowing).
browser = mapmaker.browser
preview_origin = mapmaker.preview_origin
open_editor = mapmaker.open_editor
wait_until = mapmaker._wait_until
new_empty = review_maps.new_empty
save_file = review_maps.save_file

PRESETS = ['16', '24', '32', '48', '64']
ENTRIES = {
    'tool': {'select': '#tileSize', 'number': '#tileSizeNumber', 'offer': '#tileNewLayer'},
    'layer': {'select': '#layerGrid', 'number': '#layerGridNumber', 'offer': '#layerNewGrid'},
}
OTHER = {'tool': 'layer', 'layer': 'tool'}
# Typed with the real keyboard; none of these may change tool, document or history state.
INVALID = ['', '7', '257', '0', '70.5', '-32', '1e400']


def tiles(ed):
    return [layer for layer in ed.summary()['layers'] if layer['kind'] == 'tiles']


def steps(ed):
    return ed.summary()['historySteps']


def show(ed, entry):
    """Make one entry visible without toggling an already open pane closed."""
    page = ed.page
    if entry == 'tool':
        if ed.summary()['tool'] != 'tile':
            ed.tool('tile')
        if not page.locator('#tileSizeNumber').is_visible():
            page.locator('#tab-tool').click()
    elif not page.locator('#layerGridNumber').is_visible():
        page.locator('#tab-layers').click()
    field = page.locator(ENTRIES[entry]['number'])
    field.scroll_into_view_if_needed()
    expect(field).to_be_visible()
    return field


def open_layers(ed):
    if not ed.page.locator('#addTiles').is_visible():
        ed.page.locator('#tab-layers').click()


def select_layer(ed, layer_id):
    open_layers(ed)
    ed.page.locator(f'#layerList [data-layer="{layer_id}"] .mm-layer-name').click()
    assert ed.summary()['activeLayer'] == layer_id


def commit_number(ed, entry, text):
    """Replace the field content by typing, then commit with Enter."""
    field = show(ed, entry)
    field.click()
    field.press('Control+a')
    if text:
        ed.page.keyboard.type(text)
    else:
        field.press('Backspace')
    field.press('Enter')
    return field


def assert_controls(ed, entry, size):
    """Preset select and numeric field show the effective size; the five presets stay."""
    page, ids = ed.page, ENTRIES[entry]
    expect(page.locator(ids['select'])).to_have_value(str(size))
    expect(page.locator(ids['number'])).to_have_value(str(size))
    presets = page.locator(f"{ids['select']} option:not([data-current-size])")
    assert presets.evaluate_all('nodes => nodes.map((node) => node.value)') == PRESETS
    current = page.locator(f"{ids['select']} option[data-current-size]")
    if str(size) in PRESETS:
        expect(current).to_have_count(0)
    else:
        expect(current).to_have_count(1)
        expect(current).to_have_attribute('value', str(size))
        expect(current).to_contain_text(str(size))


def undo(ed):
    ed.page.locator('#mapCanvas').focus()
    ed.page.keyboard.press('Control+z')


def redo(ed):
    ed.page.locator('#mapCanvas').focus()
    ed.page.keyboard.press('Control+Shift+z')


def paint_32(ed):
    """Occupied 32 px tile layer with one cell at column/row 20, painted by pointer input."""
    new_empty(ed)
    ed.tool('tile')
    ed.page.locator('#tileSize').select_option('32')
    ed.click_doc(640, 640)
    (layer,) = tiles(ed)
    assert layer['grid'] == 32 and [(t['col'], t['row']) for t in layer['tiles']] == [(20, 20)]
    return layer


def legacy_project(ed, tmp_path, size):
    """A valid v1 project whose occupied tile layer uses a non-preset size."""
    paint_32(ed)
    raw = save_file(ed, tmp_path / 'source.rdmap.json')
    layer = next(entry for entry in raw['layers'] if entry['kind'] == 'tiles')
    layer['grid'] = {'size': size}
    path = tmp_path / f'legacy-{size}.rdmap.json'
    path.write_text(json.dumps(raw), encoding='utf-8')
    return path, layer


def load_project(ed, path, size):
    ed.page.locator('#fileInput').set_input_files(str(path))
    has_size = "(size) => (window.rdMapmaker.summary()?.layers || []).some((l) => l.kind === 'tiles' && l.grid === size)"
    wait_until(ed, f"(size) => document.getElementById('replaceDialog').open || ({has_size})(size)", arg=size)
    if ed.page.locator('#replaceDialog').is_visible():
        ed.page.locator('#replaceDiscard').click()
    wait_until(ed, has_size, arg=size)


def hide_toast(ed):
    ed.page.locator('#toast').evaluate("(node) => { node.hidden = true; node.textContent = ''; }")


@pytest.mark.parametrize('size', [40, 70])
def test_loaded_non_preset_size_shows_actual_value_in_both_entries(open_editor, tmp_path, size):
    ed = open_editor(choose_template=False)
    path, raw = legacy_project(ed, tmp_path, size)
    load_project(ed, path, size)
    (layer,) = tiles(ed)
    assert layer['grid'] == size
    assert [(t['col'], t['row']) for t in layer['tiles']] == [(raw['cells'][0], raw['cells'][1])]
    history = steps(ed)
    show(ed, 'tool')
    assert_controls(ed, 'tool', size)
    select_layer(ed, layer['id'])
    show(ed, 'layer')
    assert_controls(ed, 'layer', size)
    # Preset 32 still works: on this occupied layer it offers a new layer instead of moving cells.
    show(ed, 'tool')
    ed.page.locator('#tileSize').select_option('32')
    assert tiles(ed) == [layer] and steps(ed) == history
    assert_controls(ed, 'tool', size)
    expect(ed.page.locator('#tileNewLayer')).to_be_visible()
    expect(ed.page.locator('#tileNewLayer')).to_contain_text('32')
    resaved = save_file(ed, tmp_path / 'resaved.rdmap.json')
    assert resaved['format'] == 'rd-mapmaker' and resaved['version'] == 1
    again = next(entry for entry in resaved['layers'] if entry['kind'] == 'tiles')
    assert again['grid'] == {'size': size}
    assert again['palette'] == raw['palette'] and again['cells'] == raw['cells']
    assert 'items' not in again
    ed.assert_clean()


@pytest.mark.parametrize('entry', ['tool', 'layer'])
def test_empty_layer_numeric_and_preset_changes_are_single_undo_steps(open_editor, entry):
    ed = open_editor(choose_template=False)
    new_empty(ed)
    open_layers(ed)
    ed.page.locator('#addTiles').click()
    (original,) = tiles(ed)
    assert original['grid'] == 32 and not original['tiles']
    start = steps(ed)
    field = commit_number(ed, entry, '70')
    assert tiles(ed)[0]['grid'] == 70 and steps(ed) == start + 1
    assert_controls(ed, entry, 70)
    field.press('Tab')  # blur after Enter must not record the same change again
    assert steps(ed) == start + 1
    field = show(ed, entry)
    field.focus()
    field.press('ArrowUp')  # native spinner key: one committed step to 71
    assert tiles(ed)[0]['grid'] == 71 and steps(ed) == start + 2
    assert_controls(ed, entry, 71)
    ed.page.locator(ENTRIES[entry]['select']).select_option('48')
    assert tiles(ed)[0]['grid'] == 48 and steps(ed) == start + 3
    assert_controls(ed, entry, 48)
    show(ed, OTHER[entry])
    assert_controls(ed, OTHER[entry], 48)
    undo(ed)
    assert tiles(ed)[0]['grid'] == 71
    for name in (entry, OTHER[entry]):
        show(ed, name)
        assert_controls(ed, name, 71)
    undo(ed)
    undo(ed)
    assert tiles(ed) == [original] and steps(ed) == start
    for name in (entry, OTHER[entry]):
        show(ed, name)
        assert_controls(ed, name, 32)
    redo(ed)
    assert tiles(ed)[0]['grid'] == 70
    show(ed, entry)
    assert_controls(ed, entry, 70)
    assert len(tiles(ed)) == 1
    ed.assert_clean()


@pytest.mark.parametrize('entry', ['tool', 'layer'])
def test_occupied_layer_keeps_cells_and_only_the_offer_creates_a_layer(open_editor, entry):
    ed = open_editor(choose_template=False)
    before = paint_32(ed)
    start = steps(ed)
    commit_number(ed, entry, '70')
    assert tiles(ed) == [before] and steps(ed) == start
    assert_controls(ed, entry, 32)
    show(ed, OTHER[entry])
    assert_controls(ed, OTHER[entry], 32)
    offer = ed.page.locator(ENTRIES[entry]['offer'])
    show(ed, entry)
    expect(offer).to_be_visible()
    expect(offer).to_contain_text('70')
    assert tiles(ed) == [before] and steps(ed) == start  # ignoring the offer changes nothing
    offer.click()
    layers = tiles(ed)
    assert len(layers) == 2 and steps(ed) == start + 1
    assert next(layer for layer in layers if layer['id'] == before['id']) == before
    new = next(layer for layer in layers if layer['id'] != before['id'])
    assert new['grid'] == 70 and not new['tiles']
    assert ed.summary()['activeLayer'] == new['id']
    for name in (entry, OTHER[entry]):
        show(ed, name)
        assert_controls(ed, name, 70)
    undo(ed)
    assert tiles(ed) == [before] and steps(ed) == start
    show(ed, 'tool')
    assert_controls(ed, 'tool', 32)  # tool target falls back to the retained layer
    select_layer(ed, before['id'])  # Undo may leave a non-tile layer active
    show(ed, 'layer')
    assert_controls(ed, 'layer', 32)
    redo(ed)
    assert len(tiles(ed)) == 2 and next(layer for layer in tiles(ed) if layer['id'] == before['id']) == before
    ed.assert_clean()


def test_refused_occupied_change_leaves_no_stale_tool_default(open_editor):
    ed = open_editor(choose_template=False)
    before = paint_32(ed)
    commit_number(ed, 'tool', '70')
    ed.page.locator('#tileSize').select_option('48')
    assert tiles(ed) == [before]
    assert_controls(ed, 'tool', 32)
    # The ordinary new-tile-layer button uses the tool default, which must still be 32.
    open_layers(ed)
    ed.page.locator('#addTiles').click()
    (new,) = [layer for layer in tiles(ed) if layer['id'] != before['id']]
    assert new['grid'] == 32 and not new['tiles']
    assert next(layer for layer in tiles(ed) if layer['id'] == before['id']) == before
    ed.assert_clean()


@pytest.mark.parametrize('size', [40, 70])
def test_refused_layer_entry_keeps_loaded_custom_size_as_default(open_editor, tmp_path, size):
    """The layer-properties entry leaves the retained custom size, not 32, as the tool default."""
    ed = open_editor(choose_template=False)
    path, _ = legacy_project(ed, tmp_path, size)
    load_project(ed, path, size)
    (before,) = tiles(ed)
    assert before['grid'] == size and before['tiles']
    history = steps(ed)
    select_layer(ed, before['id'])
    # A different valid size by typing, then by preset: both refused on the occupied layer.
    commit_number(ed, 'layer', '50')
    assert tiles(ed) == [before] and steps(ed) == history
    assert_controls(ed, 'layer', size)
    expect(ed.page.locator('#layerNewGrid')).to_be_visible()
    expect(ed.page.locator('#layerNewGrid')).to_contain_text('50')
    ed.page.locator('#layerGrid').select_option('48')
    assert tiles(ed) == [before] and steps(ed) == history
    assert_controls(ed, 'layer', size)
    show(ed, 'tool')
    assert_controls(ed, 'tool', size)
    # The ordinary new-tile-layer button (not the offer) uses the retained custom size.
    open_layers(ed)
    ed.page.locator('#addTiles').click()
    (new,) = [layer for layer in tiles(ed) if layer['id'] != before['id']]
    assert new['grid'] == size and not new['tiles']
    assert steps(ed) == history + 1
    assert next(layer for layer in tiles(ed) if layer['id'] == before['id']) == before
    assert ed.summary()['activeLayer'] == new['id']
    show(ed, 'layer')
    assert_controls(ed, 'layer', size)
    ed.assert_clean()


@pytest.mark.parametrize('entry', ['tool', 'layer'])
def test_invalid_values_are_refused_before_any_change_and_bounds_are_accepted(open_editor, entry):
    ed = open_editor(choose_template=False)
    new_empty(ed)
    open_layers(ed)
    ed.page.locator('#addTiles').click()  # empty layer: any accepted value would change it
    before = ed.summary()
    for text in INVALID:
        hide_toast(ed)
        commit_number(ed, entry, text)
        after = ed.summary()
        assert after['layers'] == before['layers'], text
        assert after['historySteps'] == before['historySteps'], text
        assert after['generation'] == before['generation'], text
        assert_controls(ed, entry, 32)  # restored, never rounded (70.5) or clamped (7, 257)
        expect(ed.page.locator('#toast')).to_be_visible()
        expect(ed.page.locator('#toast')).to_contain_text('256')
        expect(ed.page.locator(ENTRIES[entry]['offer'])).to_be_hidden()
    # Inclusive format bounds are accepted, each as exactly one step.
    for text, size, count in (('8', 8, 1), ('256', 256, 2)):
        commit_number(ed, entry, text)
        assert tiles(ed)[0]['grid'] == size and steps(ed) == before['historySteps'] + count
        assert_controls(ed, entry, size)
    assert len(tiles(ed)) == 1
    ed.assert_clean()


def test_numeric_size_without_target_changes_only_the_tool_default(open_editor):
    ed = open_editor(choose_template=False)
    new_empty(ed)
    before = ed.summary()
    commit_number(ed, 'tool', '40')
    after = ed.summary()
    assert after['layers'] == before['layers'] and after['historySteps'] == before['historySteps']
    assert after['generation'] == before['generation']
    assert_controls(ed, 'tool', 40)
    ed.click_doc(640, 640)
    (layer,) = tiles(ed)
    assert layer['grid'] == 40 and [(t['col'], t['row']) for t in layer['tiles']] == [(16, 16)]
    assert steps(ed) == before['historySteps'] + 1
    undo(ed)
    assert not tiles(ed)
    show(ed, 'tool')
    assert_controls(ed, 'tool', 40)  # transient default survives; it was never document state
    ed.assert_clean()


def test_saved_numeric_size_keeps_v1_shape_and_server_normalization(open_editor, tmp_path):
    from vtt.mapmaker_document import normalize_document

    ed = open_editor(choose_template=False)
    new_empty(ed)
    open_layers(ed)
    ed.page.locator('#addTiles').click()
    commit_number(ed, 'layer', '70')
    raw = save_file(ed, tmp_path / 'numeric.rdmap.json')
    assert raw['format'] == 'rd-mapmaker' and raw['version'] == 1
    layer = next(entry for entry in raw['layers'] if entry['kind'] == 'tiles')
    assert layer['grid'] == {'size': 70} and layer['cells'] == [] and 'items' not in layer
    normalized, _ = normalize_document(raw)
    clean = next(entry for entry in normalized['layers'] if entry['kind'] == 'tiles')
    assert clean['grid'] == {'size': 70} and clean['cells'] == []
    expect(ed.page.locator('#saveStatus')).to_have_attribute('data-state', 'saved', timeout=15000)
    ed.page.reload()
    ed.page.wait_for_selector('#restoreDialog[open]')
    ed.page.locator('#restoreYes').click()
    ed.page.wait_for_selector('#app[data-state=ready]')
    wait_until(ed, "() => (window.rdMapmaker.summary()?.layers || []).some((l) => l.kind === 'tiles' && l.grid === 70)")
    show(ed, 'tool')
    assert_controls(ed, 'tool', 70)
    show(ed, 'layer')
    assert_controls(ed, 'layer', 70)
    ed.assert_clean()


@pytest.mark.parametrize('width,language,theme', [
    (390, 'de', 'paper'), (390, 'en', 'night'), (1440, 'en', 'paper'), (1440, 'de', 'night'),
])
def test_numeric_controls_fit_panels_and_keep_canvas_stable(open_editor, width, language, theme):
    prefs = json.dumps({'schema': 1, 'language': language, 'theme': theme, 'accent': 'default'})
    ed = open_editor(width=width, choose_template=False,
                     init_script=f"localStorage.setItem('vtt.display.v1', {json.dumps(prefs)})")
    page = ed.page
    page.locator('#newEmpty').click()  # IDs keep the journey identical in both languages
    expect(page.locator('#newDialog')).to_be_hidden()
    root = page.locator('html')
    expect(root).to_have_attribute('data-vtt-theme', theme)
    expect(root).to_have_attribute('data-vtt-accent', 'default')
    expect(root).to_have_attribute('lang', language)

    def fits(selector, pane):
        box, frame = page.locator(selector).bounding_box(), page.locator(pane).bounding_box()
        assert box['width'] >= 40, selector
        assert frame['x'] - 1 <= box['x'] and box['x'] + box['width'] <= frame['x'] + frame['width'] + 1, selector
        assert box['x'] + box['width'] <= width + 1, selector

    field = show(ed, 'tool')
    expect(field).to_be_in_viewport()
    fits('#tileSizeNumber', '#pane-tool')
    canvas = page.locator('#mapCanvas').bounding_box()  # measured with this pane open
    before = ed.summary()
    commit_number(ed, 'tool', '40')
    after = ed.summary()
    assert after['layers'] == before['layers'] and after['historySteps'] == before['historySteps']
    assert_controls(ed, 'tool', 40)
    fits('#tileSizeNumber', '#pane-tool')
    fits('#tileSize', '#pane-tool')
    assert page.locator('#mapCanvas').bounding_box() == canvas
    open_layers(ed)
    page.locator('#addTiles').scroll_into_view_if_needed()
    page.locator('#addTiles').click()
    (layer,) = tiles(ed)
    assert layer['grid'] == 40  # the explicit layer button uses the committed tool default
    show(ed, 'layer')
    fits('#layerGridNumber', '#pane-layers')
    fits('#layerGrid', '#pane-layers')
    assert_controls(ed, 'layer', 40)
    canvas = page.locator('#mapCanvas').bounding_box()
    commit_number(ed, 'layer', '70')
    assert tiles(ed)[0]['grid'] == 70
    assert_controls(ed, 'layer', 70)
    fits('#layerGridNumber', '#pane-layers')
    assert page.locator('#mapCanvas').bounding_box() == canvas
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    ed.assert_clean()
