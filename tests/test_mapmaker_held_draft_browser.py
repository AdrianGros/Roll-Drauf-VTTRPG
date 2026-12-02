"""R0 native IndexedDB preservation, conditional deletion and lossless file recovery.

Every case runs the real storage module in an isolated browser context on the disposable
static origin. Deliberate quota/abort injection wraps native put; the database transaction
and its rollback remain native. These checks complement the still-required real editor UI
journeys; they do not prove role presentation, restore dialogs or app-controller wiring.
"""
import json
from pathlib import Path

import pytest
from playwright.sync_api import expect

from tests import test_map_format_compat_browser as compat_browser
from tests import test_mapmaker_browser as map_browser
from tests import test_mapmaker_library_browser as library_browser

engine = compat_browser.engine
preview_origin = map_browser.preview_origin
site = library_browser.site
LEGACY = json.loads((Path(__file__).parent / 'fixtures/map_format/legacy/assigned-base.json').read_text())
VECTOR_DOCUMENT = next(case['normalized'] for case in LEGACY['cases'] if case['id'] == 'legacy-minimal')

PRELUDE = """async (moduleUrl) => {
    const S = await import(moduleUrl || '/mapmaker/js/storage.js');
    const raw = async (action, key, value) => {
        const db = await new Promise((resolve, reject) => {
            const r = indexedDB.open('rd-mapmaker', 1);
            r.onupgradeneeded = () => r.result.createObjectStore('drafts');
            r.onsuccess = () => resolve(r.result); r.onerror = () => reject(r.error);
        });
        try {
            return await new Promise((resolve, reject) => {
                const tx = db.transaction('drafts', action === 'get' ? 'readonly' : 'readwrite');
                const os = tx.objectStore('drafts');
                const r = action === 'get' ? os.get(key) : os.put(value, key);
                tx.oncomplete = () => resolve(r.result);
                tx.onabort = () => reject(tx.error); tx.onerror = () => reject(tx.error);
            });
        } finally { db.close(); }
    };
    const record = (marker, version = 2) => ({savedAt: 123, fileClean: false,
        library: {accountId: 7, project: null, clean: false},
        doc: {format: 'rd-mapmaker', version, ...(version === 2 ? {requires: ['zz-future']} : {}),
            meta: {title: marker}, layers: [{id: 'pixels', kind: 'raster', pngBytes: Uint8Array.of(7, 11, 19, 23)}]}});
    window.__r0 = {S, raw, record};
}"""


@pytest.fixture
def draft_page(engine, preview_origin):
    _name, browser = engine
    context = browser.new_context(viewport={'width': 1280, 'height': 900})
    page = context.new_page()
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(preview_origin + '/mapmaker/js/sha256.js')
    page.evaluate(PRELUDE)
    yield page
    context.close()
    assert errors == [], errors


def test_binary_view_backing_bytes_cannot_be_lost_by_deduplication(draft_page):
    result = draft_page.evaluate("""async () => {
        const {S, raw, record} = __r0, store = new S.DraftStore('user:7');
        const first = record('same visible bytes');
        first.doc.layers[0].pngBytes = new Uint8Array(Uint8Array.of(99, 7, 11, 19, 23, 88).buffer, 1, 4);
        const second = structuredClone(first);
        new Uint8Array(second.doc.layers[0].pngBytes.buffer)[0] = 98;
        new Uint8Array(second.doc.layers[0].pngBytes.buffer)[5] = 87;
        await raw('put', store.key, first);
        const moved = await store.hold(first, S.draftVerdict(first));
        await raw('put', store.key, second);
        const again = await store.hold(second, S.draftVerdict(second));
        const view = await store.loadRecovery();
        return {moved: moved.outcome, again: again.outcome, reason: store.protectedReason,
            equal: S.exactEqual(first, second), ordinary: view.draft && [...new Uint8Array(view.draft.doc.layers[0].pngBytes.buffer)],
            held: [...new Uint8Array(view.held.draft.doc.layers[0].pngBytes.buffer)],
            offset: view.held.draft.doc.layers[0].pngBytes.byteOffset,
            visible: [...view.held.draft.doc.layers[0].pngBytes]};
    }""")
    assert result == {'moved': 'held', 'again': 'occupied', 'reason': 'occupied', 'equal': False,
                      'ordinary': [98, 7, 11, 19, 23, 87], 'held': [99, 7, 11, 19, 23, 88],
                      'offset': 1, 'visible': [7, 11, 19, 23]}


