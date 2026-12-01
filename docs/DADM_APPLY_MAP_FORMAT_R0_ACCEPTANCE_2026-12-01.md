# R0 compatibility and recovery: coordinator acceptance with required corrections

Status: bounded Apply accepted for implementation with the authoritative contracts below.
Permanent. Input: actual Claude R0-only draft, success/is_error=false42turns, one named document
written/edited. The shared798line draft's future token slices remain unaccepted proposals.
No R0 code or runtime check is implemented by this record. Whole FV05/FV09/FV10/FV18 stay open.

The R0 draft supplies the cheap header gate, reason classification, empty production registry,
atomic per-scope held slot, explicit recovery menu, protected failure state, same-baseline legacy
comparisons, bounded stale-reader disclosure and migration-free rollout. Accept those boundaries,
with these corrections; the clauses below override conflicting draft prose and examples.

## 1. Exact identity and transaction checks

The draft's savedAt/version/requires/byte-count string is NOT a record identity. Two different
maps can have all those values equal. Never use it to overwrite, deduplicate, discard or release.

- Every newly created held record gets a fresh cryptographic holdId (crypto.randomUUID) minted
  for that transaction. It is stable for that slot value, distinct from document/item IDs and
  never a permission token. Opening a held record remembers its holdId; autosave may release only
  that exact holdId in the same transaction that stores the opened/edited map successfully.
- hold(expectedDraft, classification) rereads the ordinary draft in its readwrite transaction.
  A destructive move for an earlier classification requires exact structured-value equality
  with expectedDraft, including every field and all binary bytes. No timestamp/length shortcut.
  The current record itself is put into the held wrapper, never a normalized reconstruction.
- A same-record dedup is allowed only after exact structured-value equality. Different content,
  including same timestamp/length with one changed byte, is not deduped. If a held slot differs,
  preserve both records and enter protected mode. Unknown/uncomparable structured-clone types
  are conservatively kept/protected, never treated as equal. Current ordinary records use JSON
  objects/arrays/primitives and PNG Uint8Array/ArrayBuffer leaves; exact comparison is bounded
  and does not hash/decode PNG or await inside an IndexedDB transaction. Use cycle detection and
  an operation budget; inability to prove equality refuses the destructive action and preserves
  every record. That comparison budget is not a new project-format acceptance limit.
- Explicit discard is conditional too: recheck the selected held holdId or the exact observed
  ordinary snapshot inside the transaction. If it changed after the dialog/confirmation, delete
  nothing, report a stale recovery view and refresh. Never discard an unseen replacement.
- If a draft changed or vanished during a restore classification, move nothing. Refresh the
  actual held/current state; no unchecked inspected flag may bypass later write protection.

Acceptance includes deterministic same-header/same-length/different-pixel and differing library
metadata collisions, stale confirmation, and held-slot replacement between open and autosave.

## 2. Guard every save, not only the first

The draft's first-write-only guard leaves an already-open R0 tab able to overwrite a newer v2
draft on a later save. That is avoidable and is not accepted as a residual format-loss risk.

Every DraftStore.save starts one readwrite transaction with get(current draft). Run the cheap
header/capability check on that current record before put. If it is unsupported by this reader,
atomically preserve that fresh current record into the held slot and then put the new ordinary
record. An empty held slot is usable; an exactly equal held draft may dedup; a different or
uncomparable occupied slot aborts the transaction and protects both records. Any quota/error/abort
keeps the previous draft and held values intact and pauses automatic writes for that scope/tab.
No await, image decode or full document normalization occurs inside this transaction. Reads of
the three header keys and at most16short tokens are cheap at the existing1.5s autosave cadence.

This applies after scope switches AND after any number of successful saves. Existing last-writer
wins between mutually readable ordinary drafts remains unchanged; do not broaden that statement
to unsupported formats. Add a two-tab case where an R0 tab has already saved, another reader
writes a synthetic newer draft, and the R0 tab attempts its second and third saves. Prove exact
preservation or protected refusal, including a different pre-existing held record.

## 3. Empty R0 registry and future field mechanisms

Production R0 has no supported feature token and writes only v1. Keep the bounded header gate,
typed reasons, unknown-token refusal before decoding and v1+requires refusal. No unknown prose,
user metadata or binary field can enable a production capability. Tests may inject x-probe only
through internal function arguments, never an HTTP body, URL, storage option or global switch.

The draft's generic presence-only table is insufficient for future path.material enum values
and nested points[i].round. Do not claim those features implemented or fully designed by R0.
R0 needs only the tiny production-empty registry plus internal label/asset probe fixtures. A
future token slice must explicitly extend the bounded field scanner and validator parity for
its real keys/enum values/node path. Never mark all existing path.points or path.material as a
new capability merely because those legacy keys exist. Such implementation work is not hidden
in R0. Per-token contracts remain immutable after that token is actually shipped; new incompatible
semantics need a new token. The production-empty registry exposes no future feature.

## 4. Recovery UI and binary download

File→Gesicherter Entwurf is the normal entry; no hidden URL. A held record never auto-opens or
displaces an ordinary draft. Opening is enabled only after both the capability gate AND full
existing validateDocument(binary) succeed for the current held holdId. This resolves draft A6
versus the gate-only enable rule. Validation failure retains download/discard. A materialization
failure retains the held record and reports failure; no automatic deletion or empty-map save.

Download converts only the known raster/asset pngBytes leaves to PNG data URLs without decode,
keeping their bytes and every other JSON property. Unexpected binary or non-JSON/cyclic data
refuses export explicitly and retains the original. Download success never deletes a record.
Show unknown future token names literally through the bounded grammar/textContent seam.

The logical move preserves original content and adds small wrapper metadata. Do NOT promise
that the browser needs no temporary quota during a transaction; QuotaExceededError remains a
required preservation/protected-mode test. No capacity expansion or automatic deletion.

## 5. Scope, verification and rollout

Use a fresh dedicated current-base worktree and a separate explicit ownership boundary before
implementation. Integrate exact reviewed hunks; the current brush/PNG and FV16 source candidates
own overlapping app/document/UI files and must not be overwritten. No R0 app change enters the
currently running schema quick gate or a primary release without its own final modern checks.

Retain all draft acceptance cases, with the corrected every-save and exact identity assertions,
real Chromium/Firefox IndexedDB quota/abort/multi-tab/reload/download journeys, client/server
fixtures and legacy same-baseline shape/pixel controls. The documented1.0 numeric-type divergence
is pre-existing, not a new parity success claim. Registry probe tests are not production features.
Use disposable DB fixtures only for server paths; no live failure injection.

Fresh quick/default full, commit/push, current-image/Compose verification, backup/no-server-schema,
guarded app-only release, normal DM/Player navigation/restore/recovery and cleanup are required.
Record real static cache/service-worker evidence before any feature token release. Pre-R0 tabs
remain an explicit exposure, and the first token slice must settle the bounded cache/IDB fence
before it can claim safe stale-reader rollout. No new owner permission step is introduced.

The shared draft's first path curve equivalence and glyph shaping findings remain unresolved
for their later token slices. Pending FV05 snap and FV16 publication-surface answers remain
unchanged and gate only dependent scope. No art, generative image, dependency, sharing-policy,
rules-source, server schema or privilege change is introduced by this accepted R0 boundary.
