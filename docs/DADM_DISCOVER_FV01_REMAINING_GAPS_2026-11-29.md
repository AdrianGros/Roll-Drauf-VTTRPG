# Discover FV01 remaining character-language gaps

Status: Discover only. Source reading only; nothing was executed, tested, browsed or deployed. **FV01 remains partial and is not complete.** The register was not changed. Assigned 2026-11-29 and finished on 2026-11-30 after the first run hit the coordinator's turn limit (not a quota or provider failure). The filename keeps its assigned date.

Inputs: `AGENTS.md`, the handoff `docs/CLAUDE_HANDOFF_FV01_REMAINING_GAPS_2026-11-29.md`, FV01 register entry `docs/plans/VTT_NEXT_FULL_VERSION_2026-11-23.md:64-74`, and the labels/content/equipment/species Monitors (`DADM_MONITOR_FV01_CREATOR_LABELS_2026-11-24.md`, `DADM_DEPLOY_MONITOR_FV01_CREATOR_CONTENT_2026-11-24.md`, `…_CREATOR_EQUIPMENT_…`, `…_SPECIES_LABELS_…`). Base is `010a867ce` plus the frozen numeric-grid candidate. Neither the candidate archive nor any of its files were opened or changed. Only this report was written. No images were read.

## Current state (from source)

- **Localization helpers.** `vtt/static/js/display-preferences.js` exposes `VTTI18n` (`:229`):
  - `t`/`literal` use the site UI language (`:37-38`).
  - `module()` returns `rulesI18n`, which resolves the same catalog in `contentLocale()` (`:52-58`, `:110`; `auto` follows the UI language).
  - `translate` only uses the rules language for nodes inside `[data-rules-locale-scope]` (`:43`, `:62-64`).
  - `apiError` (`:184-194`) and the Eagle `report` adapter (`:196-221`) always use the **site** language. Neither is used by the creator.
- **Creator consumers.** `srd-creator.js:5` and `srd-creator-steps.js:5` bind `ui()` to `VTTI18n.module().literal`. Step titles (`srd-creator.js:11-14`) and severity labels (`:15`) are lazy rules-language getters. Only `vtt/templates/srd-creator.html:9,29,37,72,80` carry `data-rules-locale-scope`.
- **Rule-name overlay.** `srd-creator-locale.js` maps canonical IDs to English names and terms (`:20-65`). It returns the German name with `lang="de"` when English is missing (`:29-41`), shows an honest fallback status (`:66-70`), and keeps homebrew literal (`:24`, `:52-60`).
- **Builder.** `tools/build_creator_locale.py` allows only fixed term kinds (`:135-163`). Each term must be quoted verbatim from a pinned English document (`:82-90`). It declares `unresolved: species-option-descriptions, remaining-rule-labels, validation, editor` (`:168`).

## Inventory of remaining gaps

The **Kind** column separates:
- **chrome**: website UI
- **module**: labels, help, status, validation and options inside the creator or editor
- **canonical**: canonical German data or IDs
- **user**: text authored by a user or homebrew
- **source-only**: found by reading source only; needs browser proof

Severity is my assessment of what a user sees in English rules mode.

### A. Creator (`/srd-creator`)

| # | Evidence | What a user sees | Kind | Sev |
|---|---|---|---|---|
| A1 | `srd-creator-steps.js:247-250`; data `vtt/rules_content/creator_data.py:885-898` | The six lineage/legacy descriptions stay German, with a fallback notice and `lang="de"` (see section C) | module + honest marked fallback | Medium |
| A2 | `srd-creator.js:394-400`; messages from `vtt/rules_content/creator_rules.py:154-155` (e.g. `:186`, `:191`, `:193`, `:207`, `:212`) | Finding text is German server prose. The prefix `Regel: „…“` (`:400`) bypasses `ui()`, and the quote is German without `lang` | module validation | Medium |
| A3 | `srd-creator.js:294-300` | Rejected-save problems show the raw `path` plus a German server `message` | module validation | Medium |
| A4 | `srd-creator.js:655-660` | A failed draft creation shows the German server message, or a German fallback, through `setStatus` without `ui()` (compare `setStatusSource`, `:94`). Server text comes from `vtt/characters/srd_creator.py:189/837` | module status | Medium |
| A5 | `srd-creator.js:723-742` | Import error codes are localized, but appended `problems`/`blockers` details and `import_invalid` messages are German server text | module validation | Low–Med |
| A6 | `srd-creator-steps.js:537`, `:629`, `:668`, `:727` | Invocation prerequisite/cost, feat `prerequisite.raw`, item `variant`, AC `formula` and `verdict.reasons` show German data or server prose without `lang` marking | canonical / derived; needs a display contract, not a translation | Low–Med |
| A7 | `srd-creator-steps.js:263` | Shows `choice.label`, if the data supplies one, before the localized `CHOICE_LABELS` getter | source-only | Low |
| A8 | `srd-creator-steps.js:270` (`keine Dunkelsicht`), `:318` (`veröffentlicht`) | App-written literals not passed through `ui()` inside homebrew details. The surrounding homebrew text itself is user text and correctly stays literal | module (homebrew path) | Low |
| A9 | `srd-creator.js:214`, `:281`, `:287`, `:312`, `:324` | Save-status strings pass through `ui()`. It was not verified that every source string is in the catalog | source-only | Low |

