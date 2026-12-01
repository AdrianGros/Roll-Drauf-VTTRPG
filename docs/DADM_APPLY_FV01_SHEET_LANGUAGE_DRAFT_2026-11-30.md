# Apply DRAFT — FV01 character sheet/editor rules language

Status: **Apply draft (rework 1), for Codex review. Not accepted.** I only read source; nothing was implemented, run, tested, browsed or deployed. **FV01 remains partial.** I wrote only this file; the register, catalogs, code and tests are unchanged.

- **Rework:** resolves the eight points of `docs/DADM_APPLY_FV01_SHEET_LANGUAGE_REVIEW_2026-11-30.md` (map in §11), plus the coordinator's inventory-identity fact (§2.4, §4.4).
- **Base:** worktree `roll-drauf-vtt-fv05-discovery-20261129` at `010a867ce`, plus the dirty candidates in the tree. Live is `5408db1e9`, which includes the six species descriptions. That delivery did not change the sheet consumers this draft names.
- **Source limitation:** I read this worktree, not `5408db1e9` itself. Every `file:line` here is a worktree reference. Before any edit, the reference must be reconciled against the coordinator's exact integration base. That is a reconciliation step, not open discovery: the facts below were verified in source for this Apply. Facts I could **not** verify are listed as retained acceptance gaps in §2.7, never handed to Deploy as open contracts.
- **Inputs:** `AGENTS.md`, `CLAUDE.md`, `dadm/framework/runtime/cards/apply-card.md`, the handoff `docs/CLAUDE_HANDOFF_FV01_SHEET_LANGUAGE_DRAFT_2026-11-30.md`, and the inventory `docs/DADM_DISCOVER_FV01_REMAINING_GAPS_2026-11-29.md` (items B1–B7, A2–A6).
- **Settled scope (owner, not re-asked):** the selected rules language controls the entire character creator **and** editor. The surrounding website keeps its own UI language (register `docs/plans/VTT_NEXT_FULL_VERSION_2026-11-23.md:68-78`).
- **Separate delivery:** the six creator option descriptions already have their own verified candidate and stay a separate delivery. This draft does not touch them.

---

## 1. Design summary

The sheet/editor switches rules language **in place**. Nothing is torn down and rebuilt.

1. **Bound text.** Every module string that stays in the DOM is written through a small, additive *binding* API on the existing `VTTI18n.module()`. The API stores the authored source plus typed parameters next to the node. On a rules-language change, only bound **leaf text and attributes** are re-resolved.
   - Controls, values, focus, caret, selected files, `<details>` state, active tabs, scroll position, request tokens and in-flight closures are never replaced.
2. **Static template labels.** The sheet template's existing `data-ui-key` labels already switch live through the existing marked-node translator once their containers carry `data-rules-locale-scope`. A small `data-site-locale-scope` opt-out keeps settings chrome nested inside the module in the site language.
3. **Rule names.** Names and terms come from the existing source-pinned overlay (`/api/srd-creator/creator-display`, 847 names / 147 terms) and are looked up by **canonical identity only**. A new adapter `SrdRulesDisplay` does this without any creator app state. The creator stays unchanged.
   - Missing English for an ID or key **in the canonical index** → canonical German, marked `lang="de"`.
   - Homebrew, user, custom and imported text stays literal, with **no** `lang` claim.
   - Stored inventory names and costs are **never replaced**. Identity-backed rows get a separate, authored reference line with the pinned name and price (§4.4).
4. **API errors.** Server error **codes** map to authored module labels. Unknown codes show an authored generic sentence plus the server `message` **literally, with no `lang` claim**. The server writes both German messages (`srd_creator.py:536`) and English ones (`dnd5e_portable.py:133`), so a language cannot be asserted.
   - Validation semantics are unchanged.
   - `lang="de"` is set only where this Apply proved a German producer (§2.6). Everything else stays literal. No wording is invented.

---

## 2. Source evidence (current state)

### 2.1 Localization infrastructure

- `vtt/static/js/display-preferences.js`
  - `:30` — the UI language is fixed until reload.
  - `:110` — `contentLocale()` follows the UI language in `auto` mode.
  - `:131-146` — `commit()` reloads only when the **UI** language changes (`:145`). A rules-language change on `/character-sheet` is therefore a live, in-page switch.
  - `:39-50` — `translate()` handles only `data-ui-key` / `data-ui-*` nodes. It picks the language with `closest('[data-rules-locale-scope]')`. Keys come from the catalog, without parameters.
  - `:52-58` — `rulesI18n` (`module()`) has `locale/t/literal/translate` and is frozen.
  - `:59-65` — `translateAll()` also sets `lang` on every rules scope.
  - `:79-97` — `apply()` runs `translateAll()` and then dispatches `vtt:displaychange`. This happens on **every** preference change: theme, unit, branding fetch (`:238`), and the cross-tab `storage` event (`:240`).
  - `:235-237` — a `MutationObserver` with `childList` + `subtree` only runs `translateAll()` on added **elements**.
  - `:66` — `number()` uses the site language.
  - `:184-195` — `apiError()` uses the site language. Unknown codes return the server message only when the site is German.
- `vtt/static/js/auth.js:173-188`
  - `makeAuthRequest` throws `Error(VTTI18n.error(body))` with `err.apiError = body.error`.
  - The raw server `message` is **discarded**, so callers cannot show the honest server detail in EN mode.
- `tools/i18n/build_catalog.py:46-73`
  - New strings enter through disjoint `tools/i18n/tasks/*.json` fragments (`{source: {de, en}}`), with placeholder parity enforced.
  - The generated files are `vtt/static/js/ui-catalog.js` and `vtt/static/i18n/ui.{de,en}.json`.

### 2.2 Creator precedents (reused as patterns, not changed)

- `vtt/templates/srd-creator.html:9,29,37,72,80`
  - The title, titlebar, main area, dialog and footer are rules-scoped. Only the site navigation is excluded.
  - This is the boundary precedent for the sheet.
- `vtt/static/js/srd-creator-locale.js`
  - `:18` — the overlay is used only when `display.canonicalHash === app.canonicalHash`.
  - `:20-28` — names are looked up by ID; homebrew stays literal.
  - `:62-68` — honest German fallback with `lang:'de'`.
  - `:79-104` — load sequence, per-hash in-flight dedupe, and a stale guard `seq!==app.localeSeq || selected!==locale()`.
  - Everything depends on `window.SrdCreator`/`app` (`:4`), so the sheet cannot reuse it directly.
- `vtt/static/js/srd-creator.js`
  - `:83` — the hash comes from the response header `X-Creator-Data-SHA256`.
  - `:831` — uses the `?displaySchema=1` cache-buster.
  - `:606-626` — the locale-only `renderAll(true)` with explicit value/focus/pending capture, which is needed because the creator re-renders.
  - `:883` — `homeLabels` updates `Text.data` in place on switch. **This is the precedent for leaf binding.**
- `vtt/static/js/srd-rule-preview.js:34` — `subclass(id, level, newLevelOnly, ui, resolve)` already accepts a label function and a source resolver (the creator passes them at `srd-creator-steps.js:504`). Its labels are one-shot.
- `vtt/characters/srd_creator.py`
  - `:114-120` — `creator-data` sends the hash header with `max-age=300`.
  - `:123-139` — `creator-display` (JWT, `no-cache`) returns 503 `creator_display_unavailable` on failure.
  - `:49-50` — every error is `{error: code, message: German}`.

### 2.3 Sheet consumers (all site-language or raw German today)

**`vtt/templates/character-sheet.html`**

- **No rules scope.**
  - `:2` — the page has `lang="de"`.
  - `:9` — the title.
  - `:751-759` — ribbon navigation and reader badge (site chrome).
  - `:762-775` — titlebar.
  - `:777-1084` — frame and spread (module).
  - `:1090` — the file picker sits outside the template and is moved to the body at `:2487`.
- **Load-time constant maps:**
  - `:1541` — `SRD_ABILITY_NAMES`
  - `:1548` — `SRD_ROLL_MODES`
  - `:1555-1558` — `SRD_LOCAL_REASONS` (raw)
  - `:1979-1981` — provenance `stacking` (raw)
  - `:2153-2155` — homebrew `editions`/`sizes` (raw)
