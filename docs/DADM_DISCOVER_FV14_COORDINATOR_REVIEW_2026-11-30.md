# FV14 source discovery · coordinator qualifications

Status: source review only30Nov, permanent. The realClaude inventory is retained as an
immutable source-only report; this companion corrects/qualifies it before any Apply. No
new implementation or runtime authorization defect is claimed.

1. **Reject R7 and related absence claims.** At010a867ce and current source,
   origin_profiles.selected_ids lines27–29 explicitly iterate nested featureChoices and
   collect homebrew feat references. The creator state uses that nested shape. A pure
   diagnostic collected homebrew.feat.35 under fighter/fighting-style while ignoring the
   same-looking strings in name/notes. origin_catalog.resolve already iterates those IDs.
   Do not build redundant collection work or a permission allegation on the report's R7.
   Proof: docs/proofs/fv14-homebrew-discovery-2026-11-30/feature-choice-source-review.json.
2. **Resolve the source unknowns.** SrdCreatorDraft has no campaign column (model lines7–32).
   character-sheet.html renderSrdSheet loads creator-data into one shared srdCreatorData
   at1852–1854, then loadSrdProgression consumes it. Progression feat and feat-category pickers
   filter that shared data at srd-progression-ui.js505 and630. Both preview/commit server
   handlers supply sheet_link.rules_data(char), currently SRD plus existingpins; they do not
   resolve newly selected revisions. These are concrete future campaign-target/catalog and
   new-pin entry points, rather than a second rules engine.
3. **Qualify global publication severity.** Source permits active unsuspended authors to
   publish globally while CE flags enable it. Whether that community-publication policy is
   intended is unknown; this alone is not a demonstrated authorization vulnerability.
   The future explicit campaign allowlist must cover every selected non-SRD revision so
   global/personal scope cannot bypass that new restriction. No global-publication policy
   change is authorized merely by this report. Private audience access must remain enforced.
4. The report's nine questions are Apply inputs, not nine new mandatory owner approvals.
   The owner already specified campaign-specific explicit published-choice approval,
   authoritative prerequisites and no Player-context elevation. Routine implementation
   contracts may be designed within that authorization; genuinely ambiguous product changes
   need focused clarification. No FV14 Apply or packet completion is claimed yet.

Next: bounded Apply must name exact immutable revision approval, campaign-aware selection and
all enforcement points, revocation/finished-pin behavior, progression resolution, server role
checks and meaningful tests. No production config/content/database was accessed here.

Read-only live flag check at sourceec390f2cb confirms CE_AUTHORING, CE_PLAYABLE_SPECIES and
CE_PLAYABLE_ORIGINS are all enabled. Only these three booleans were returned; no user/content
rows queried or changed. Evidence: docs/proofs/fv14-homebrew-discovery-2026-11-30/live-flags.json.