Already handled and to be kept: step titles, severity labels, placeholders (`srd-creator-steps.js:29-32`), the locale fallback (`srd-creator-locale.js:66-70`), and the pressed-pointer/autosave fix `78f`.

### B. Existing character editor / sheet (`/character-sheet`)

| # | Evidence | Gap | Sev |
|---|---|---|---|
| B1 | `vtt/templates/character-sheet.html:2` has no `data-rules-locale-scope` (the only marked roots are in `srd-creator.html`). Scripts `:1095-1098` load inventory, rule-preview, progression and manage UI | **No sheet or editor part follows the rules language.** Module labels follow the site language instead, so DE-site/EN-rules shows German and EN-site/DE-rules shows English chrome next to German rule names. This contradicts register acceptance `:72-74` | **High** |
| B2 | `srd-inventory-ui.js:1`, `:9-26` | Labels and errors are resolved once at script load, through the site-language `VTTI18n.literal` | High (part of B1) |
| B3 | `character-sheet.html:1543`, `:1853` load `/api/srd-creator/creator-data` only. No creator-display overlay is loaded, and the sheet scripts never call `contentLocale`/`creator-display` (those calls exist only in the creator, reader, compendium and preference files) | Class, spell, item and species names on the sheet stay canonical German in EN rules mode, with no `lang` marking and no fallback notice | High |
| B4 | `srd-inventory-ui.js:31` (`de-DE` kg), `:34-39` (`GM/SM/KM`), `:67` (`localeCompare(...,'de')`) | Units, coin abbreviations and sort order are hard-wired German; the creator already has coin terms | Medium |
| B5 | `srd-inventory-ui.js:71`, `srd-manage-ui.js:44` | Fallback errors are not passed through `ui()`, and server messages are shown raw. `srd-progression-ui.js:59` wraps its fallback | Medium |
| B6 | `srd-inventory-ui.js:332`, `srd-progression-ui.js:803` | Findings and blockers show German server messages | Medium |
| B7 | `vtt/characters/srd_creator.py:49-50` and sheet endpoints `:358-501`, `:657-691` | Every API error sends a stable `error` code plus a German `message`. The codes are usable for code-keyed display; the messages are German only | Medium |

### C. The six retained German option descriptions (established)

`creator_data.py:885-898` builds `lineage` options for Elf (`elf-elven-lineage-table`) and Tiefling (`tiefling-fiendish-legacy-table`). Each option's `description` is the German "Level 1" cell (`row[1]`). Gnome options (`:915-919`) and Dragonborn options (`:875-884`) have no description. The six are:

| Species | Option (English source name) | Approved English source |
|---|---|---|
| Elf | Drow | `srd-5.2.1-en/documents/origins.species.json:306-311`, table "Elven Lineages" (`:298`) |
| Elf | High Elf | `:312-317` |
| Elf | Wood Elf | `:318-323` |
| Tiefling | Abyssal | `:526-529`, table "Fiendish Legacies" (`:520`) |
| Tiefling | Chthonic | `:530-533` |
| Tiefling | Infernal | `:534-537` |

