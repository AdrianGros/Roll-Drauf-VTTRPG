# FV01 S5 diagnostics: implementation handoff (UNVERIFIED)

Status: candidate implementation by Claude (actual subscription), 3 December 2026, worker
`fix/fv01-prototype-20261203`, following the accepted `DADM_APPLY_FV01_DIAGNOSTICS_2026-12-03.md`. File tools
only: nothing was generated, run, linted, tested, committed or deployed. FV01 is not complete (S6, S7 open).

## Changed paths (exactly the nine allowed)

| Path | Change |
|---|---|
| `vtt/static/js/srd-rules-display.js` | Additive pure `diagnostic`, `multiclassReason`, `provenanceLabel`, `partLabel`, `diagnosticCodes`; `DIAGNOSTICS` table. No attach/fetch/state. |
| `vtt/templates/srd-creator.html` | Script tag before `srd-creator.js`. |
| `vtt/static/js/srd-creator.js` | `findingList` row: `data-diagnostic-code`, EN-only lead (list already rebuilt on switch), exact detail span; `Regel:` prefix authored, quote literal. Sort/fix/`stepOf` unchanged. |
| `vtt/templates/character-sheet.html` | `buildSrdProvenance` only: summary/part labels by key/source id, `data-source-id`, recognised synthetic ids not printed. |
| `vtt/static/js/srd-inventory-ui.js` | Finding row seam; lead toggled by existing `data-inv-locale-only` sync. |
| `vtt/static/js/srd-progression-ui.js` | Blocker rows and ineligible multiclass list items; lead toggled by sheet `data-sheet-locale-only` sync. |
| `tools/i18n/tasks/fv01-sheet-diagnostics.json` | 79 new sources (66 leads + 13 labels); grep found none already in `ui.de.json`/tasks. Reused: Rüstungsklasse, Trefferpunkte, Bewegungsrate (m), Initiative, Übungsbonus, Passive Wahrnehmung, `{ability}-Rettungswurf`, `Zauberangriff ({name})`, Schild, Expertise, Attributswerterhöhung. |
| `tests/test_sheet_diagnostics_browser.py` | 4 Chromium/1280 candidates (creator, provenance, progression blockers, inventory). |
| this file | Record. |

Codes checked against `creator_rules.py` `findings.add` (63 codes incl. `homebrew-category`/`homebrew-prerequisite`,
`roll-*`, `manual-*`, `asi-pattern`, `background-*`, `choice-duplicate`, `class-option-prerequisite`) and
`creator_drafts.finalize_blockers` (`name-missing`, `armor-not-in-package`, `shield-not-in-package`). Multiclass
reason checked at `vtt/characters/srd_progression.py:261`.

## Codex steps

Regenerate catalogs from the new task file; syntax/lint; run `tests/test_sheet_diagnostics_browser.py`, creator
findings (`test_c02_character_browser`), `test_srd_progression_browser`, `test_srd_inventory_browser`,
`test_origin_workspace_browser` (asserts DE `Initiative: 4`, expected byte-identical), FV01 sheet browser
tests; `--prototype` gate. Then review/commit/push/app-only deploy and live check creator EN/DE and sheet
provenance/progression/inventory.

## Candid residual gaps

- DE summary labels are now authored by key (e.g. `{ability}-Rettungswurf` → "Geschicklichkeit-Rettungswurf",
  `speed` → "Bewegungsrate (m)") and may differ slightly from the former server label; values/totals unchanged.
- Multiclass `<option title>` (`srd-progression-ui.js:935`) stays the literal reason (an attribute cannot hold the
  toggled lead); the visible ineligible list carries the lead. No browser journey reaches that list (fixture
  ability scores unknown); covered only by a pure-API assertion.
- Provenance labels need the attached creator data; built before attach they fall back to today's literals and
  are not restructured later. `levels.<n>` and `class.<ck>` labels need a canonical class; homebrew stays literal.
- The creator test assumes `name-missing` is in `app.blockers` for a fresh draft and that `app.dirty` clears after
  save; the progression test assumes the level-6 preview still has at least one known-code blocker after the
  hit-point roll. Adjust fixtures, not assertions, if a premise is wrong.
- Leads are generic; details, notes, `ref.quote`, HP method labels, AC formula and homebrew text stay German/literal.
