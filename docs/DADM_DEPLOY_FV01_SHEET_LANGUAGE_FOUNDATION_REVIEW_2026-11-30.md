# FV01 foundation: coordinator implementation review

Status: bounded rework required before foundation acceptance30November2026. Permanent.
Actual Claude returned only the5owned source/test/handoff paths. Three JS syntax checks and
the new test's repository lint ratchet passed;36browser cases and working quick not run yet.
No primary source integration or delivery. Initial candidate archived immutably at
/srv/migration/2026-11-30/fv01-sheet-foundation-first-candidate.

Medium contract gap: accepted canonical term kinds were left unindexed despite their proven
source already being enumerated in tools/build_creator_locale.py176–188. They are NOT
unavailable-source S7 work:
- sizes: every canonical species.sizes string;
- creatureTypes: species.creatureType;
- speciesTraits: key species.id+'/'+trait, name the exact canonical trait string;
- speciesOptions: for choices.kind==='option', key species.id+'/'+choice.id+'/'+option.id,
  name option.name;
- damageTypes: exact option.damageType in those option choices (only the5known keys).
Use the same canonical structured identities as the builder, skip homebrew entries and
malformed values. Do not infer identity or language from arbitrary strings, overlay-only
IDs, user labels or unknown keys. No new terms/English text/pins/catalog/builder edits.

Add real browser coverage of ALL147 compiled overlay terms through actual canonical data
and real creator-display endpoint, including their lang transitions/fallback and canonical
German values. Keep all existing candidate assertions/tests; strengthen coverage, not source
mirroring. Reuse the existing real-endpoint fixture. Missing arbitrary keys remain literal
with no language claim even if a forged overlay contains them. Update the handoff so the
missing-kind statement is superseded truthfully. Scope: only srd-rules-display.js, the new
foundation browser module and its handoff. No other changes.

Low reviewed choices accepted: part-kind signature; detached initial writes; independent
slot cleanup; strict membership-gated fallback; no refresh POST on locale switch; locale
grouped canonical reference prices; failure may retry on a subsequent explicit load.
No source assertion or product dependency/permission decision is required.

Next: bounded implementation rework inside accepted design, then Codex browser/quick checks
after the primary full recheck's resource isolation. Do not run any tests from Claude.
