# FV01 S5 diagnostics: bounded Apply (implementation-ready)

Status: accepted bounded Apply by coordinator after source/contract review; drafted by Claude (actual subscription), 3 December 2026, worker `fix/fv01-prototype-20261203` with the
S1–S4 consumer source of `d98568115`. File tools only; nothing run. Does not touch the S1–S4 release Codex is
deploying. Basis: `PROTOTYPE_FIRST_2026-12-02.md`; accepted contract `DADM_APPLY_FV01_SHEET_LANGUAGE_ACCEPTANCE_
2026-11-30.md` (server messages/formulas/provenance/user text literal, no invented `lang`; S5 retained); S3/S4
record (blockers literal "until S5"). S6 shared view and S7 pinned-term gaps stay separate.

## 1. Verified producers

- `vtt/rules_content/creator_rules.py:150` `_Findings.add` → `{severity, code, message, path, ref}`; ~60 stable
  kebab codes (`:186–:854`: `unknown-class`, `no-class`, `level-cap`, `point-buy-*`, `species-*`, `advancement-*`,
  `feat-*`, `multiclass-prerequisite`, `subclass-*`, `class-skills`, `skill-duplicate`, `expertise-*`, `choice-*`,
  `mastery-proficiency`, `hp-roll`, `armor-*`, `shield-untrained`, `cantrip*`/`spell*`/`prepared-*`, `override-*`).
  Messages are German f-strings embedding exact counts, canonical/homebrew names, prerequisites; no params.
- Same file `:165–168` `part()`/`explain()` → `provenance[key]` with German labels. Stable keys: `ability.<a>`,
  `modifier.<a>`, `save.<a>`, `skill.<sid>`, `hp.max`, `armorClass`, `speed`, `initiative`, `proficiencyBonus`,
  `passivePerception`, `spellAttack.<ck>`, `spellSaveDc.<ck>`. Stable synthetic `source.id`s: `abilityBase.<a>`,
  `ability-cap`, `ability.<a>`, `modifier.<a>`, `armor.unarmored`, `equipment.shield`, `levels.proficiencyBonus`,
  `levels.<n>` (+`classKey`), `proficiency.<sid>` (+`grantedBy`, `expertiseSelection`), `class.<ck>`,
  `skill.wahrnehmung`, `overrides.<key>`, `advancements.<i>`. Others are canonical/homebrew ids or `source_ref`.
  Override label `'Manuell: '+reason`; exact reason also structured in `evaluation.overrides[]` (`:717–724`).
- `creator_drafts.py:129` `finalize_blockers` → `{code, severity, message, path}` (findings + `name-missing` and
  draft-only codes after `:141`). `srd_progression.py:368/:513` return these as `blockers`; `needs()` is already
  structured (S3); `multiclass_options` (`:235–263`) gives a composed German `reason` with only `eligible/owned`.
- `srd_inventory.py:412` `notes` are code-less German f-strings; `:623` `findings` = evaluation findings on
  `equipment.*` paths (same codes).

## 2. Verified consumers

- `srd-creator.js:391` `SC.findingList`: `SEV_LABEL` + raw `f.message` + `Regel: „quote“`; reused for finalize
  blockers (`srd-creator-steps.js:900`, `:909`). `ui` = `VTTI18n.module().literal` (`:5`); re-render on locale
  change (`:876–892`). `srd-rules-display.js` is loaded only by `character-sheet.html:1097`.
- `character-sheet.html:2225` `buildSrdProvenance`: summary label literal; stacking already authored by code; part
  labels literal; `sourceLine` prints raw synthetic ids (`modifier.dex`) because `resolve({rule})` falls back.
- `srd-inventory-ui.js:555` finding message, `:236` notes; `srd-progression-ui.js:935/950` multiclass reason,
  `:992–994` blockers — all literal.

## 3. Contract (additive in existing `SrdRulesDisplay`; no new framework)

```
SrdRulesDisplay.diagnostic(item) -> {known, code, severity, lead, detail}
  known = typeof item.code==='string' && own(DIAGNOSTICS, item.code); lead = known ? authored source : null
  detail = String(item.message ?? '')            // exact server text, unaltered, never lang-tagged
SrdRulesDisplay.provenanceLabel(key, value, ctx) -> descriptor | null   (null = keep literal value.label)
SrdRulesDisplay.partLabel(part, key, ctx) -> {label: descriptor|null, internal: bool}
  ctx = {overrides: evaluation.overrides, level: evaluation.level, armorIds: Set, classRef: srdClassRef}
```

- Lookup only by `code`, provenance `key`, `source.id` prefix and structured fields; never by message/label text.
  Descriptors `{source, params}`; params are numbers, literal strings or existing refs (`term`/`abbr`/`rule`).
- Known item: authored lead span **only when the rules/content locale is `en`** (accepted generic-lead pattern),
  then exact `detail` in a separate span (`data-diagnostic-detail`, no `lang`); row has `data-diagnostic-code`.
  DE shows today's message once. Unknown/missing code, user/homebrew text: detail only, no lead, no `lang`.
  Leads are generic actionable sentences (`point-buy-budget` → "Die Punktekosten überschreiten das Budget.");
  counts/prerequisites remain in `detail`. `ref.quote` literal; only the `Regel:` prefix authored.
