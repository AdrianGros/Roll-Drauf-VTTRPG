# Shared map-format draft: coordinator review

Status: Apply review, rework before acceptance. Permanent. Input: actual Claude draft
DADM_APPLY_MAP_FORMAT_FV05_FV09_FV10_DRAFT_2026-11-30.md,798lines. Actual CLI returned
success/is_error=false44turns and wrote/edited only that named draft. No commands or runtime
verification by Claude. Source rechecked on current production-equivalent consumers by Codex.

The v2/required-feature approach gives a defensible explicit refusal boundary and independent
release slices. It is not accepted for implementation yet. Review R0 separately; later fields
can remain proposals while the compatibility foundation is made concrete.

## Findings requiring rework

1. Medium, R0 recovery is underspecified. The draft says quarantine is per-scope and offered by a
   newer editor, but provides no record/key contract, transaction semantics, overwrite/dedup bounds,
   quota-failure behavior, precedence when a newer ordinary draft exists, or discoverable recovery
   entry. Moving an unreadable draft must never delete/overwrite its only copy before a durable
   replacement commits. A failed quarantine must leave the original intact and prevent automatic
   writes over it while still allowing an explicit file recovery path. Define these contracts,
   without an unbounded archive, new dependency or inaccessible recovery URL. Existing DraftStore
   uses one IndexedDB drafts store and per-account key; app.js148–177 currently creates an empty map
   after a restore failure. Distinguish unsupported capability/version from ordinary invalid data.
2. Medium, stale-reader scope is too strong. A rollback floor alone does not establish that no
   pre-R0 cached page can read a newer draft. The draft itself discloses unverified HTTP caching.
   Bound that statement, specify supported recovery/rollback and record actual stale/cache evidence
   before claiming loss is impossible. Do not invent a new owner approval gate for routine recovery.
3. Medium, legacy compatibility wording promises byte-identical save output too broadly. R0 must
   preserve legacy normalized shape/defaults/appearance and existing serializer behavior. Raster
   serialization has an independently reviewed exact-PNG candidate that changes compressed bytes;
   do not promise arbitrary PNG/JSON bytes stay identical across encoders or browser versions.
   Define same-input/same-baseline comparisons and retain original custom PNG bytes as required.
4. Medium, R0 capability detection must have an exact bounded path/key/enum table, cheap validation
   order, explicit error codes and a shared fixture contract. Do not recursively classify arbitrary
   prose/user metadata or decode images before an unsupported capability is refused. Empty-registry
   R0 must reject nonempty requires; define empty requires, malformed types, v1+requires and presence
   of default-valued gated fields. Every supported token is immutable once shipped. Both sides
   must agree on new contracts while preserving existing validation behavior.
5. Medium, future path-node geometry does not reproduce the current first curve. render.js99–107
   starts the first quadratic at P0 with control P1 and end midpoint(P1,P2); draft5.3 instead begins
   that curve at midpoint(P0,P1), adding a straight lead. Its claimed round=1 equivalence is false.
   Later S-PN must correct this and retain the exact legacy branch when no override exists. Node,
   path-style, mouth and labels are not part of R0 acceptance.
6. Medium, later per-glyph label layout does not yet settle grapheme/combining and joined-script/font
   shaping. Bad Script joins are already disclosed. Require an explicit compatible contract and
   meaningful supported-font/text evidence before S-LT/S-LA code, not a Deploy-time guess.
7. Process, several questions are routine technical recommendations. Q2 flip, Q5 presets, Q6 bound,
   Q7 edit transactions, Q8 package representation and Q9 private declaration versioning are root
   design decisions within the authorized scope; they are not mandatory owner approvals. Keep the
   actual pending owner FV05 snap and FV16 publication-surface questions distinct. Retain all scope.

## Bounded next step

Prepare one R0-only Apply draft, no source changes, resolving1–4 with exact interfaces, UI entry,
bounded storage/atomicity/failure behavior, acceptance, migration-free rollout and recovery.
Keep5–6 as explicit later-slice rework, not hidden resolved claims. No generic permission checklist,
new framework, dependency, DB schema, art generation or publication-policy expansion. Root reviews
that bounded output before assigning implementation. Other verified candidates remain isolated.
