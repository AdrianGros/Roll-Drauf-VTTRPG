# Deploy (candidate source) — FV01 sheet language, S1 remainder: sheet core + feedback

Status: **candidate source only, for Codex review.** Claude wrote source and tests with file tools
(Read/Write/Edit/Grep/Glob). **Nothing was executed:** no syntax check, lint, test, browser, catalog
generation, git, commit, push or deployment. This is one internal part of the single S1–S4 "FV01 sheet
language" release and is **never integrated or delivered on its own**. FV01 remains partial; the
inventory, progression, manage and preview consumers (S2–S4) are still untranslated and are not claimed.

- Phase/task: Deploy, FV01 accepted S1 remainder (sheet core/feedback), handoff
  `docs/CLAUDE_HANDOFF_FV01_SHEET_CORE_2026-12-01.md`.
- Worktree/branch: `roll-drauf-vtt-fv01-sheet-language-20261130`, `fix/fv01-sheet-language-20261130`,
  base `355d44cd4` plus the accepted, unchanged foundation (`display-preferences.js`, `srd-rules-display.js`,
  `auth.js`, `tests/test_sheet_rules_bindings_browser.py`).
- Inputs: `AGENTS.md`, `CLAUDE.md`, Apply draft §2–§4.7 and §6, the coordinator acceptance (authoritative
  clarifications), the foundation Deploy record. Callsites were re-read in the actual owned files before
  editing; server roll labels were checked in `vtt/characters/sheet_link.py:55-78`.

## 1. Files (owned paths only)

| File | Change |
|---|---|
| `vtt/templates/character-sheet.html` | Scopes, adapter load order, bound module text, canonical references, error adapter, roll descriptors, scroll generation, locale-switch wiring |
| `vtt/static/js/sheet-feedback.js` | Bound tabs/labels, semantic grouping, site-scoped settings, rules-locale numbers/search/sort, coin abbreviations, literal loadout |
| `tools/i18n/tasks/fv01-sheet-core.json` | **New** fragment: 84 new authored sources (DE = source, proposed EN) |
| `tests/test_sheet_core_rules_locale_browser.py` | **New** browser module, Chromium + Firefox |
| `docs/DADM_DEPLOY_FV01_SHEET_CORE_2026-12-01.md` | This record |

Not touched: the three foundation JS files and their 38-case test, panels (`srd-inventory-ui.js`,
`srd-progression-ui.js`, `srd-manage-ui.js`, `srd-rule-preview.js`), creator files, Python, endpoints,
schema, builder, pins, overlay data, generated catalogs, other tests/docs.

## 2. Implementation

### 2.1 Template boundary and load order
- `data-rules-locale-scope` on `<title>`, `.book-dashboard-titlebar` and `.book-shell-frame`. The ribbon,
  reader badge, BookScene loader, focus-page region label and main nav stay outside (site language).
- `srd-rules-display.js` loads after `display-preferences.js` (head) and before the panel scripts.
- Two notices under the SRD heading: `#srdRulesNotice` (existing partial-coverage source, visible in EN
  rules) and `#srdRulesFallback` (new sheet-specific source, visible in EN rules while the adapter is in
  `fallback`). Both `role="status"`, bound once, toggled by `hidden`.

### 2.2 Adapter integration (`renderSrdSheet`)
- `creator-data` is now an authenticated `fetch` of `/api/srd-creator/creator-data?displaySchema=1`
  (same 401 refresh/redirect pattern as `srdTableRequest`), reading `X-Creator-Data-SHA256`; a missing or
  malformed hash is passed as `null` (adapter falls back). The payload object is unchanged.
- `SrdRulesDisplay.attach({data, canonicalHash, subclassNames})` after the subclass names; the resolver is
  registered once. First build waits for `load()` (no German flash in EN) but at most
  `SRD_DISPLAY_WAIT_MS = 4000`, so a hanging overlay never blocks the sheet; a late result refreshes leaves
  in place. A natural render retries only from `fallback` or for a changed locale.
- `vtt:displaychange` → `onSheetDisplayChange`: locale-only toggles, notices, `load()` only when the rules
  locale differs from the last loaded one, scroll restore/settle. It never calls `loadSheet`,
  `renderSheet`, `renderSrdSheet`, a panel `render()` or `toggleSheetLock`, and changes no token, data, ID
  or version.

### 2.3 Bound text, references and literals
- Helpers: `fillRuleText` binds a leaf (`setText`) for reference-free or single-reference templates and
  uses a `label` child for mixed sentences (per-part `lang`); `setLiteralText` clears a slot before literal
  writes; `ruleNode` builds inline labels. Containers that held a `data-ui-key` span are emptied first
  (what the old `textContent =` did), so no node is double-owned.
