# Deploy (candidate source) — FV01 sheet language, internal foundation

Status: **candidate source only, for Codex review.** Claude wrote source and tests with file tools.
Nothing was executed: no syntax check, lint, test, browser, gauntlet, git, commit, push or deployment.
This foundation is one internal, reviewable part of the single S1–S4 "FV01 sheet language" release
and is **never delivered on its own**. FV01 remains partial.

## 0. Bounded rework (30 November 2026, after the coordinator review)

Input: `DADM_DEPLOY_FV01_SHEET_LANGUAGE_FOUNDATION_REVIEW_2026-11-30.md` (one medium gap). The first
candidate is archived by Codex; this rework edits only `srd-rules-display.js`, the new browser module
and this handoff. `display-preferences.js` and `auth.js` were not touched in the rework. **Nothing was
executed or delivered by Claude**: no syntax check, lint, test, browser, git or deployment.

- **Gap fixed in `srd-rules-display.js` (`buildIndex`).** The five term kinds are now indexed from the
  attached canonical `species`, with the identities that `tools/build_creator_locale.py:176–188` uses.
  Each is labelled with its exact canonical German value:
  - `sizes`: every string in `species.sizes`; the label is the string itself;
  - `creatureTypes`: `species.creatureType`; the label is the string itself;
  - `speciesTraits`: key `species.id + '/' + trait`; the label is the trait string;
  - `speciesOptions`: for `choice.kind === 'option'`, key `species.id + '/' + choice.id + '/' + option.id`;
    the label is `option.name`;
  - `damageTypes`: `option.damageType` from those option choices; the label is the string itself.
- **Skipped values.** Species without a string `id` or marked `homebrew` are skipped. So are non-string
  or empty sizes, creature types, traits, choice/option IDs, names and damage types, non-option choices
  and non-record entries. No identity is inferred from labels, case variants, unscoped names,
  overlay-only keys or user/imported values. These stay literal without `lang`, even when an overlay
  contains them. No term, English text, pin, catalog or builder change was made.
- **Tests, strengthened (every earlier assertion kept):**
  - `test_compiled_overlay_parity_through_real_endpoints` now also binds **all 147 compiled overlay
    terms**. That is each term name, plus the 11 compiled abbreviations (abilities and coins). The
    terms are attached from the real `creator-data` endpoint and its hash, and English is served by the
    real `creator-display` endpoint. The test asserts:
    - DE: canonical German without `lang`;
    - EN: the pinned English with `lang="en"`;
    - back to DE: canonical German without `lang`.

    Expected German labels are derived in the test from the canonical file under the builder's
    identities. The test asserts that this key set equals the overlay's 147 keys.
  - New `test_compiled_terms_fall_back_and_unproven_keys_stay_literal_with_forged_overlay`. It uses the
    real data and hash, with one homebrew species and one malformed species appended. The routed
    display endpoint first returns 503, then the real compiled overlay plus forged terms. The test
    asserts:
    - all 147 terms in DE, then in EN fallback (canonical German, `lang="de"`), then after one explicit
      retry (`ready`, English, `lang="en"`), then in DE again;
    - two GETs in total;
    - 23 unproven refs (homebrew, user/imported, label-guess, overlay-only kind, malformed, and an
      overlay-only abbreviation on a canonical size) render their literal fallback without `lang` in
      every phase.
- **Superseded:** the earlier §3.4 statement that these kinds are unindexed and an S2/S7 gap.

- Phase/task: Deploy, FV01, accepted foundation only.
- Worktree/branch: `roll-drauf-vtt-fv01-sheet-language-20261130`, `fix/fv01-sheet-language-20261130`,
  base `355d44cd4` (includes live `5408db1e9`). The owned JS files were read at that base before editing.
- Governing inputs: `AGENTS.md`, `CLAUDE.md`, `dadm/framework/runtime/cards/deploy-card.md`,
  `DADM_APPLY_FV01_SHEET_LANGUAGE_DRAFT_2026-11-30.md` §4.1–§4.3, §4.6 step 1, §4.7 step 1, and
  `DADM_APPLY_FV01_SHEET_LANGUAGE_ACCEPTANCE_2026-11-30.md` (its clarifications take precedence).
  Precedents read: `srd-creator-locale.js`, `srd_creator.py` `creator-data`/`creator-display`,
  `creator_locale.py`, `srd_inventory.py` `cost_text`, `test_creator_rules_locale_browser.py`,
  `test_srd_creator_browser.py` fixtures.

