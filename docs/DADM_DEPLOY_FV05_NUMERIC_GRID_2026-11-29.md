# FV05 Deploy (worker handoff): numeric tile-grid sizes

Status: **implemented, NOT run, NOT verified, NOT deployed.** Claude worker output for the
FV05 numeric-grid subscope only; Codex owns review, test execution, quick/full gauntlet on
the final modern source, locale/catalog generation, integration, push and live delivery.
Input: approved [Apply](DADM_APPLY_FV05_NUMERIC_GRID_2026-11-29.md), base `010a867ce`,
worktree `roll-drauf-vtt-fv05-discovery-20261129` (historical branch name). Nothing was
committed; no execution, git, network, database or production access was used. All existing
FV05/FV16 reports and untracked handoff/evidence files were left untouched.

## Implementation summary

- Both entries (tile-tool panel and tile-layer properties) now have a linked numeric field
  next to the unchanged five-preset select. Preset change, numeric `change` and Enter all go
  through one shared commit path (`UI.commitTileSize`); display sync for both entries is one
  function (`UI.syncTileSizeControls` → `UI.showTileSize`), called from `updateTargets`,
  `refreshLayers` and after every commit, so import, layer selection, Undo/Redo and layer
  creation keep select, number field and tool default in step.
- Strict parsing (`parseTileGridSize`, exported from `ui.js`): only a plain digit string whose
  value lies in `LIMITS.tileGrid` (reused from `document.js`, 8–256) is accepted. Blank, `7`,
  `257`, `0`, `70.5`, negative, exponent/nonfinite and badInput text are refused **before**
  any tool/document/history change; the field is restored to the effective value (never
  rounded or clamped) and the existing toast explains the bounds. The HTML `min`/`max`
  attributes are overwritten from `LIMITS.tileGrid` at bind time.
- Typing only edits the field (`input` sets a page-local `data-editing` flag and the field is
  not overwritten by refreshes meanwhile). Enter, `change` (blur/spinner keys) or blur commit
  once; a second event for the already effective value is a no-op (`data-committed`), so
  Enter + change/blur cannot add a duplicate Undo step or repeat a refusal/offer.
- Current-value option: when the effective size is not a preset (e.g. legacy 40/70 px), the
  select gets exactly one extra `<option data-current-size>` labelled `"{size} px (aktuell)"`,
  inserted in numeric order; it is removed again when the effective size is a preset. The
  five preset options, their IDs and `data-ui-key`s are unchanged. Native popups unchanged.
- Target rules (unchanged semantics, now shared by both inputs of each entry):
  no tile target → only the transient `tileOpts.size` changes (no history, no document);
  empty target → the existing undoable `setLayerProp(…, "gridSize")` command (one step);
  occupied target → existing refusal plus explicit new-layer offer at the requested size,
  cells/layer/history untouched; only the offer button creates a new empty layer (existing
  `newTileLayer`, one reversible command). Layer-properties entry follows the same rule.
- Fix for the stale default: **both** entries now set `tileOpts.size` to the **retained
  layer's** effective `grid.size` after a valid command, accepted or refused (previously a
  refused preset left e.g. 48 in `tileOpts`, and the layer entry never synced it, so a loaded
  40/70 px layer left the ordinary default at 32). Invalid numeric entry still returns before
  `commitTileSize` and changes nothing; with no active tile layer the layer entry still does
  nothing; the tool entry without a target still sets only the transient default. The offer
  button still uses the offer's own size, so existing offer tests keep their behavior.
- `app.js` `setLayerProp` grid-size branch: added a strict guard (integer within
  `LIMITS.tileGrid`, else `refreshLayers()` and `return false`) before any mutation, so the
  document-facing command itself can never store a transient/invalid size. No other app.js
  change. No document/serialization/server/schema change; v1 `grid.size` + cell triples and
  coordinates unchanged; no migration, snapping, 2×2, rotation, transform, palette/theme,
  map-dimension or provenance work. The pending 13-vs-25 snap clarification was not touched.

