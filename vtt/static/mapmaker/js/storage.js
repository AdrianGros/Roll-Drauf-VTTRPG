globalThis.VTTUi ||= (source,parameters={}) => globalThis.VTTI18n?.literal(source,parameters) ?? source.replace(/\{([a-zA-Z0-9_]+)\}/g,(m,k)=>Object.prototype.hasOwnProperty.call(parameters,k)?String(parameters[k]):m);
globalThis.VTTUiHTML ||= source => globalThis.VTTUi(source).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
// Browser-local autosave (IndexedDB) and file download helpers.
import { NEWER_REASONS, checkCapabilities } from "./document.js";

const DB_NAME = "rd-mapmaker";
const STORE = "drafts";
const KEY = "autosave";
// R0 held slot: one record per draft key in the same store ("held:autosave",
// "held:autosave:user:<id>"). Pre-R0 code reads only the draft keys.
const HELD_PREFIX = "held:";
export const HELD_KIND = "rd-mapmaker-held-draft";
// Bounds of the exact record comparison. They are not a project-format limit:
// beyond them equality counts as unproven and every destructive step is refused.
const COMPARE_NODES = 4000000;
const COMPARE_BYTES = 512 * 1024 * 1024;
const PNG_PREFIX = "data:image/png;base64,";

export class AutosaveUnavailable extends Error {}
/** Automatic writes are paused for this scope and tab so a stored record cannot be overwritten. */
export class DraftProtected extends Error {}
/** A recovery record cannot be converted to a file without loss. */
export class RecoveryExportError extends Error {}

function requestToPromise(request) {
    return new Promise((resolve, reject) => {
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => reject(request.error || new Error(globalThis.VTTUi("IndexedDB-Fehler")));
    });
}

function isPlain(value) {
    if (value === null || typeof value !== "object") return false;
    const proto = Object.getPrototypeOf(value);
    return proto === Object.prototype || proto === null;
}

function binaryKind(value) {
    if (value instanceof ArrayBuffer) return "ab";
    if (Object.getPrototypeOf(value) === Uint8Array.prototype) return "u8";
    return null;
}

/**
 * Exact structured-value comparison of stored records: every own key in order,
 * every primitive (Object.is) and every byte of Uint8Array/ArrayBuffer leaves.
 * No hashing, no decoding, no await. Returns true (proven equal), false
 * (proven different) or null (unknown type, shared or cyclic reference, or
 * budget exhausted). Only `true` may justify a destructive step.
 */
export function exactEqual(a, b, { nodes = COMPARE_NODES, bytes = COMPARE_BYTES } = {}) {
    const seenA = new Set();
    const seenB = new Set();
    const stack = [a, b];
    while (stack.length) {
        const y = stack.pop();
        const x = stack.pop();
        nodes -= 1;
        if (nodes < 0) return null;
        const ox = x !== null && typeof x === "object";
        const oy = y !== null && typeof y === "object";
        if (!ox || !oy) {
            if (ox !== oy || !Object.is(x, y)) return false;
            continue;
        }
        if (seenA.has(x) || seenB.has(y)) return null;
        seenA.add(x);
        seenB.add(y);
        const bx = binaryKind(x);
        const by = binaryKind(y);
        if (bx || by) {
            if (!bx || !by) return isPlain(x) || isPlain(y) || Array.isArray(x) || Array.isArray(y) ? false : null;
            if (bx !== by) return false;
            let u, v;
            if (bx === "u8") {
                // Structured clone retains the complete backing buffer and the view shape.
                // Equal visible PNG bytes cannot justify dropping different retained padding.
                if (!(x.buffer instanceof ArrayBuffer) || !(y.buffer instanceof ArrayBuffer)) return null;
                if (x.byteOffset !== y.byteOffset || x.byteLength !== y.byteLength
                    || x.buffer.byteLength !== y.buffer.byteLength) return false;
                if (seenA.has(x.buffer) || seenB.has(y.buffer)) return null;
                seenA.add(x.buffer);
                seenB.add(y.buffer);
                u = new Uint8Array(x.buffer);
                v = new Uint8Array(y.buffer);
            } else {
                u = new Uint8Array(x);
                v = new Uint8Array(y);
            }
            if (u.byteLength !== v.byteLength) return false;
            bytes -= u.byteLength;
            if (bytes < 0) return null;
            for (let i = 0; i < u.length; i += 1) if (u[i] !== v[i]) return false;
            continue;
        }
        const ax = Array.isArray(x) && Object.getPrototypeOf(x) === Array.prototype;
        const ay = Array.isArray(y) && Object.getPrototypeOf(y) === Array.prototype;
        if (!(ax || isPlain(x)) || !(ay || isPlain(y))) return null;
        if (ax !== ay || (ax && x.length !== y.length)) return false;
        const keysX = Object.keys(x);
        const keysY = Object.keys(y);
        if (keysX.length !== keysY.length) return false;
        nodes -= keysX.length;
        if (nodes < 0) return null;
        for (let i = 0; i < keysX.length; i += 1) {
            if (keysX[i] !== keysY[i]) return false;
            stack.push(x[keysX[i]], y[keysY[i]]);
        }
    }
    return true;
}