## 1. Files changed (owned paths only)

| File | Change |
|---|---|
| `vtt/static/js/display-preferences.js` | Additive binding API on `VTTI18n.module()`, nearest-scope precedence with `data-site-locale-scope`, binding refresh inside `translateAll`, pre-switch event in `apply()` |
| `vtt/static/js/srd-rules-display.js` | **New.** `window.SrdRulesDisplay`: hash-pinned canonical index and EN overlay resolver |
| `vtt/static/js/auth.js` | Additive `err.apiMessage` in `makeAuthRequest` |
| `tests/test_sheet_rules_bindings_browser.py` | **New.** Behavioral browser checks, Chromium and Firefox |
| `docs/DADM_DEPLOY_FV01_SHEET_LANGUAGE_FOUNDATION_2026-11-30.md` | This handoff |

Not touched: templates, panels, `sheet-feedback.js`, creator files, catalog/task fragments,
generated catalogs, builder, pins, overlay data, Python, schema, config, other docs and existing tests.
No page loads `srd-rules-display.js`, and nothing calls the binding API yet. No new authored string was
added, so no catalog fragment is needed for this part.

## 2. Implementation summary

### 2.1 `display-preferences.js`

The existing members `locale/t/literal/translate` of the frozen module object, `VTTI18n`, `VTTDisplay`,
`VTTUi`, `apiError`, `report` and the `vtt:displaychange` event are unchanged. New members on the
same frozen object:

```text
R.setText(el, source, params?)       -> el    slot 'text', mode leaf
R.setAttr(el, attr, source, params?) -> el    slot 'attr:<attr>', attr ∈ title|placeholder|aria-label|alt
R.label(source, params?, tag?)       -> el    new element, slot 'text', mode label (Text + <bdi> parts)
R.clear(el, slot?)                   -> void
R.refresh(root=document)             -> void
R.useResolver(fn|null)               -> void  fn(ref) -> {text, lang}
```

- **Registry:** `WeakMap<Element, Map<slot, descriptor>>` plus the `data-rules-bound` marker. No global
  list exists, so detached elements are released with the element.
- **Slots are independent.** Each has its own descriptor and signature. An attribute slot writes only
  its attribute, and only when the value differs.
- **Signature:** JSON of `[text, lang, parts.map(p => [p.kind, p.text, p.lang])]`. This is the accepted
  `[text, lang, parts]` plus the part kind (authored text vs value), so a change in the structure of a
  label part also rewrites it. Equal text with a changed language (`Charisma`) is rewritten.
- **Typed parameters:**
  - `source` and `{ui, params?}` are catalog-resolved in the rules locale, with nesting capped at 8 levels.
  - `string|number|boolean` values are inserted literally and never looked up.
  - `{de}` is a literal; its part gets `lang="de"` in EN rules and no `lang` in DE.
  - `{number, max?}` is formatted with `de-DE`/`en-US` in the rules locale.
  - `{rule}`, `{term}`, `{abbr}` and `{price}` go to the registered resolver.
  - Without a resolver, or on a resolver error: `fallback` with no `lang`. `{price}` then falls back to
    the `cost_text` code choice (`GM`/`SM`/`KM`) with no `lang`.
  - `null`/`undefined` render as empty. A missing parameter keeps its `{name}` placeholder, as
    `literal()` already does.
- **Leaf language:** only a template that resolves to exactly one value part sets the element's `lang`,
  or removes it when that part has none. A mixed template removes a `lang` the slot set before and
  otherwise leaves `lang` alone.
- **Initial setter:** each setter resolves and writes immediately, including on a disconnected node
  (acceptance clarification). Refresh on `document` or another connected root skips disconnected
  nodes. An explicit `R.refresh(detachedRoot)` refreshes that detached subtree because the caller asked
  for it.