def test_binary_view_shape_and_shared_backing_refuse_unproven_deletion(draft_page):
    result = draft_page.evaluate("""async () => {
        const {S, raw, record} = __r0, store = new S.DraftStore('user:7');
        const offsetA = new Uint8Array(Uint8Array.of(7, 11, 7, 11).buffer, 0, 2);
        const offsetB = new Uint8Array(Uint8Array.of(7, 11, 7, 11).buffer, 2, 2);
        const lengthA = new Uint8Array(Uint8Array.of(7, 11, 23).buffer, 0, 2);
        const lengthB = new Uint8Array(Uint8Array.of(7, 11, 23, 99).buffer, 0, 2);
        const viewLengthA = new Uint8Array(Uint8Array.of(7, 11, 23).buffer, 0, 2);
        const viewLengthB = new Uint8Array(Uint8Array.of(7, 11, 23).buffer, 0, 3);
        const value = record('shared backing retained'), backing = Uint8Array.of(1, 2, 3, 4).buffer;
        value.firstView = new Uint8Array(backing, 0, 2);
        value.secondView = new Uint8Array(backing, 2, 2);
        await raw('put', store.key, value);
        const snapshot = await store.load();
        const moved = await store.hold(snapshot, S.draftVerdict(snapshot));
        const view = await store.loadRecovery();
        return {offsetEqual: S.exactEqual(offsetA, offsetB), backingLengthEqual: S.exactEqual(lengthA, lengthB),
            viewLengthEqual: S.exactEqual(viewLengthA, viewLengthB),
            sharedEqual: S.exactEqual(snapshot, structuredClone(snapshot)), outcome: moved.outcome,
            protected: !!store.protectedReason, noHeld: view.held === undefined,
            bytes: [...new Uint8Array(view.draft.firstView.buffer)],
            sameBuffer: view.draft.firstView.buffer === view.draft.secondView.buffer};
    }""")
    assert result == {'offsetEqual': False, 'backingLengthEqual': False, 'viewLengthEqual': False,
                      'sharedEqual': None, 'outcome': 'protected', 'protected': True,
                      'noHeld': True, 'bytes': [1, 2, 3, 4], 'sameBuffer': True}


def test_every_save_preserves_a_newer_draft_then_protects_a_different_one(draft_page):
    result = draft_page.evaluate("""async () => {
        const {S, raw, record} = __r0, store = new S.DraftStore('user:7');
        await store.save(record('ordinary first', 1));
        const future = record('future'); await raw('put', store.key, future);
        await store.save(record('ordinary second', 1));
        const held = await raw('get', store.heldKey), ordinary = await raw('get', store.key);
        const different = structuredClone(future);
        different.doc.layers[0].pngBytes[3] ^= 1; // SAME savedAt/version/requires/byte lengths
        await raw('put', store.key, different);
        let error = null;
        try { await store.save(record('ordinary third', 1)); } catch (e) { error = e instanceof S.DraftProtected; }
        return {first: S.exactEqual(held.draft, future), id: typeof held.holdId === 'string' && !!held.holdId,
            ordinary: ordinary.doc.meta.title, error, protected: store.protectedReason,
            currentKept: S.exactEqual(await raw('get', store.key), different),
            heldKept: S.exactEqual(await raw('get', store.heldKey), held)};
    }""")
    assert result == {'first': True, 'id': True, 'ordinary': 'ordinary second', 'error': True,
                      'protected': 'occupied', 'currentKept': True, 'heldKept': True}