/**
 * Cheap verdict for a stored ordinary draft record: null when this reader may
 * overwrite it (absent, or its document passes the header gate). Otherwise
 * {reason: "newer"|"invalid", code, tokens, message}. Reads only the record
 * shape and the three header keys; never decodes or normalizes.
 */
export function draftVerdict(record) {
    if (record === undefined) return null;
    if (!isPlain(record) || !isPlain(record.doc)) {
        return { reason: "invalid", code: "record_invalid", tokens: [], message: globalThis.VTTUi("Der Eintrag enthält keine lesbare Karte.") };
    }
    try {
        checkCapabilities(record.doc);
        return null;
    } catch (error) {
        const code = typeof error?.reason === "string" ? error.reason : "format_invalid";
        return { reason: NEWER_REASONS.includes(code) ? "newer" : "invalid", code,
            tokens: Array.isArray(error?.tokens) ? [...error.tokens] : [], message: String(error?.message || error) };
    }
}

/** Verdict for a draft whose header passed but whose full validation failed. */
export function invalidVerdict(error) {
    return { reason: "invalid", code: typeof error?.reason === "string" ? error.reason : "invalid", tokens: [], message: String(error?.message || error) };
}

export function isHeldRecord(value) {
    return isPlain(value) && value.kind === HELD_KIND && value.v === 1 && typeof value.holdId === "string"
        && value.holdId.length > 0 && Object.hasOwn(value, "draft");
}

/** The stored record itself goes into the wrapper, never a normalized reconstruction. */
function heldRecord(draft, verdict) {
    return { kind: HELD_KIND, v: 1, holdId: crypto.randomUUID(), heldAt: Date.now(), reason: verdict.reason,
        code: verdict.code, draft };
}

function protectionFor(error) {
    return error && error.name === "QuotaExceededError" ? "quota" : "error";
}

export class DraftStore {
    constructor(scope = "guest") {
        this.dbPromise = null;
        this.key = scope === "guest" ? KEY : `${KEY}:${scope}`;
        this.heldKey = HELD_PREFIX + this.key;
        // Set when a record this reader may not overwrite could not be moved;
        // automatic writes then stop for this scope and tab until an explicit discard or reload.
        this.protectedReason = null;
        this.pendingHold = null;
        this.protectionGeneration = 0;
    }

    open() {
        if (this.dbPromise) return this.dbPromise;
        this.dbPromise = new Promise((resolve, reject) => {
            let request;
            try {
                if (typeof indexedDB === "undefined" || !indexedDB) throw new Error(globalThis.VTTUi("IndexedDB fehlt"));
                request = indexedDB.open(DB_NAME, 1);
            } catch (error) {
                reject(new AutosaveUnavailable(String(error.message || error)));
                return;
            }
            request.onupgradeneeded = () => request.result.createObjectStore(STORE);
            request.onsuccess = () => {
                const db = request.result;
                // A newer page upgrading the database is never blocked by this tab.
                db.onversionchange = () => {
                    db.close();
                    if (this.dbPromise === promise) this.dbPromise = null;
                };
                resolve(db);
            };
            request.onerror = () => reject(new AutosaveUnavailable(String(request.error || "IndexedDB blockiert")));
            request.onblocked = () => reject(new AutosaveUnavailable("IndexedDB blockiert"));
        });
        const promise = this.dbPromise;
        return promise;
    }

    async load() {
        const db = await this.open();
        const tx = db.transaction(STORE, "readonly");
        return requestToPromise(tx.objectStore(STORE).get(this.key));
    }

    /** Ordinary draft and held slot from one read transaction. */
    async loadRecovery() {
        const db = await this.open();
        const store = db.transaction(STORE, "readonly").objectStore(STORE);
        const [draft, held] = await Promise.all([requestToPromise(store.get(this.key)), requestToPromise(store.get(this.heldKey))]);
        return { draft, held };
    }

