# DAD-M Deploy — FV01 sheet language, S2 inventory (internal part)

Status: **internal S2 implementation candidate, unverified.** Written by Claude (existing subscription,
Read/Write/Edit/Grep/Glob only). I ran nothing: no tests, lint, syntax check, catalog build, browser, git,
network or DB. The new tests are **candidates, not evidence**, until Codex runs them. S2 is never committed,
integrated or deployed on its own; S1–S4 ship as one coherent release after Codex's full gate (Apply §7).
S1 (foundation/core) is not touched, repaired or claimed as accepted here. FV01 stays partial.

- **Contract:** `DADM_APPLY_FV01_SHEET_LANGUAGE_DRAFT_2026-11-30.md` §2.4, §2.6, §3.2, §4.3, §4.4, §4.5
  (`srd-inventory-ui.js`), §4.6, A3–A6, A9, A11, B1–B3, K3; overridden where stated by
  `DADM_APPLY_FV01_SHEET_LANGUAGE_ACCEPTANCE_2026-11-30.md`.
- **Worktree:** `roll-drauf-vtt-fv01-sheet-language-20261130`, branch `fix/fv01-sheet-language-20261130`,
  HEAD `355d44cd4` plus the uncommitted S1 candidates already in the tree.
- **Used, read-only:** the binding API in `display-preferences.js` (`VTTI18n.module()`: `setText`/`setAttr`/
  `label`/`clear`, typed params, the resolver hook), `SrdRulesDisplay` (`resolve`; attached by the sheet), and
  `auth.js` `err.apiMessage`. No other translator, framework or adapter was added.

## Files (exactly the four permitted paths)

| File | Change |
|---|---|
| `vtt/static/js/srd-inventory-ui.js` | Modified: S2 callsites (below) |
| `tools/i18n/tasks/fv01-sheet-inventory.json` | New: 27 new DE/EN sources |
| `tests/test_sheet_inventory_rules_locale_browser.py` | New: Chromium/Firefox candidates |
| `docs/DADM_DEPLOY_FV01_SHEET_INVENTORY_2026-12-02.md` | New: this record |

I did not touch anything else: S1 files, template, sheet-feedback, progression/manage/preview, CSS, generated
catalogs, creator, Python, endpoints, schema, data, art and existing tests.

## Implementation summary (`srd-inventory-ui.js`)

- **Source maps.** `KIND_LABELS`, `CHOICE_LABELS` and `ERRORS` now hold authored sources. They resolve when
  bound, not when the script loads. I added `KNOWN_ERRORS`, a copy of the known-code list in
  `VTTI18n.error` (`display-preferences.js`), as sources, per §4.3 step 2.
- **Binding helpers** (local, thin wrappers over the accepted API):
  - `text()` binds the leaf itself (`setText`) when the template is one reference or has no reference.
  - For words mixed with references, `text()` uses `R.label` instead, so every `<bdi>` part keeps its own `lang`.
  - `bindAttr()` binds `placeholder` and `aria-label`.
  - `labelled()` binds the inner `.srd-inv-field-label` span and never the `<label>` that holds the control.
  - Buttons have no icons. Each binds its own leaf text, so the button node, its handler and its focus stay.
- **Literal, with no `lang` (always):**
  - stored `item.name` and `item.cost` for catalog, variant, custom and imported rows;
  - `attack.name`, `item.rarity`, `item.description` and `item.source`;
  - unknown `item.kind`;
  - package option labels (server compositions in an unproven language);
  - `payload.notes`, `finding.message`, provenance labels and formulas (G1/S5);
  - the damage dice text and the versatile dice.
  - No path compares names with each other.
- **Separate reference line (§4.4).** `.srd-inv-meta.srd-inv-reference[data-reference-id]` is a non-focusable `R.label`.
  - It shows `'Regelwerk: {name} · {price}'`, or `'Regelwerk: {name}'` when the entry has no cost.
  - `{name}` is `{rule: itemId}` and `{price}` is `{price: entry.costCp}`.
  - It appears only when `item.custom === false` and `itemId` is a non-homebrew equipment entry of
    `srdCreatorData`, the same data the sheet attaches to `SrdRulesDisplay`.
  - `SrdRulesDisplay` resolves the English name only from the hash-pinned overlay. Otherwise it shows canonical German, with `lang="de"` in EN rules.
  - The line is rendered in every locale, so the DOM structure does not depend on the locale.
- **Proven German (`{de}`).**
  - `item.summary`;
  - weapon property strings that carry a range/versatile suffix, or every property string when the client's
    canonical entry is missing or its list length differs (G2);
  - the damage types `Hieb`, `Stich` and `Wucht` (G3; any other damage type stays literal);
  - `payload.coinNames`, but only when the attached data does not know the coin code.