- **Ownership and safety:**
  - `setText` is rejected with `console.error`, no write and no registration when the element:
    - has `data-ui-key`;
    - is an `input`, `textarea` or `select`;
    - already has element children (icon/control containers).
  - `setAttr` is rejected when the element has the matching `data-ui-<attr>`.
  - A leaf that gains element children later is skipped with a warning and never overwritten.
  - A label whose children include any element it did not create is skipped with a warning; parts are
    rebuilt only through `replaceChildren` with `Text` and `<bdi>` nodes.
  - No `innerHTML` is used anywhere. `label()` accepts only non-interactive tags (span, div, p,
    headings, list/table cells and similar), otherwise `span`, so the label never takes focus.
- **Options:** before the first write, `setText` on an `<option>` without a `value` attribute
  materializes `value` from the current implicit value. Text writes never add, remove or reorder
  options, and never touch `value`, `selected`, `id`, `disabled` or `dataset`.
- **`R.clear`:**
  - With a slot, it releases only that slot. Releasing `text` removes a `lang` that this slot had set.
  - Without a slot, it releases every slot.
  - The marker and the registry entry are removed when no slot remains; unknown slots are a no-op.
  - Refresh drops a marker that has no registry entry, for example one copied by `cloneNode`.
- **Refresh hook:**
  - `translateAll(root)` ends with `refreshBindings(root)`. `apply()` therefore refreshes the document,
    and the existing `MutationObserver` refreshes each newly attached subtree.
  - Leaf and attribute writes are `characterData`/attribute mutations, which the observer ignores.
  - Label `<bdi>` insertions reach the observer, but they carry no marker, so there is no loop.