    /**
     * One readwrite transaction: get every key, then `decide(store, values)`
     * runs synchronously in the last get's success callback (no await inside
     * the transaction). An exception aborts the transaction; nothing is written.
     */
    async transact(keys, decide) {
        const db = await this.open();
        return new Promise((resolve, reject) => {
            let tx;
            let result;
            let failure = null;
            try {
                tx = db.transaction(STORE, "readwrite");
                const store = tx.objectStore(STORE);
                const requests = keys.map((key) => store.get(key));
                requests[requests.length - 1].onsuccess = () => {
                    try {
                        result = decide(store, requests.map((request) => request.result));
                    } catch (error) {
                        failure = error;
                        try { tx.abort(); } catch (_ignored) { /* already finishing */ }
                    }
                };
            } catch (error) {
                reject(error);
                return;
            }
            tx.oncomplete = () => resolve(result);
            tx.onabort = () => reject(failure || tx.error || new Error(globalThis.VTTUi("Speichern abgebrochen")));
            tx.onerror = () => reject(failure || tx.error || new Error(globalThis.VTTUi("Speichern fehlgeschlagen")));
        });
    }

    /**
     * Guarded save; every call, not only the first. The current ordinary draft
     * is reread in this transaction. If this reader may not overwrite it, the
     * fresh record moves into an empty held slot (or dedups against an exactly
     * equal one) before the new record is put; an occupied, different or
     * uncomparable slot writes nothing and protects both records.
     * `releaseHoldId` deletes the held slot only if it still holds exactly that
     * id, in the same transaction that stores the opened map.
     */
    async save(record, { releaseHoldId = null } = {}) {
        if (this.protectedReason) throw new DraftProtected(this.protectedReason);
        let guarded = null;
        const protectionGeneration = this.protectionGeneration;
        let outcome;
        try {
            outcome = await this.transact([this.key, this.heldKey], (store, [current, held]) => {
                if (this.protectedReason) throw new DraftProtected(this.protectedReason);
                const verdict = draftVerdict(current);
                const releasable = releaseHoldId !== null && isHeldRecord(held) && held.holdId === releaseHoldId;
                const result = { held: null, released: false, blocked: null };
                if (verdict) {
                    guarded = { expected: current, verdict };
                    if (held === undefined || releasable) {
                        store.put(heldRecord(current, verdict), this.heldKey);
                        result.held = "held";
                        result.released = releasable;
                    } else if (isHeldRecord(held) && exactEqual(held.draft, current) === true) {
                        result.held = "already_held";
                    } else {
                        result.blocked = "occupied";
                        return result; // nothing written
                    }
                } else if (releasable) {
                    store.delete(this.heldKey);
                    result.released = true;
                }
                store.put(record, this.key);
                return result;
            });
        } catch (error) {
            if (guarded) this.pauseForHold(guarded, protectionFor(error), protectionGeneration);
            throw error;
        }
        if (outcome.blocked) {
            this.pauseForHold(guarded, outcome.blocked, protectionGeneration);
            throw new DraftProtected(this.protectedReason || outcome.blocked);
        }
        return outcome;
    }

    // Remember one already-read snapshot by reference, never a new archive/copy.
    // An older async completion must not replace a newer protection decision.
    pauseForHold(pending, reason, generation) {
        if (this.protectionGeneration !== generation) return;
        this.protectionGeneration += 1;
        this.pendingHold = pending;
        this.protectedReason = reason;
    }

    /**
     * Explicit move of a classified draft into the held slot. Requires exact
     * equality between the fresh record and `expected`; a changed or vanished
     * draft moves nothing. Outcomes: held, already_held, changed, gone,
     * occupied (protected), protected (quota/error, nothing written).
     */
    async hold(expected, verdict) {
        if (this.protectedReason === "transient") return { outcome: "protected" };
        const pending = { expected, verdict };
        this.protectionGeneration += 1;
        this.pendingHold = pending;
        let result;
        try {
            result = await this.transact([this.key, this.heldKey], (store, [current, held]) => {
                if (current === undefined) {
                    return { outcome: isHeldRecord(held) && exactEqual(held.draft, expected) === true ? "already_held" : "gone" };
                }
                const equality = exactEqual(current, expected);
                if (equality !== true) return { outcome: equality === null ? "protected" : "changed" };
                if (held === undefined) {
                    const wrapped = heldRecord(current, verdict);
                    store.put(wrapped, this.heldKey);
                    store.delete(this.key);
                    return { outcome: "held", holdId: wrapped.holdId };
                }
                if (isHeldRecord(held) && exactEqual(held.draft, current) === true) {
                    store.delete(this.key);
                    return { outcome: "already_held", holdId: held.holdId };
                }
                return { outcome: "occupied" };
            });
        } catch (error) {
            if (this.pendingHold === pending) this.protectedReason = protectionFor(error);
            if (error instanceof AutosaveUnavailable) throw error;
            return { outcome: "protected", error };
        }
        if (this.pendingHold === pending) {
            if (["held", "already_held", "gone"].includes(result.outcome)) {
                this.pendingHold = null;
                this.protectedReason = null;
            } else this.protectedReason = result.outcome;
        }
        return result;
    }

    /** Pause automatic writes after a draft failed to load for a non-validation reason. */
    protect(reason) {
        this.protectionGeneration += 1;
        this.pendingHold = null;
        this.protectedReason = reason;
    }