- **Resolved-once or raw dynamic strings:**
  - `setEditMode` `:1309-1347`
  - journey hints `:1374-1388`
  - legacy panes `:1478-1533` (`'No spells yet'`, `Level`, `Weight total:`)
  - roll destination `:1686`, `:1699`, `:1706`
  - roll result `:1741`, `:1749`, `:1753` (uses the **server** `result.label`)
  - jump links `:1802`
  - species action form `:1936-1940`, `:1958-1960`
  - provenance `:1984-1990` (server German labels)
  - `RW`/`SG`/`Grad`/`Paktmagie` at `:2050`, `:2077`, `:2081-2082`
  - export and legacy status messages `:2196-2198`, `:2280-2287`, `:2376-2473`
- **Rule names come from canonical German data with no `lang` marking:**
  - species, background and alignment `:2005-2016`
  - classes and subclasses `:2008-2011` (subclass names come from the **DE** compendium, `:1855`)
  - skills `:2063`
  - spells `:2087`
  - feats `:2095`
- **Creator data and render tokens:**
  - `:1853` — creator data is loaded through `makeAuthRequest`, so the hash header is unavailable.
  - Tokens to preserve: `srdRenderToken` `:1848`, `sheetLoadSeq` `:2255`, `srdRollContextToken` `:1647`.
- **Destructive redraws already exist:** `toggleSheetLock` `:1173-1188`, and each panel's `render()`. They are not used for a language switch.

**`vtt/static/js/sheet-feedback.js`**

- `:7` — `TABS` is frozen.
- `:128`, `:212` — theme/unit selects. These are **settings chrome**.
- `:165-166` — **groups nodes by text equality** with the site-language `VTTUi("Zauberwirken")`/`("Talente")`. This breaks as soon as subtitles follow the rules language.
- `:91`, `:99`, `:103` — `'de'` collation and search.
- `:209` — number format follows the site locale.
- `:224` — raw coin codes.

**`vtt/static/js/srd-inventory-ui.js`**

- Frozen maps: `:9-26`.
- German format and sort: `:30-39` (`de-DE` kg, `GM/SM/KM`), `:67` (`localeCompare(...,'de')`).
- Raw literals: `:99`, `:127-170`, `:190`, `:245`, `:251-254`, `:287-311`.
- Server-sourced text: German notes `:84`, findings `:332`, provenance labels `:200-202`, properties `:208`.
- Item rows: stored names, summaries and costs at `:219-226`.
- `render()` is destructive (`:321`) and pending add-form inputs are not kept in state.

**`vtt/static/js/srd-progression-ui.js`**

- Frozen maps: `:9-29`.
- `numberText` uses the site `<html lang>` (`:55`).
- Notices are stored **as resolved strings**: `:145`, `:218`, `:824`.
- `render()` is destructive and only restores focus by id or button text (`:241-284`). The XP amount/note inputs are not kept in state.
- Raw literals: `:126`, `:159`, `:406`, `:411`, `:425`, `:667`.
- Rule previews without `ui/resolve`: `:445`, `:780`.
- Server German: `verdict.reasons` `:570`, `prerequisite/cost` `:649`, `grants.source` `:668`, `reason` `:749`, `:764`, `blockers` `:803`.

**`vtt/static/js/srd-manage-ui.js`**

- Frozen maps: `:8-19`, with raw `TP aktuell`/`RK` at `:10`.
- Raw fallbacks and labels: `:44`, `:90`, `:126`, `:130`.

### 2.4 Inventory data identity

Verified paths. A stored name says **nothing** about authorship:

- `vtt/characters/srd_inventory.py:184-205` — `item_view` returns the stored `name` and `cost`, `itemId` from `effects.srd`, and `custom: entry is None`. So `custom` only says whether `itemId` resolves in the catalog (`:186`, `:200`). It is **not** a provenance flag.
- `srd_inventory.py:235-248` — catalog insertion stores `name or entry["name"]` and `cost_text(costCp)` (`:75-82`, German codes `GM/SM/KM`).
- `srd_inventory.py:396` — variant rows store `"{base} ({variant})"` with a known `itemId`.
- `vtt/characters/srd_creator.py:565-577` — the inventory PATCH renames a row only when `row.item_type == 'custom'` (`:568-570`).
- `vtt/characters/dnd5e_portable.py:71-75` — portable import permits free `inventory.name`, `cost`, `type` and `effects`.
  - `:97-108` `_check_metadata` limits shape and size only. `RESERVED_METADATA` (`:20-21`) does **not** reserve `srd`.
  - `:184-187` `import_payload` copies the fields into `InventoryItem`.

So an imported row can carry a known `effects.srd.itemId` with a user-authored `name` and `cost`, including a name equal to the canonical string. This is a **presentation ambiguity**, not a permission or security defect. Equality between a stored name and a canonical name therefore proves nothing, and §4.4 never uses it.

### 2.5 Anonymous shared page

- `vtt/templates/shared-sheet.html:32` loads only `srd-shared-ui.js`. There is no `display-preferences.js`, so the page is German regardless of preferences.
- `srd-shared-ui.js:113` fetches anonymously.
- The payload carries names without canonical IDs (`:41`, `:90`, `:95`).
- Its anonymous-view permissions are **not** re-checked here. S6 rechecks them in its own Discover.

### 2.6 Verified term keys and proven German producers

**Overlay term keys** (`vtt/rules_content/srd-5.2.1-en/generated/creator-display.json`, `terms`, `:5361-6103`). These are the exact keys; no mapping is invented:

| Kind | Exact keys | Consumer key source (verified) |
|---|---|---|
| `abilities` (with `abbreviation`, e.g. `Str.`) | `str` `dex` `con` `int` `wis` `cha` | `character-sheet.html:1540-1541` uses the same keys. **Identity, no mapping table** |
| `coins` (with `abbreviation` `CP/SP/EP/GP/PP`) | `KM` `SM` `EM` `GM` `PM` | `srd-inventory-ui.js:8`, `srd_inventory.py:23` `COIN_ORDER`. Identity |
| `damageTypes` | `Blitz` `Feuer` `Gift` `Kälte` `Säure` (only these five) | Weapon attacks send `Hieb`/`Stich`/`Wucht` (`srd_inventory.py:25`, `:533`, `:514`). **None of them is pinned** |
| `weaponProperties` | `Finesse` `Geschosse` `Laden` `Leicht` `Schwer` `Vielseitig` `Weitreichend` `Wurfwaffe` `Zweihändig` | The canonical weapon entry's `properties[].name` (`srd_inventory.py:87-88`) |
| `weaponMasteries` | `Auslaugen` `Einkerben` `Plagen` `Spalten` `Stoßen` `Streifen` `Umstoßen` `Verlangsamen` | `weapon["mastery"]` (`srd_inventory.py:536`) |
| `sizes` | `Klein` `Mittelgroß` (only these two) | — |
| `alignments` | the nine slugs (`rechtschaffen-gut` … `chaotisch-boese`) | — |
| `skills` | eighteen slugs (`akrobatik` … `wahrnehmung`) | — |

**Proven German producers.** Only these get `lang="de"` when shown untranslated in EN rules:
- names, abbreviations and terms of entries in the canonical index (German `creator-data`);
- `item.summary` — `summary()` (`srd_inventory.py:108-127`) composes German from canonical data (`Meisterschaft`, `RK`, `GES`, `W` dice);
- `attack.properties` entries — `weapon_properties()` (`:85-95`): canonical name plus an optional `(… m)` or `(…W…)` suffix;
- `attack.damageType` **only** when it is `Hieb`, `Stich` or `Wucht` (`:25`). The raw fallback `DAMAGE_TYPES.get(t, t)` (`:533`) is not proven German, so it stays literal without `lang`;
- `payload.coinNames` — canonical coin names from `creator-data` (`:616`).

Not proven German, so **literal without `lang`**:
- every server `message`;
- the server roll `result.label` (`srd_creator.py:414` route; producer not read);
- `armorClass.formula` (`creator_rules.py:707`; producer not read);
- provenance `value.label`/`part.label`;
- all imported or user text.

