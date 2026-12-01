# FV14 campaign approvals: coordinator Apply review

Status: source-backed review of actual Claude draft, not accepted for implementation yet.
Permanent30November2026. Input draftSHA25623b53e6437691548f3a2190582946eb4c9fe686b38481cddeaafc0c68fa14b13,565lines.
Claude returned file-only success and wrote only the authorized draft. No implementation or tests.
The full FV14 scope remains retained. Root's independent Undo full run stays frozen.

The exact-revision allowlist, readable intersection, all-scope gate, early target, occurrence
multiset, passive pins and single evaluator are appropriate. The campaign catalog explicitly
includes every approved immutable revision, without latest-only collapse. The proposed
progression-local catalog avoids mutation of the shared SRD data. Resolve these before Deploy:

1. Medium, assignment concurrency. Current routes.py assign_character_campaign reads through
   _get_character_or_404 and later writes campaign_id without a character row lock. Proposed
   approval checks followed by that write can race a level-up: assignment checks old pins forY;
   level-up appends a feat approved only inX; assignment then commits intoY. The new design must
   use writes.lock_character (with_for_update+populate_existing) BEFORE reading current campaign,
   state/pins or approval checks, and keep it through commit. Recheck owner/deleted/archive and
   existing assignment/token restrictions on the locked row. All writers use character→rules
   lock order, including assignment and progression. Test both deterministic concurrent orders
   on throwaway PostgreSQL; no partial campaign/state/pin writes. This is a new-design race to
   prevent, not a claim that the current app has an approval vulnerability.
2. Medium, transfer visibility/digest contract. E5 says no revision-table reads, but the shared
   unapproved() contract assumes access-checked publication rows, and usable-inX requires
   can_select. Define transfer as a NEW campaign selection: resolve each referenced pinned
   kind/revision against its current immutable row for access and digest matching, while
   retaining the character's existing pin as its mechanical source. Compare approval digest,
   row.profile_digest and pin.digest; reject unavailable/mismatched/unreadable choices without
   exposing another user's content. Do not re-evaluate existing passive characters from rows.
   Unreferenced stale pins are ignored by the NEW approval check only; preserve existing
   campaign-binding restrictions, including the recordedR6 behavior. Tests must cover missing
   row, digest drift, personal/foreign scope and transfer vs passive evaluation.
3. Medium, lock freshness/lifecycle. Take the rules-row shared lock before querying approvals
   for each enforcement commit, refresh identity-map values, and query approvals after the
   lock; no cached preview/candidate list grants authority. Define atomic lazy-row creation
   (ability_methods[], homebrew_version0, updated_at through existing model default), its
   first-write conflict response and rollback, without an early transaction commit. Confirm
   the lock exists for homebrew checks and add deterministic revoke/finalize/assign/level-up
   order tests. A SQLite pass is no substitute for PostgreSQL semantics.
4. Low, exact campaign target semantics. Distinguish missing finalize campaign_id from explicit
   null using key presence, as the draft's effective-campaign rule promises. Test no target,
   targeted finalize, mismatch, explicit clear via draft CAS, and legacy request compatibility.
   Use route variable campaign_id, so install_http_guard's view_args resource check applies.

Coordinator has resolved the outstanding source/review facts:
- The owner decision PLAYTABLE_ROLE_SEPARATION_2026-11-01 explicitly excludes replacing global
  account/campaign management. A normal campaign-management request uses _campaign_member→
  _is_dm; a carried Player context lowers it, invalid context403 and mismatched resource403.
  This is the existing accepted non-table boundary. New table-originating requests must carry
  their context; no missing-header shortcut is introduced. Test the actual header cases.
- Current primary355d has no m82 migration. migrations/README requires migration execution
  before cutover, not production create_all; ProductionConfig.AUTO_CREATE_SCHEMA defaultsfalse.
  The existing release helper's additive-model schema function does not ALTER existing columns.
  FV14 needs its explicit transactional additive SQL/column verification under backup, using
  the existing deployment migration boundary; never rely on runtime db.create_all. Recheck
  numbering and actual live schema immediately before delivery. No new framework dependency.
- Both real progression pickers at srd-progression-ui.js505 and630 read srdCreatorData.feats;
  the designed local approved+pins projection must reach both.
- Q1: no auto-seeded or inferred approvals. Empty initial allowlist for NEW selections follows
  the explicit DM-approval requirement; existing finished character occurrences stay stable.
  A seed would be new unrequested behavior. Q2: approval cannot grant private read access and
  no sharing workflow was requested; these are already the assigned boundary. Do not create
  extra owner permission questions for those consequences. No one is instructed to republish
  private content globally; users may retain it outside campaigns or deliberately publish in
  an authorized scope through the existing UI.

Next: targeted Apply draft rework of the four contracts, retaining exact tests/files/rollout
coverage. No application edits before coordinator acceptance. No art, publication-policy,
marketplace, evaluator, source-content or global-role expansion.
