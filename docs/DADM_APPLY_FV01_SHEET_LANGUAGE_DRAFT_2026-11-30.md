# Apply DRAFT — FV01 character sheet/editor rules language

Status: **Apply draft only, for Codex review.** I only read source; nothing was implemented, run, tested, browsed or deployed. **FV01 remains partial.** I wrote only this file; the register, catalogs, code and tests are unchanged.

- **Base:** worktree `roll-drauf-vtt-fv05-discovery-20261129` at `010a867ce`, plus the dirty numeric-grid and species-description candidates present in the tree. Live is numeric `afc9047b2`. This source is not claimed to be identical to every live file, so Deploy must re-verify every line reference against the coordinator's exact integration base.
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
   - Missing English → canonical German, marked `lang="de"`.
   - Homebrew, user and custom text stays literal.
4. **API errors.** Server error **codes** map to authored module labels. Unknown codes show an authored generic sentence plus the German server detail, marked `lang="de"`.
   - Validation semantics are unchanged.
   - Server findings, formulas and prerequisites stay canonical German with `lang="de"` until a later code-keyed or source-pinned slice exists. No wording is invented.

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
  - The raw server `message` is **discarded**, so callers cannot show the honest German detail in EN mode.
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

`vtt/characters/srd_inventory.py`:

- `:184-205` — each row returns its stored `name`, `itemId` from metadata and `custom: entry is None`.
- `:236-247` — catalog insertions store the canonical German name at insert time.
- `:396` — variant rows store `"{base} ({variant})"`.
- `:611` — package option labels are German compositions.

I found no rename path for catalog rows; PATCH changes only quantity and equipped (read only, not exhaustive).

### 2.5 Anonymous shared page

