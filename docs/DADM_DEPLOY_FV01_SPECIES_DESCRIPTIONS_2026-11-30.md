# FV01 Deploy (worker source handoff): source-backed species option descriptions

Status: **source and tests written, nothing executed.** This is the Claude worker handoff for the
approved [bounded Apply](DADM_APPLY_FV01_SPECIES_DESCRIPTIONS_2026-11-30.md). No generation, test,
lint, gauntlet, commit, push, deployment or live check was run by this worker; all of that is owned
by Codex/coordinator. Do not count this subscope as delivered until the steps below are green
and live-verified.

Worker: `/home/admin/projects/roll-drauf-vtt-fv05-discovery-20261129`, base `010a867ce` plus the
frozen numeric-grid candidate. I did not touch the candidate files (FV05 numeric source, tests, catalog,
proofs and reports in the dirty tree), the candidate archive or the coordinator worktree.
Tools used: Read/Write/Edit/Grep/Glob only. There were no quota or access errors.

## Implementation summary

- **Reviewed pins** `tools/creator_locale/descriptions.json` (new): `review.status =
  approved_source_cells` plus exactly six `speciesOptionDescriptions` pins. Each pin is keyed
  `species.id/choice.id/option.id` with `documentId`, `ruleId`, `rowName`, `column` and `quote`:
  - `character-origins.species.elf/lineage/{drow,hochelf,waldelf}` are in
    `origins.species.elf.table-1`, rows Drow / High Elf / Wood Elf.
  - `character-origins.species.tiefling/lineage/{abyssisch,chthonisch,infernalisch}` are in
    `origins.species.human.table-1` (the real "Fiendish Legacies" anchor, not renamed), rows
    Abyssal / Chthonic / Infernal.
  - Each quote is the full `Level 1` cell copied verbatim from
    `vtt/rules_content/srd-5.2.1-en/documents/origins.species.json` (lines 308, 314, 320, 528, 532, 536).
    The Drow cell keeps its source U+200B between `feet. ` and ` You`. It is stored as the raw
    character, the same way the source document stores it. Grep confirmed it is the only non-ASCII
    character in the file. Source units (feet) are not converted.
- **Builder** `tools/build_creator_locale.py`. Three small helpers were added:
  - `description_keys(canonical)` derives the expected key set from nonempty canonical option descriptions.
  - `source_cell(...)` binds one pin.
  - `compile_descriptions(...)` checks review status, exact coverage and the exact field set.

  Rejection rules:
  - review status is not `approved_source_cells`;
  - key set differs from canonical (missing, extra or unknown keys);
  - pin field set is not exact;
  - English document is not in the already-pinned `sourceHashes`;
  - document/anchor/row differs from the option's existing English label term (`documentId`, `ruleId`, `name`);
  - block is not a table, or the column is not the unique `Level 1`;
  - row is not unique;
  - quote is not the complete cell.

  Source drift is still caught by the existing hash check, and `sourceHashes`, names and terms are
  unchanged. Output gains `speciesOptionDescriptions` (`text`, `documentId`, `ruleId`, `rowName`,
  `column`). `unresolved` becomes `['remaining-rule-labels','validation','editor']`. The CLI message
  is now computed from the payload: `847 reviewed entity names, 147 source-backed terms, 6 source-cell
  species option descriptions; pinned sources verified`.
- **Helper** `vtt/static/js/srd-creator-locale.js`: `SC.speciesOptionDescription(species, choice, option)`
  returns `{text, lang, fallback}`:
  - Homebrew: the literal text, `lang` undefined, no fallback, even when it reuses canonical IDs.
  - Valid English overlay with a mapped key: the exact cell, `lang='en'`, no fallback.
  - Otherwise: the unchanged canonical German text, `lang='de'`, and `fallback` set exactly when English rules were requested.

  The existing `overlay()` hash/locale gate is reused. The key is optional, so an older or
  unavailable overlay degrades to the fallback.
- **Selected-option note** `vtt/static/js/srd-creator-steps.js` (`speciesChoiceControl` only): it now uses
  the helper's `lang`/`text`. The existing fallback notice string is shown only when `fallback` is
  true. Text still goes through `h(..., {text})`, i.e. `textContent`. No new UI messages.

The API loader `vtt/rules_content/creator_locale.py` passes the extra top-level key through unchanged,
so no server change was needed. Not touched: canonical data, documents, pins/terms, other catalogs,
the generated `creator-display.json`, sheet/editor, validators, schema, dependencies and artwork.

## Files changed (this slice only)

| File | Change |
|---|---|
| `tools/creator_locale/descriptions.json` | new: six exact-cell pins |
| `tools/build_creator_locale.py` | description compilation, payload key, unresolved list, CLI message |
| `vtt/static/js/srd-creator-locale.js` | `SC.speciesOptionDescription` |
| `vtt/static/js/srd-creator-steps.js` | selected-option note uses the helper |
| `tests/test_creator_display.py` | fixture copies `descriptions.json`; new exact-cell and rejection tests |
| `tests/test_creator_species_browser.py` | the two old Drow/Abyssal German-fallback assertions replaced (Apply cited inline) |
| `tests/test_creator_species_descriptions_browser.py` | new browser coverage |
| `docs/DADM_DEPLOY_FV01_SPECIES_DESCRIPTIONS_2026-11-30.md` | this report |