def test_hold_dedups_only_exact_records_and_stale_classification_moves_nothing(draft_page):
    result = draft_page.evaluate("""async () => {
        const {S, raw, record} = __r0, store = new S.DraftStore('user:7'), first = record('same');
        await raw('put', store.key, first);
        const moved = await store.hold(first, S.draftVerdict(first)), held = await raw('get', store.heldKey);
        await raw('put', store.key, first);
        const dedup = await store.hold(first, S.draftVerdict(first));
        const missing = (await raw('get', store.key)) === undefined;
        const changed = structuredClone(first); changed.library.clean = true;
        await raw('put', store.key, changed);
        const stale = await store.hold(first, S.draftVerdict(first));
        const staleKept = S.exactEqual(await raw('get', store.key), changed);
        const occupied = await store.hold(changed, S.draftVerdict(changed));
        return {moved: moved.outcome, dedup: dedup.outcome, missing, stale: stale.outcome, staleKept,
            occupied: occupied.outcome, currentKept: S.exactEqual(await raw('get', store.key), changed),
            heldKept: S.exactEqual(await raw('get', store.heldKey), held)};
    }""")
    assert result == {'moved': 'held', 'dedup': 'already_held', 'missing': True, 'stale': 'changed',
                      'staleKept': True, 'occupied': 'occupied', 'currentKept': True, 'heldKept': True}


@pytest.mark.parametrize('failure', ['quota', 'abort'])
def test_failed_native_hold_transaction_keeps_the_only_copy(draft_page, failure):
    result = draft_page.evaluate("""async (failure) => {
        const {S, raw, record} = __r0, store = new S.DraftStore('user:7'), first = record('kept');
        await raw('put', store.key, first);
        const put = IDBObjectStore.prototype.put;
        IDBObjectStore.prototype.put = function(value, key) {
            if (key !== store.heldKey) return put.call(this, value, key);
            if (failure === 'quota') throw new DOMException('synthetic quota', 'QuotaExceededError');
            const request = put.call(this, value, key); this.transaction.abort(); return request;
        };
        let outcome;
        try { outcome = await store.hold(first, S.draftVerdict(first)); }
        finally { IDBObjectStore.prototype.put = put; }
        let refused = false;
        try { await store.save(record('must not replace', 1)); } catch (e) { refused = e instanceof S.DraftProtected; }
        return {outcome: outcome.outcome, protected: !!store.protectedReason, refused,
            currentKept: S.exactEqual(await raw('get', store.key), first),
            noHeld: (await raw('get', store.heldKey)) === undefined};
    }""", failure)
    assert result == {'outcome': 'protected', 'protected': True, 'refused': True, 'currentKept': True, 'noHeld': True}


def test_stale_discard_cannot_delete_a_replacement_in_either_slot(draft_page):
    result = draft_page.evaluate("""async () => {
        const {S, raw, record} = __r0, store = new S.DraftStore('user:7'), first = record('first');
        await raw('put', store.key, first); await store.hold(first, S.draftVerdict(first));
        const observed = await raw('get', store.heldKey), replacement = structuredClone(observed);
        replacement.holdId = crypto.randomUUID(); replacement.draft.doc.layers[0].pngBytes[0] ^= 1;
        await raw('put', store.heldKey, replacement);
        const held = await store.discardHeld(observed);
        const current = record('ordinary', 1), changed = structuredClone(current);
        changed.doc.layers[0].pngBytes[0] ^= 1;
        await raw('put', store.key, changed);
        const ordinary = await store.discardDraft(current);
        return {held: held.outcome, ordinary: ordinary.outcome,
            heldKept: S.exactEqual(await raw('get', store.heldKey), replacement),
            currentKept: S.exactEqual(await raw('get', store.key), changed)};
    }""")
    assert result == {'held': 'stale', 'ordinary': 'stale', 'heldKept': True, 'currentKept': True}