### 2.7 Retained acceptance gaps (not delegated to Deploy)

- **G1 — formula/provenance/roll-label language.** These stay literal without `lang`. Marking them `lang="de"` needs a later proof of their producers (S5). Until then A4 does not claim `lang` for them.
- **G2 — decorated properties.** `attack.properties` entries with a range or versatile suffix are server compositions with no structured parameters. They stay German `lang="de"` (proven producer) and are not translated until S7 adds structured fields or pins.
- **G3 — weapon damage types.** `Hieb`/`Stich`/`Wucht` have no pinned English term. They stay `lang="de"` until S7.
- **G4 — integration-base reconciliation.** Line references come from this worktree (see Base).

---

## 3. Solution boundary

### 3.1 Module scopes (rules language)

| Surface | Scope decision | Mechanism |
|---|---|---|
| `<title>` of `/character-sheet` | Module (matches creator `:9`) | `data-rules-locale-scope` on `<title>` |
| `.book-dashboard-titlebar` (`:762-775`): eyebrow, title, copy, mode and character chips | Module | Scope attribute. Dynamic chips use bound text |
| `.book-shell-frame` (`:777-1084`): frame header, `messageBox`, empty/load states, both pages, identity pane, section nav, quick ledger, journey pane, homebrew origin, export, SRD sheet, legacy form/panes | Module | Scope attribute. Dynamic text uses bindings |
| SRD sheet body, the inventory/progression/manage panels, rule previews, and the sheet-feedback tabs, spell panel, wallet and loadout | Module | Bindings plus the name adapter |
| Native `confirm()` texts from module actions | Module | One-shot `module().literal` at call time |
| Ribbon navigation and reader badge (`:751-759`), BookScene loader (`:746`), `vtt-main-nav.js`, the settings dialog (`display-preferences.js:147-182`) | **Site chrome**: unchanged, site language | Stays outside every scope |
| sheet-feedback theme/unit selects (`sheet-feedback.js:128`, `:212`) | **Settings chrome** nested in the module | Wrapper gets `data-site-locale-scope` |
| `/party` (`srd-party-ui.js`), Eagle/Creation Engine authoring, the table roll/chat log written by the server | **Outside FV01**. These are campaign, authoring and table surfaces, not the creator/editor | Unchanged (see §9 Q1 for the table log) |

### 3.2 Content classes and how each is displayed

| Class | Examples (source) | Rule |
|---|---|---|
| **Authored module label** | Section titles, buttons, help, statuses, error tables, roll modes, kind labels | Catalog source resolved in the rules locale through a binding. Never shown from raw literals |
| **Canonical rule name/term** (identity known) | species/class/subclass/spell/feat/item IDs; abilities, skills, alignments, coins, weapon masteries/properties, sizes | `SrdRulesDisplay` by ID. English when the overlay is ready and mapped (`lang="en"`), else canonical German (`lang="de"`) |
| **German data from a proven producer, without a pinned English source** | `item.summary`, decorated `attack.properties`, `attack.damageType` ∈ {`Hieb`,`Stich`,`Wucht`}, `payload.coinNames` (§2.6) | Shown verbatim, wrapped `lang="de"`. Never paraphrased. English only after S7 |
| **Server text of unproven language** | `armorClass.formula`, `prerequisite`, `cost`, `grants.source`, provenance labels, roll `result.label`, package labels | Shown verbatim, **no** `lang` claim (G1). S5 may prove or key them later |
| **Server diagnostics** | `error` codes; `message`, `finding.message`, `blockers[].message`, `verdict.reasons`, `notes` | A known code gives an authored label. An unknown code gives an authored generic sentence plus `message` literally, **no** `lang` claim. Findings and blockers stay literal until S5 |
| **User/homebrew/imported text** | Character name, custom item names, companion fields, notes, homebrew origin name/traits/prose, campaign/session names, uploaded file names, all imported fields | Literal and never looked up. No `lang` attribute (consistent with the creator, `srd-creator-locale.js:24`, `:60`) |
| **Stored inventory names and costs** | `item.name`, `item.cost`, variant names, `attack.name` | **Always literal**, no `lang` claim, whatever `itemId` or `custom` says. Identity-backed rows add a separate reference line (§4.4). No equality or resemblance test exists |
| **Numbers/units** | XP, kg, bonuses, distances | Digits format in the rules locale. Units stay canonical (kg, and the existing m/ft preference). No lb conversion (§9 Q2) |

### 3.3 Non-goals

- No changes to canonical IDs, stored names, mechanics, evaluation, permissions, schema, server validation or authority.
- No second rules engine, and no creator behavior change.
- No change to the six-description delivery.
- No translation of rule prose that has no pinned English source.
- No server-side localization in S1–S4.

---

## 4. Interfaces

### 4.1 Binding API (additive members on `VTTI18n.module()`, owned by `display-preferences.js`)

```text
R = VTTI18n.module()                       // existing: locale(), t(), literal(), translate()
R.setText(el, source, params?)       -> el           // owns slot 'text' of a leaf element
R.setAttr(el, attr, source, params?) -> el           // owns slot 'attr:'+attr; attr ∈ title|placeholder|aria-label|alt
R.label(source, params?, tag='span') -> HTMLElement  // new element; owns its slot 'text' as Text + <bdi> parts
R.clear(el, slot?)                   -> void         // releases one slot (or all) before a literal write
R.refresh(root=document)             -> void
R.useResolver(fn)                    -> void         // ref -> {text: string, lang: 'de'|'en'|null}

Slot       = 'text' | 'attr:title' | 'attr:placeholder' | 'attr:aria-label' | 'attr:alt'
Descriptor = {source: string, params: object, mode: 'leaf'|'label'|'attr', signature: string|null}
Registry   = WeakMap<Element, Map<Slot, Descriptor>>, plus the marker attribute data-rules-bound
Resolved   = {text: string, lang: 'de'|'en'|null, parts: Array<{text: string, lang: 'de'|'en'|null}>}
signature  = JSON of [text, lang, parts.map(p => [p.text, p.lang])]
```

**Source.** Always an authored catalog source string (German source, as today).
- Lookup is `bySource` in `R.locale()`.
- A source missing from the catalog is shown verbatim. The existing compiler checks and B1 (§6) catch that case.

**Parameters.** Each value has exactly one type:

| Value | Meaning | Treatment |
|---|---|---|
| `string \| number \| boolean` | **Literal** (user text, server text, IDs, already-formatted numbers) | Inserted verbatim and **never** looked up in the catalog. This protects user and server text from accidental translation. |
| `{ui: source, params?}` | Nested authored label | Resolved recursively in the rules locale |
| `{de: string}` | Literal from a **proven German producer** (§2.6 list only) | Inserted verbatim, never looked up. Part `lang` = `'de'` when the rules locale is EN, `null` when DE. Not allowed for server messages, imported or user text |
| `{number: n, max?: k}` | Number | `Intl.NumberFormat(R.locale()==='en'?'en-US':'de-DE', {maximumFractionDigits:k??2})` |
| `{rule: id, fallback}` / `{term: [kind,key], fallback}` / `{abbr: [kind,key], fallback}` | Canonical reference, by the exact keys of §2.6 | Passed to the registered resolver. Without a resolver: `fallback`, no `lang` |
| `{price: costCp}` | Catalog price of a canonical item | `{number}` of the unit amount plus `{abbr:['coins',code]}`, with the code chosen exactly as `cost_text` does (`srd_inventory.py:75-82`: `GM` if divisible by 100, `SM` if by 10, else `KM`). `lang` = the abbreviation's `lang` |

There is deliberately **no** `{item: row}` reference. A stored row is never resolved (§4.4).

**Semantics.**
- **Independent slots.** One element may own a `text` slot **and** several `attr:*` slots. Each slot has its own descriptor and signature. Refreshing one slot never reads or writes another.
- **Signature includes language and parts.** A slot is written when `[text, lang, parts]` changes, not only when the text changes. Example: `Charisma` is identical in DE and EN, but its `lang` must change from none (DE rules) to `en` (EN ready) or `de` (EN fallback). The signature catches that.
- **Single ownership.** A slot has exactly one owner:
  - `setText` on an element that carries `data-ui-key`, or `setAttr(el, a)` on an element with `data-ui-<a>`, is **rejected**: no write, a `console.error`, and the binding check B1 (§6) fails. A callsite that makes a static node dynamic removes its `data-ui-key` in the same change.
  - A callsite that later writes literal text into a bound slot calls `R.clear(el, slot)` first. Otherwise the next refresh would overwrite the literal.