## Tests written (not run)

- `test_creator_display.py`
  - `test_six_species_option_descriptions_are_exact_level1_cells` checks:
    - all six entries against an independent table reader;
    - the Drow U+200B, via `chr(0x200b)`;
    - label row/anchor equality, including the Human anchor;
    - canonical German descriptions and creator data unchanged;
    - 847/147 counts and the 64 identical `sourceHashes`;
    - the new `unresolved` list.
  - `test_builder_rejects_missing_extra_misbound_or_invented_descriptions` has 15 rejection cases:
    - missing, extra and wrong-choice keys;
    - wrong row, invented Tiefling anchor, wrong table;
    - unpinned document;
    - `Level 3` column;
    - removed U+200B, converted-units paraphrase, partial cell, swapped cell;
    - extra and missing fields;
    - unreviewed status.

    It also checks that the restored input compiles identically and that a changed English source
    cell fails the hash check.
- `test_creator_species_browser.py`: only the Elf/Tiefling `index=1` block changed. It now expects the
  English cell in `span[lang="en"]` and no German-only notice. Everything else is unchanged.
- `test_creator_species_descriptions_browser.py` (fixtures reused via `creator_browser.site`/`.wiz`
  assignment). The note text is compared through raw `textContent`, because Playwright text matchers
  normalise U+200B.
  - Six-way DE/DE, DE/EN, EN/DE, EN/EN and both auto cases × all six options: text, `lang`, no
    notice, option label `lang`, site `lang`, canonical descriptions still German.
  - Saved draft with live DE↔EN switching, focus kept, reload and auto: snapshot of
    data/state/evaluation/id/version unchanged every time.
  - Fallback invariant kept: `unmapped` (one key removed from a real overlay), `absent` (older overlay
    without the key) and `unavailable` (503) each show the German text with `lang="de"` and the notice.
    The mapped neighbour stays English only while the overlay is valid.
  - Homebrew reusing canonical IDs, with HTML-like authored text: shown as literal text, with no
    `lang`, no notice, no child elements and no script execution. Direct helper checks cover
    homebrew, an unknown canonical option, and a mapped option. Afterwards, the canonical view
    is restored and the snapshot is unchanged.

No skips, timeouts, known-failure entries or weakened assertions were added.

## Exact Codex handoff (in order)

1. Review this diff against the Apply. Then `python tools/build_creator_locale.py` to regenerate
   `vtt/rules_content/srd-5.2.1-en/generated/creator-display.json`. Expect the six-description message,
   with no `species-option-descriptions` in `unresolved`, and otherwise byte-identical names, terms and
   sourceHashes. Then run `python tools/build_creator_locale.py --check`.
   Until regeneration, `test_reviewed_names_terms_and_source_differences_keep_canonical_data`
   (`generated==value`) and the browser tests that expect English cells will fail. That is expected.
2. `pytest tests/test_creator_display.py tests/test_creator_species_browser.py
   tests/test_creator_species_descriptions_browser.py tests/test_creator_content_browser.py`, plus lint ratchet.
3. `tools/gauntlet.py --quick`, then a fresh default-base full gauntlet on the final integrated
   fingerprint (including the numeric-grid candidate as integrated by root).
4. Commit/push, reconcile live source, back up, deploy, and do the DM/Player creator Origin-step
   journeys (settings language, live switch, reload) with QA cleanup and rollback reference.

## Acceptance checklist (worker view)

- [x] Six exact pins, real anchors, U+200B kept, no unit conversion or paraphrase (source-inspected)
- [x] Builder derives coverage from canonical data and binds to the label row and the unique Level 1 cell
- [x] Names/terms/sourceHashes inputs untouched; generated data not hand-edited
- [x] Helper/note: en/de/fallback/homebrew semantics, textContent only, no new UI strings
- [x] Tests for matrix, live switch/reload/auto, fallback (unmapped/absent/503), homebrew/escaping, rejection
- [ ] Generation, `--check`, targeted tests, lint, quick and full gauntlet: **not run (Codex)**
- [ ] Commit, push, deploy, live verification: **not done (Codex)**

## Residual risks

- Low: browser selectors (`.sc-detail div:has(#scSpc-lineage) > p.sc-muted`) and the
  `route.fetch().json()` overlay rewrite are unexecuted. If they fail mechanically, the fix belongs in
  the test, not in the contract.
- Low: the homebrew render case swaps the `SC.L.species` view entry and calls `SC.renderAll(true)`. It
  never touches `app.data` or the draft, and the snapshot equality proves that.
- Still open, as the Apply states: sheet/editor language, validation, remaining rule labels, and the wider FV01/FV18 goals.