- Provenance (sheet): summary by key (`ability.<a>`/`skill.<sid>` → term; `modifier.<a>`/`save.<a>` → "{ability}
  Modifikator/Rettungswurf"; `spell*.<ck>` → "… {class}"; fixed keys authored; unknown → literal). Parts by
  `source.id`: authored labels for every synthetic id above; `modifier.<a>` → `{abbr}` plus "(nach Rüstungslimit)"
  when key is `armorClass` and the first part's `source.id` ∈ `armorIds` (`srdCreatorData.equipment.armor`);
  `levels.proficiencyBonus` → "Gesamtstufe {n}" from `evaluation.level`; `proficiency.<sid>` → Expertise vs.
  Fertigkeitsübung by `expertiseSelection`; `levels.<n>` → "Stufe {n} · {class}" + literal method label;
  `overrides.<key>` → "Manuell: {reason}", reason literal from `evaluation.overrides` by exact key (prefix for
  `spellAttack`/`spellSaveDc`). Synthetic ids set `internal`, so no raw id is printed as source (kept in
  `data-source-id`). Canonical ids use existing `ruleRef`; homebrew/grant/`source_ref` parts stay literal.
- Progression multiclass: `!owned && !eligible` → EN lead "Mehrklassigkeit verlangt Mindestwerte in den
  Hauptattributen." + exact `reason`. Inventory `notes` stay literal.

## 4. Owned paths and shipping boundary

| Path | Change |
|---|---|
| `vtt/static/js/srd-rules-display.js` | `DIAGNOSTICS` table (all §1 codes incl. verified draft-only), three pure functions, additive API; callable before `attach` |
| `vtt/templates/srd-creator.html` | one script tag before `srd-creator.js` |
| `vtt/static/js/srd-creator.js` | `findingList` via `diagnostic()`; sort/fix/`stepOf` unchanged |
| `vtt/templates/character-sheet.html` | `buildSrdProvenance` only |
| `vtt/static/js/srd-inventory-ui.js`, `srd-progression-ui.js` | finding row `:555`; blockers `:994`, reason `:935/:950` |
| `tools/i18n/tasks/fv01-sheet-diagnostics.json` | new sources only; reuse existing |
| `tests/test_sheet_diagnostics_browser.py`, `docs/DADM_DEPLOY_FV01_DIAGNOSTICS_2026-12-03.md` | acceptance; record |

No Python, schema, endpoint, permission, dependency, state, pin or provider change; no server field is essential.
Optional later additive only: `multiclass_options.prerequisites[{classKey,abilities,mode,minimumScore}]`, inventory
`noteCodes`, if fully localized details are wanted.
**Shipping boundary.** Ship code-keyed leads (creator findings/blockers, inventory findings, progression blockers, multiclass), known
provenance labels and raw-id suppression. Not shipped: localized details, notes, `ref.quote`, homebrew/grant
labels, AC formula string, S6, S7; unavailable approved rule content stays deferred.

## 5. Acceptance (focused, chromium, one width)

1. Creator EN: no class + point-buy over budget → `no-class`/`point-buy-budget` rows show English lead + exact
   German detail without `lang`; DE unchanged single message; fix buttons work; finalize `name-missing` same.
2. Injected `{code:'x-custom', message:'Mein Text'}` and a code-less item render exact text once, no lead/`lang`.
3. Sheet EN, overlay ready: `armorClass` summary authored; `modifier.dex` shows pinned abbreviation; no visible
   `modifier.dex`/`armor.unarmored`; override shows "Manual:" + exact reason; overlay failure → German canonical
   with `lang="de"`; totals unchanged.
4. Progression EN: blocker lead + exact detail; ineligible multiclass keeps exact reason incl. minimum score;
   rules switch issues no non-GET request and keeps wizard state.
5. Inventory: `armor-strength` lead + exact detail with armor name and strength number intact.

## 6. Risks

- Medium: DE duplicate lead/detail → lead EN-only; test 1 asserts DE unchanged.
- Medium: table drift on new codes → literal fallback, no loss; Deploy lists checked codes.
- Medium: wrong provenance term → exact key/`source.id` only, unknown literal, totals untouched; test 3.
- Low: creator script dependency → pure functions, no attach/fetch; missing global → today's literal.
- Low: duplicate known-error tables (S3/S4) remain; consolidation post-v1.

## 7. Honest fallback limits

EN users still read German detail (counts, names, prerequisites) in findings, blockers, notes and multiclass
reasons; leads are generic. Homebrew/imported text never translated or tagged. HP method labels, AC formula and
feat/grant part labels stay literal. No claim that rule text is English.

## 8. Deploy handoff (Codex)

Base: the delivered commit after the `d98568115` S1–S4 release is live; separate small release. Regenerate
catalogs; syntax/lint; new browser file + creator findings, `test_srd_progression_browser`, inventory and FV01
sheet browser tests; `--prototype` gate. Review, commit, push, app-only deploy; live-check creator (EN/DE) and
Characters provenance/progression. Record deferred checks. FV01 stays partial (S6, S7, optional detail fields).

Coordinator clarifications: bound leaf/label updates only; preserve existing correction links, sorting and state. No message parsing or locale-triggered writes/rerenders. Code-less notes/formulas and specific details remain exact literal fallback. Missing context or malformed synthetic identity returns the existing literal, never an inferred replacement. Known synthetic source ids are presentation labels, not new authorities or mechanics. Prototype gate plus focused changed-flow tests; broad matrices remain deferred.