def test_uncomparable_invalid_v1_draft_cannot_be_overwritten_after_failed_hold(draft_page):
    result = draft_page.evaluate("""async () => {
        const {S, raw, record} = __r0, store = new S.DraftStore('user:7'), value = record('unreadable v1', 1);
        value.doc.layers[0].pngBytes = new Blob(['the only copy']);
        await raw('put', store.key, value);
        const moved = await store.hold(value, {reason: 'invalid', code: 'invalid', tokens: [], message: 'opaque pixels'});
        let refused = false;
        try { await store.save(record('must not replace', 1)); } catch (e) { refused = e instanceof S.DraftProtected; }
        const current = await raw('get', store.key), blob = current.doc.layers[0].pngBytes;
        return {outcome: moved.outcome, refused, title: current.doc.meta.title,
            blobKept: blob instanceof Blob && await blob.text() === 'the only copy',
            noHeld: (await raw('get', store.heldKey)) === undefined};
    }""")
    assert result == {'outcome': 'protected', 'refused': True, 'title': 'unreadable v1',
                      'blobKept': True, 'noHeld': True}




def test_a_queued_save_cannot_bypass_a_newer_protection_decision(draft_page):
    result = draft_page.evaluate("""async () => {
        const {S, raw, record} = __r0, store = new S.DraftStore('user:7'), first = record('ordinary kept', 1);
        await raw('put', store.key, first); await store.open();
        const pending = store.save(record('must not overwrite', 1));
        store.protect('transient');
        let refused = false;
        try { await pending; } catch (e) { refused = e instanceof S.DraftProtected; }
        return {refused, reason: store.protectedReason, kept: S.exactEqual(await raw('get', store.key), first)};
    }""")
    assert result == {'refused': True, 'reason': 'transient', 'kept': True}


def test_discarding_another_held_record_keeps_uncomparable_ordinary_protected(draft_page):
    result = draft_page.evaluate("""async () => {
        const {S, raw, record} = __r0, store = new S.DraftStore('user:7'), first = record('old held');
        await raw('put', store.key, first); await store.hold(first, S.draftVerdict(first));
        const held = await raw('get', store.heldKey), corrupt = record('corrupt v1', 1);
        corrupt.doc.unexpected = new Blob([Uint8Array.of(3, 5, 7)]);
        await raw('put', store.key, corrupt);
        await store.hold(corrupt, S.invalidVerdict(new Error('invalid body')));
        const discarded = await store.discardHeld(held);
        let refused = false;
        try { await store.save(record('must not overwrite', 1)); } catch (e) { refused = e instanceof S.DraftProtected; }
        const current = await raw('get', store.key);
        return {discarded: discarded.outcome, refused, protected: !!store.protectedReason,
            title: current.doc.meta.title, bytes: current.doc.unexpected instanceof Blob
                ? Array.from(new Uint8Array(await current.doc.unexpected.arrayBuffer())) : null};
    }""")
    assert result == {'discarded': 'discarded', 'refused': True, 'protected': True,
                      'title': 'corrupt v1', 'bytes': [3, 5, 7]}


def test_discarding_held_retries_exact_pending_ordinary_hold_before_autosave(draft_page):
    result = draft_page.evaluate("""async () => {
        const {S, raw, record} = __r0, store = new S.DraftStore('user:7'), first = record('old held');
        await raw('put', store.key, first); await store.hold(first, S.draftVerdict(first));
        const observed = await raw('get', store.heldKey), corrupt = record('corrupt but comparable', 1);
        corrupt.doc.layers = 'not a layer array'; await raw('put', store.key, corrupt);
        const blocked = await store.hold(corrupt, S.invalidVerdict(new Error('invalid layers')));
        const discarded = await store.discardHeld(observed), held = await raw('get', store.heldKey);
        const moved = S.isHeldRecord(held) && S.exactEqual(held.draft, corrupt) === true;
        const noOrdinary = (await raw('get', store.key)) === undefined;
        await store.save(record('ordinary after safe hold', 1));
        return {blocked: blocked.outcome, discarded: discarded.outcome, moved, noOrdinary,
            unprotected: !store.protectedReason, heldKept: S.exactEqual(await raw('get', store.heldKey), held),
            current: (await raw('get', store.key)).doc.meta.title};
    }""")
    assert result == {'blocked': 'occupied', 'discarded': 'discarded', 'moved': True, 'noOrdinary': True,
                      'unprotected': True, 'heldKept': True, 'current': 'ordinary after safe hold'}