- **Canonical terms/rules by identity:**
  - undecorated weapon properties: `{term:['weaponProperties', canonical prop.name]}`;
  - mastery: `{term:['weaponMasteries', attack.mastery]}`;
  - coins: `{abbr:['coins',code]}` · `{term:['coins',code]}`;
  - weight-bar size: `{term:['sizes', size]}`. The adapter returns an unknown size literally, with no `lang`;
  - pending-choice options and catalog search options: `{rule: itemId}`, only for canonical ids. The option value stays the explicit `itemId`;
  - catalog search price: `{price: costCp}`.
- **Numbers.** kg values use `{number}` (max 2 fraction digits) in the rules locale. The `kg` unit stays.
- **Roll buttons.**
  - They now pass `{source, params}` descriptors to the sheet's `srdRollButton`: `Angriff {p0}`,
    `Schaden {damage} {type}`, `Kritisch` and `Zweihändig {p0}`.
  - This relies on the S1-core contract in this tree: a string becomes `{source}` and a descriptor becomes a bound label child.
- **Errors (§4.3).** `current.error` holds a failure descriptor, not a resolved string.
  1. A panel code shows its authored text.
  2. A known API code shows its authored text.
  3. Otherwise:
     - DE rules: the server `apiMessage` alone, literal;
     - EN rules: the authored generic sentence, then the literal message (`[data-inv-server-message]`, no `lang`);
     - no message: the generic sentence.
  - The EN lead is the only structure that depends on the locale. It carries `data-inv-locale-only="en"`. A
    `vtt:displaychange` listener toggles its `hidden` state and does nothing else.
  - `current.notice` is a descriptor (`{source, params}`), or the server notes as a literal string.
- **Switch behavior.**
  - The panel adds no switch-time render, request or data mutation, and changes no token, version or context.
  - Bound leaves and attributes refresh through the existing `translateAll` → `refreshBindings`.
  - Inputs, selections, caret, `<details>`, option values (all explicit), the active tab and the list node stay as they are.
  - A data change still calls the existing `render()`. Completion redraws are unchanged.
- **Search.** A query matches the canonical German name **or** the name shown in the rules language.
  `toLocaleLowerCase` and sorting use the rules locale when the list is built. A switch does not re-sort (§8, Low).

### DE output compatibility (intended, not proven)

In German rules the visible text is meant to stay byte-identical to the previous strings, with two exceptions:
- **New reference line.** Identity-backed rows gain a line. This was accepted in Apply §8.
- **Search prices.** Catalog-search option prices now use `Intl` grouping, so `1500 GM` becomes `1.500 GM`.
  This comes from the specified `{price}` formatting.

The existing `tests/test_srd_inventory_browser.py` strings were checked by reading only: `Gegenstände (14)`,
`Noch zu wählen: Arkaner Fokus`, `Tragelast`, button names, `Münzen gespeichert`, `Ungültige Münzmenge`.
Codex must confirm by running it.

Other behavior changes:
- An unknown error code with no server message now shows `Die Änderung ist fehlgeschlagen.`. Before, it showed
  the site-language `VTTI18n.error` text.
- A network `TypeError` also shows the generic sentence. Before, it showed its raw message.

## Catalog fragment

`tools/i18n/tasks/fv01-sheet-inventory.json` holds 27 sources.
- By grep, each one is absent from `ui-catalog.js`, `ui-inventory.json`, `extra-messages.json` and the other task fragments, so `build_catalog.py` should not raise a conflict.
- Placeholders match in DE and EN.
- Existing sources are reused unchanged.
- I added `Wert {cost}` as a new source because the existing `Wert {p0}` has the EN text "Score {p0}", which is wrong for an item value. I did not override it.
- Verbatim templates such as `{p0} · {p1}`, `{weight} kg`, `{abbr} · {name}` and `{name} (…)` are deliberately not catalog sources.
- **Codex must regenerate** `ui-catalog.js` / `ui.{de,en}.json`. Until then the new sources render in German.

## New browser candidates (`tests/test_sheet_inventory_rules_locale_browser.py`)

**Fixtures.** The tests use the existing disposable `tests.test_srd_sheet.site` and `tests.test_srd_creator_api.data`.
- Each case creates a real finalized wizard character.
- Canonical rows (Dolch, Lederrüstung) go through the real `srd_inventory.add_catalog_item`.
- K3-shaped rows are stored the way `import_payload` stores them:
  - (a) Langschwert itemId with the canonical name and cost;
  - (b) Lederrüstung itemId named `Omas Lederwams` with cost `3 Hühner`;
  - (c) an unknown itemId carrying the Kettenpanzer name.
- A custom row is named `Waffe`, which equals an authored label.
- **Limitation:** the rows are written directly in the import shape. They do not go through the portable import endpoint.