- Bound: mode chip/label/buttons, journey hint, empty/load states, identity cards (converted from
  `innerHTML` to DOM; IDs and `onclick` targets unchanged; `alt` via `setAttr`), legacy panes, roll bar
  (label, mode options with explicit values, buttons via label children, jump nav + `aria-label`),
  destination, homebrew origin/action labels (inner spans of `<label>` wrappers; placeholder via `setAttr`),
  provenance authored text, `buildSrdSheet` labels, notes, links, homebrew-origin labels and size enum.
- Canonical references by identity only: species/background/class/subclass/spell/feat `{rule}`;
  abilities `{term|abbr:['abilities',str…cha]}`; skills `{term:['skills',slug]}`; alignment
  `{term:['alignments',slug]}`; provenance source names `{rule:source.id}` (non-canonical → literal).
- Literal, no `lang`: character name, stored class text, homebrew origin values, session/campaign names,
  server `value.label`/`part.label`, `armorClass.formula`, hit dice, server messages, stored item names
  in the loadout. A user name equal to a UI label stays literal (tested).
- `confirm()` texts use one-shot `RULES.literal` at call time.

### 2.4 Errors (§4.3)
`errorNode(error, generic)`: a known code (same list as `VTTI18n.error`) → authored source in the rules
language; otherwise, with a server `apiMessage`, the message is a literal `[data-sheet-server-message]`
span without `lang`, preceded by the authored generic lead that is visible only in EN rules
(`data-sheet-locale-only="en"`, toggled on switch, never rebuilt); without a message → the authored generic
sentence. `makeMultipartAuthRequest` additively sets `apiError`/`apiMessage`. Used by roll, roll context,
load state, export, identity, species action and legacy save/add/delete paths. `showMessage(string)`
stays literal (existing test contract), and also accepts descriptors, nodes or lists.

### 2.5 Roll history
Entries store `{kind, key, mode, shown, total, serverLabel, classId, className, natural, logged, table,
reason}`. Known kinds compose authored templates with references (`'{ability}-Probe'`,
`'{ability}-Rettungswurf'`, skill term, `'Zauberangriff ({name})'`, Initiative, Todesrettungswurf); in DE
this reproduces the server labels of `sheet_link.py`. Unknown kinds show `result.label` literally. The roll
request body, payload and the server's table log are unchanged. Past entries are bound labels and switch.

### 2.6 sheet-feedback
Tabs, tablist `aria-label`, portraits, spell panel, counts (`{number}`), grade select, empty state,
"Bilder verwalten" are bound. `compose` groups by `data-sheet-group` (`spellcasting`, `feats`, set in
`buildSrdSheet`); the text compare remains only for unmarked legacy nodes. `.sf-controls` carries
`data-site-locale-scope`; theme/unit keep `VTTUi`. Distance digits use the rules locale. Spell search
matches the displayed or canonical German name; sort uses the rules-language display name at build time
only. Wallet: `{number}` + `{abbr:['coins',code]}`; loadout names literal.

### 2.7 Scroll preservation (§4.7, one generation)
`SheetRulesScroll` (sheet-local): `vtt:ruleslocalewillchange` → `begin()` ends any active generation
(listeners removed, inline `overflow-anchor` restored) and records window + nested scrollers in the rules
scopes, saves prior inline `overflow-anchor` (value + priority) and sets `none`, adds capture listeners for
`wheel/touchstart/keydown/pointerdown`. Restore points: synchronously in the displaychange handler, after
`document.fonts.ready` + 2 frames, after the overlay load + 2 frames. The last point ends the generation.
User input ends it immediately. Stale callbacks check `closed`/`active` and never restore or touch styles.
A handler failure still settles and closes the window. Exposed hook for later S3 islands only:
`window.SheetRulesScroll = {restore, preserve(fn), state}`.

## 3. Catalog literals (for Codex generation)

All new sources are in `tools/i18n/tasks/fv01-sheet-core.json` (verbatim list; DE = source; EN proposed,
review welcome). Every source was grep-checked as absent from the current `ui-catalog.js`, so no conflict is
expected. Reused existing sources were not duplicated. Deliberately not added (pure placeholder templates,
shown verbatim): `{name}`, `{name}{expertise}`, `{amount} {coin}`. Until regeneration, new sources render as
their German source in both locales; the tests read expected UI text from the generated catalog.

## 4. Tests (written, not run)

`tests/test_sheet_core_rules_locale_browser.py`, both engines, existing fixtures (`tests.test_srd_sheet.site`,
`tests.test_srd_creator_api.data`) and a real finalized Magier 5 created like `test_srd_sheet.py`. Real
endpoints and the compiled overlay unless stated; page errors must be empty.