- **`setText` (mode `leaf`)** is only for elements **without element children**: `<option>`, `<summary>`, chips, status divs, and the text `<span>` of a control.
  - It writes `Text.data` of the single child `Text` when one exists (the node stays the same), else `textContent`. Focus stays on a focused button because the button element is untouched.
  - **Mixed text/icon children.** If an element has, or later gains, element children, refresh **skips** it and warns. It never overwrites them. Controls with an icon plus text bind a dedicated text `<span>`; the icon child is never a binding target. `labelled()`/`<label>` wrappers bind their inner `span`, never the `label`.
  - **`lang` of a leaf.** If the source is exactly one reference (`'{name}'`), the slot sets `el.lang` to the resolved `lang`, or removes `lang` when it is `null`. A leaf whose template mixes authored words with a reference can only carry one language. Such a template is allowed only on elements that cannot hold markup (`<option>`, `<title>`). There the slot leaves `lang` unset (scope language) — a documented limitation. Everywhere else it must use `label`.
- **`<option>` values are frozen.** Before the first text write, `setText` on an `<option>` without a `value` attribute materializes the implicit value: `el.setAttribute('value', el.value)`. The implicit value (the current text) becomes explicit, so a text change cannot change it. Text writes never touch `id`, `value`, `selected`, `defaultSelected`, `disabled` or `dataset`. `select.value` and `selectedIndex` stay unchanged because no option is added, removed or reordered.
  - Today every owned-file option already passes an explicit value: `srd-inventory-ui.js:146,148,168,281`; `srd-progression-ui.js:122,153,435-439,467-471,509-513,585,628-632`; `srd-manage-ui.js:201,205`; `sheet-feedback.js:31`; `character-sheet.html:1699-1700,1780`. The materialization guards missed and future cases.
- **`setAttr` (mode `attr`)** writes only that attribute. Updating `placeholder`/`aria-label`/`title` on a focused input keeps focus, value and caret. An attribute cannot carry a per-part language: a German fallback name inside an EN `aria-label` stays unmarked. That is a documented limitation.
- **`label` (mode `label`)** creates an element that **the binding owns**. Refresh regenerates its children from `parts`:
  - literal segments become `Text`;
  - each reference becomes a `<bdi>`, with `lang` set only when the resolver returns one.
  - Callers never append controls into it, and it is never focusable. It exists so that a rule name inside a sentence can carry its own `lang`.
- **Registry.** `WeakMap<Element, Map<Slot, Descriptor>>` plus the marker `data-rules-bound`.
  - Refresh scans `root.querySelectorAll('[data-rules-bound]')` (and `root` itself).
  - Disconnected elements are skipped; the `WeakMap` releases them. There is no global list to prune.
- **When refresh runs:**
  - `translateAll(root)` calls `refreshBindings(root)` after `translate`. So `apply()` (every `vtt:displaychange`) refreshes the document, and the existing `MutationObserver` refreshes every newly attached subtree.
  - A subtree built in one locale and attached after a switch is therefore corrected on insertion.
- **Observer safety.**
  - `setText`/`setAttr` writes produce `characterData`/`attributes` (or text-only `childList`) mutations. The observer handles `childList` element additions only (`:237`), so it does nothing for these.
  - `label` regeneration adds `<bdi>` elements. The observer then calls `translateAll(bdi)`, and refresh finds no `data-rules-bound` there, so there is no loop.
  - The signature check prevents repeated writes.
- **Opt-out scope.**
  - `translate()` chooses its language by `node.closest('[data-rules-locale-scope],[data-site-locale-scope]')?.hasAttribute('data-rules-locale-scope')`.
  - `translateAll()` sets `lang=language` (site) on `[data-site-locale-scope]` nodes.
  - The creator uses neither, so its behavior is unchanged.
- **One-shot use.** `R.literal()` stays the API for transient strings (`confirm()`, download names). Persistent DOM text must use a binding. B1 (§6) checks the result behaviorally.

**Trust boundary.** Only the `source` argument and `{ui}` parameters are ever catalog-resolved. Everything a user, homebrew author, importer or server writes enters as a literal parameter. It cannot become a catalog key, even if it equals a catalog source string. Canonical references are built only from **identity fields** (`itemId`, `source.id`, ability/coin/skill keys, canonical entry fields), never from display strings.

### 4.2 `SrdRulesDisplay` (new `vtt/static/js/srd-rules-display.js`; independent of creator state)

```text
SrdRulesDisplay.attach({data, canonicalHash, subclassNames})  // builds the canonical ID index; idempotent per hash
SrdRulesDisplay.load()          -> Promise<boolean>   // follows VTTI18n.contentLocale(); false if superseded
SrdRulesDisplay.state()         -> 'canonical'|'loading'|'ready'|'fallback'
SrdRulesDisplay.resolve(ref)    -> {text, lang?}      // the resolver registered via R.useResolver
SrdRulesDisplay.entrySource(id) -> {id, locale, featureIds?, fallback?}  // for SrdRulePreview.subclass
```

**Index.** The same canonical collections as `srd-creator-locale.js:9-17`: classes, species, backgrounds, feats, classOptions, equipment items/weapons/armor, class features and spells. Subclass fallbacks come from `subclassNames`. Entries with `homebrew` and homebrew pins stay literal.

**Resolution.** Only for `locale==='en' && state==='ready'`. Otherwise the canonical German result is returned with `lang:'de'` when the rules locale is EN, and with no `lang` when it is DE.

