# R0 map compatibility and kept-draft recovery: release candidate

Status: delivered and live verified under owner-authorized prototype policy. See DADM_DEPLOY_MONITOR_MAP_FORMAT_R0_2026-12-02.md; prior fullred remains deferred, not called green. Durable Deploy artifact. This record implements the accepted R0 Apply and its retention addenda, without enabling any future format feature. It is not a full-version completion claim.

## Implementation and boundary

Ten runtime files implement the bounded shared client/server format header gate, typed refusals, empty immutable production capability registry, v1-only writes, account-scoped kept draft, recovery controls and DE/EN messages. `mapmaker_document.py`, Mapmaker `document.js`, `storage.js`, `app.js`, `library.js`, `ui.js`, `index.html` and the three generated catalogs are the entire runtime overlay. No dependency, server schema, artwork, permission or sharing-policy change.

Every save checks the fresh ordinary record inside its IndexedDB write transaction. Unsupported records are moved exactly into one kept slot, or both raw records are protected when that slot differs or comparison is unprovable. Exact identity includes typed-array shape, all backing bytes and alias relationships. Opening a readable held draft releases only its matching hold ID with a successful atomic save. Explicit deletion rechecks the selected snapshot/ID; stale confirmations delete nothing. Download converts only known PNG byte leaves without decoding and preserves other JSON properties; unsupported export types retain the original. A startup read failure pauses autosave until a clean reload can retry. Atlas retains its authorized save path and initializes no personal draft database.

Normal entry: Dashboard → Maps → Kartenwerkstatt, then File → Gesicherter Entwurf / Kept draft. Intended roles: signed-in DM and Player, with existing guest/local scope retained. Kept drafts do not replace the ordinary restore prompt or auto-open. Unreadable records can be downloaded or explicitly deleted; readable records also offer Open. No hidden navigation URL is required.

## Evidence available before final gates

- Earlier isolated candidate: 108 server cases (including 57 new capability cases and unchanged review/library tests), 36 recovery and 2 capability browser cases.
- Modern exact compatibility: 20 legacy client comparisons against a frozen delivered control, exact serialized values/PNG bytes and materialized RGBA in Chromium and Firefox. The first unfrozen-clock control was invalid and is retained separately.
- Modern native/UI recovery: 52 passed, including every-save multi-tab protection, failed-read retry, typed-array backing collisions, stale confirmation, literal keys, quota/abort, transient image preparation and exact downloads. Two additional Atlas cases passed with no personal IndexedDB initialized and refused stored bundles preserved.
- Before/after retention controls fail for the former backing-byte deduplication and failed-startup-read overwrite; bounded corrections and original failures are archived.
- Two preserved browser runs were red (9 passed/1 failed and 12 passed/1 failed). They remain evidence. A deterministic control established that the shared in-memory SQLite fixture lets reader-context cleanup roll back another thread's transaction. The fixture now uses disposable file SQLite; every existing test/helper function AST apart from the fixture is unchanged. This establishes a fixture defect, not the precise cause of each original timeout. The affected 12 server-UI recovery cases passed (645.93s), followed by all 14 preserved workflows (792.83s) on the corrected fixture; source unchanged.
- Catalog generation and placeholders checked: 3,940 entries per language, all 3,905 delivered entries unchanged. Release proof helpers pass independent E9/F/B/C901 lint.

Proofs: `docs/proofs/map-format-r0-2026-12-01/`. Exact retained gate receipts identify source hashes and failures. Fresh quick/default full receipts, source commit, image, live outcomes and cleanup will be added only after they exist.

## Release acceptance checklist

- [x] Apply contracts, exact modern integration and unrelated navigation/tips/PNG preservation reviewed.
- [x] Same-baseline legacy format/pixel controls; native recovery and separate Atlas checks.
- [x] Before controls and bounded retention corrections; unchanged catalog entries/placeholders.
- [x] Corrected-file-DB 12 affected recovery UI cases (645.93s) and 14 preserved workflows (792.83s).
- [x] Owner-authorized prototype gate GREEN on frozen881ff290:209unit+12PostgreSQLpasses,13unchangedknown, allcriticalchecks passed. Fullred remains deferred.
- [x] Commit and push only this bounded source/test slice and its durable evidence.
- [x] Guard current navigation image/source/Compose and all shipped source plus 64 pinned rules inputs.
- [x] Build ten-file overlay, readable backup and no-schema check; preserve recoverable prior image.
- [x] Activate app only; normal live DM/Player recovery/download/restore/delete/import-refusal journeys.
- [x] Public/running source hashes, other services unchanged, cleanup, health and Monitor record.

## Rollout, residuals and next step

Expected base is the delivered navigation source `d12e2acba2f2198800bb1438e8dda3112a567067`, image `sha256:c50a4d427782e88d029004fd77abd59dbb4ac74294a7070d218c3287938cfa80`. `prepare.py` refuses drift and a stale full verdict. The release tool takes a readable PostgreSQL backup and verifies zero added tables before app-only activation. Rollback reference will be the guarded prior navigation image, with no server migration to reverse. Browser-held records are additive keys in the existing IDB v1 store.

**Medium, retained future-release gate:** pre-R0 tabs and a rollback below R0 do not gain this protection. The production capability registry remains empty; R0 cannot prove a safe rollout of a feature token. Before the first such token, settle the cache/reader/IndexedDB fence and stale-reader tests. Current no-cache responses and absence of registration calls alone are insufficient evidence. No future FV05/FV09/FV10/FV12 feature is hidden in this release.

**Low, explicit limits:** readable ordinary drafts retain existing last-writer-wins semantics. Structured-value comparison has a conservative work budget; unsupported/unprovable values are kept and protected, not newly accepted document types. Download can refuse non-JSON data and never silently drops it. Quota exhaustion can still prevent an atomic move and pauses autosave. The known client/server 1.0 numeric-type divergence is pre-existing. Actual external OAuth, physical German keyboard and combined final-version acceptance remain FV18.

Next step: complete the frozen gates, then carry this candidate through its guarded release and Monitor in the same work cycle. A red result is incomplete and is not substituted with another packet's green verdict.

Final modern full receipt: `modern-final-full-red.json`, fingerprint617f351b. Unit1974pass/43known/3skip; PostgreSQL434pass/12known plus `test_t04_two_processes_contend_for_one_charge[False]`, competing worker notfinished within unchanged25s. Cause is unconfirmed. Keep the red result, investigate originalcase on a disposable DB, and require a completed defaultfullGREEN before any sourcecommit/push/release. No test/assertion/deadline/known-list change is authorized by this result.

Owner policy2December supersedes the earlier fullGREEN prerequisite in this record/Apply. Release now requires current `--prototype` GREEN plus the affected focused behavior and normal DM/Player UI acceptance. `prepare.py` validates that current scoped verdict via the shared release validator and records `release_gate`, not a fictitious fullGREEN. No test assertion/deadline/known-list entry is changed.
