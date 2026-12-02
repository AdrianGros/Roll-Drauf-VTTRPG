"""Normal Maps recovery through two synthetic DM/Player browser profiles.

Only a test-profile local draft is seeded. No response overrides, app-controller mutation,
server map publication, real-user data or original artwork is involved.
"""
import copy
import json
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(os.environ['PROOF_ROOT'])
ORIGIN = 'https://vtt.roll-drauf.de'
COMBOS = [('chromium', 'dm', 1440, 'de', 'night'), ('firefox', 'player', 390, 'en', 'paper')]
FUTURE = {'format': 'rd-mapmaker', 'version': 2, 'requires': ['zz-future'],
          'meta': {'title': 'R0 future QA', 'seed': 0, 'created': '', 'modified': ''},
          'size': {'w': 256, 'h': 256}, 'sea': {'top': '#2f5d6e', 'bottom': '#7fa9a8'},
          'layers': [{'id': 'labels', 'name': 'Places', 'kind': 'labels', 'visible': True,
                      'opacity': 1, 'effects': {'coast': False}, 'items': []}],
          'futureExtra': {'literal': '<kept> & ü', 'values': [5, True, None]}}

RAW = """async ({key, value, write}) => {
    const db = await new Promise((resolve, reject) => {
        const request=indexedDB.open('rd-mapmaker',1);
        request.onupgradeneeded=()=>request.result.createObjectStore('drafts');
        request.onsuccess=()=>resolve(request.result);request.onerror=()=>reject(request.error);
    });
    try {return await new Promise((resolve,reject)=>{
        const tx=db.transaction('drafts',write?'readwrite':'readonly');
        const store=tx.objectStore('drafts'), request=write?store.put(value,key):store.get(key);
        tx.oncomplete=()=>resolve(request.result === undefined ? null : request.result);
        tx.onabort=()=>reject(tx.error);tx.onerror=()=>reject(tx.error);
    });}finally{db.close();}
}"""