def test_release_is_conditional_and_failed_save_cannot_remove_the_held_record(draft_page):
    result = draft_page.evaluate("""async () => {
        const {S, raw, record} = __r0, store = new S.DraftStore('user:7'), future = record('future');
        await raw('put', store.key, future); await store.hold(future, S.draftVerdict(future));
        const held = await raw('get', store.heldKey), ordinary = record('ordinary', 1);
        await store.save(ordinary, {releaseHoldId: crypto.randomUUID()});
        const wrongKept = S.exactEqual(await raw('get', store.heldKey), held);
        const put = IDBObjectStore.prototype.put;
        IDBObjectStore.prototype.put = function(value, key) {
            if (key === store.key) throw new DOMException('synthetic quota', 'QuotaExceededError');
            return put.call(this, value, key);
        };
        let failed = false;
        try { await store.save(record('failed', 1), {releaseHoldId: held.holdId}); } catch (_) { failed = true; }
        finally { IDBObjectStore.prototype.put = put; }
        const rollbackHeld = S.exactEqual(await raw('get', store.heldKey), held);
        const rollbackDraft = S.exactEqual(await raw('get', store.key), ordinary);
        const final = record('opened and edited', 1);
        const saved = await store.save(final, {releaseHoldId: held.holdId});
        return {wrongKept, failed, rollbackHeld, rollbackDraft, released: saved.released,
            noHeld: (await raw('get', store.heldKey)) === undefined,
            final: S.exactEqual(await raw('get', store.key), final)};
    }""")
    assert result == {'wrongKept': True, 'failed': True, 'rollbackHeld': True, 'rollbackDraft': True,
                      'released': True, 'noHeld': True, 'final': True}


def test_scopes_and_held_slots_are_independent(draft_page):
    result = draft_page.evaluate("""async () => {
        const {S, raw, record} = __r0, stores = ['guest', 'user:7', 'user:8'].map(scope => new S.DraftStore(scope));
        for (let i = 0; i < stores.length; i++) {
            const value = record(String(i)); await raw('put', stores[i].key, value);
            await stores[i].hold(value, S.draftVerdict(value));
        }
        const views = await Promise.all(stores.map(store => store.loadRecovery()));
        const untouched = new S.DraftStore('user:9');
        return {keys: new Set(stores.map(s => s.key)).size, heldKeys: new Set(stores.map(s => s.heldKey)).size,
            titles: views.map(v => v.held.draft.doc.meta.title), noDrafts: views.every(v => v.draft === undefined),
            absent: (await untouched.load()) === undefined && (await untouched.loadRecovery()).held === undefined};
    }""")
    assert result == {'keys': 3, 'heldKeys': 3, 'titles': ['0', '1', '2'], 'noDrafts': True, 'absent': True}