- `vtt/templates/shared-sheet.html:32` loads only `srd-shared-ui.js`. There is no `display-preferences.js`, so the page is German regardless of preferences.
- `srd-shared-ui.js:113` fetches anonymously.
- The payload carries names without canonical IDs (`:41`, `:90`, `:95`).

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
| **Canonical/derived German data without a pinned English source** | AC `formula`, `item.summary`, `attack.damageType` for weapon types not in `damageTypes`, `prerequisite`, `cost`, `variant`, `grants.source`, package labels | Shown verbatim, wrapped `lang="de"`. Never paraphrased. English only after a pinned-term content slice (S7) |
| **Server diagnostics** | `error` codes; `message`, `finding.message`, `blockers[].message`, `verdict.reasons`, `notes` | A known code gives an authored label. An unknown code gives an authored generic sentence plus the German detail in `lang="de"`. Findings and blockers stay German `lang="de"` until S5 |
| **User/homebrew text** | Character name, custom item names, companion fields, notes, homebrew origin name/traits/prose, campaign/session names, uploaded file names | Literal and never looked up. No `lang` attribute (consistent with the creator, `srd-creator-locale.js:24`, `:60`) |
| **Stored inventory names** | `item.name` | §4.4 identity rule only. Never matched by resemblance |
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
R = VTTI18n.module()           // existing: locale(), t(), literal(), translate()
R.setText(el, source, params?)          -> el
R.setAttr(el, attr, source, params?)    -> el    // attr ∈ title|placeholder|aria-label|alt
R.label(source, params?, tag='span')    -> HTMLElement (owned leaf element)
R.refresh(root=document)                -> void
R.useResolver(fn)                       -> void  // one resolver: ref -> {text, lang?}
```

**Source.** Always an authored catalog source string (German source, as today).
- Lookup is `bySource` in `R.locale()`.
- A source missing from the catalog is shown verbatim. The static test (§6, T-static) forbids that case in owned files.

**Parameters.** Each value has exactly one type:

| Value | Meaning | Treatment |
|---|---|---|
| `string \| number \| boolean` | **Literal** (user text, server text, IDs, already-formatted numbers) | Inserted verbatim and **never** looked up in the catalog. This protects user and server text from accidental translation. |
| `{ui: source, params?}` | Nested authored label | Resolved recursively in the rules locale |
| `{number: n, max?: k}` | Number | `Intl.NumberFormat(R.locale()==='en'?'en-US':'de-DE', {maximumFractionDigits:k??2})` |
| `{rule: id, fallback}` / `{term: [kind,key], fallback}` / `{abbr: [kind,key], fallback}` / `{item: row}` | Canonical reference | Passed to the registered resolver. Without a resolver: `fallback`, no `lang` |

**Semantics.**
- **`setText`** owns the element's whole text content. It is for leaf elements without element children: buttons, `<option>`, chips, status divs and `<summary>`.
  - Refresh writes `textContent` only if the resolved string changed. This never touches focus: a focused button keeps focus because only its child `Text` changes.
  - Reference parameters are flattened to text. An `<option>` whose source is exactly one `{x}` reference gets `option.lang` from the resolver.
  - If the element has element children, refresh skips it and logs a dev warning. A binding therefore never deletes a control: `labelled()`/`<label>` wrappers must bind their inner `span`, never the `label`.
- **`setAttr`** works the same way for the four attributes. Updating `placeholder`/`aria-label` on a focused input keeps focus, value and caret.
- **`label`** creates an element that **the binding owns**. Refresh regenerates its children from the resolved template:
  - literal segments become `Text`;
  - each reference becomes a `<bdi>`, with `lang` set only when the resolver returns one.
  - Callers must not append controls into it. It exists so that a rule name inside a sentence can carry its own `lang="de"` fallback, which a single `Text` node cannot.
- **Registry.** A `WeakMap<Element, Descriptor>` plus a marker attribute `data-rules-bound`.
  - Refresh scans `root.querySelectorAll('[data-rules-bound]')` (and `root` itself).
  - Detached nodes are skipped and garbage-collected; there is no global list to prune.
  - Each descriptor caches a signature (`locale + resolved output`), so unchanged leaves are never written.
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
- **One-shot use.** `R.literal()` stays the API for transient strings (`confirm()`, download names). Persistent DOM text must use a binding. The T-static check enforces this per owned file.

**Trust boundary.** Only the `source` argument and `{ui}` parameters are ever catalog-resolved. Everything a user, homebrew author or server writes enters as a literal parameter or through `{item}`/`{rule}` with an identity check. It cannot become a catalog key, even if it equals a catalog source string.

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
| `{term:[kind,key]}` | `terms[kind+':'+key].name`, for kinds abilities, skills, languages, alignments, weaponMasteries, weaponProperties, coins, sizes, creatureTypes, damageTypes | canonical label |
| `{abbr:[kind,key]}` | `.abbreviation` (abilities, coins) | canonical abbreviation/code |
| `{item:row}` | §4.4 | literal stored name |

An unknown ID or key returns the fallback **with `lang:'de'` only if** the ID belongs to the canonical index. Unknown non-canonical values get no `lang`.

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
  3. otherwise the authored generic source (for example `'Die Änderung ist fehlgeschlagen.'`), followed by `apiMessage` as a `<span lang="de">` when the rules locale is EN and the message exists. When the rules locale is DE, `apiMessage` is shown alone, as today.
- **No change** to codes, statuses, validation or retry behavior.

### 4.4 Inventory identity rule (stored names)

A stored row shows the overlay name **only if all of these hold**:
- `row.custom === false`;
- `row.itemId` is in the canonical index;
- `row.name === canonicalIndex[row.itemId].name`, i.e. the row is the unmodified catalog insertion from `srd_inventory.py:245`.

In every other case the stored `row.name` is shown literally:
- variant rows (`:396`);
- rows stored under an older canonical name;
- handout or custom labels;
- custom rows.

Identity-backed rows that keep German text get `lang="de"`. Custom rows get no `lang`.

The same rule decides `item.cost`: it is recomputed from catalog `costCp` with `{abbr:['coins',…]}` only if it equals the German `cost_text` of that same `itemId`, else literal. Attack names (`attack.name`) follow their inventory row through `inventoryId`. No string-similarity matching exists anywhere.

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
- **Constant maps become source maps** (resolved at bind time): `SRD_ABILITY_NAMES` becomes `{term:['abilities',key]}`, plus `SRD_ROLL_MODES`, `SRD_LOCAL_REASONS`, `stacking`, `editions`/`sizes` and the jump labels.
- **Roll bar and results:**
  - roll bar labels (`:1776-1814`) and the destination (`:1675-1717`); `context.message` goes through §4.3 by `context.error`, and `context.session.name` stays literal;
  - the local roll result (`:1741-1764`) is composed client-side from `kind` and the canonical `key` using authored roll-label sources with reference parameters (for example `'{ability}-Probe'` with `{term:['abilities',key]}`, and `'{weapon}: Schaden'` with `{item:row}`);
  - an unknown `kind` falls back to the server `result.label` in `lang="de"`;
  - the server's table log is unchanged.
- **`buildSrdSheet` (`:2000-2126`):**
  - species, background, alignment, class, subclass, spell, feat and skill names come from references;
  - `RW`/`SG`/`Grad`/`Paktmagie` and the note/link are bound;
  - `armorClass.formula` goes to `lang="de"`;
  - add `data-sheet-group="spellcasting"` and `"feats"` to the two subtitles.
- **`buildSrdProvenance` (`:1968-1998`):**
  - bind the authored labels;
  - server `value.label`/`part.label` stay German `lang="de"` (S5 maps them by `source.id` codes);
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

- `TABS`, tab buttons, `aria-label`, spell-panel labels, counts, wallet (`{abbr:['coins',code]}`) and loadout (`{item}`) are bound.
- `compose` groups by `dataset.sheetGroup`; the text compare stays only as a legacy fallback.
- The speed-cell text fallback (`:204-207`) stays a fallback only.
- `updateDistance` numbers use the rules locale.
- Spell search matches the display **or** canonical name.
- Sorting uses the rules locale at build time.
- `.sf-controls` gets `data-site-locale-scope`; theme and unit stay `globalThis.VTTUi`, i.e. the site language.

**`srd-inventory-ui.js`**

- Maps become source maps.
- `kg()` becomes the `{number}` param plus `' kg'`.
- `costText` uses `{abbr:['coins',…]}`.
- Coin labels: `{abbr}` · `{term:['coins',code]}`, falling back to `payload.coinNames[code]` (`lang="de"`). Input IDs `srdCoin${code}` are unchanged.
- Kinds, buttons and labelled spans are bound.
- `itemRow` names, costs and summary follow §4.4; the summary stays `lang="de"` (S7).
- Attacks:
  - mastery uses `{term:['weaponMasteries',…]}`;
  - properties map only exact keys;
  - weapon `damageType` uses `{term:['damageTypes',…]}` where the key exists, else `lang="de"`;
  - the damage label uses an authored source with params.
- Search matches the display or canonical name, using the rules-locale lower-case form. The catalog `<option>`s bind text through `setText`, so they are not rebuilt on a switch.
- `failureText` follows §4.3.
- `current.notice`/`error` become descriptors.
- `payload.notes` and `finding.message` stay German `lang="de"` (S5).

**`srd-progression-ui.js`**

- Maps become source maps; `ABILITY_NAMES` and options use term/rule references.
- Store `current.notice` and `w.error` as descriptors, not strings.
- `numberText` uses the rules locale.
- Raw literals are bound.
- `SrdRulePreview.subclass(id, lvl, newOnly, R.literal, SrdRulesDisplay.entrySource)`.
- `prerequisite`/`cost`/`reasons`/`grants.source`/`reason`/`blockers` stay German `lang="de"` (S5).
- `localeCompare` uses `R.locale()`.

**`srd-manage-ui.js`:** `FIELDS`/`ERRORS` become source maps; raw labels and buttons are bound; companion values stay literal.

**`srd-rule-preview.js`:** additive only. Expose `wrap.srdReady` (the internal promise, including its catch) plus `wrap.dataset.subclassLevel` and `wrap.dataset.newOnly`, so the sheet can rebuild an island.

### 4.6 Live switch sequence and preservation contract

1. A preference commit, `update()` or a cross-tab `storage` event calls `apply()`. `translateAll(document)` switches the scoped `data-ui-key` labels and the scope `lang`, and refreshes all bindings with the current adapter state. EN with the overlay not yet loaded shows German names marked `lang="de"`, so there is no wrong-language claim.
2. `vtt:displaychange`. If the rules locale is unchanged (a theme or unit change), only the cheap signature-skipped refresh has run. Otherwise `SrdRulesDisplay.load()` runs. When it resolves and is still current, `R.refresh()` runs; a stale response is ignored.
3. **Rule-preview islands** (`[data-subclass-preview]`, whose content is fetched rule text):
   - For each island, build a replacement off-DOM with the new `entrySource`, then await `srdReady`.
   - If the locale or seq changed in the meantime, discard the replacement.
   - Otherwise swap atomically, but only if `!island.contains(document.activeElement)`. If the island holds focus, defer the swap to its first `focusout`.
   - Copy `details.open` by `data-feature-level`, and compensate scroll by the island's top-delta when it is above the viewport.
4. **Never done on a switch:**
   - any non-GET request;
   - `loadSheet`/`renderSheet`/`renderSrdSheet`/panel `render()`/`toggleSheetLock`;
   - changes to `sheetLoadSeq`, `srdRenderToken`, `previewToken`, `srdRollContextToken`, `current.wizard`, `state.confirm`, `pendingIdentityKind`, `pendingKey` or `activeTab`;
   - re-sorting existing lists (a moved node would lose focus). The new collation applies at the panel's next natural render.

**Preservation (this is the acceptance contract):**
- pending input values and `<select>` values (including the add-item search, results, quantity, custom name/weight, XP amount/note, wizard rolled HP and companion fields);
- focus element and caret/selection range;
- the selected file and in-flight upload;
- the active sheet-feedback tab, `<details>` open state, open wizard and level-down/manage confirmations;
- window and nested scroll positions;
- character id/version/evaluation;
- in-flight responses, which complete into their current tokens and render their text in the then-current locale.

Pre-existing destructive panel redraws *after a data change* (for example an inventory PATCH) are unchanged and out of scope.

---

## 5. Slices (the entire FV01 scope is retained)

| Slice | Content | Files (exclusive ownership during the slice) | Release |
|---|---|---|---|
| **S1 Foundation + sheet core** | §4.1 API, opt-out, refresh hook; §4.2 adapter; §4.3 `auth.js`; template scopes; inline sheet (§4.5 character-sheet bullets); `sheet-feedback.js` | `vtt/static/js/display-preferences.js`, `vtt/static/js/srd-rules-display.js` (new), `vtt/static/js/auth.js`, `vtt/templates/character-sheet.html`, `vtt/static/js/sheet-feedback.js`, `tools/i18n/tasks/fv01-sheet-language.json` (new), generated `vtt/static/js/ui-catalog.js` + `vtt/static/i18n/ui.{de,en}.json`, `tests/test_sheet_rules_locale_browser.py` (new), `tests/test_sheet_rules_locale_static.py` (new) | S1–S4 are released **together** as "FV01 sheet language", so no half-switched sheet is ever live. Each is a separately reviewable commit |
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

| ID | Check | Where |
|---|---|---|
| A1 | Ribbon, badge, main nav, settings dialog and sheet-feedback theme/unit controls appear in the **site** language with `lang` = site | C1–C6 × V1 |
| A2 | Title, titlebar, frame, every module label, button, placeholder, `aria-label`, status, empty/load state, tab and `confirm()` text appear in the **rules** language. Scope `lang` = rules locale | C1–C6 × V1–V4 |
| A3 | In EN rules: species, class, subclass, background, alignment, ability, skill, spell, feat, weapon and armor names, masteries and coin abbreviations equal `creator-display.json` (`lang="en"`). In DE rules: canonical German | C2, C4, C6 vs C1, C3, C5 |
| A4 | Unmapped canonical strings (formula, summary, prerequisite, unmapped damage type, server findings) are German, marked `lang="de"`, and the partial-coverage notice is visible. No invented English | C2, C4, C6 |
| A5 | Custom item, companion fields, character name, homebrew origin/traits and campaign/session names stay byte-identical in every combination. A custom item literally named like a catalog item stays literal | C1–C6 |
| A6 | Variant rows and rows whose stored name ≠ the current canonical name stay literal (`lang="de"` if identity-backed). Unmodified catalog rows switch | C2, C4 |
| A7 | Overlay 503 / hash mismatch → German names with `lang="de"`, the fallback status is visible, and the sheet stays fully usable | C2, C4 |
| A8 | Reload preserves the combination; K1 opens without a German flash in EN rules; stored data and evaluation are unchanged (API responses byte-equal before and after) | C1–C6 |
| A9 | Live switch DE→EN→DE (in-page and cross-tab `storage`) preserves the full §4.6 contract. Proof: typed values with a caret mid-text, a focused element, an open wizard with choices, an open `<details>`, the active `inventory` tab, scroll offsets (±2 px), a selected file with its upload in flight, and a level-up preview in flight. The network log shows **no** non-GET and no `/characters/<id>`, `/sheet` or `/progression` refetch caused by the switch | C2↔C1, C4↔C3 × V1, V4 |
| A10 | Stale overlay: the `creator-display` response is delayed, and the user switches EN→DE before it arrives → German throughout, and the late response has no effect. At most one overlay GET per hash per page | C2 |
| A11 | Error codes: a forced `not_enough_coins`, `level_conflict` and `draft_limit` give the authored text in the rules language; an unknown code gives the generic text plus German detail `lang="de"` (EN) or the German message (DE). Statuses, retry and validation are unchanged | C1–C4 |
| A12 | sheet-feedback tab grouping is identical in all combinations (spells discarded into the spell panel, feats in `features`) | C1–C6 |
| A13 | Rule preview: subclass text EN with `lang="en"` or the German fallback note. A live switch swaps the island without stealing focus and keeps `details.open` | C2↔C1 |
| A14 | V2–V4 gain no edit controls or handlers through a switch; the server-authorized paths are unchanged | C1–C4 × V2–V4 |
| A15 | K2: module labels follow the rules language; homebrew content stays literal | C2, C3 |
| A16 | Creator regression: the existing creator browser tests and species/descriptions tests pass **unchanged** (`test_creator_rules_locale_browser.py`, `test_creator_content_browser.py`, `test_creator_equipment_browser.py`, `test_creator_species_browser.py`, `test_creator_species_descriptions_browser.py`) | — |
| A17 | Existing sheet suites pass unchanged (`test_srd_sheet.py`, `test_character_sheet_resources.py`, `test_review_sheet_browser.py`). Any assertion that changes because of intended behavior is disclosed, never weakened | — |

**T-static** (`tests/test_sheet_rules_locale_static.py`), for the owned files:
- every literal source passed to `setText`/`setAttr`/`label` and every source map value is in the catalog with `de` and `en`;
- no `globalThis.VTTUi(` remains outside the documented site-chrome allowlist (`sheet-feedback` controls, ribbon/badge, BookScene status);
- the scope attributes sit exactly at §4.5's elements;
- the fragment has no placeholder mismatch (the builder already enforces this).

**Verification gates (Codex):**
- `tools/gauntlet.py --quick` while working;
- the full gauntlet before integration; red means not done;
- live acceptance on `https://vtt.roll-drauf.de` through Characters → open character, for the owner and reader roles;
- the coordinator's species browser/full gates run without interruption.

---

## 7. Rollout and rollback

- **Rollout:**
  - Rebase onto the coordinator's exact integration base, which must include the live numeric `afc9047b2` and whatever species/description candidate is accepted.
  - Re-verify the §2 line references.
  - Regenerate the catalog after the rebase, because the generated outputs conflict while fragments stay disjoint.
  - Implement S1→S4 as four commits and release them together.
  - Record the user journey, roles, source commit, image, checks, live proof (A1–A15 sampled live in C2 and C3, both views) and the rollback reference, as required by the Live Delivery Rule.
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
| Medium | Catalog gaps leave German sources in EN | T-static fails the build |
| Low | Lists keep their old collation after a live switch until the next render | Documented. It avoids focus loss from moving nodes |
| Low | User text has no `lang` (it inherits the scope `lang`) | Consistent with the creator. `lang=""` could be revisited globally later |
| Low | Rows stored under an older canonical name stay German | Honest under the identity rule. It never guesses |
| Low | The overlay (847 names) is fetched once per hash on the sheet | `private, no-cache`, deduped per hash |
| Low | `abilities` term IDs might not equal the sheet's `str…cha` keys (not verified) | Deploy verifies against `creator-data.json` and maps through `data.abilities` if they differ |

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
  - claim delivery before the full gauntlet and live verification.
- **Then:** S5 Apply addendum (code inventory), the S6 shared-page Discover, and the S7 content pins. FV01 stays partial until all of them and the six-description delivery are live and verified.