| Test | Covers |
|---|---|
| `test_site_and_rules_language_are_independent_on_the_real_sheet` (DE/EN, EN/DE) | scope `lang`, `.sf-controls` site `lang`, tab/title vs ribbon/settings language, class name + `lang`, notices |
| `test_live_switch_refreshes_leaves_and_preserves_state_ids_tokens` | DE→EN→DE→EN in page: same nodes, focus, caret, value, select value/index/option values, selected file, tab, `<details>`, tokens/sheet/version/mode unchanged, only GETs of overlay/compendium, no character/sheet/progression request |
| `test_cross_tab_switch_updates_the_open_sheet_without_reload` | `storage` event from a second tab |
| `test_user_text_equal_to_ui_labels_stays_literal_and_grouping_is_semantic` | names "Zauberwirken"/"Talente" literal, no `lang`; grouping in DE, after switch and in a fresh EN load |
| `test_roll_history_keeps_descriptors_and_errors_follow_codes` | current + history switch; known code authored in both; unknown code with a German and an English server message: literal without `lang`, generic lead only in EN |
| `test_overlay_failure_falls_back_without_blocking_and_stale_overlay_is_ignored` | 503 → marked German, fallback notice, usable sheet; held overlay + EN→DE → German, ≤ 1 GET |
| `test_window_and_nested_offsets_are_exact_or_clamped_and_styles_restore` | exact window/nested offsets (or clamp), forced nested clamp, inline styles restored |
| `test_user_scroll_cancels_and_a_newer_switch_supersedes_the_window` | open generation, wheel cancels, late overlay does not restore; supersession keeps the newer baseline |

Test precisions: the current sheet CSS has no nested scroller, so the tests make the real
`#sfPanel-play` scrollable with inline styles. Overlay holds use an in-page `fetch` wrapper because a
blocking sync-Playwright route handler would stall the driver. No source-string assertions.

## 5. Risks and uncertainties (for review)

- **Medium — nothing executed.** Syntax and browser behavior are unverified (template script, sheet-feedback,
  new tests). Most likely review points: Playwright `times=` routes, `set_input_files` buffer in Firefox,
  the cross-tab page on `/static/js/ui-catalog.js`, wheel targeting.
- **Medium — intended DE text changes (A17 disclosure).** Previously raw English legacy texts now have German
  sources ("No spells yet" → "Noch keine Zauber", "Sheet reloaded" → "Charakterbogen neu geladen.",
  "Level/AC/Weight total" → "Stufe/RK/Gesamtgewicht"); non-API errors show the authored generic sentence
  instead of browser text; multipart upload errors no longer show a raw code. Coin amounts ≥ 1000 gain
  locale grouping (`1.500 GM`). Existing assertions I found (`test_srd_sheet.py` roll labels, `#sfWallet`
  `0 GM`/`37 GM`, `#messageBox` "gespeichert"/"saved", `showMessage('…')`, `#sheetLoadMessage`) should still
  hold; Codex should confirm with the A16/A17 suites.
- **Medium — catalog collisions.** New sources `Klein`, `Mittelgroß`, `Groß`, `Winzig`, `Riesig`,
  `Gigantisch`, `Sprachen`, `Nutzung`, `Voraussetzungen` are short; any other code passing such a canonical
  string through `VTTUi`/`literal` would now translate it. Please grep before generation.
- **Medium — interim mixed language.** Until S2–S4, panel text (inventory/progression/manage/previews)
  stays in the site language inside a rules-scoped frame; static `data-ui-*` nodes inside the frame now
  follow the rules language. Acceptable only because S1–S4 ship together.
- **Low — design precisions within the contract:** the 4 s bounded first-build wait; retry from `fallback`
  only on a natural render; the `data-sheet-locale-only` toggle for the generic error lead; the
  `SheetRulesScroll` hook; `srdRollContext` keeps `message` and adds `apiMessage`/`generic`.
- **Low — roll label parity.** DE composition must equal `sheet_link.py` labels; skill names use the
  canonical term with the server label as fallback.
- Retained gaps unchanged: G1 (formula/provenance/roll-label language), G2/G3 (S7), S5, S6.

## 6. Next

Codex: review; generate catalogs from the fragment; syntax-check; run the new module, the foundation
module, A16 creator suites and A17 sheet suites in both engines without competing with the primary full
job; then assign S2–S4. Integration, commit, push and deployment only after a fresh green full gauntlet on
the integrated S1–S4 fingerprint and same-cycle live verification.