## Files changed

| File | Change |
|---|---|
| `vtt/static/mapmaker/index.html` | `#tileSizeNumber` field + `#tileSizeNumberLabel` after the tile-tool field row; `#layerGridNumberRow`/`#layerGridNumber` + `#layerGridNumberLabel` after `#layerGridRow` (hidden with it). Both `type=number min=8 max=256 step=1 inputmode=numeric`, class `mm-number` inside `mm-field` (existing CSS; no CSS edit). |
| `vtt/static/mapmaker/js/ui.js` | `parseTileGridSize`, `TILE_SIZE_ENTRIES`; preset handlers replaced by `bindTileSizeEntry("tool"/"layer")`; new `commitTileSizeNumber`, `commitTileSize`, `syncTileSizeControls`, `showTileSize`; `refreshLayers` toggles the numeric row and syncs; `updateTargets` syncs instead of setting `#tileSize` directly. |
| `vtt/static/mapmaker/js/app.js` | Strict bounds/integer guard at the start of the `gridSize` branch in `setLayerProp`. |
| `tests/test_fv05_numeric_grid_browser.py` | New browser tests (below), written, not run. |
| `docs/DADM_DEPLOY_FV05_NUMERIC_GRID_2026-11-29.md` | This handoff. |

No locale source, generated catalog, `document.js`, server, CSS, other test, artwork,
navigation, permission, dependency or register file was written by the Claude worker.

## Review rework 1 (bounded follow-up)

- Writes limited to `vtt/static/mapmaker/js/ui.js`, `tests/test_fv05_numeric_grid_browser.py`
  and this file. `app.js`, `index.html`, locale task, catalogs and every other file untouched.
- `ui.js` `commitTileSize('layer', size)`: after `setLayerProp(…, "gridSize", size)` on the
  active tile layer, `ed.tileOpts.size = layer.grid.size` (the retained size). No change to
  parsing, invalid-entry refusal, no-target/no-tile behavior, presets, offer, cells or history.
- New regression `test_refused_layer_entry_keeps_loaded_custom_size_as_default[40|70]`
  (expected to fail on the pre-rework source at the `new['grid'] == size` assertion, which
  would have given 32).
- Docstring/handoff wording corrected: the fixtures do display existing catalogue tiles and
  render blank maps; the precise claim is that no AI artwork is generated and no Ducky
  material or archives are used.
- Localization: **coordinator-reported**: Codex added the three entries in
  `tools/i18n/tasks/fv05-numeric-grid.json` and regenerated the three catalogs, and reports
  the existing 847 names/147 terms and all old UI translations as unchanged. The Claude
  worker did not run or verify that work and left those files exactly as they were.
- Still nothing executed: no syntax check, lint, pytest, browser, git or network.

## New user-visible literals (locale entries added by Codex, coordinator-reported)

| German source (exact) | Proposed English | Where |
|---|---|---|
| `Genaue Kachelgröße (px)` | `Exact tile size (px)` | Label of both numeric fields (`#tileSizeNumberLabel`, `#layerGridNumberLabel`); static HTML fallback text, set via `VTTUi` in `bindTileSizeEntry`, no `data-ui-key` (same pattern as `referenceGridLabel`). |
| `{size} px (aktuell)` | `{size} px (current)` | The single current-value option in `#tileSize` / `#layerGrid`. |
| `Kachelgröße muss eine ganze Zahl von {min} bis {max} px sein.` | `Tile size must be a whole number from {min} to {max} px.` | Toast on refused numeric input (`min`=8, `max`=256 from `LIMITS.tileGrid`). |

Reused existing literals: offer notice/button texts (`Belegte Kacheln behalten ihre Größe. …`,
`Neue Kachelebene mit {size} px`). The coordinator reports that Codex has added these three
entries and regenerated the catalogs, with the 847 names/147 terms preserved. The worker has
not verified this, and no i18n check or test has run in this packet.

## Proposed tests (written, NOT run)

