# Full-version code, bug and delivery accounting

Status: measured retrospective snapshot, 2 December 2026. Durable Monitor artifact, responding to the owner's request for concrete output since the gauntlet was introduced. This is not a new feature, a completion claim or a substitute for release acceptance.

No additional implementation packet has closed since 25 November. The six delivered packets were already closed before then; FV17 is an owner scope decision. Ten functional source commits have reached the live site since gauntlet introduction, as smaller deliveries within still-open packets. Packet closure, a live slice, a source candidate and passing tests must not be reported as interchangeable progress.

## Measured source lines

Git snapshot comparisons, avoiding repeated commit churn. Runtime code includes Python, JS, CSS and HTML under `vtt/` and app entry points. Tests, tools, generated catalogs, pinned rule data, assets and documentation are separate. Added lines include replacements; net = additions minus removals. Independent candidate patches are summed as written work, not claimed to be one integrated build.

| Runtime scope | Added | Removed | Net |
| --- | ---: | ---: | ---: |
| Whole plan baseline `7e0a3c8595` → live `d12e2acba` | 3,154 | 491 | 2,663 |
| Gauntlet introduction `e6495c149` (25 Nov) → live | 543 | 50 | 493 |
| Unshipped R0 recovery | 919 | 28 | 891 |
| Unshipped FV01 sheet foundation/core and inventory candidate | 1,501 | 395 | 1,106 |
| Unshipped FV12 outline fill | 698 | 3 | 695 |
| Unshipped FV14 approval foundations | 67 | 14 | 53 |
| Unshipped FV16 private image declarations | 101 | 21 | 80 |
| All five candidate patches | 3,286 | 461 | 2,825 |
| Live plus five candidate patches | **6,440** | **952** | **5,488** |

Additional test code: **9,958 added lines** (5,376 in the live history; 4,582 in unshipped candidates), 9,825 net. Tools/schema: 662 added lines in the live history and 131 candidate lines. Generated catalogs and docs/proofs are excluded; the live history alone has 48,651 added documentation/proof text lines, which are not product code. The comparison snapshot excludes later accounting paperwork itself.

The S2inventory session originally ended after its source/task writes. Its resumed context then returned source, new tests and a handoff, with no writes outside its four owned paths among748compared files. Syntax and newtestlint passed; behavioral review/execution and coherentS1-S4release remain pending. A fixture-registration lint correction changes no test function/class AST. The384newtestlines update the prior9,574testline snapshot to9,958; runtime addition counts are unchanged. Original receipts are retained; current worker paths/bases/hashes are in candidate-lines-current.json.

## What the gauntlet has actually approved

**3,154 added runtime lines (2,663 net) are in the live source covered by the latest completed green default full gauntlet.** Of those, 543 additions/493 net were made after gauntlet introduction. The latest full receipt is for navigation source `d12e2acba`, fingerprint `e284877a…`: 1,917 unit and 435 PostgreSQL tests passed, with 55 unchanged approved baseline failures and 3 skips; lint ratchet green. Focused browser/live gates are separate; the full browser suite was not run.

This is approval under the configured checks, not per-line coverage, zero defects or an absolute clean-lint claim. None of the five unshipped candidates has a completed modern integrated full verdict. R0 has 180 quick passes/13 unchanged known failures, 52 recovery cases, 2 Atlas cases, 12 affected server-UI reruns and 14 preserved workflows passed; its first full process ended without a verdict. The unchanged restart completed RED:1,974unit+434PostgreSQLpasses,55knownfailures,3skips,plus one new T04contention worker timeout. Source stays uncommitted/unreleased, cause unconfirmed, no threshold/deadline/known-list change. It is not counted green.

## Confirmed bugs: conservative minimum

A deduplicated evidence ledger substantiates **14 distinct issues since gauntlet introduction**:

- **8 live product fixes:** creator click loss during autosave, table-seat request-order failure, phone overflow, incomplete/unreadable night surfaces, optional account memo rejection, incomplete optional-property Undo, changed raster channels during Firefox PNG serialization, and the opaque navigation surround.
- **5 unshipped recovery implementation defects:** protection/pending-hold state, raw export dropping array properties, misleading stale/protected classification, backing-buffer identity deduplication, and overwriting a draft after a failed startup read. These are candidate defects caught before release, not five shipped fixes for users.
- **1 test-fixture defect:** shared in-memory SQLite reader cleanup could roll back a concurrent HTTP writer. The exact causes of the earlier individual timing failures remain unconfirmed.

The ledger is a verified minimum, not a complete historical incident tracker. Browser variants and repeated assertions count once per cause class. Numeric grids, source-backed descriptions and new tips are features and excluded from bug counts. New-test selector/modal/oracle mistakes and unconfirmed timing sightings are excluded. The 55 approved failing test cases are not 55 new distinct bugs and have not been claimed fixed.

## Evidence and implication

[Machine-readable totals](proofs/fv18-progress-accounting-2026-12-02/summary-current.json), [Git line receipts](proofs/fv18-progress-accounting-2026-12-02/git-lines.json), [candidate paths/bases/hashes](proofs/fv18-progress-accounting-2026-12-02/candidate-lines-current.json), [deduplicated bug ledger](proofs/fv18-progress-accounting-2026-12-02/bug-ledger.json). Reproducible accounting scripts are retained as text alongside these receipts. Ten live source commits and their original Monitor/release records are listed in the Git receipt and plan delivery history; the current nav delivery is separate from historical entries.

Progress since the gauntlet has mostly been verification, smaller fixes and unshipped foundations; no new whole implementation packet has been completed. The next concrete delivery remains R0 recovery after its completed full verdict and normal live acceptance. Work continues on the existing scope without counting paperwork or passing tests as finished features.