**Fixture checks.** Both engines record page errors and every console message that mentions `VTTI18n.module`
(rejected double ownership or skipped non-leaf bindings). Either kind fails the case. Such a message may also
come from S1 code; if it does, Codex attributes it.

| Case | Covers |
|---|---|
| `test_stored_names_and_costs_stay_literal_beside_a_separate_canonical_reference` × DE/DE, DE/EN, EN/DE, EN/EN | Panel scope `lang` = rules; stored names/costs byte-literal without `lang` for all six rows; reference line only for canonical/(a)/(b), with name/price from the overlay (`lang` en/de) or German (no `lang`); none for (c)/custom; custom `Waffe` literal; weight number per locale; only the summary is `lang="de"` in EN (A3, A4, A5, A6) |
| `test_attacks_coins_and_terms_use_identities_and_proven_german_only` × DE, EN | Literal attack names (including the equal-name import), mastery and undecorated property terms, decorated properties `lang="de"`, `Stich` as `lang="de"`, coin abbreviation/name terms (A3, A4) |
| `test_live_switch_updates_bound_leaves_only_and_preserves_pending_state` | In-page DE→EN→DE→EN plus two switches with focus on a select. Same nodes (list, status, inputs, selects, button, reference, details); focus, caret, value, search, qty, `select.value`/`selectedIndex`, every option value, seed placeholder value; open `<details>`; active inventory tab; labels and reference updated; only GETs of creator-display/compendium; no `/characters/<id>`, `/sheet` or `/progression` request (A9, B3) |
| `test_cross_tab_switch_updates_the_open_inventory_without_reload` | `storage` switch: same page and list node, pending input kept, labels EN (A9) |
| `test_fixed_known_errors_follow_the_rules_language_and_server_text_stays_literal` | `not_enough_coins` (panel code; server message ignored) and `version_conflict` (known list) in the rules language across switches; unknown code with a German and an English message: literal without `lang`, alone in DE, generic + message in EN (A11) |
| `test_a_held_pre_switch_patch_completes_once_and_the_switch_initiates_no_write` | A quantity PATCH is held in the page before the switch; during the switch only allowed GETs run and nothing is redrawn; after release the PATCH runs exactly once with `{"quantity": 2}`, it is the only non-GET request, and the normal completion redraw renders in EN (A9 write attribution) |

S3/S4 consumers, preview islands, scroll offsets and file pickers are not asserted here. Those belong to S1/S3.

## Acceptance checklist (all pending Codex execution)

- [ ] `node --check` / syntax of `srd-inventory-ui.js` (not run)
- [ ] `tools/i18n/build_catalog.py` regeneration plus check with the new fragment (not run)
- [ ] New candidates green in Chromium and Firefox (not run)
- [ ] Unchanged existing suites: `test_srd_inventory_browser.py`, `test_srd_inventory.py`,
      `test_protocol_feedback_browser.py` (uses `Münzen speichern`), `test_srd_sheet.py`,
      `test_review_sheet_browser.py`, plus the S1 foundation/core candidates (not run)
- [ ] Coherent S1–S4 modern integration, quick and default full gauntlet, then live, all Codex-owned (not started)

## Retained gaps and limitations (visible, not invented)

- **G1/S5:** server findings, notes, provenance labels/formulas, package labels and arbitrary messages stay literal with no `lang`.
- **G2/G3 (S7):** decorated property strings and `Hieb`/`Stich`/`Wucht` stay German, `lang="de"`. Other damage types stay literal.
- **Unpinned canonical German.** `item.summary` (for example `RK`, `GES`, `Meisterschaft`) is never paraphrased.
- **Missing pins:** a size other than `Klein`/`Mittelgroß`, a missing mastery/property/coin pin, or a missing item name pin gives German with `lang="de"`.
- **Mixed `<option>` templates** (`{name} (…)`) and `aria-label`s cannot tag individual parts with a language.
  The element stays in the scope language. This limitation is documented in §4.1.
- **No re-sort on a switch.** Search results keep their build-time order until the next natural render or search input.
- **Dependencies on S1 core in this tree:**
  - the descriptor-accepting `srdRollButton`;
  - `SrdRulesDisplay` being attached and `useResolver` registered before `loadSrdInventory`;
  - `SheetRulesScroll` (optional; the test waits for it only if present).
  - If S1 changes these contracts, Codex reconciles them during integration.
- **No CSS for `.srd-inv-reference`.** CSS is not owned in this slice, so the line uses the existing `.srd-inv-meta` style.

## Next (Codex)

Review the diff → regenerate catalogs → syntax + the new and existing inventory browser tests (both engines)
→ continue S1 review/S3/S4 in the same accepted design → coherent integrated quick/full → commit/push/deploy
and live owner/reader verification of the whole S1–S4 release. Nothing in this record is a green or live claim.
