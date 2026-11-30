"""FV01 species option descriptions: exact English source cells or the honest German fallback.

Contract: docs/DADM_APPLY_FV01_SPECIES_DESCRIPTIONS_2026-11-30.md
"""
import json

import pytest

import tests.test_srd_creator_browser as creator_browser
from vtt.rules_content.creator_rules import load_creator_data

# Reuse the shared fixtures without re-importing names that test arguments would shadow.
site = creator_browser.site
wiz = creator_browser.wiz

ZWSP = chr(0x200b)  # Preserved verbatim from the Drow source cell.
SPECIES = {'Elf': 'character-origins.species.elf', 'Tiefling': 'character-origins.species.tiefling'}
ENGLISH = {
    ('Elf', 'drow'): 'The range of your Darkvision increases to 120 feet. ' + ZWSP + ' You also know the Dancing Lights cantrip.',
    ('Elf', 'hochelf'): 'You know the Prestidigitation cantrip. Whenever you finish a Long Rest, you can replace that cantrip with a different cantrip from the Wizard spell list.',
    ('Elf', 'waldelf'): 'Your Speed increases to 35 feet. You also know the Druidcraft cantrip.',
    ('Tiefling', 'abyssisch'): 'You have Resistance to Poison damage. You also know the Poison Spray cantrip.',
    ('Tiefling', 'chthonisch'): 'You have Resistance to Necrotic damage. You also know the Chill Touch cantrip.',
    ('Tiefling', 'infernalisch'): 'You have Resistance to Fire damage. You also know the Fire Bolt cantrip.',
}
NOTE = '.sc-detail div:has(#scSpc-lineage) > p.sc-muted'


def german(species, option_id):
    entry = next(s for s in load_creator_data()['species'] if s['id'] == SPECIES[species])
    lineage = next(c for c in entry['choices'] if c['id'] == 'lineage')
    return next(o for o in lineage['options'] if o['id'] == option_id)['description']


def prefs(page, ui, content):
    # Only the first load is seeded so live switches persist across reload.
    value = json.dumps(json.dumps({'language': ui, 'contentLanguage': content}))
    page.add_init_script("if(!localStorage.getItem('vtt.display.v1'))localStorage.setItem('vtt.display.v1'," + value + ")")


def snapshot(page):
    return page.evaluate("() => {const a=SrdCreator.app;return {data:a.data,state:a.draft.state,evaluation:a.evaluation,id:a.draft.id,version:a.draft.version}}")


def open_origin_step(page, origin):
    page.goto(origin + '/srd-creator');page.locator('#scNewGuided').click()
    page.locator('#scSteps button').nth(1).click()
    page.wait_for_function("() => ['canonical','ready','fallback'].includes(SrdCreator.app.localeState)")


def expect_note(page, text, lang, notice):
    # Compare raw textContent: Playwright text matchers normalise the source zero-width space.
    page.wait_for_function('([sel,text]) => document.querySelector(sel)?.textContent===text', arg=[NOTE + ' > span', text])
    span = page.locator(NOTE + ' > span')
    assert span.get_attribute('lang') == lang
    assert span.evaluate('node => node.children.length') == 0
    assert page.locator(NOTE + ' > small').count() == (1 if notice else 0)


@pytest.mark.parametrize(('ui', 'content', 'resolved'), [
    ('de', 'de', 'de'), ('de', 'en', 'en'), ('en', 'de', 'de'), ('en', 'en', 'en'), ('de', 'auto', 'de'), ('en', 'auto', 'en'),
])
def test_all_six_descriptions_follow_the_rules_language(wiz, ui, content, resolved):
    page, origin, app, info = wiz;prefs(page, ui, content)
    open_origin_step(page, origin)
    assert page.evaluate('SrdCreator.app.localeState') == ('ready' if resolved == 'en' else 'canonical')
    for (species, option_id), english in ENGLISH.items():
        page.get_by_role('button', name=species, exact=False).first.click()
        page.locator('#scSpc-lineage').select_option(option_id)
        expect_note(page, english if resolved == 'en' else german(species, option_id), resolved, False)
        assert page.locator('#scSpc-lineage option:checked').get_attribute('lang') == resolved
    assert page.evaluate('document.documentElement.lang') == ui
    # Display text never replaces the canonical German description used by the creator data.
    for species, species_id in SPECIES.items():
        shown = page.evaluate("(id) => SrdCreator.L.species[id].choices.find(c=>c.id==='lineage').options.map(o=>[o.id,o.description])", species_id)
        assert shown == [[option_id, german(species, option_id)] for option_id, _ in shown]


