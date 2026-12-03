# FV01 S3/S4 sheet progression + manage: implementation candidate (Deploy handoff)

Status: source/test candidate by Claude, 3 December 2026, on the coordinator worker at `47cd1add4` with the
reviewed S1 core and S2 inventory candidate present. **Nothing was run** (no syntax check, lint, catalog build,
browser or gate; file tools only). FV01 is not complete, integrated, deployed or live. Codex owns
verification, generated catalogs, integration, commit, deployment and live acceptance.

Basis: accepted Apply (`DADM_APPLY_FV01_SHEET_LANGUAGE_ACCEPTANCE_2026-11-30.md`), draft §4.5 progression/
manage/preview callsites, §4.6 switch/island contract, §4.7 via the existing `SheetRulesScroll` hook, prototype
policy of 2 December. No template, S1/S2 file, server, schema or endpoint change. No new framework.

## Files (exactly the six assigned)

| File | Change |
|---|---|
| `vtt/static/js/srd-progression-ui.js` | S3 consumer + preview-island refresh |
| `vtt/static/js/srd-manage-ui.js` | S4 consumer |
| `vtt/static/js/srd-rule-preview.js` | additive: `wrap.srdReady` (true / false after its catch), `data-subclass-level`, `data-new-only`, `data-feature-later` |
| `tools/i18n/tasks/fv01-sheet-progression-manage.json` | 34 genuinely missing sources (formerly raw literals); all other sources reused, checked against compiled `ui.de.json` and other fragments |
| `tests/test_sheet_progression_manage_locale_browser.py` | 3 new chromium candidates |
| this record | — |

## Implementation summary

- **Progression.** Source maps for choices/options/errors; every authored leaf, attribute, option, button and
  label span is bound (`setText`/`setAttr`/`label`, same helper shapes as S2). Identity references: classes by
  `classKey`→canonical id, subclasses/feats/spells/weapons/class options/features by id (`{rule}`),
  abilities/skills/languages/weapon masteries by key (`{term}`). Numbers use `{number}` (rules locale).
  `current.notice` and `w.error` are descriptors; failures follow the accepted adapter (panel/known code →
  authored; else `apiMessage` literal without `lang`, generic lead only in EN via the sheet's existing
  `data-sheet-locale-only` sync). Literal, no `lang`: server reasons, prerequisites/costs, `grants.source`,
  blockers, multiclass `reason`, feat-category label, history notes (separate span), user inputs.
  Spell sort uses the displayed name + rules collation at sort time; search matches canonical or displayed name.
- **Islands.** `vtt:displaychange` with a changed rules locale → `setTimeout(0)` (the sheet's own listener is
  registered later and starts the overlay GET) → if the adapter is still `loading`, join `SrdRulesDisplay.load()`
  (deduplicated per hash; up to 3 joins) → rebuild every `#srdProgression [data-subclass-preview]` off-DOM with
  `R.literal` + `entrySource`. Discard when superseded (switch seq or locale changed), disconnected or
  `srdReady === false`. Swap only if no descendant is focused; otherwise one pending replacement per island
  (latest wins, marker `data-rules-preview-pending`), `focusout` → `setTimeout(0)` + `requestAnimationFrame` →
  recheck connection/focus/locale/seq. Copies `details.open` by level+ordinal and `data-feature-later`.
  Scroll: `SheetRulesScroll.restore()` while the window is open, else `SheetRulesScroll.preserve(swap)`.
- **Manage.** Field/attacks/notes label spans, buttons, confirmation text/yes/cancel (state stores sources),
  sharing controls/hint, archive title, party link, `Keine Kampagne`/`Aktuelle Kampagne` options and statuses
  are bound; campaign names, companion values, share URL and server messages stay literal. Generic failure
  `Die Aktion ist fehlgeschlagen.` (accepted generic EN lead).
- A switch calls no `render()`, changes no wizard/confirmation/token/state and initiates no non-GET request.
  Normal data-change redraws and in-flight completions are unchanged.

## Limitations / residual gaps (candid)

1. Joining `load()` bumps the adapter sequence, so the template's own load call returns `false`; its notice
   sync still runs after the joined call sets the final state (promise reaction order on the shared request).
   Reviewed by reasoning only — Codex should confirm the fallback/ready notices in the browser.
2. If the first-render overlay wait (4 s, S1) times out, islands stay German-fallback until the next switch or
   natural render (no overlay-ready event exists; not added).
3. Island UI words come from `R.literal` (one-shot); a German fallback rule name inside an EN island heading has
   no per-part `lang` (existing preview design).
4. Option labels `magician/warden/protector/thaumaturge` and feature-choice titles stay authored source maps
   (no pinned identity); unknown ids fall back to the literal id.
5. Download fallback file names (`charakterbogen.pdf`, …) stay literal; only used when the server omits them.
6. Duplicate error-adapter/known-code tables across inventory/progression/manage — consolidation is post-v1.
7. Tests are candidates only: chromium, one width; tolerant of EN compendium absence (DE fallback). Timing
   of the deferred swap and catalog regeneration may need adjustment once run; assertions must not be weakened.

## Handoff to Codex

Regenerate catalogs with the new fragment; run syntax/lint, the new browser file plus existing
`test_srd_progression_browser`, `test_srd_manage_browser`, `test_feedback_b04_browser`,
`test_catalog_actions_browser`, the S1/S2 FV01 browser tests and the prototype gate. Then review, integrate
with S1/S2 as the single FV01 sheet-language release, deploy and live-check the owner Characters journey.