def test_file_conversion_keeps_binary_and_json_fields_and_refuses_unrepresentable_values(draft_page):
    result = draft_page.evaluate("""() => {
        const {S, record} = __r0, value = record('portable'), before = structuredClone(value);
        const text = S.recoveryFile(value), parsed = JSON.parse(text), bytes = atob(parsed.layers[0].png.split(',')[1]);
        const refused = [];
        for (const extra of [new Date(0), new Blob(['x']), Uint8Array.of(1), 1n, NaN]) {
            const bad = record('unrepresentable'); bad.doc.extra = extra;
            try { S.recoveryFile(bad); refused.push(false); } catch (e) { refused.push(e instanceof S.RecoveryExportError); }
        }
        const cyclic = record('cyclic'); cyclic.doc.self = cyclic.doc;
        let cycle = false; try { S.recoveryFile(cyclic); } catch (e) { cycle = e instanceof S.RecoveryExportError; }
        const special = JSON.parse('{"__proto__":{"literal":"kept"},"constructor":"literal value"}');
        special.pngBytes = Uint8Array.of(3, 5, 7);
        const withSpecial = record('keys'); withSpecial.doc.assets = [special];
        const exported = JSON.parse(S.recoveryFile(withSpecial)).assets[0];
        return {bytes: [...bytes].map(c => c.charCodeAt(0)), same: S.exactEqual(value, before), title: parsed.meta.title,
            refused, cycle, cycleKept: cyclic.doc.self === cyclic.doc,
            special: Object.hasOwn(exported, '__proto__') && exported.__proto__.literal === 'kept'
                && exported.constructor === 'literal value'};
    }""")
    assert result == {'bytes': [7, 11, 19, 23], 'same': True, 'title': 'portable', 'refused': [True] * 5,
                      'cycle': True, 'cycleKept': True, 'special': True}



def test_recovery_refuses_array_data_json_cannot_represent(draft_page):
    result = draft_page.evaluate("""async () => {
        const {S, raw, record} = __r0, results = [];
        for (const location of ['layers', 'assets', 'meta']) {
            const value = record('non-JSON array'), array = [{literal: 'kept'}];
            array.extra = 'must not disappear'; value.doc[location] = array;
            await raw('put', 'array-case', value);
            const stored = await raw('get', 'array-case');
            let refused = false;
            try { S.recoveryFile(stored); } catch (e) { refused = e instanceof S.RecoveryExportError; }
            results.push({location, refused, original: stored.doc[location].extra,
                kept: S.exactEqual(await raw('get', 'array-case'), stored)});
        }
        return results;
    }""")
    assert result == [{'location': location, 'refused': True, 'original': 'must not disappear', 'kept': True}
                      for location in ['layers', 'assets', 'meta']]



def test_uncomparable_discard_reports_protection_and_keeps_each_raw_value(draft_page):
    result = draft_page.evaluate("""async () => {
        const {S, raw, record} = __r0, results = [];
        for (const slot of ['draft', 'held']) {
            const store = new S.DraftStore('user:7'), value = record('opaque raw value', 1);
            value.opaque = new Blob([Uint8Array.of(17, 23, 31)]);
            const key = slot === 'draft' ? store.key : store.heldKey;
            await raw('put', key, value); store.protect('transient');
            const observed = await raw('get', key);
            const discarded = slot === 'draft' ? await store.discardDraft(observed) : await store.discardHeld(observed);
            const kept = await raw('get', key);
            results.push({slot, outcome: discarded.outcome, title: kept.doc.meta.title,
                bytes: Array.from(new Uint8Array(await kept.opaque.arrayBuffer())), reason: store.protectedReason});
        }
        return results;
    }""")
    assert result == [{'slot': slot, 'outcome': 'protected', 'title': 'opaque raw value',
                       'bytes': [17, 23, 31], 'reason': 'transient'} for slot in ['draft', 'held']]


def test_large_opaque_draft_moves_and_downloads_without_byte_loss(draft_page):
    result = draft_page.evaluate("""async () => {
        const {S, raw, record} = __r0, store = new S.DraftStore('user:7'), value = record('large opaque');
        const pixels = new Uint8Array(45 * 1024 * 1024);
        for (let i = 0; i < pixels.length; i++) pixels[i] = (i * 13 + (i >>> 8)) & 255;
        value.doc.layers[0].pngBytes = pixels;
        await raw('put', store.key, value);
        const moved = await store.hold(value, S.draftVerdict(value)), held = await raw('get', store.heldKey);
        const same = S.exactEqual(held.draft, value), parsed = JSON.parse(S.recoveryFile(held.draft));
        const decoded = atob(parsed.layers[0].png.split(',')[1]);
        let exact = decoded.length === pixels.length;
        for (let i = 0; exact && i < pixels.length; i++) if (decoded.charCodeAt(i) !== pixels[i]) exact = false;
        return {moved: moved.outcome, same, bytes: decoded.length, exact,
            noDraft: (await raw('get', store.key)) === undefined,
            heldStillThere: S.exactEqual(await raw('get', store.heldKey), held)};
    }""")
    assert result == {'moved': 'held', 'same': True, 'bytes': 45 * 1024 * 1024, 'exact': True,
                      'noDraft': True, 'heldStillThere': True}


