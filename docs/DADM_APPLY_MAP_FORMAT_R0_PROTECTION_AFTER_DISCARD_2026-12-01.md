# R0 protection after held-slot discard: bounded implementation correction

Status: coordinator Apply addendum, accepted for the isolated R0 candidate only. No live change. The original R0 acceptance remains authoritative.

Review found that discardHeld clears every non-transient protection reason after deleting a different held record. An ordinary v1 record whose full validation failed can then pass the cheap header guard and be overwritten. Removing one slot never authorizes destruction of a different blocking record. The original draft requires retrying the pending hold once after explicit discard; that retry is missing.

Keep at most one pending hold expectation/classification per DraftStore scope, as a reference to the already-read raw snapshot, with a generation/identity guard for async completion. This adds no persistent slot, deep copy, schema or unbounded archive. Record it for failed hold and for a guarded save blocked by an occupied slot or aborted during preservation. A direct transient protect must not be cleared by a held-slot action.

After a successful conditional held discard, retry the same pending hold exactly once through the existing fresh-read/exact-comparison transaction. Never replace the expectation with an unseen newer value merely to unlock writes. Only held/already-held or a freshly proven absent ordinary value may clear that same protection generation. Changed, uncomparable, quota, abort or other failure retains protection and every surviving record. No retry loop. Ordinary discard remains exact-snapshot conditional and clears only the protection for that successfully removed record.

The controller refreshes both slots after the retry, shows a newly held record when applicable and schedules autosave only after the store has safely cleared protection. Preserve stale account/store guards, actual download behavior, holdId compare-and-delete and the production-empty capability registry.

Before/after acceptance: a corrupt v1 ordinary record with an unexpected Blob must remain intact and unsavable after deleting a different held record; an exactly comparable corrupt v1 record must move to the now-empty held slot before ordinary autosave resumes. Include quota/stale-replacement failure on the one retry, and transient protection unchanged. Native Chromium/Firefox IndexedDB tests, not a mock store, are required. No test deadline or original assertion changes.

Separate open finding: arbitrary uncomparable malformed records cannot currently be conditionally discarded through the snapshot comparator. Keep them protected; do not invent weak Blob size/type equality. A subsequent bounded Apply must define a safe stable-identity recovery path and truthful UI before R0 can be called complete. Array-property export correction has a pure Node before/after proof; its native browser case is still pending.


Implementation detail within the same protection contract: recheck the store's current
protection state inside the save readwrite callback as well as before queuing it. An async
save already queued before protect(transient) must abort without replacing the ordinary
record. No new read/normalization or schema is introduced. Generation guards keep older
async completions from clearing a later pause. A fast real-method/in-memory-adapter control
reproduces all3destructive behaviors before and passes all3after. This is not native IndexedDB
acceptance; the corresponding real browser cases remain pending.


Comparability review clarification: [the accepted refusal contract](DADM_APPLY_MAP_FORMAT_R0_COMPARABILITY_REFUSAL_2026-12-01.md)
supersedes the earlier suggestion that a new stable-identity recovery protocol is required
for every malformed value. Unknown values stay protected; an accurate refusal and native
preservation proof resolve this UI finding within existing R0 scope. No owner scope is dropped.
