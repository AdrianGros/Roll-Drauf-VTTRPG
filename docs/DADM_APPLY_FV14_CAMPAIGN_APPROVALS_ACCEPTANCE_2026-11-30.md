# FV14 campaign approvals: coordinator acceptance

Status: completed bounded Apply accepted for implementation30November2026, with the
authoritative clarifications below. Permanent. Input: source-backed Discover+review and
actual Claude revised draftSHA256021ab530d1093e4b6433447b5dad49d3f04b333320d9437997e0a9305836c794,837lines.
The draft retry returned success/is_errorfalse and edited only the authorized document.
No code/tests/migration run or implemented. The whole FV14 packet stays open.

The revised draft resolves locked assignment/level-up ordering, fresh approval reads after
shared rules lock, atomic first-write/defaults, transfer access+three-way digest checks,
missing-vs-null draft target, explicit production migration and all new campaign routes'
resource-context guard. Preserve its path-aware occurrence collector (selected_ids parity),
single checker/evaluator, exact revision identity, all-scope readable intersection, existing
passive pins and R6 binding behavior. Empty initial allowlist for NEW selections and no
private read grant/no sharing flow follow the assigned requirements; no permission question
is pending for those already-defined boundaries.

## Authoritative technical clarifications before code

1. Concurrent first writes to the shared rules anchor include existing PUT/rules. Draft10.1's
   statement that an unlocked PUT insert can conflict safely is incomplete: only PATCH's new
   handler would catch it. Reuse the same atomic exclusive anchor acquisition/defaults in
   set_campaign_rules and map a first-insert IntegrityError in BOTH routes to a rollback and
   bounded409 conflict. Existing ability-method validation/payload remains; ability-only edits
   must not reset or silently bump homebrew_version. Add both deterministic first-PUT/PATCH
   order tests and verify no500/lost rules or approvals. These files are already owned byFV14.
2. Reference contracts distinguish new choices from missing pins: omit pinDigest for a truly
   new, unpinned reference; a transfer/reused-pin reference MUST carry a valid existing pin
   digest. Missing/null/invalid digest there is a uniform refusal, never downgraded to an
   unpinned reference. A new explicit repeat of an already-pinned feat checks approval AND
   the digest of the pin whose mechanics will be reused. If current row/approval digest
   differs, reject the new occurrence; never replace the old pin or change passive evaluation.
   Test a missing transfer pin and drifted row+new approval against an older reused pin.
3. Species kind comes from the chosen CeSpeciesRevision table; that model has no row.kind.
   Only CeRuleRevision background/feat rows have a kind field to compare. Require exact typed
   reference/kind/table agreement without accessing a nonexistent species attribute.
4. Internal catalog functions may accept campaign_id, but the public campaign-aware routes
   use /campaigns/<int:campaign_id>/species-catalog and /origin-catalog (both under the campaign
   prefix). Existing campaign-less endpoints keep behavior. Every UI callsite uses those
   exact resource-bound paths; stale query-based draft references are superseded by§7.
5. The listed lock order proves ordering only for the defined writers, not an absolute claim
   that arbitrary repository operations can never deadlock. PostgreSQL ordering evidence must
   come from disposable test databases. Production acceptance checks normal approved/refused
   role journeys, never deliberate concurrent failure injection against real campaigns.

## Boundary and verification

Use a fresh dedicated modern worktree when source ownership is assigned; no implementation
in the FV16 worker or the frozen primary Undo tree. Sheet-language work overlaps progression
and the template, so integrate reviewed hunks and regenerate disjoint i18n fragments on the
final current base. Never copy older whole consumers/catalog outputs over delivered work.

Coherent release includes schema/API/server enforcement/DM UI/Player read view/early creator
target/progression selection together. Internal source steps are reviewable, not separately
delivered. Required: role/visibility/id-probing and server bypass checks, all selection paths,
repeated feats, transfer/revocation/passive pins/digests, real PostgreSQL locking+first-write
races, idempotent additive migration+rollback evidence, working quick, fresh modern default
full, commit/push, backup/migration/app-only cutover, normal owner/Player-context acceptance,
source/public hashes and scoped QA cleanup. No implementation evidence exists yet.

Risks: medium permission/regression/race risks bounded by the explicit contracts and tests;
medium migration risk bounded by backup, transactional DDL with verification and failure-stop
before activation. No owner product question, new dependency, marketplace, publication-policy,
rules-source or art/generative change is introduced. Next: assign isolated implementation
inside this accepted contract after the current release/integration queue is reconciled.