`tests/test_fv05_numeric_grid_browser.py` — static preview server + disposable Chromium
contexts from `tests/test_mapmaker_browser.py` (fixtures registered by module import and
assignment, no F811 shadowing); synthetic projects come from the editor's own save and JSON
edit; the normal fixtures display existing catalogue tiles and render blank maps, but no AI
artwork is generated and no Ducky material or archives are used; no live/lane DB. Motivated by
`docs/proofs/fv05-numeric-grid-2026-11-29/before-ui-probe.json` (blank presets and no numeric
controls for a valid 40 px grid) — those assertions should fail on the base and pass here.

1. `test_loaded_non_preset_size_shows_actual_value_in_both_entries[40|70]` — load valid v1
   file; both selects show the size via one current option, five presets intact, numeric
   fields show the size; cells keep col/row; preset 32 on the occupied layer offers instead
   of moving; re-save keeps `grid == {"size": N}`, palette and cell triples byte-equal.
2. `test_empty_layer_numeric_and_preset_changes_are_single_undo_steps[tool|layer]` — typed
   70 + Enter (+1), Tab blur (no extra step), ArrowUp spinner → 71 (+1), preset 48 (+1),
   other entry synchronized, Undo/Redo restore layer data and both entries.
3. `test_occupied_layer_keeps_cells_and_only_the_offer_creates_a_layer[tool|layer]` — 70 on
   occupied 32 px layer: unchanged cells/history/size, both entries show 32, offer shows 70;
   ignoring changes nothing; offer → new empty 70 px layer, old layer equal; Undo/Redo.
4. `test_refused_occupied_change_leaves_no_stale_tool_default` — after refused 70/48,
   "+ Kachelebene" creates 32 px (fails on base for the preset path).
4b. `test_refused_layer_entry_keeps_loaded_custom_size_as_default[40|70]` (rework 1) — loaded
   occupied non-preset layer selected; layer-properties numeric 50 and preset 48 are both
   refused (cells, history and both entries unchanged, offer shows 50); the ordinary
   "+ Kachelebene" then creates an empty layer at the retained 40/70 px (one step, old layer
   equal, layer entry shows the size). Expected to fail before the rework (it would create 32).
5. `test_invalid_values_are_refused_before_any_change_and_bounds_are_accepted[tool|layer]` —
   keyboard-typed `''`, `7`, `257`, `0`, `70.5`, `-32`, `1e400` on an empty layer: layers,
   history and generation unchanged, controls restored to 32, toast mentions 256, no offer;
   then 8 and 256 accepted as one step each, no extra layer.
6. `test_numeric_size_without_target_changes_only_the_tool_default` — no tile layer: 40 is
   transient (no history/generation); first painted tile creates a 40 px layer at (16,16);
   Undo removes it and the tool default stays 40.
7. `test_saved_numeric_size_keeps_v1_shape_and_server_normalization` — saved v1 shape, server
   `normalize_document` keeps `{"size": 70}`, autosave restore after reload shows 70 in both.
8. `test_numeric_controls_fit_panels_and_keep_canvas_stable[390-de-paper|390-en-night|1440-en-paper|1440-de-night]`
   — `data-vtt-theme`, `data-vtt-accent=default`, `lang`; fields/selects inside their pane and
   viewport, canvas box unchanged by commits, no horizontal overflow, tool default carried
   into "+ Kachelebene", layer-entry commit.

Existing affected tests intentionally unchanged and expected to keep passing:
`tests/test_full_version_layers_browser.py::test_occupied_grid_cannot_silently_move_tiles`,
the tile section of `tests/test_mapmaker_browser.py` (48 px refusal/offer/save/reload),
reference-grid and stamp-grid tests.

## Acceptance checklist (Apply §Verification) — all unverified until Codex runs them