| Ref | English source | Fallback |
|---|---|---|
| `{rule:id}` | `names[id].name` | canonical `name`, else `fallback` |
| `{term:[kind,key]}` | `terms[kind+':'+key].name`, with the exact keys of §2.6 (key = the consumer's identity value, no mapping table) | canonical label |
| `{abbr:[kind,key]}` | `terms[kind+':'+key].abbreviation` (abilities, coins) | canonical abbreviation/code |
| `{price:cp}` | number + `{abbr:['coins',code]}` | `cost_text`-equivalent German code |

`lang:'de'` on a fallback is set **only** if the ID or key belongs to the canonical index (German `creator-data`), so the German producer is proven. An unknown or non-canonical value gets its `fallback` with `lang:null`. Example: `{term:['damageTypes','Hieb']}` has no pinned term; the call site uses the §2.6 rule instead (`Hieb` is a proven German producer value, so it is shown as `lang="de"` literal).

**Load.** The same contract as `srd-creator-locale.js:79-104`:
- `seq = ++loadSeq`, `wanted = contentLocale()`;
- `de` gives `canonical` immediately;
- `en` → GET `/api/srd-creator/creator-display?locale=en&v=<hash>`, deduped per hash and cached per hash;
- validate `schemaVersion===1`, `locale==='en'`, `canonicalHash===hash`, and that `names`/`terms` are objects;
- a superseded call (`seq` or `wanted` changed) returns `false` **without** touching state;
- success or failure sets state and calls `R.refresh()`. A 503, schema mismatch or hash mismatch gives `fallback`.

**Canonical hash on the sheet.** Replace `character-sheet.html:1853` with an authenticated `fetch` (same pattern as `srdTableRequest`, `:1632-1642`) of `/api/srd-creator/creator-data?displaySchema=1`, reading `X-Creator-Data-SHA256`. The payload is unchanged. A missing or invalid header gives `fallback` (as in the creator, `:86`).

**Parity, not convergence.** The creator keeps `srd-creator-locale.js`. Both consumers are tested against the same generated `creator-display.json`. Migrating the creator onto the adapter is optional later work with its own parity proof, and is not part of FV01 sheet delivery.

### 4.3 Error/diagnostic adapter (module side)

- **`auth.js`, additive.** Set `err.apiMessage = typeof body.message === 'string' ? body.message : undefined` beside `err.apiError`. Existing `err.message` behavior is unchanged.
- **Per-panel tables hold sources, not resolved strings** (`ERRORS` in inventory, progression and manage, plus `SRD_LOCAL_REASONS`). A shared helper decides what to show:
  1. a panel-table code → `{ui: table[code]}`;
  2. a code in the `apiError` known list (`display-preferences.js:186-190`) → the same source, in the rules locale;
  3. otherwise the authored generic source (for example `'Die Änderung ist fehlgeschlagen.'`), followed by `apiMessage` as a **literal** part with **no** `lang` attribute, when the rules locale is EN and the message exists. When the rules locale is DE, `apiMessage` is shown alone, as today. No language is asserted, because the server writes German (`srd_creator.py:536`) and English (`dnd5e_portable.py:133`) messages.
- The same literal-without-`lang` rule applies to `srdRollHistory` errors, the roll `result.label` fallback and local client errors that embed server text.
- **No change** to codes, statuses, validation or retry behavior.

### 4.4 Inventory identity rule (stored names)

**Stored text is never replaced.** `row.name`, `row.cost`, variant names and `attack.name` are always shown **literally**, with **no** `lang` claim, in every locale and for every row: catalog, variant, handout, custom and imported. There is no equality or resemblance test, and user intent is never inferred (§2.4: an imported row may carry a known `itemId` with a user-authored name, even one equal to the canonical string).

**Reference line for identity-backed rows.** A row gets one extra line **only if** `row.custom === false` **and** `row.itemId` is in the client canonical index. Both are identity facts.
- It is an `R.label` element `.srd-inv-reference`, never focusable, with the authored source `'Regelwerk: {name} · {price}'`, or `'Regelwerk: {name}'` when the canonical entry has no `costCp`. The parameters are `{rule: row.itemId}` and `{price: entry.costCp}`.
- Name and price come **only** from the canonical entry for `itemId` (the same `creator-data` that `srd_inventory.py:59-65` reads), never from the row.
- It is rendered in **every** rules locale. In DE it shows the canonical German reference. In EN it shows the pinned English name and `GP/SP/CP` price, or the German fallback with `lang="de"`. The DOM structure is therefore locale-independent, so a live switch only updates leaves (§4.6).
- If the server says `custom === false` but the client index lacks the `itemId` (for example a hash difference), no reference line is shown. That is the honest fallback.
- `custom === true` rows (including imported rows whose `itemId` does not resolve) get no reference line.

**Attacks** (rows come from canonical weapon entries, `srd_inventory.py:520-537`):
- `attack.name` is literal. The weapon reference line is not repeated in the attack table.
- Mastery: `{term:['weaponMasteries', attack.mastery]}`. The server takes `attack.mastery` from the canonical entry (`:536`), not from the row.
- Properties: walk the canonical weapon entry's `properties[i]`, found via `attack.inventoryId` → row → `itemId`. An entry without `range`/`versatile` becomes `{term:['weaponProperties', prop.name]}`. A decorated entry shows the server string `attack.properties[i]` as `{de: …}` (G2). If the two lists differ in length, all server strings are shown as `{de: …}`.
- Damage type: `Hieb`/`Stich`/`Wucht` as `{de: …}` (G3); any other value literal.
- No string-similarity matching exists anywhere.

### 4.5 Exact callsite contract

"Bind" means `setText`/`setAttr`/`label` with the existing German source.

**`character-sheet.html`**

- **Scope attributes:**
  - `data-rules-locale-scope` on `<title>` (`:9`), `.book-dashboard-titlebar` (`:762`) and `.book-shell-frame` (`:777`);
  - `data-site-locale-scope` is not needed in the template, because the ribbon and badge are outside the scopes.
- **Script order:** load `srd-rules-display.js` after `display-preferences.js` and before the panel scripts (`:1095`).
- **Bind or convert:**
  - `setEditMode` (`:1311-1328`): chip, mode label, mode and lock buttons;
  - `updateJourneyContext` (`:1358`, `:1387`);
  - `renderCore` fallbacks (`:1401-1403`);
  - identity cards (`:1428-1462`): convert `innerHTML` templates to DOM plus bindings; button `id`s and `onclick` targets stay unchanged;
  - `renderEmpty`/legacy panes (`:1478-1533`);
  - `showMessage` (`:1215`): accepts `{source, params}` or a literal;
  - load state (`:2204-2219`);
  - every status in `saveCore`/`add*`/`delete*`/`export`/`identity` (`:2196-2473`).
- **Constant maps become source maps** (resolved at bind time): `SRD_ABILITY_NAMES` becomes `{term:['abilities',key]}` with the sheet's own keys `str…cha` (`:1540`, identical to the overlay keys, §2.6), plus `SRD_ROLL_MODES`, `SRD_LOCAL_REASONS`, `stacking`, `editions`/`sizes` and the jump labels.
- **Roll bar and results:**
  - roll bar labels (`:1776-1814`) and the destination (`:1675-1717`); `context.message` goes through §4.3 by `context.error`, and `context.session.name` stays literal;
  - the local roll result (`:1741-1764`) is composed client-side from `kind` and the canonical `key` using authored roll-label sources with reference parameters (for example `'{ability}-Probe'` with `{term:['abilities',key]}`, and `'{weapon}: Schaden'` with the **literal** stored `attack.name`);
  - an unknown `kind` falls back to the server `result.label` as a literal with **no** `lang` (G1);
  - `srdRollHistory` entries (`:1752-1758`, rendered at `:1621`, `:1628`) store descriptors (`kind`, `key`, numbers, `reason` code, literal server text), not resolved strings, so past entries switch too;
  - the server's table log is unchanged.
- **`buildSrdSheet` (`:2000-2126`):**
  - species, background, alignment, class, subclass, spell, feat and skill names come from references;
  - `RW`/`SG`/`Grad`/`Paktmagie` and the note/link are bound;
  - `armorClass.formula` stays literal with **no** `lang` (G1);
  - add `data-sheet-group="spellcasting"` and `"feats"` to the two subtitles.
- **`buildSrdProvenance` (`:1968-1998`):**
  - bind the authored labels;
  - server `value.label`/`part.label` stay literal with **no** `lang` (G1; S5 maps them by `source.id` codes);
  - rule-source names go through `{rule:id}` when `source.id` is canonical.
- **`buildSrdOrigin`/`buildSrdOriginAction` (`:1896-1966`):** authored labels are bound into inner spans; homebrew values stay literal.
- **`renderHomebrewOrigin` (`:2128-2180`):** labels and enum maps are bound; origin content stays literal.
- **`renderSrdSheet` (`:1838-1881`):**
  - first load: `attach` and `await load()` together with `creator-data` before `buildSrdSheet`, so there is no German flash in EN; failure means fallback, never a blocked sheet;
  - register `R.useResolver(SrdRulesDisplay.resolve)` once;
  - the `vtt:displaychange` listener calls `SrdRulesDisplay.load()` only when `contentLocale()` differs from the last loaded locale, and refreshes the rule-preview islands (§4.6).
  - **No** listener calls `loadSheet`, `renderSheet`, `renderSrdSheet` or any panel `render()`.
- **Notices:** a bound `aria-live` notice under the SRD sheet heading.
  - It shows the existing catalog source `'Einige Regelnamen und Regeltexte sind derzeit nur auf Deutsch verfügbar.'` (`fv01-character-module.json:2`) whenever the rules locale is EN.
  - A second bound status shows a new sheet-specific source while the state is `fallback`: `'Die englischen Regelnamen konnten nicht geladen werden. Deutsche Namen werden angezeigt; dein Charakter bleibt bearbeitbar.'` The creator wording ("Entwurf") is not reused.

**`sheet-feedback.js`**

- `TABS`, tab buttons, `aria-label`, spell-panel labels, counts and wallet (`{abbr:['coins',code]}` with the codes `KM…PM`, §2.6) are bound. Loadout item names stay the **literal** stored names (§4.4).
- `compose` groups by `dataset.sheetGroup`; the text compare stays only as a legacy fallback.
- The speed-cell text fallback (`:204-207`) stays a fallback only.
- `updateDistance` numbers use the rules locale.
- Spell search matches the display **or** canonical name.
- Sorting uses the rules locale at build time.
- `.sf-controls` gets `data-site-locale-scope`; theme and unit stay `globalThis.VTTUi`, i.e. the site language.

**`srd-inventory-ui.js`**

- Maps become source maps.
- `kg()` becomes the `{number}` param plus `' kg'`.
- `costText` (`:34-39`) is used only for catalog search results and becomes `{price: cp}`. Stored `item.cost` is never re-derived (§4.4).
- Coin labels: `{abbr}` · `{term:['coins',code]}`, falling back to `{de: payload.coinNames[code]}`. Input IDs `srdCoin${code}` are unchanged.
- Kinds, buttons and labelled spans are bound.
- `itemRow` (`:214-227`): the stored name and the `Wert {cost}` value are literal; the `.srd-inv-reference` line follows §4.4; the summary is `{de: item.summary}` (S7).
- Attacks (`:190-208`): as §4.4. The damage label `'Schaden {damage} {type}'` is a `label` with `{damage}` literal and `{type}` from the damage-type rule. The `Bonusquellen` labels stay literal (G1).
- Search matches the display or canonical name, using the rules-locale lower-case form. The catalog `<option>`s bind text through `setText`, so they are not rebuilt on a switch.
- `failureText` follows §4.3.
- `current.notice`/`error` become descriptors.
- `payload.notes` and `finding.message` stay literal with **no** `lang` (S5).

**`srd-progression-ui.js`**

- Maps become source maps; `ABILITY_NAMES` and options use term/rule references.
- Store `current.notice` and `w.error` as descriptors, not strings.
- `numberText` uses the rules locale.
- Raw literals are bound.
- `SrdRulePreview.subclass(id, lvl, newOnly, R.literal, SrdRulesDisplay.entrySource)`.
- `prerequisite`/`cost`/`reasons`/`grants.source`/`reason`/`blockers` stay literal with **no** `lang` (G1, S5).
- `localeCompare` uses `R.locale()`.

**`srd-manage-ui.js`:** `FIELDS`/`ERRORS` become source maps; raw labels and buttons are bound; companion values stay literal.

**`srd-rule-preview.js`:** additive only. Expose `wrap.srdReady` (the internal promise, including its catch) plus `wrap.dataset.subclassLevel` and `wrap.dataset.newOnly`, so the sheet can rebuild an island. Mark the "later features" `<details>` (`:61`) with `data-feature-later`.

### 4.6 Live switch sequence and preservation contract

1. A preference commit, `update()` or a cross-tab `storage` event calls `apply()`. `translateAll(document)` switches the scoped `data-ui-key` labels and the scope `lang`, and refreshes all bindings with the current adapter state. EN with the overlay not yet loaded shows German names marked `lang="de"`, so there is no wrong-language claim.
2. `vtt:displaychange`. If the rules locale is unchanged (a theme or unit change), only the cheap signature-skipped refresh has run. Otherwise `SrdRulesDisplay.load()` runs. When it resolves and is still current, `R.refresh()` runs; a stale response is ignored.
3. **Rule-preview islands** (`[data-subclass-preview]`, whose content is fetched rule text):
   - For each island, build a replacement off-DOM with the new `entrySource`, then await `srdReady`.
   - **Stale check:** discard the replacement if `contentLocale()` or the switch sequence changed, or the island is no longer connected.
   - **Focus guard:** swap only if **no** descendant of the island is focused: `!island.contains(document.activeElement)`. Its `<summary>` elements are focusable.
   - **Deferred swap.** If a descendant holds focus, the island keeps one pending replacement (a newer switch replaces it; the latest wins, so there are never two swaps). It listens for `focusout` on the island:
     - if `event.relatedTarget` is inside the island, focus only moved to another descendant: keep waiting;
     - otherwise, including `relatedTarget === null`, wait until focus settles (one `setTimeout(0)`, then one `requestAnimationFrame`) and **re-check** `island.isConnected`, `island.contains(document.activeElement)`, `contentLocale()` and the sequence;
     - swap only if all pass. Still focused → keep waiting. Stale → discard.
   - Copy `details.open` by `data-feature-level`, and for the "later features" `<details>` by a new `data-feature-later` marker (additive in `srd-rule-preview.js`).
   - Scroll is preserved by §4.7. The swap does not compute its own compensation.
4. **Never done on a switch:**
   - the switch **initiates no write** (no non-GET request). Requests that were already in flight when the switch happened were authorized before it and may complete normally into their current tokens;
   - `loadSheet`/`renderSheet`/`renderSrdSheet`/panel `render()`/`toggleSheetLock`;
   - changes to `sheetLoadSeq`, `srdRenderToken`, `previewToken`, `srdRollContextToken`, `current.wizard`, `state.confirm`, `pendingIdentityKind`, `pendingKey` or `activeTab`;
   - re-sorting existing lists (a moved node would lose focus). The new collation applies at the panel's next natural render.

**Preservation (this is the acceptance contract):**
- pending input values and `<select>` values (including the add-item search, results, quantity, custom name/weight, XP amount/note, wizard rolled HP and companion fields);
- focus element and caret/selection range;
- the selected file and in-flight upload;
- the active sheet-feedback tab, `<details>` open state, open wizard and level-down/manage confirmations;
- window and nested scroll offsets, exactly as §4.7 defines;
- character id/version/evaluation;
- in-flight responses, which complete into their current tokens and render their text in the then-current locale.

Pre-existing destructive panel redraws *after a data change* (for example an inventory PATCH) are unchanged and out of scope. If such a write was in flight during a switch, its own completion redraw is that pre-existing behavior, not one caused by the switch.

### 4.7 Scroll preservation contract (one rule)

**Rule: numeric offsets are exact.** After a language switch settles, these equal their values from immediately before the switch, as rounded integer pixels:
- `window.scrollX`/`scrollY`;
- `scrollLeft`/`scrollTop` of every nested scroller inside the module scopes and the sheet-feedback panels (computed `overflow` `auto`/`scroll` with content larger than the box).

The only allowed deviation is the browser's clamp when content became shorter than the old offset. The proof then asserts the clamped maximum. Visible content may move by the height change of text above the viewport. That is the stated consequence of this rule, not a hidden relaxation. No destructive render is used.

**Mechanism** (in the sheet; the creator is untouched):
1. **Record before any write.** `apply()` dispatches a new additive event `vtt:ruleslocalewillchange` **before** `translateAll()`, only when `contentLocale()` differs from the last applied value. The sheet records the window offsets and each nested scroller (element, left, top). The creator does not listen, so it is unchanged.
2. **Neutralize browser scroll anchoring for the window.** Set inline `overflow-anchor: none` on `document.documentElement` and on each recorded scroller. Save the previous inline values and restore them when the window ends. Chrome/Firefox anchoring then cannot shift offsets between restores; Safari has none, and the explicit restore covers it.
3. **Restore points** (`scrollTo` only, clamped by the browser):
   - synchronously in the `vtt:displaychange` handler, in the same task as the leaf writes and before paint;
   - after `await document.fonts.ready` plus two `requestAnimationFrame`s;
   - after the overlay load resolves (or fails) and its `R.refresh()`, plus two frames;
   - immediately after each immediate island swap.
   The window ends after the last of these. A **deferred** island swap (§4.6) takes its own record immediately before the swap and restores immediately after it.
4. **The user wins.** Any `wheel`, `touchstart`, `keydown` or `pointerdown` (window, capture phase) during the window cancels all of its pending restores.

---

## 5. Slices (the entire FV01 scope is retained)

| Slice | Content | Files (exclusive ownership during the slice) | Release |
|---|---|---|---|
| **S1 Foundation + sheet core** | §4.1 API, opt-out, refresh hook; §4.2 adapter; §4.3 `auth.js`; template scopes; inline sheet (§4.5 character-sheet bullets); `sheet-feedback.js` | `vtt/static/js/display-preferences.js`, `vtt/static/js/srd-rules-display.js` (new), `vtt/static/js/auth.js`, `vtt/templates/character-sheet.html`, `vtt/static/js/sheet-feedback.js`, `tools/i18n/tasks/fv01-sheet-language.json` (new), generated `vtt/static/js/ui-catalog.js` + `vtt/static/i18n/ui.{de,en}.json`, `tests/test_sheet_rules_locale_browser.py` (new) | S1–S4 form **one** release, "FV01 sheet language", so no half-switched sheet is ever live. Each slice is an internal, reviewable diff step in the assigned worktree. None is integrated or pushed on its own (§7) |
| **S2 Inventory** | §4.4, inventory callsites | `vtt/static/js/srd-inventory-ui.js` (+ the S1 fragment and tests) | with S1 |
| **S3 Progression + previews** | progression callsites, preview islands | `vtt/static/js/srd-progression-ui.js`, `vtt/static/js/srd-rule-preview.js` (additive) | with S1 |
| **S4 Manage** | manage callsites | `vtt/static/js/srd-manage-ui.js` | with S1 |
| **S5 Code-keyed diagnostics** | Creator A2–A5 plus sheet findings, blockers, `verdict.reasons`, provenance labels by stable `code`/`source.id`. Only VTT-authored validation prose gets authored labels; quoted rule text stays German `lang="de"`; parameters only from structured fields | creator + panel consumers, a new fragment; possibly additive structured params server-side | Separate Apply addendum. It needs a code inventory of `creator_rules.py`, the progression service and the evaluation provenance keys (not read here) |
| **S6 Anonymous shared page** | Load `ui-catalog.js` + `display-preferences.js` (viewer's local preference); scope the page; additive canonical IDs in `/api/srd-creator/shared/<token>`; token-scoped name subset from the same pinned overlay (no new anonymous overlay endpoint, no auth change) | `vtt/templates/shared-sheet.html`, `vtt/static/js/srd-shared-ui.js`, the shared endpoint module | Separate. A short Discover of the shared endpoint comes first |
| **S7 Pinned-term gaps** | Weapon damage types, item summaries/properties, sizes and other canonical strings lacking pins. Each needs a verbatim English SRD quote through `build_creator_locale.py` | builder, pins, `creator-display.json` | Separate content slice, with the builder rules unchanged in spirit |
| (separate) | Six creator descriptions | already independently verified | Their own delivery |

Not touched by S1–S4:
- `srd-creator*.js` and `srd-creator.html`;
- `tools/build_creator_locale.py`, the pins and `creator-display.json`;
- all Python;
- the schema;
- the register and other docs (Codex owns register and Deploy records).

---

## 6. Acceptance matrix

**Combinations C1–C6:**
- C1 DE/DE
- C2 DE/EN
- C3 EN/DE
- C4 EN/EN
- C5 auto with a DE site
- C6 auto with an EN site

**Views V1–V4:**
- V1 owner edit
- V2 owner `mode=view`
- V3 owner with the local lock
- V4 a reader (`permissions.editCore=false`, for example a DM or party member)

**Characters:**
- K1 an existing SRD character created before the change, with stored German names, a spellcaster with a subclass, catalog, variant and custom inventory items, and a companion
- K2 a legacy non-SRD character with a homebrew origin
- K3 an **imported** character: K1 exported through the portable export, inventory edited in the JSON, then imported (`dnd5e_portable.py:169-187`). Rows: (a) a known `effects.srd.itemId` with the name **equal** to the canonical German name, (b) a known `itemId` with a different name and cost, (c) an unknown `itemId`

| ID | Check | Where |
|---|---|---|
| A1 | Ribbon, badge, main nav, settings dialog and sheet-feedback theme/unit controls appear in the **site** language with `lang` = site | C1–C6 × V1 |
| A2 | Title, titlebar, frame, every module label, button, placeholder, `aria-label`, status, empty/load state, tab and `confirm()` text appear in the **rules** language. Scope `lang` = rules locale | C1–C6 × V1–V4 |
| A3 | In EN rules, for the exact §2.6 keys: species, class, subclass, background, alignment, ability, skill, spell, feat, masteries, undecorated weapon properties, coin abbreviations and reference-line names/prices equal `creator-display.json` and carry `lang="en"`. Strings identical in both languages (`Charisma`, `Finesse`) still change `lang`. In DE rules: canonical German without `lang` | C2, C4, C6 vs C1, C3, C5 |
| A4 | Proven-German strings (§2.6) carry `lang="de"` in EN rules. Unproven server text (G1) and every server `message` carry **no** `lang` of their own. The partial-coverage notice is visible. No invented English | C2, C4, C6 |
| A5 | Custom items, companion fields, character name, homebrew origin/traits, campaign/session names and every K3 imported field stay byte-identical, with no `lang` of their own, in every combination. A custom item literally named like a catalog item stays literal | C1–C6 |
| A6 | Stored names and costs of catalog, variant, custom and K3 rows are byte-identical in all combinations. K3 (a) and (b) and K1 catalog/variant rows show the reference line with the canonical name/price; K3 (c) and custom rows show none. No row's display depends on name equality | C1–C4 |
| A7 | Overlay 503 / hash mismatch → German names with `lang="de"`, the fallback status is visible, and the sheet stays fully usable | C2, C4 |
| A8 | Reload preserves the combination; K1 opens without a German flash in EN rules; stored data and evaluation are unchanged (API responses byte-equal before and after) | C1–C6 |
| A9 | Live switch DE→EN→DE (in-page and cross-tab `storage`) preserves §4.6 and §4.7, proven in a **real browser**. Typed values keep `value` and `selectionStart/End`. A focused button and a focused `<select>` stay the same `document.activeElement`. Every `<select>` keeps `value`/`selectedIndex`, and every option keeps `value`. Also kept: an open wizard with choices, open `<details>`, the active `inventory` tab, a selected file, and a level-up preview GET in flight. Window and one nested scroller offsets are **exactly** equal (or the asserted clamp) after the window. **Write attribution:** a PATCH started and held by route interception **before** the switch, then released after it, completes exactly once with its pre-switch body. No request is **initiated** after the switch timestamp except GETs of `creator-display` and compendium entries, and the switch initiates no `/characters/<id>`, `/sheet` or `/progression` request | C2↔C1, C4↔C3 × V1, V4 |
| A10 | Stale overlay: the `creator-display` response is delayed, and the user switches EN→DE before it arrives → German throughout, and the late response has no effect. At most one overlay GET per hash per page | C2 |
| A11 | Error codes: a forced `not_enough_coins`, `level_conflict` and `draft_limit` give the authored text in the rules language; an unknown code gives the generic text plus the server message literally, without `lang` on it (EN), or the message alone (DE). The fixtures include one German and one English server message. Statuses, retry and validation are unchanged | C1–C4 |
| A12 | sheet-feedback tab grouping is identical in all combinations (spells discarded into the spell panel, feats in `features`) | C1–C6 |
| A13 | Rule preview: subclass text EN with `lang="en"` or the German fallback note. Live switch with focus on a preview `<summary>`: no swap while focus moves between descendants (Tab to the next summary). The swap happens only after focus has left the island and settled. A swap made stale by a second switch is discarded. Both kinds of `details.open` are kept, and offsets follow §4.7 | C2↔C1 |
| A14 | V2–V4 gain no edit controls or handlers through a switch; the server-authorized paths are unchanged | C1–C4 × V2–V4 |
| A15 | K2: module labels follow the rules language; homebrew content stays literal | C2, C3 |
| A16 | Creator regression: the existing creator browser tests and species/descriptions tests pass **unchanged** (`test_creator_rules_locale_browser.py`, `test_creator_content_browser.py`, `test_creator_equipment_browser.py`, `test_creator_species_browser.py`, `test_creator_species_descriptions_browser.py`) | — |
| A17 | Existing sheet suites pass unchanged (`test_srd_sheet.py`, `test_character_sheet_resources.py`, `test_review_sheet_browser.py`). Any assertion that changes because of intended behavior is disclosed, never weakened | — |

**Binding checks B1–B4** (behavioral, in `tests/test_sheet_rules_locale_browser.py`; there is no source-string test):
- **B1** After DE→EN with the overlay ready, walk every bound slot on K1, K2 and K3. No slot still shows its German catalog value where the catalog has a different EN value. No element owns both `data-ui-key` and a bound `text` slot, or both `data-ui-<a>` and `attr:<a>`.
- **B2** An icon-plus-text control keeps the **same** icon node after the switch, and its text span changes.
- **B3** An `<option>` bound through the public API without an explicit `value` keeps its `value`, and `select.value` is unchanged.
- **B4** The module scope `lang` equals the rules locale. `.sf-controls`, the ribbon and the settings dialog keep the site language.

Catalog coverage and placeholder parity reuse the existing compiler checks (`tools/i18n/build_catalog.py`). No test mirrors helper names, source strings or template layout.

**Verification gates (Codex):**
- `tools/gauntlet.py --quick` while working;
- a fresh, completed **full** gauntlet verdict on the exact integrated fingerprint before any integration or push; red, partial or stale means not done;
- live acceptance on `https://vtt.roll-drauf.de` through Characters → open character, for the owner and reader roles;
- the coordinator's species browser/full gates run without interruption.

---

## 7. Rollout and rollback

- **Rollout:**
  - Work on the coordinator's exact integration base, which must include live `5408db1e9` (numeric grid and six species descriptions). Reconcile the §2 line references against it (G4).
  - Regenerate the catalog on that base, because the generated outputs conflict while fragments stay disjoint.
  - Implement S1→S4 as internal, file-only steps in the assigned worktree. Each step is reviewable, but **nothing is integrated, committed to the integration branch or pushed** before the gate below. No step is claimed as delivered.
  - **Gate:** Codex runs a fresh, completed full gauntlet on the exact integrated fingerprint of the whole S1–S4 change. Only a green full verdict allows integration and push.
  - **Same cycle:** push, deploy and live verification of the whole slice happen together, with no half-switched sheet live in between. Record the user journey, roles, source commit, image, checks, live proof (A1–A15 sampled live in C2 and C3, owner and reader) and the rollback reference, as the Live Delivery Rule requires.
- **Rollback:**
  - Redeploy the previous image.
  - There are no schema, data, preference-key or stored-text changes, so a rollback leaves characters, drafts and `vtt.display.v1` intact.
  - The adapter fails closed to German (`fallback`), never to a broken sheet.

---

## 8. Risks and tradeoffs

| Sev | Risk | Mitigation |
|---|---|---|
| Medium | A display-preferences change regresses the creator, which uses the same translator and observer | Additive members only. The opt-out is unused by the creator, and refresh only touches `[data-rules-bound]`. A16 is a required gate |
| Medium | Missed text-equality couplings (`sheet-feedback.js:165-166`, `:204-207`; progression `restoreFocus` by button text `:252`, which stays same-render and same-locale) | Semantic `data-sheet-group` markers plus A12. Deploy should grep for other `textContent ===` comparisons in the owned files |
| Medium | Live source differs from this worktree | Rebase plus re-verification of the references before editing |
| Medium | Duplicated overlay lookup (creator vs adapter) could diverge | Both are tested against the same generated JSON (A3). Convergence is optional later |
| Medium | `aria-live` regions announce again when their bound text switches | This is accepted: the announcement is in the new language and happens once, guarded by the signature skip. Deploy checks there is no repeated announcement loop |
| Medium | Catalog gaps leave German sources in EN | Existing compiler checks plus B1 |
| Low | Lists keep their old collation after a live switch until the next render | Documented. It avoids focus loss from moving nodes |
| Low | User text has no `lang` (it inherits the scope `lang`) | Consistent with the creator. `lang=""` could be revisited globally later |
| Low | Rows stored under an older canonical name stay German | Honest under the identity rule. It never guesses |
| Low | The overlay (847 names) is fetched once per hash on the sheet | `private, no-cache`, deduped per hash |
| Low | The reference line adds one small line per identity-backed row, also in DE | Accepted. It keeps the DOM locale-independent (leaf-only switch) and avoids inferring intent from name equality (§2.4) |
| Low | Exact numeric offsets let visible content move by the text-height change above the viewport | This is the stated §4.7 rule, measured by A9. It is not hidden |
| Low | Text or attribute leaves that mix a German fallback name into EN words cannot be language-tagged per part (`<option>`, `<title>`, attributes) | Documented in §4.1. Sentences in normal elements use `label` with `<bdi>` parts |

No medium-or-higher risk needs an owner decision to proceed. The Discover's open questions are resolved as routine Apply decisions:
- **Q1** — localization is client-side and code-keyed, with the German server message as the marked fallback.
- **Q2** — formulas and prerequisites are canonical German with `lang="de"`; English comes only through S7 pins.
- **Q3** — settled by the owner: the entire module follows the rules language.

---

## 9. Genuine open product choices (none block S1–S4)

1. **Table roll/chat log language.** Rolls are logged once by the server in German and are seen by every table member, each with their own language. Localizing them per viewer requires structured log entries. That is a playtable/session change, not an editor change. Should it be scheduled? If yes, it belongs to a table packet, not FV01.
2. **Weight units in EN rules.** The sheet shows canonical kg, derived from the German SRD's convention. Showing lb would be a new derived display (like the existing m/ft distance preference). Recommendation: keep kg now, and optionally add a weight-unit preference later.

---

## 10. Deploy handoff

- **Phase:** Deploy of FV01 sheet language S1–S4 as one release. It may start only after Codex review accepts this draft and the coordinator supplies the integration base and file ownership (§5).
- **Smallest first step:**
  1. S1 foundation (`display-preferences.js` binding API + `srd-rules-display.js` + `auth.js` `apiMessage`).
  2. The template scopes.
  3. One converted consumer (`setEditMode` + the `buildSrdSheet` names), proven with A2/A3/A9 in C2 before the remaining callsites are converted.
- **Must not:**
  - touch creator files, builder, pins, overlay data, Python, schema or the register;
  - re-render on a language switch;
  - translate user, homebrew or server text by string match;
  - integrate, commit to the integration branch or push any S1–S4 step before the full verdict on the integrated fingerprint (§7);
  - claim delivery before the full gauntlet and same-cycle live verification;
  - replace stored inventory names or costs, or assert a language for server, user or imported text.
- **Then:** S5 Apply addendum (code inventory, G1), the S6 shared-page Discover (including anonymous-view permissions), and the S7 content pins (G2, G3). FV01 stays partial until all of them are live and verified. Table-log language and weight conversion (§9) are not added to this version.

---

## 11. Review resolution map

| Review point | Resolution |
|---|---|
| 1 Binding slots | §4.1: `WeakMap<Element, Map<Slot, Descriptor>>`, independent `text`/`attr:*` slots, a signature over `[text, lang, parts]`, single ownership with `data-ui-*` rejected, `R.clear` |
| 2 Options/leaf ownership | §4.1: implicit `<option>` values materialized before the first write, with the explicit-value callsites listed; mixed icon/text children are never overwritten; real-browser A9, B2, B3 |
| 3 Preview focus | §4.6 step 3: `relatedTarget` inside the island keeps waiting; after settle, re-check `activeElement`, connection, locale and sequence; latest-wins pending swap; A13 |
| 4 Scroll | §4.7: one rule, exact numeric offsets (clamp the only deviation), recorded before any write via `vtt:ruleslocalewillchange`, anchoring neutralized, restore points after fonts/layout/overlay/swaps, the user wins; A9 |
| 5 Diagnostics language | §1, §2.6, §3.2, §4.3: `lang="de"` only for proven producers; server messages, unproven server text, user and imported text literal without `lang`; stored inventory text always literal (§4.4) |
| 6 Verification | §6: behavioral A-checks and B1–B4; no source-string test; compiler checks reused; A9 attributes requests to the switch and lets a held pre-switch PATCH complete |
| 7 Rollout | §5, §7, §10: internal steps only; full verdict on the integrated fingerprint before any integration or push; same-cycle live delivery |
| 8 Source evidence | §2.6: exact overlay keys and consumer keys verified in source (abilities, coins, damage types, properties, masteries); remaining unknowns kept as acceptance gaps G1–G4 (§2.7), not delegated to Deploy; S6 rechecks shared-view permissions |
| Coordinator inventory fact | §2.4 verified paths; §4.4 literal stored names/costs plus an identity-gated reference line; K3 fixture; A6 |