@pytest.fixture
def recovery_editor(engine, site):
    _name, browser = engine
    page, errors = site[3](browser)
    page.locator('#newEmpty').click()
    page.locator('#mapTitle').fill('R0 Recovery fixture')
    expect(page.locator('#saveStatus')).to_have_attribute('data-state', 'saved', timeout=15000)
    page.evaluate(PRELUDE, '/static/mapmaker/js/storage.js')
    yield page, site[1][0]
    library_browser.clean(page, errors)


def test_real_editor_keeps_newer_draft_downloads_it_and_prefers_ordinary_restore(recovery_editor, tmp_path):
    page, account = recovery_editor
    seeded = page.evaluate("""async ({source, account}) => {
        const doc = structuredClone(source); doc.version = 2; doc.requires = ['zz-future'];
        doc.meta.title = 'Future <kept>';
        const record = {savedAt: 123, doc, fileClean: false, library: {accountId: account, project: null, clean: false}};
        await __r0.raw('put', 'autosave:user:' + account, record);
        return record;
    }""", {'source': VECTOR_DOCUMENT, 'account': account})
    page.reload()
    page.wait_for_selector('#errorDialog[open]')
    expect(page.locator('#errorText')).to_contain_text('zz-future')
    expect(page.locator('#restoreDialog')).to_be_hidden()
    page.wait_for_selector('#newDialog[open]')
    page.locator('#newEmpty').click()
    page.locator('#errorClose').click()
    page.evaluate(PRELUDE, '/static/mapmaker/js/storage.js')
    page.locator('#fileMenuBtn').click()
    page.locator('#heldDraftBtn').click()
    held = page.locator('#heldDraftList section[data-slot="held"]')
    expect(held).to_contain_text('Future <kept>')
    expect(held.get_by_role('button', name='Öffnen', exact=True)).to_be_disabled()
    with page.expect_download() as downloaded:
        held.get_by_role('button', name='Als Datei herunterladen', exact=True).click()
    target = tmp_path / 'future-recovered.rdmap.json'
    downloaded.value.save_as(target)
    assert json.loads(target.read_text()) == seeded['doc']
    assert page.evaluate("""async ({account, expected}) => {
        const store = new __r0.S.DraftStore('user:' + account);
        return __r0.S.exactEqual((await store.loadRecovery()).held.draft, expected);
    }""", {'account': account, 'expected': seeded}) is True
    page.locator('#heldDraftClose').click()
    page.locator('#mapTitle').fill('Ordinary takes precedence')
    page.locator('#mapTitle').press('Tab')
    expect(page.locator('#saveStatus')).to_have_attribute('data-state', 'saved', timeout=15000)
    page.reload()
    page.wait_for_selector('#restoreDialog[open]')
    page.locator('#restoreYes').click()
    page.wait_for_selector('#app[data-state=ready]')
    expect(page.locator('#mapTitle')).to_have_value('Ordinary takes precedence')
    page.evaluate(PRELUDE, '/static/mapmaker/js/storage.js')
    assert page.evaluate("""async ({account, expected}) => {
        const view = await new __r0.S.DraftStore('user:' + account).loadRecovery();
        return view.draft.doc.meta.title === 'Ordinary takes precedence' && __r0.S.exactEqual(view.held.draft, expected);
    }""", {'account': account, 'expected': seeded}) is True