- **Nearest scope:**
  - `translate()` uses the nearest `[data-rules-locale-scope],[data-site-locale-scope]` ancestor. With
    neither marker present (the creator's site navigation, for example), the site language applies as
    before.
  - `translateAll()` sets `lang` = site language on site scopes that are not themselves rules scopes.
  - Scope `lang` is now written only when it differs. The resulting DOM state is identical to before.
- **Bindings always resolve in the rules locale**, even inside a site opt-out, because they are the
  module API. Settings chrome in an opt-out keeps using `VTTUi` and `data-ui-*` markers.
- **Pre-switch event:**
  - `apply()` dispatches `vtt:ruleslocalewillchange` with `detail {from, to}` as its first action, before
    any theme, scope, translation or binding write.
  - It fires only when the resolved `contentLocale()` differs from the last applied value: never on the
    first apply, and never for theme- or unit-only changes. Cross-tab `storage` changes also go through
    `apply()`.
  - No scroll manager is included; the sheet consumer implements that later on top of this event.

### 2.2 `srd-rules-display.js` (`window.SrdRulesDisplay`, frozen)

```text
attach({data, canonicalHash, subclassNames}) -> api   idempotent; a new hash drops the overlay, supersedes loads
load()          -> Promise<boolean>                  false when superseded (no state change)
state()         -> 'canonical'|'loading'|'ready'|'fallback'
resolve(ref)    -> {text, lang: 'en'|'de'|null}
entrySource(id) -> {id, locale, featureIds?, differences?, fallback?}
```

- **Index:** built from the same collections as `srd-creator-locale.js:9-17` (classes, species,
  backgrounds, feats, classOptions, equipment items/weapons/armor, class-level features, spells). Entries
  marked `homebrew` are excluded. `subclassNames` accepts `id -> name` or `id -> {name}`.
- **Term kinds indexed from canonical `creator-data`:**
  - `abilities` (name and abbreviation), `skills`, `alignments` (name and abbreviation) and `languages`;
  - `coins`, keyed by code, with the code itself as the canonical German abbreviation;
  - `weaponProperties` (`weapons[].properties[].name`) and `weaponMasteries` (`weapons[].mastery`);
  - (rework, §0) `sizes`, `creatureTypes`, `speciesTraits`, `speciesOptions` and `damageTypes` from
    non-homebrew `species`, using the builder's identities.
- **Resolution:**
  - English comes only from a validated overlay for the attached hash, while the state is `ready`, and
    only for an ID or key that is in the canonical index. The result is then `lang:'en'`.
  - Otherwise a proven canonical entry gives canonical German, with `lang:'de'` in EN rules and `null`
    in DE.
  - Anything not in the index, including IDs that appear only in the overlay, gives `fallback` with
    `lang:null`.
  - `{price}` uses the `cost_text` code choice, the rules-locale number and the coin abbreviation
    reference. Its `lang` is the abbreviation's `lang`.
- **Load:**
  - Increments the sequence and captures the wanted locale and the hash.
  - DE: sets `canonical` immediately.
  - EN: uses the per-hash cache if present. Otherwise it issues one per-hash deduped
    `GET /api/srd-creator/creator-display?locale=en&v=<hash>` with `credentials:'same-origin'`.
  - The response must match `schemaVersion===1`, `locale==='en'`, `canonicalHash===hash`, and `names`
    and `terms` must be objects. A 503, a non-OK status, a mismatch or a missing/invalid hash gives
    `fallback`.
  - A superseded call returns `false` without touching state: the sequence changed, the locale changed
    or a new hash was attached. Stale EN→DE responses therefore have no effect, although a valid late
    response still fills the per-hash cache.
  - Success or fallback calls `VTTI18n.module().refresh()`.
- **No other requests:** there is no token refresh, retry or non-GET request, so a switch initiates no
  write (A9).

### 2.3 `auth.js`

`err.apiMessage = typeof body.message === 'string' ? body.message : undefined`, set beside
`err.apiError`. The existing `err.message`, `err.apiError`, `err.status`, the 401 refresh/redirect and
the return values are unchanged.

## 3. Bounded implementation precisions (inside the accepted design; for review)

1. **Kind in the signature.** The part kind is included in the signature (a superset of the accepted
   fields).
2. **Rejected targets are not registered.** Form controls are rejected as leaf targets. Rejected setters
   leave no registration, so no marker is left on non-owned nodes.
3. **Strict adapter.** English and the `de` fallback marker require membership in the attached canonical
   index. A consumer that renders subclasses must pass `subclassNames`.
4. **Superseded by the rework (§0).** The first candidate left `sizes`, `damageTypes`,
   `creatureTypes`, `speciesTraits` and `speciesOptions` unindexed. The review proved their source paths
   (`build_creator_locale.py:176–188`), and they are now indexed. This item is no longer a gap.
5. **Cache and failure handling.**
   - Successful overlays are cached per hash and not revalidated, which matches "at most one overlay
     GET per hash per page". The creator's revalidating loader is unchanged.
   - Failures are not cached, so a later explicit `load()` may retry with one GET.
   - An expired access token yields `fallback` rather than a refresh POST.
6. **`entrySource` fallback flag.** `fallback:true` is set only for a known canonical ID in EN rules.
   The creator sets it for any ID.
7. **Grouped prices.** `{price}` numbers use locale grouping (`1.500 GM` / `1,500 GP`). The server
   `cost_text` shows plain digits. Stored costs are never re-derived (§4.4).

## 4. Verification

**None was run by Claude.** Proposed for Codex, without competing with the primary full PostgreSQL job:

- Syntax check of the three JS files (for example `node --check`).
- `tests/test_sheet_rules_bindings_browser.py` in both engines (after the rework: 13 test functions,
  19 cases per engine, 38 runs across 2 engines).
- Unchanged regression suites:
  - creator (A16): `test_creator_rules_locale_browser.py`, `test_creator_content_browser.py`,
    `test_creator_equipment_browser.py`, `test_creator_species_browser.py`,
    `test_creator_species_descriptions_browser.py`;
  - sheet (A17);
  - auth tests touching `makeAuthRequest`.
- `tools/gauntlet.py --quick`. The full gauntlet is required only on the final integrated S1–S4
  fingerprint.

The new test module uses the existing disposable `site` fixture (temporary SQLite and an in-process
Flask server) and a synthetic HTML fixture route on that origin. It loads the real static scripts and
uses synthetic overlay payloads. The last test uses the real compiled overlay through the real
`creator-data` and `creator-display` endpoints with the fixture user's JWT cookie. The tests use no
production data, original art, source-string, layout or helper-name assertions, and no timing budgets.
One test awaits a single `setTimeout(0)` plus one animation frame so that mutation records are delivered
before counting; that is a task turn, not a time budget.

## 5. Acceptance checklist (foundation scope; all pending execution)

| Requirement | Covered by test (unexecuted) |
|---|---|
| Independent text/attr slots; equal text with different `lang`; attr refresh writes only its attribute | `test_independent_slots_follow_rules_locale_with_language_in_signature` |
| Initial setter on a detached node; document refresh skips detached nodes; attachment refresh | `test_detached_initial_render_then_attachment_refresh` |
| Literal user text that matches a catalog source stays literal; `{de}` marked; unknown/unpinned literal without `lang`; markup inert | `test_literal_user_text_stays_literal_and_only_proven_german_is_marked` |
| Mixed icon/control safe; no double ownership with `data-ui-*`; leaf that gained children and label with a foreign element left intact | `test_icon_controls_and_marker_owned_nodes_are_never_overwritten` |
| Implicit/explicit options keep identity, value, selection and focus | `test_options_keep_identity_value_and_selection` |
| Focused input value/caret/selection and selected file survive | `test_focus_caret_and_selected_file_survive_locale_update` |
| `R.clear` slot and marker lifecycle, `lang` release, rebinding | `test_clear_releases_one_slot_then_the_marker` |
| Nearest site opt-out over outer rules scope, nested rules scope, unscoped site nodes; pre-switch event ordering and conditions | `test_nearest_site_opt_out_and_pre_switch_event` (2 combinations) |
| No repeated writes; no observer loop | `test_refresh_makes_no_repeated_writes_and_no_observer_loop` |
| 503 / schema / locale / hash / shape / missing-hash fallback with marked canonical German | `test_overlay_failure_falls_back_to_marked_canonical_german` (6 cases) |
| Per-hash dedupe; stale EN→DE response ignored; cache reuse | `test_overlay_requests_are_deduped_and_stale_responses_ignored` |
| Parity with the compiled overlay and canonical data; all 147 compiled terms DE → EN → DE through the real endpoints | `test_compiled_overlay_parity_through_real_endpoints` |
| All 147 terms in EN fallback with `lang="de"`, then retry to English; homebrew, user/imported, label-guess, overlay-only and malformed keys literal despite a forged overlay | `test_compiled_terms_fall_back_and_unproven_keys_stay_literal_with_forged_overlay` |
| Creator unchanged; existing methods compatible | Existing creator suites (A16), unchanged; not run |

## 6. Residual risks and unresolved items

- **Medium. Nothing has executed.** Syntax errors or browser differences are possible until Codex runs
  the checks. Assumptions most likely to need review:
  - the Playwright `route.fulfill(json=...)` usage;
  - `set_input_files` with a buffer in Firefox;
  - `requestAnimationFrame` settling in headless Firefox.
- **Medium. Shared translator.** `display-preferences.js` loads on most pages. The changes are
  additive, but `translateAll` now also queries `[data-rules-bound]` for each observed insertion, and
  scope `lang` writes are guarded by inequality. A16/A17 are the regression gate.
- **Medium. Overlay sync dependency.** The parity test depends on the generated overlay matching
  canonical data. If it does not, the endpoint returns 503 and the test fails, which is a true signal.
- **Low. Console noise.** A leaf that gained element children logs a warning on every refresh. Rejected
  setters log `console.error`; that is intended so B1 can detect misuse.
- **Low. Pre-existing `auth.js` behavior.** A `null` JSON error body would already throw at
  `error.error`. This is unchanged and out of scope.
- **Open for consumers (S1–S4).** The following stay with the remaining consumers:
  - template scopes and the `sheet-feedback` opt-out;
  - every callsite conversion and the new catalog sources;
  - the sheet's authenticated `creator-data` fetch with the hash header;
  - `useResolver` registration and the `displaychange` → `load()` wiring;
  - the scroll manager on `vtt:ruleslocalewillchange`;
  - rule-preview islands;
  - the inventory reference line.
- **Low (rework). The test's identity derivation.** The two compiled-term tests derive their expected
  German labels from the canonical file under the builder's identities, and they assert exactly 147
  overlay keys. A future overlay change must update `COMPILED_TERM_COUNT` on purpose.
- **Low (rework). Global keys.** `sizes`, `creatureTypes` and `damageTypes` are global keys, as in the
  builder. A consumer must pass a literal (not a `{term}`) for homebrew values that happen to equal a
  canonical key, as the creator's `speciesTerm` already does.

## 7. Next step

Codex reviews this diff, runs the syntax check, the new browser module in both engines and the
unchanged creator/sheet/auth regressions, and records the results. If accepted, Codex assigns the
remaining S1–S4 consumers inside the accepted design. Integration, commit, push and deployment happen
only after the whole S1–S4 release passes a fresh full gauntlet on its integrated fingerprint.