- [ ] 1 Legacy 40/70 px: actual size in both entries, coordinates/triples unchanged, preset 32 works (tests 1, 7).
- [ ] 2 70 on empty layer from both entries, one Undo step each, synchronized Undo/Redo (test 2).
- [ ] 3 70 on occupied 32 px layer from both entries, explicit new layer, Undo, old layer intact; same effective default after either entry (tests 3, 4, 4b).
- [ ] 4 Blank/7/257/fractional/nonfinite refused without change; 8/256; Enter; no duplicate step/extra layer (tests 2, 5).
- [ ] 5 Save/reload/server normalization v1 shape; 390/1440, DE/EN, paper/night, no displacement (tests 7, 8); existing tile/grid/reference/hidden-layer tests unchanged.
- [ ] Quick + full gauntlet on the final modern source (Codex).
- [ ] Locale source + generated catalogs for the three literals: done by Codex per the coordinator, not verified by the worker; i18n check not run.
- [ ] Commit, push, deploy, signed-in live Maps verification, rollback reference (Codex).

## Limitations and residual risks

- Nothing was executed: no syntax check, lint, pytest or browser run. Assertions depend on
  Chromium behaviors assumed but not observed here: keyboard ArrowUp on `type=number` fires
  `input` + `change`; typing `1e400` yields an empty/badInput value (refused either way);
  Playwright `keyboard.type` delivers `-`, `.` and `e` into a number field.
- Strictness choice inside the Apply: exponent notation such as `1e2` is refused even though
  it denotes 100; only plain digits count as a whole number. Leading zeros (`070`) are accepted.
- Refusal feedback is the existing toast (role=status, 3.2 s) plus restored value; there is no
  persistent inline error or `aria-invalid` because the notice paragraphs belong to the
  occupied-grid offer and CSS was out of scope. Reviewer may want a persistent message later.
- The tool-panel numeric field sits below the four-field row (full panel width) rather than
  inside it, to avoid squeezing the row at 390 px without a CSS change; this adds one static
  row of panel height (not interaction-dependent).
- The current-value option text (`… (aktuell)`) is longer than preset texts; select widths are
  governed by existing `.mm-field select` CSS (believed full-width); test 8 checks pane fit.
- Pre-existing dead check in `setLayerProp` (off-map cells after a size change, unreachable
  because occupied layers are refused first) was left untouched as out of scope.
- The layer entry still applies to a hidden active tile layer exactly as the preset did before
  (FV04 rules unchanged); the tool entry targets `targetLayer("tiles", {quiet: true})` as before.
- Locale entries/catalogs are coordinator-reported (Codex). English rendering of the three
  literals has not been observed in a browser.
- The rework assumes `setLayerProp` mutates the same layer object (same assumption the tool
  entry already makes when it reads `layer.grid.size` after the command); unobserved.
- No quota or access failure occurred in this session.

Next: Codex reviews the diff (including rework 1), runs the
focused tests above plus the affected existing tile tests, quick and full gauntlet on the final
modern source, then integrates, pushes, deploys and verifies live. Do not label this packet
done before that.


## Coordinator verification ·30 November

The exact archived numeric candidate is now on446f81909, preserving the delivered memo/auth
corrections and all later palette/width/seat/creator fixes. All8 code/test/task files match
the reviewed archive; all3899 previous UI messages and847names147terms64sourcepins remain.
Catalog --check verifies3902sources. JS syntax and changed-Python lint ratchet are green.
One final modern-source run passed20cases in299.86s (17new+3preserved tile/occupied/reference).
Focused quick green:57passed,13approved baseline failures. Default-base full green at30Nov
06:14:12UTC on frozen0867593541f89ecaacf4c4fb9dfa7464463d77cb13d8f8d9794f76af59bd81f9:
1915unitpass/43knownfail/3skip;435PGpass/12knownfail;57changedPythonfiles lintgreen, no new
or healed-known failures, known55list unchanged. This is not a fullbrowser-suite claim.
See proofs/fv05-numeric-grid-2026-11-29/release-gates.json. Commit/push, guarded image overlay
and4normal live Maps journeys follow; nothing is called delivered until those finish and
synthetic QA credentials/data are removed. Snap/rotation/map dimensions remain separate.