def journey(playwright, fixture, combo):
    engine, role, width, language, theme = combo
    label = f'{role}-{engine}-{width}-{language}-{theme}'
    browser = getattr(playwright, engine).launch(headless=True, **({'args': ['--no-sandbox']} if engine == 'chromium' else {}))
    context = browser.new_context(viewport={'width': width, 'height': 1000}, reduced_motion='reduce', accept_downloads=True)
    auth = fixture['users'][role]
    context.add_cookies([
        {'name': 'access_token_cookie', 'value': auth['token'], 'url': ORIGIN, 'httpOnly': True, 'secure': True},
        {'name': 'csrf_access_token', 'value': auth['csrf'], 'url': ORIGIN, 'secure': True}])
    prefs = json.dumps({'schema': 1, 'language': language, 'theme': theme, 'accent': 'default'})
    context.add_init_script('if (!localStorage.getItem("vtt.display.v1")) localStorage.setItem("vtt.display.v1", ' + json.dumps(prefs) + ');')
    page = context.new_page()
    page.set_default_timeout(30000)
    page.on('dialog', lambda dialog: dialog.accept())
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    draft_key = f'autosave:user:{auth["id"]}'
    held_key = 'held:' + draft_key
    doc = copy.deepcopy(FUTURE)
    doc['meta']['title'] += ' ' + role
    draft = {'savedAt': 314159, 'doc': doc, 'fileClean': False,
             'library': {'accountId': auth['id'], 'project': None, 'clean': False}}
    try:
        page.goto(ORIGIN + '/dashboard')
        # Fresh profile, before its first Mapmaker: there is no old editor that could save on leave.
        page.evaluate(RAW, {'key': draft_key, 'value': draft, 'write': True})
        page.locator('.book-dashboard-ribbon:visible a[href="/mapmaker"]').click()
        page.wait_for_url(ORIGIN + '/static/mapmaker/index.html', wait_until='load')
        page.wait_for_selector('#app[data-state=ready]')
        page.wait_for_selector('#newDialog[open]')
        expect(page.locator('#errorText')).to_contain_text('zz-future')
        expect(page.locator('#restoreDialog')).to_be_hidden()
        page.locator('#newEmpty').click()
        page.locator('#errorClose').click()
        page.locator('#fileMenuBtn').click()
        page.locator('#heldDraftBtn').click()
        row = page.locator('#heldDraftList section[data-slot="held"]')
        expect(row).to_contain_text(doc['meta']['title'])
        expect(row.get_by_role('button', name='Open' if language == 'en' else 'Öffnen', exact=True)).to_be_disabled()
        page.screenshot(path=str(ROOT / f'{label}-held.png'))
        with page.expect_download() as downloaded:
            row.get_by_role('button', name='Download as file' if language == 'en' else 'Als Datei herunterladen', exact=True).click()
        recovered = ROOT / f'{label}-recovered.rdmap.json'
        downloaded.value.save_as(recovered)
        assert json.loads(recovered.read_text()) == doc
        held = page.evaluate(RAW, {'key': held_key, 'write': False})
        assert held['draft'] == draft and held['holdId']
        page.locator('#heldDraftClose').click()
        title = 'R0 ordinary QA ' + role
        page.locator('#mapTitle').fill(title)
        page.locator('#mapTitle').press('Tab')
        expect(page.locator('#saveStatus')).to_have_attribute('data-state', 'saved', timeout=15000)
        page.reload()
        page.wait_for_selector('#restoreDialog[open]')
        page.locator('#restoreYes').click()
        page.wait_for_selector('#app[data-state=ready]')
        expect(page.locator('#mapTitle')).to_have_value(title)
        page.locator('#fileMenuBtn').click()
        page.locator('#heldDraftBtn').click()
        row = page.locator('#heldDraftList section[data-slot="held"]')
        expect(row).to_contain_text(doc['meta']['title'])
        row.get_by_role('button', name='Delete …' if language == 'en' else 'Löschen …', exact=True).click()
        page.locator('#heldDraftConfirmYes').click()
        page.locator('#heldDraftClose').click()
        expect(page.locator('#heldDraftBtn')).to_have_attribute('hidden', '')
        assert page.evaluate(RAW, {'key': held_key, 'write': False}) is None
        expect(page.locator('#saveStatus')).to_have_attribute('data-state', 'saved', timeout=15000)
        before = page.evaluate('rdMapmaker.summary()')
        with page.expect_file_chooser() as chooser:
            page.locator('#importActionBtn').click()
        chooser.value.set_files(recovered)
        page.wait_for_selector('#errorDialog[open]')
        expect(page.locator('#errorText')).to_contain_text('zz-future')
        page.locator('#errorClose').click()
        after = page.evaluate('rdMapmaker.summary()')
        for key in ['title', 'generation', 'historySteps', 'localGeneration']:
            assert before[key] == after[key], (key, before[key], after[key])
        ordinary = page.evaluate(RAW, {'key': draft_key, 'write': False})
        assert ordinary['doc']['version'] == 1 and 'requires' not in ordinary['doc']
        assert ordinary['doc']['meta']['title'] == title
        assert not errors, errors
        page.screenshot(path=str(ROOT / f'{label}-restored.png'))
        return {'role': role, 'engine': engine, 'width': width, 'language': language, 'theme': theme,
                'future_download_exact': True, 'ordinary_restore_precedence': True, 'conditional_delete': True,
                'unsupported_file_refused_without_change': True, 'page_errors': errors, 'status': 'pass'}
    finally:
        context.close()
        browser.close()


fixture = json.loads(Path(os.environ['R0_PRIVATE_CREDENTIALS']).read_text())
result = {'status': 'running', 'scope': 'two normal live DM/Player Maps/recovery/restore/file-refusal journeys', 'journeys': []}
try:
    with sync_playwright() as playwright:
        for combo in COMBOS:
            result['journeys'].append(journey(playwright, fixture, combo))
            (ROOT / 'live.json').write_text(json.dumps(result, indent=2) + '\n')
    result['status'] = 'pass'
except BaseException as error:
    result['status'] = 'red'
    result['failure'] = str(error)
    raise
finally:
    (ROOT / 'live.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'status': result['status'], 'journeys': len(result['journeys'])}))