def test_live_switch_saved_draft_reload_and_auto_keep_canonical_state(wiz):
    from playwright.sync_api import expect
    page, origin, app, info = wiz;prefs(page, 'de', 'en')
    open_origin_step(page, origin)
    page.get_by_role('button', name='Tiefling', exact=False).first.click()
    control = page.locator('#scSpc-lineage');control.select_option('chthonisch')
    expect_note(page, ENGLISH[('Tiefling', 'chthonisch')], 'en', False)
    page.wait_for_function('() => !SrdCreator.app.dirty && !SrdCreator.app.saving')
    before = snapshot(page);control.focus()
    for language, state, text, lang in [('de', 'canonical', german('Tiefling', 'chthonisch'), 'de'),
                                        ('en', 'ready', ENGLISH[('Tiefling', 'chthonisch')], 'en')]:
        page.evaluate('(language) => VTTDisplay.update({contentLanguage:language})', language)
        page.wait_for_function('(state) => SrdCreator.app.localeState===state', arg=state)
        expect_note(page, text, lang, False)
        expect(control).to_be_focused();assert snapshot(page) == before
    page.reload();expect(control).to_have_value('chthonisch')
    expect_note(page, ENGLISH[('Tiefling', 'chthonisch')], 'en', False)
    assert snapshot(page) == before
    # Auto follows the German site language in this journey.
    page.evaluate("VTTDisplay.update({contentLanguage:'auto'})")
    page.wait_for_function("() => SrdCreator.app.localeState==='canonical'")
    expect_note(page, german('Tiefling', 'chthonisch'), 'de', False)
    assert snapshot(page) == before
    assert page.evaluate('SrdCreator.app.draft.state.species.choices.lineage') == 'chthonisch'
    assert page.evaluate('document.documentElement.lang') == 'de'


@pytest.mark.parametrize('mode', ['unmapped', 'absent', 'unavailable'])
def test_missing_mapping_or_overlay_keeps_marked_german_fallback(wiz, mode):
    # Preserves the original missing-source fallback invariant now that the six real cells are mapped.
    from playwright.sync_api import expect
    page, origin, app, info = wiz;prefs(page, 'en', 'en')
    drow = SPECIES['Elf'] + '/lineage/drow'

    def overlay(route):
        if mode == 'unavailable':
            return route.fulfill(status=503, json={'error': 'creator_display_unavailable'})
        value = route.fetch().json()
        if mode == 'unmapped':
            del value['speciesOptionDescriptions'][drow]
        else:
            del value['speciesOptionDescriptions']
        return route.fulfill(status=200, json=value)
    page.route('**/creator-display?*', overlay)
    open_origin_step(page, origin)
    page.get_by_role('button', name='Elf', exact=False).first.click()
    control = page.locator('#scSpc-lineage');control.select_option('drow')
    expect_note(page, german('Elf', 'drow'), 'de', True)
    page.wait_for_function('() => !SrdCreator.app.dirty && !SrdCreator.app.saving')
    assert page.evaluate('SrdCreator.app.draft.state.species.choices.lineage') == 'drow'
    control.select_option('hochelf')
    if mode == 'unmapped':
        expect_note(page, ENGLISH[('Elf', 'hochelf')], 'en', False)
    else:
        expect_note(page, german('Elf', 'hochelf'), 'de', True)
    if mode == 'unavailable':
        expect(page.locator('#scLocaleStatus')).to_be_visible()
        expect(control.locator('option:checked')).to_have_text('Hochelf')
    else:
        expect(control.locator('option:checked')).to_have_text('High Elf')
        expect(control.locator('option:checked')).to_have_attribute('lang', 'en')


def test_homebrew_reusing_canonical_ids_stays_literal_and_escaped(wiz):
    page, origin, app, info = wiz;prefs(page, 'en', 'en')
    open_origin_step(page, origin)
    page.get_by_role('button', name='Elf', exact=False).first.click()
    page.locator('#scSpc-lineage').select_option('drow')
    expect_note(page, ENGLISH[('Elf', 'drow')], 'en', False)
    page.wait_for_function('() => !SrdCreator.app.dirty && !SrdCreator.app.saving')
    before = snapshot(page)
    authored = '<img src=x onerror="window.__fv01Injected=1"> Eigene Drow & <b>Regel</b>'
    # A test-owned homebrew view record deliberately reuses the canonical species/choice/option IDs.
    page.evaluate("""(authored) => {
        const SC=SrdCreator,id='character-origins.species.elf',s=SC.L.species[id];window.__fv01Canonical=s;
        SC.L.species[id]={...s,homebrew:true,choices:s.choices.map(c=>c.id!=='lineage'?c:
            {...c,options:c.options.map(o=>o.id==='drow'?{...o,description:authored}:o)})};
        SC.renderAll(true);
    }""", authored)
    expect_note(page, authored, None, False)
    assert page.evaluate('window.__fv01Injected') is None
    helper = page.evaluate("""() => {
        const SC=SrdCreator,id='character-origins.species.elf',lineage={id:'lineage'};
        const own=SC.speciesOptionDescription(SC.L.species[id],lineage,{id:'drow',description:'Charaktere'});
        const unknown=SC.speciesOptionDescription(window.__fv01Canonical,lineage,{id:'mondelf',description:'Mondlicht'});
        const mapped=SC.speciesOptionDescription(window.__fv01Canonical,lineage,{id:'hochelf',description:'Hochelf'});
        return {own:[own.text,own.lang===undefined,own.fallback],unknown:[unknown.text,unknown.lang,unknown.fallback],
                mapped:[mapped.text,mapped.lang,mapped.fallback]};
    }""")
    assert helper == {'own': ['Charaktere', True, False], 'unknown': ['Mondlicht', 'de', True],
                      'mapped': [ENGLISH[('Elf', 'hochelf')], 'en', False]}
    page.evaluate("() => {SrdCreator.L.species['character-origins.species.elf']=window.__fv01Canonical;SrdCreator.renderAll(true);}")
    expect_note(page, ENGLISH[('Elf', 'drow')], 'en', False)
    assert snapshot(page) == before