def test_real_editor_opens_readable_held_map_and_releases_only_after_autosave(recovery_editor):
    page, account = recovery_editor
    held_id = page.evaluate("""async ({source, account}) => {
        const doc = structuredClone(source); doc.meta.title = 'Opened recovery';
        const record = {savedAt: 123, doc, fileClean: false, library: {accountId: account, project: null, clean: false}};
        const store = new __r0.S.DraftStore('user:' + account);
        await __r0.raw('put', store.key, record);
        await store.hold(record, {reason: 'invalid', code: 'invalid', tokens: [], message: 'previous reader'});
        return (await store.loadRecovery()).held.holdId;
    }""", {'source': VECTOR_DOCUMENT, 'account': account})
    # Reload exposes the normal File entry from persisted state; the held map never auto-opens.
    page.reload()
    page.wait_for_selector('#app[data-state=ready]')
    page.locator('#newEmpty').click()
    page.locator('#mapTitle').fill('Unsaved ordinary map before recovery')
    page.locator('#fileMenuBtn').click()
    page.locator('#heldDraftBtn').click()
    held = page.locator('#heldDraftList section[data-slot="held"]')
    expect(held).to_contain_text('Opened recovery')
    expect(held.get_by_role('button', name='Öffnen', exact=True)).to_be_enabled()
    held.get_by_role('button', name='Öffnen', exact=True).click()
    page.wait_for_selector('#replaceDialog[open]')
    page.locator('#replaceDiscard').click()
    expect(page.locator('#mapTitle')).to_have_value('Opened recovery')
    expect(page.locator('#heldDraftDialog')).to_be_hidden()
    expect(page.locator('#saveStatus')).to_have_attribute('data-state', 'saved', timeout=15000)
    page.evaluate(PRELUDE, '/static/mapmaker/js/storage.js')
    result = page.evaluate("""async ({account, heldId}) => {
        const view = await new __r0.S.DraftStore('user:' + account).loadRecovery();
        return {title: view.draft.doc.meta.title, noHeld: view.held === undefined, openedIdWasPresent: !!heldId};
    }""", {'account': account, 'heldId': held_id})
    assert result == {'title': 'Opened recovery', 'noHeld': True, 'openedIdWasPresent': True}


def test_real_editor_explains_uncomparable_refusal_without_deleting_the_raw_record(recovery_editor):
    page, account = recovery_editor
    page.evaluate("""async ({source, account}) => {
        const value = {savedAt: 123, doc: structuredClone(source), opaque: new Blob([Uint8Array.of(17, 23, 31)])};
        value.doc.meta.title = 'Opaque malformed record';
        await __r0.raw('put', 'held:autosave:user:' + account, value);
    }""", {'source': VECTOR_DOCUMENT, 'account': account})
    page.reload()
    page.wait_for_selector('#restoreDialog[open]')
    page.locator('#restoreYes').click()
    page.wait_for_selector('#app[data-state=ready]')
    page.evaluate(PRELUDE, '/static/mapmaker/js/storage.js')
    page.locator('#fileMenuBtn').click()
    page.locator('#heldDraftBtn').click()
    held = page.locator('#heldDraftList section[data-slot="held"]')
    expect(held).to_contain_text('Opaque malformed record')
    expect(held.get_by_role('button', name='Öffnen', exact=True)).to_be_disabled()
    held.get_by_role('button', name='Löschen …', exact=True).click()
    page.locator('#heldDraftConfirmYes').click()
    expect(page.locator('#heldDraftStatus')).to_contain_text('nicht sicher gelöscht')
    expect(held).to_contain_text('Opaque malformed record')
    kept = page.evaluate("""async (account) => {
        const value = await __r0.raw('get', 'held:autosave:user:' + account);
        return {title: value.doc.meta.title, bytes: Array.from(new Uint8Array(await value.opaque.arrayBuffer()))};
    }""", account)
    assert kept == {'title': 'Opaque malformed record', 'bytes': [17, 23, 31]}
