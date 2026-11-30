# FV01 bounded Apply: source-backed species option descriptions

Status: approved bounded Apply inside the retained FV01 language goal. Input: the
[remaining-gap discovery](DADM_DISCOVER_FV01_REMAINING_GAPS_2026-11-29.md), verified canonical
data and existing pinned English SRD5.2.1 tables. Retention: permanent. This closes only the
six option-description fallback cases after delivery; sheet/editor language, validation,
remaining labels and the whole FV01/FV18 goals stay open.

## Source and identity contract

The existing six nonempty canonical option descriptions are Elf `lineage` choices `drow`,
`hochelf`, `waldelf`, and Tiefling `lineage` choices `abyssisch`, `chthonisch`, `infernalisch`.
Their scoped keys are `species.id/choice.id/option.id`, matching the existing label identity
contract. Their English label mappings are already pinned. The English rows are respectively
Drow, High Elf, Wood Elf in `origins.species.elf.table-1`, and Abyssal, Chthonic, Infernal in
`origins.species.human.table-1`, all in `origins.species.json`. The latter unusual anchor is
the actual source and must not be invented or renamed to a Tiefling anchor.

Use only the exact English `Level 1` cell for the corresponding row. Preserve its source
characters, including the Drow cell's zero-width space, and its original source units.
Do not convert, paraphrase or manufacture official wording. Do not edit any of the64 pinned
rule inputs, the canonical German JSON, existing847 name mappings or147 term mappings.
Canonical numeric distances, spell grants, selections, mechanics and chosen unit preference
remain unchanged; these are display texts from the existing English source.

Add a reviewed `tools/creator_locale/descriptions.json` input containing exactly those six
scoped keys and document/anchor/row/column/quote references. The builder must derive the
expected key set from nonempty canonical option descriptions and require exact coverage.
Each pin must refer to an already hash-pinned English source, the same document/table as its
existing English option label, the matching English row name and the unique `Level 1`
column. The quote must equal that complete cell verbatim. Reject missing/extra/unknown keys,
misbound rows/columns/anchors, unpinned sources and changed/invented text; do not merely look
for the words somewhere in the chapter. Keep original source hashes unchanged.

## Display interface and UI behavior

Extend the read-only schemaVersion1 overlay with optional `speciesOptionDescriptions`, keyed
by those scoped identities, containing `text`, `documentId`, `ruleId`, `rowName` and `column`.
This is presentation data, not character persistence or a new rules engine. Keep names/terms,
the canonical hash and the existing API/cache/ETag contract. Remove only
`species-option-descriptions` from the builder's unresolved list after all six validate;
retain `remaining-rule-labels`, `validation` and `editor`.

Add one `SC.speciesOptionDescription(species, choice, option)` helper returning
`{text, lang, fallback}`. In English rules mode, a matching valid overlay supplies the exact
English cell with `lang="en"` and no fallback notice. In German rules mode use the unchanged
canonical description with `lang="de"`. Missing/unavailable overlay or an unmapped official
description keeps the current German text, `lang="de"` and the existing honest fallback
notice when English was requested. Homebrew remains literal, without an invented language
attribute or fallback notice, even if it deliberately reuses canonical IDs. Render text with
the existing textContent helper; never interpret rule or authored text as HTML.

Use this helper only at the current selected-option note in `srd-creator-steps.js`. Keep
both creator modes, autosave/pointer deferral, input focus, draft identity/version, selected
canonical IDs and evaluation data intact during rules-language switching and reload. Site
UI language remains independent, and auto selection follows the existing preference contract.
No change to sheet/editor scope, API validation, source rule documents, permissions, schema,
dependencies, palettes, map controls or artwork is authorized by this slice.

## Implementation ownership and verification

Claude-owned source: `tools/creator_locale/descriptions.json`, `tools/build_creator_locale.py`
(description compilation plus accurate output message/unresolved metadata only),
`vtt/static/js/srd-creator-locale.js` (the helper), and
`vtt/static/js/srd-creator-steps.js` (selected-option note only). Keep new validation helpers
small enough for the lint ratchet. The compiled
`vtt/rules_content/srd-5.2.1-en/generated/creator-display.json` remains coordinator-generated;
do not hand-edit it or any other generated catalogue.

Tests owned by this slice: `tests/test_creator_display.py` (extend its copied-input fixture
with the new fragment and meaningful source/coverage rejection cases),
`tests/test_creator_species_browser.py` (replace only the old expected German fallback for
the now source-backed first Elf/Tiefling choices, explicitly citing this Apply; preserve
all other assertions), and new `tests/test_creator_species_descriptions_browser.py`.
Register reused fixtures through module import/assignment in new files. The worker writes
tests but executes nothing; Codex owns generation and verification. Worker handoff:
`docs/DADM_DEPLOY_FV01_SPECIES_DESCRIPTIONS_2026-11-30.md`.

Acceptance: all six texts match exact pinned table cells and expose correct language tags;
DE/DE, DE/EN, EN/DE, EN/EN and both auto resolutions; live rules-language switching, an
existing saved draft and reload; no canonical state/evaluation/version or source-data change;
source drift/missing/misbound/invented input rejection; unknown/unavailable overlay and
homebrew literal/escaped fallback coverage. Explicitly retain missing-source fallback rather
than deleting that invariant when its two previous examples become mapped.

Run compiler generation/`--check`, affected API/builder/browser tests, quick and a fresh
default-base full gauntlet on the final integrated fingerprint. A separate coordinator's
memo-release verdict cannot authorize this later source state. No skips, timeout inflation,
known-failure expansion or weakened assertions. Commit/push, reconcile actual live source,
preserve/back up, deploy the exact reviewed slice and verify normal DM/Player creator
entry/settings/language/reload journeys with scoped QA cleanup and rollback evidence before
claiming this subscope delivered.

## Risks and handoff

Medium source misbinding is resolved by exact scoped coverage and table/row/column binding,
including the actual Human anchor. Medium state/authority risk is resolved by a read-only
overlay, unchanged hashes/mechanics and snapshot tests. Medium false-completion risk is
resolved by retaining the sheet/editor/validation work explicitly. No new owner decision is
needed: the approved English source already exists; unavailable extra rules stay deferred.

Next: actual Claude implements only this contract in the separate modern worker, preserving
its frozen numeric-grid candidate files. The coordinator remains frozen for its independent
capture-enabled full gauntlet and subsequent memo release.
