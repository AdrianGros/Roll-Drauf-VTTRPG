"""R0 acceptance: actual sibling tabs, versionchange and transient restore failure.

Native records and transactions remain real. The transient test injects one exception
at the ensureDocumentImages boundary through a test-local module response; all UI,
validation, protection, later saves and reloads use the actual controller.
"""
from pathlib import Path

from playwright.sync_api import expect

from tests import test_mapmaker_held_draft_browser as held

engine = held.engine
preview_origin = held.preview_origin
draft_page = held.draft_page
site = held.site
recovery_editor = held.recovery_editor


def sibling(page, module_url='/mapmaker/js/storage.js'):
    other = page.context.new_page()
    other.goto(page.url)
    other.evaluate(held.PRELUDE, module_url)
    return other


def test_two_tabs_classifying_the_same_future_draft_keep_one_exact_copy(draft_page):
    page = draft_page
    other = sibling(page)
    try:
        page.evaluate("""async () => {
            const {S, raw, record} = __r0;
            __r0.store = new S.DraftStore('user:7');
            await raw('put', __r0.store.key, record('both readers'));
            __r0.expected = await __r0.store.load();
        }""")
        other.evaluate("""async () => {
            __r0.store = new __r0.S.DraftStore('user:7');
            __r0.expected = await __r0.store.load();
        }""")
        # Both classify before either move. Native readwrite transactions serialize the moves.
        for tab in (page, other):
            tab.evaluate("""() => {
                __r0.pending = __r0.store.hold(__r0.expected, __r0.S.draftVerdict(__r0.expected));
            }""")
        outcomes = [tab.evaluate('async () => (await __r0.pending).outcome') for tab in (page, other)]
        assert sorted(outcomes) == ['already_held', 'held']
        for tab in (page, other):
            assert tab.evaluate("""async () => {
                const view = await __r0.store.loadRecovery();
                return view.draft === undefined && __r0.S.isHeldRecord(view.held)
                    && __r0.S.exactEqual(view.held.draft, __r0.expected) === true
                    && __r0.store.protectedReason === null;
            }""") is True
    finally:
        other.close()


def test_native_versionchange_closes_old_tab_and_further_saves_are_unavailable(draft_page):
    page = draft_page
    other = sibling(page)
    try:
        page.evaluate("""async () => {
            __r0.store = new __r0.S.DraftStore('user:7');
            await __r0.store.save(__r0.record('existing', 1));
            __r0.openCalls = 0;
            const open = indexedDB.open.bind(indexedDB);
            indexedDB.open = (...args) => { __r0.openCalls++; return open(...args); };
        }""")
        assert other.evaluate("""async () => {
            const db = await new Promise((resolve, reject) => {
                const request = indexedDB.open('rd-mapmaker', 2);
                request.onsuccess = () => resolve(request.result);
                request.onerror = () => reject(request.error);
            });
            __r0.upgraded = db;
            return db.version;
        }""") == 2
        result = page.evaluate("""async () => {
            const unavailable = [];
            for (let i = 0; i < 3; i++) {
                try { await __r0.store.save(__r0.record('must not write', 1)); unavailable.push(false); }
                catch (error) { unavailable.push(error instanceof __r0.S.AutosaveUnavailable); }
            }
            return {unavailable, openCalls: __r0.openCalls};
        }""")
        assert result == {'unavailable': [True, True, True], 'openCalls': 1}
        assert other.evaluate("""async () => {
            const tx = __r0.upgraded.transaction('drafts', 'readonly');
            const request = tx.objectStore('drafts').get('autosave:user:7');
            return await new Promise((resolve, reject) => {
                request.onsuccess = () => resolve(__r0.S.exactEqual(request.result, __r0.record('existing', 1)));
                request.onerror = () => reject(request.error);
            });
        }""") is True
    finally:
        other.close()