- **English source availability.** Real English source text exists for all six in the same English SRD document the species-label slice already uses.
- **The builder cannot carry them yet.** It has no description term kind (`build_creator_locale.py:135-148`), and its verbatim-quote rule (`:88`) is written for names.
- **Source quirks to handle when this is implemented:**
  - The Drow cell contains a zero-width space (`:308`).
  - The Fiendish Legacies table sits under `ruleId` `origins.species.human.table-1` (`:539`). This matches the Monitor's "Fiendish Legacies anchor under Human" note.
  - The English Fiendish table has only a "Level 1" column (`:521-524`). The descriptions use only that column.
- **German option names and slug IDs** come from the German table and were not re-read in this pass.

### D. Not counted as bugs

- **User and homebrew text** stays literal on purpose (`srd-creator-locale.js:24`, `:52-54`; test `test_creator_species_browser.py:61-68`).
- **Canonical IDs and values** and German mechanics stay unchanged.
- **Quoted German rule text** behind a correct `lang="de"` fallback is honest until English source is wired in.
- **Owner-deferred content** (English Oglan, additional backgrounds) is out of scope.
- **The retired G1 creator** is treated as unreachable and superseded, following the Monitors ("omitted superseded G1"). Its files were not re-inspected in this pass (unverified).

## Test coverage (read only, nothing run)

- **Creator, all six combinations** (DE/DE, DE/EN, EN/DE, EN/EN, auto→DE, auto→EN): labels in `tests/test_creator_rules_locale_browser.py:9-40`; names and details in `tests/test_creator_content_browser.py:21-24`.
- **Live switch, existing draft and reload:** `test_creator_rules_locale_browser.py:43-135`, `test_creator_content_browser.py:41-117`.
- **Equipment and species:** only DE/EN and EN/DE (`test_creator_equipment_browser.py:8`, `test_creator_species_browser.py:11`), plus reload of an existing draft (`species :12-37`).
- **The six descriptions:** `test_creator_species_browser.py:57-60` asserts the current German fallback for Elf and Tiefling. An Apply that adds English text must change this assertion openly, as an explicit acceptance change, not by weakening the test.
- **Missing coverage:**
  - Any sheet or editor test in English rules mode. `contentLanguage` appears only in the five creator test files, so none of `test_srd_sheet.py`, `test_character_sheet_resources.py` or `test_review_sheet_browser.py` sets it.
  - Localized findings, save problems or API errors in any combination.
  - Opening a finalized character from the creator in the editor under each combination.
  - Live/runtime proof of any item above (all source-only).

## Risks

- **High:** B1–B3. The editor ignores the rules language entirely; this is the largest unmet part of the register acceptance.
- **Medium:**
  - A1–A4 and B4–B7: German validation, status and API text in English rules mode.
  - Server messages are German-only. Localizing them by error/finding `code` must not change validation, and must not invent rule wording.
  - Sheet labels are fixed at load (B2), so a live rules-language switch on the sheet needs re-render care like the creator's preservation work (pending input, focus, draft/character version).
- **Low:** A5–A9; the descriptions' source quirks; the G1 status is assumed, not re-verified.
- **Assumptions:**
  - The Monitors' statements about pins and live state still hold for `010a867ce`.
  - Catalog membership of the `ui()` strings was not checked.

## Open questions for the owner/coordinator

1. Should finding, validation and API text be localized from codes on the client, or should the server send presentation text? (This is an Apply decision; Discover does not choose.)
2. Should derived formula, prerequisite and variant strings (A6) be treated as "rule text with marked German fallback" or as module labels?
3. Should the sheet follow the rules language for all module chrome, or only for rule-derived content (register `:66` says the "entire … editor")?

## Recommended next step (smallest bounded Apply)

**Apply FV01-descriptions:** define the contract to show the six English "Level 1" descriptions from the pinned English SRD table rows (section C). It must include:
- handling of the zero-width space and the `human.table-1` anchor;
- canonical option-ID mapping;
- keeping homebrew literal and the German fallback when the overlay is missing;
- the explicit update to `test_creator_species_browser.py:57-60`.

It needs no mechanics, schema or permission change.

The next separate Apply after that should be the sheet/editor rules-language scope (B1–B4), because it is the largest unmet acceptance. Then code-keyed findings and API errors (A2–A5, B5–B7). Each needs browser proof across all six combinations plus reload and an existing character. No packet-complete claim is made.