    /** Delete the held slot only if it still is the observed record (holdId, or exact value if malformed). */
    async discardHeld(observed) {
        const pending = this.pendingHold;
        const generation = this.protectionGeneration;
        const result = await this.transact([this.heldKey], (store, [held]) => {
            const same = isHeldRecord(observed)
                ? isHeldRecord(held) && held.holdId === observed.holdId
                : held === undefined ? false : exactEqual(held, observed);
            if (same === null) return { outcome: "protected" };
            if (same !== true) return { outcome: "stale" };
            store.delete(this.heldKey);
            return { outcome: "discarded" };
        });
        if (result.outcome === "discarded" && pending && this.pendingHold === pending
            && this.protectionGeneration === generation) {
            const retry = await this.hold(pending.expected, pending.verdict);
            return { ...result, retry: retry.outcome };
        }
        return result;
    }

    /** Delete the ordinary draft only if it is exactly the observed snapshot. */
    async discardDraft(observed) {
        const generation = this.protectionGeneration;
        const result = await this.transact([this.key], (store, [current]) => {
            const same = current === undefined ? false : exactEqual(current, observed);
            if (same === null) return { outcome: "protected" };
            if (same !== true) return { outcome: "stale" };
            store.delete(this.key);
            return { outcome: "discarded" };
        });
        if (result.outcome === "discarded" && this.protectionGeneration === generation) {
            this.protectionGeneration += 1;
            this.pendingHold = null;
            this.protectedReason = null;
        }
        return result;
    }
}

function bytesToBase64(bytes) {
    let binary = "";
    const chunk = 0x8000;
    for (let i = 0; i < bytes.length; i += chunk) binary += String.fromCharCode.apply(null, bytes.subarray(i, i + chunk));
    return btoa(binary);
}

/** Known binary leaf (layers[i] / assets[k] `pngBytes`) → `png` data URL in the same key position, bytes unchanged. */
function withPngText(entry) {
    if (!isPlain(entry) || !Object.hasOwn(entry, "pngBytes") || Object.hasOwn(entry, "png")) return entry;
    const value = entry.pngBytes;
    const kind = value !== null && typeof value === "object" ? binaryKind(value) : null;
    if (!kind) return entry;
    const bytes = kind === "u8" ? value : new Uint8Array(value);
    const out = Object.create(null);
    for (const key of Object.keys(entry)) {
        if (key === "pngBytes") out.png = PNG_PREFIX + bytesToBase64(bytes);
        else out[key] = entry[key];
    }
    return out;
}

// JSON arrays cannot retain holes, custom prototypes or non-index own keys.
function jsonArray(value) {
    if (!Array.isArray(value) || Object.getPrototypeOf(value) !== Array.prototype) return false;
    const keys = Object.keys(value);
    return keys.length === value.length && Object.getOwnPropertySymbols(value).length === 0
        && keys.every((key, index) => key === String(index));
}

/**
 * Lossless file text of a recovery record: its map document (or the whole
 * value if it has none) with only the known PNG byte leaves converted, without
 * decoding. Any other binary, non-JSON or cyclic value refuses explicitly.
 */
export function recoveryFile(record) {
    const source = isPlain(record) && isPlain(record.doc) ? record.doc : record;
    let doc = source;
    if (isPlain(source)) {
        doc = { ...source };
        for (const key of ["layers", "assets"]) {
            if (!Array.isArray(source[key])) continue;
            if (!jsonArray(source[key])) throw new RecoveryExportError("unexpected");
            doc[key] = Array.from(source[key], withPngText);
        }
    }
    let unexpected = false;
    let text;
    try {
        text = JSON.stringify(doc, function replacer(key, value) {
            const original = this[key];
            const type = typeof original;
            if (original === undefined || type === "bigint" || type === "function" || type === "symbol"
                || (type === "number" && !Number.isFinite(original))) unexpected = true;
            else if (original !== null && type === "object" && !isPlain(original)
                && !jsonArray(original)) unexpected = true;
            return unexpected ? undefined : value;
        });
    } catch (_error) {
        throw new RecoveryExportError("cyclic");
    }
    if (unexpected || typeof text !== "string") throw new RecoveryExportError("unexpected");
    return text;
}

/** Trigger a download via an <a download>; blob URLs are only used for navigation, never as image sources. */
export function downloadBlob(blob, filename) {
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    link.rel = "noopener";
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
}

export function slugify(title) {
    const slug = String(title || "karte")
        .toLowerCase()
        .replace(/ä/g, "ae").replace(/ö/g, "oe").replace(/ü/g, "ue").replace(/ß/g, "ss")
        .replace(/[^a-z0-9]+/g, "-")
        .replace(/^-+|-+$/g, "")
        .slice(0, 60);
    return slug || "karte";
}