def test_second_and_third_editor_autosaves_preserve_a_sibling_tabs_newer_bytes(recovery_editor):
    page, account = recovery_editor
    other = page.context.new_page()
    other.goto(page.url.rsplit('/', 1)[0] + '/js/sha256.js')
    other.evaluate(held.PRELUDE, '/static/mapmaker/js/storage.js')
    try:
        # An initial ordinary autosave already completed in recovery_editor.
        # These future records have identical metadata/headers/length, differing in one byte only.
        write_future = """async ({account, byte}) => {
            const value = __r0.record('identical future title');
            value.library.accountId = account;
            value.doc.layers[0].pngBytes[3] = byte;
            await __r0.raw('put', 'autosave:user:' + account, value);
        }"""
        other.evaluate(write_future, {'account': account, 'byte': 23})
        page.locator('#mapTitle').fill('Second ordinary autosave')
        page.locator('#mapTitle').press('Tab')
        page.wait_for_function("""async (account) => {
            const view = await new __r0.S.DraftStore('user:' + account).loadRecovery();
            return view.draft?.doc.meta.title === 'Second ordinary autosave';
        }""", arg=account, timeout=15000)
        expect(page.locator('#saveStatus')).to_have_attribute('data-state', 'saved')
        assert other.evaluate("""async (account) => {
            const expected = __r0.record('identical future title'); expected.library.accountId = account;
            const view = await new __r0.S.DraftStore('user:' + account).loadRecovery();
            return __r0.S.exactEqual(view.held.draft, expected);
        }""", account) is True
        other.evaluate(write_future, {'account': account, 'byte': 24})
        page.locator('#mapTitle').fill('Third ordinary autosave must be refused')
        page.locator('#mapTitle').press('Tab')
        expect(page.locator('#saveStatus')).to_have_attribute('data-state', 'protected', timeout=15000)
        page.locator('#mapTitle').fill('Further edits must remain protected')
        page.locator('#mapTitle').press('Tab')
        page.wait_for_timeout(3000)
        assert other.evaluate("""async (account) => {
            const first = __r0.record('identical future title'); first.library.accountId = account;
            const next = structuredClone(first); next.doc.layers[0].pngBytes[3] = 24;
            const view = await new __r0.S.DraftStore('user:' + account).loadRecovery();
            return __r0.S.exactEqual(view.held.draft, first) === true
                && __r0.S.exactEqual(view.draft, next) === true;
        }""", account) is True
        page.locator('#fileMenuBtn').click()
        page.locator('#heldDraftBtn').click()
        expect(page.locator('#heldDraftList section')).to_have_count(2)
        for slot in ('draft', 'held'):
            row = page.locator(f'#heldDraftList section[data-slot="{slot}"]')
            expect(row).to_contain_text('identical future title')
            if slot == 'held':
                expect(row.get_by_role('button', name='Öffnen', exact=True)).to_be_disabled()
            else:
                expect(row.get_by_role('button', name='Öffnen', exact=True)).to_have_count(0)
        page.locator('#heldDraftClose').click()
    finally:
        other.close()


def test_transient_image_preparation_failure_protects_raw_draft_until_clean_reload(recovery_editor):
    page, account = recovery_editor
    record = {'savedAt': 314159, 'doc': held.VECTOR_DOCUMENT, 'fileClean': False, 'library': None}
    page.evaluate("""async ({account, record}) => {
        await __r0.raw('put', 'autosave:user:' + account, record);
    }""", {'account': account, 'record': record})
    path = Path('vtt/static/mapmaker/js/stamps.js')
    source = path.read_text()
    anchor = 'const ensureDocumentImages = async (doc) => {'
    assert source.count(anchor) == 1
    injected = source.replace(anchor, anchor + '\n throw new Error("R0 transient image preparation fixture");', 1)
    pattern = '**/static/mapmaker/js/stamps.js'
    page.route(pattern, lambda route: route.fulfill(status=200, content_type='text/javascript', body=injected))
    page.reload()
    page.wait_for_selector('#restoreDialog[open]')
    page.locator('#restoreYes').click()
    page.wait_for_selector('#errorDialog[open]')
    expect(page.locator('#errorText')).to_contain_text('R0 transient image preparation fixture')
    # The normal map chooser is the top modal after a failed restore.
    page.locator('#newEmpty').click()
    page.locator('#errorClose').click()
    page.locator('#mapTitle').fill('Cannot overwrite the failed restore')
    page.locator('#mapTitle').press('Tab')
    page.wait_for_timeout(3000)
    expect(page.locator('#saveStatus')).to_have_attribute('data-state', 'protected')
    page.evaluate(held.PRELUDE, '/static/mapmaker/js/storage.js')
    assert page.evaluate("""async ({account, expected}) => {
        const view = await new __r0.S.DraftStore('user:' + account).loadRecovery();
        return __r0.S.exactEqual(view.draft, expected) === true && view.held === undefined;
    }""", {'account': account, 'expected': record}) is True
    page.unroute(pattern)
    page.reload()
    page.wait_for_selector('#restoreDialog[open]')
    page.locator('#restoreYes').click()
    page.wait_for_selector('#app[data-state=ready]')
    expect(page.locator('#mapTitle')).to_have_value(held.VECTOR_DOCUMENT['meta']['title'])


def test_native_read_abort_cannot_be_followed_by_overwriting_the_unread_draft(recovery_editor):
    page, account = recovery_editor
    record = {'savedAt': 271828, 'doc': held.VECTOR_DOCUMENT, 'fileClean': False, 'library': None}
    page.evaluate("""async ({account, record}) => {
        await __r0.raw('put', 'autosave:user:' + account, record);
    }""", {'account': account, 'record': record})
    source = Path('vtt/static/mapmaker/js/storage.js').read_text()
    anchor = '''        const tx = db.transaction(STORE, "readonly");
        return requestToPromise(tx.objectStore(STORE).get(this.key));'''
    assert source.count(anchor) == 1
    replacement = '''        const tx = db.transaction(STORE, "readonly");
        if (!sessionStorage.getItem('r0-read-abort-injected')) {
            sessionStorage.setItem('r0-read-abort-injected', '1');
            queueMicrotask(() => tx.abort());
        }
        return requestToPromise(tx.objectStore(STORE).get(this.key));'''
    pattern = '**/static/mapmaker/js/storage.js'
    page.route(pattern, lambda route: route.fulfill(status=200, content_type='text/javascript',
                                                  body=source.replace(anchor, replacement, 1)))
    page.reload()
    page.wait_for_selector('#app[data-state=ready]')
    page.wait_for_selector('#newDialog[open]')
    assert page.evaluate("sessionStorage.getItem('r0-read-abort-injected')") == '1'
    error_seen = page.locator('#errorDialog').is_visible()
    if error_seen:
        expect(page.locator('#errorText')).to_contain_text('unverändert gespeichert')
    page.locator('#newEmpty').click()
    if error_seen:
        page.locator('#errorClose').click()
    page.locator('#mapTitle').fill('Must preserve the unread draft')
    page.locator('#mapTitle').press('Tab')
    page.wait_for_timeout(3000)
    page.evaluate(held.PRELUDE, '/static/mapmaker/js/storage.js')
    kept = page.evaluate("""async ({account, expected}) => {
        const view = await new __r0.S.DraftStore('user:' + account).loadRecovery();
        return __r0.S.exactEqual(view.draft, expected) === true && view.held === undefined;
    }""", {'account': account, 'expected': record})
    assert kept is True
    assert error_seen is True
    expect(page.locator('#saveStatus')).to_have_attribute('data-state', 'protected')
    page.unroute(pattern)
    page.reload()
    page.wait_for_selector('#restoreDialog[open]')
    page.locator('#restoreYes').click()
    page.wait_for_selector('#app[data-state=ready]')
    expect(page.locator('#mapTitle')).to_have_value(held.VECTOR_DOCUMENT['meta']['title'])
