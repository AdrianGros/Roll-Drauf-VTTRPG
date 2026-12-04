# FV05 B native tile transforms: Deploy candidate (UNVERIFIED), 2026-12-03

Status: **candidate only. Nothing has been run, and FV05 has not been delivered.** Claude wrote this in the isolated scratch snapshot (baseline `31da21ab0`, R0 and numeric grids present) using only the file tools Read/Write/Edit/Grep/Glob. No tests, lint, browser, git, network or DB were used. The authority is `DADM_APPLY_FV05_PROTOTYPE_GRIDS_2026-12-03.md` §B; the supporting detail is draft §5.1. Codex merges the reviewed hunks after A, runs every check and owns commit/deploy.

## Changed paths (hunks only; no whole-file replacement)
- `vtt/mapmaker_document.py`:
  - `CAPABILITIES = {"tile-transform": (("tiles","transforms"),)}` (still a `MappingProxyType`).
  - `PROBE_SCOPES` gains `tiles`.
  - New `_tile_layers` scan container.
  - New `_tile_transforms` validator.
  - Tile branch emits `transforms` only when the list is non-empty.
  - Minimal-version rewrite at the end: v2 + `requires:["tile-transform"]` only when a transform is emitted, with key order `format, version, requires, …`.
- `vtt/static/mapmaker/js/document.js`:
  - Same registry and scope changes.
  - Tile-layer scan in `scanGatedKeys`, which now **always** runs; it returns early when there are no undeclared rows.
  - New helpers: `TILE_TRANSFORM`, `tileRef`, `tileValue`, `tileAsset`, `composeTileTransform`.
  - `validateTiles` parses `transforms` into `asset#t` runtime values.
  - `referencedAssetIds` uses the base asset.
  - `plainTiles` writes the palette from base ids and adds `transforms` row-major.
  - `serialize` writes the minimal version.
- `render.js`:
  - New `drawTileImage` with exact integer matrices. It stretches the image to the cell, mirrors when `t&4`, then turns clockwise `t&3` times about the cell centre. `t=0` keeps the old `drawImage` call.
  - `drawTiles` resolves `tileRef`.
- `app.js`:
  - Imports.
  - `tileOpts.turn` (transient, 0).
  - The preview uses `drawTileImage`.
  - `chooseTile` returns `tileValue(asset, turn)`.
  - New `setTileTurn` and `transformSelectedTiles` (one history command, fixed keys).
  - `summary()`: tiles return the base `asset` plus `turn` only when nonzero, and a new top-level `tileTurn`.
- `ui.js`:
  - `tileAsset` import.
  - `syncTileTurn`.
  - Paint-orientation bindings in `bindTiles`.
  - Selected-tile buttons, shown in `refreshInspector` only when tiles are selected.
  - `objectRows` and the layer filter group by base asset.
- `index.html`: `#tileTurnField` in the tile tool panel and `#groupTileTransform` in `#groupInspector`. Both use existing classes; there are no CSS changes.
- `stamps.js` (`ensureDocumentImages`) and `credits.js` (`creditsForDocument`): use the base asset.
- New files:
  - `tools/i18n/tasks/fv05-native-tile-transform.json`: 10 entries, source → {de,en}, placeholders `{degrees}` and `{name}` matched. **Codex must check that this matches the real task schema and is disjoint from the catalog**; the snapshot has no example task file.
  - `tests/fixtures/fv05-tile-transform-cases.json`
  - `tests/test_fv05_tile_transform.py`
  - `tests/test_fv05_tile_transform_browser.py`

Unchanged:
- calibration, `newMap`/`newEmpty`/chooser, `starter.js`, numeric-grid commit paths, CSS, auth, storage, `selection.js`, `landmass-dialog.js` (writes t=0), history/eraser and Undo copies (opaque);
- existing error codes and messages, caps, R0 draft hold.

## Invariants to review
1. The wire format keeps `palette`/`cells` with the original ids. `transforms` holds triples with t 1..7, on occupied cells only, unique, length ≤ 3 × occupied cells, written row-major.
2. `transforms` present (even empty or null) without the token declared → `capability_inconsistent`, raised by the scan **before any decode**. Under a declared token, a malformed list → reason `invalid` (new message "ungültige Kacheldrehungen"). A declared but unused token → v1 output, byte-identical to legacy.
3. An R0 image (empty registry) refuses a transformed document by token name before decode. It does not strip anything.
4. World composition: cw `r+1`; flipH `r=-r, f^=1`; flipV `r=2-r, f^=1` (all mod 4).

## Intentional existing-test expectation changes (READ ONLY here, for Codex to apply)
- `tests/test_map_format_compat_server.py::test_production_registry_is_empty_immutable_and_matches_the_snapshot` and `tests/test_map_format_compat_browser.py` (assert `CAPABILITIES == {}`): the snapshot `tests/fixtures/map_format/capabilities.json` must become `{"tile-transform": [["tiles","transforms"]]}`. The server assertion compares a dict of tuples against JSON lists, so it needs an explicit conversion.
- The compat test docstrings and comments say "production … emit only version 1". That remains true for those fixtures.
- Not in the snapshot, so not checked: `compat_cases.json` and `legacy/assigned-base.json`. Re-grep them for any tile layer carrying a `transforms` key, or a case that uses `tile-transform` as the unknown token.

## Checks Codex must run (prototype gate plus these)
- `pytest tests/test_fv05_tile_transform.py tests/test_map_format_compat_server.py tests/test_mapmaker_library.py`
- `pytest tests/test_fv05_tile_transform_browser.py tests/test_map_format_compat_browser.py tests/test_mapmaker_library_browser.py` and the related mapmaker browser/snapshot tests.
- Catalog compile and placeholder parity for the new task; JS syntax/lint on the edited modules.
- Live acceptance on vtt.roll-drauf.de by the intended DM/editor user:
  1. Tile tool: ↻/⇋/⇵/0°, then paint.
  2. Select a cell, then rotate/flip it.
  3. Undo/Redo.
  4. Library save/reload, file save/open, PNG/ZIP export.

## Fixture and test premises (unverified)
- Fixtures:
  - `builtin:compass` and `builtin:pin` exist in the server's `known_assets()`. The browser test passes them as known ids.
  - The fixture map is 256×256 with grid 32, giving 8×8 cells.
  - The poison asset only proves that no decode happened.
- Browser test imports:
  - `tests.test_mapmaker_browser.preview_origin` and `test_mapmaker_browser.browser`; these import styles are copied from the existing tests.
  - It also reuses `site`, `summary`, `save` and `clean` from `test_mapmaker_library_browser.py`.
- Journey test:
  - Assumes `#newEmpty` creates a map without a tile layer, so the first tile creates one and makes it active. It also assumes `#tilePalette .mm-tile-btn` loads, and that `#undoVisible`/`#redoVisible` are visible at 1440 px.
  - Uses whatever catalog tile is first. It reads ids and pixels only through `summary()` and `sampleRegion`; the test itself opens no art files.
- Geometry test: uses a generated 2×2 canvas, with an independent mirror/turn reference.

## Residual gaps and risks
- Not covered by an automated test here: file open/save, draft restore, PNG/ZIP and thumbnail/table/Atlas parity, the R0-image hold path in a real browser, and the selection-move value carry. All of these use the shared `drawTiles` or opaque copies; Codex should cover at least file and PNG in the focused browser run.
- `endpoints/mapmaker.py`, `atlas.py` and the table code are not in the snapshot. Re-grep them for `version == 1` assumptions or cell readers.
- The credits wording still says "Spiegelung" and does not mention rotation (an open Apply wording point; the text is unchanged).
- "Tile as symbol" does not carry the paint orientation.
- The snap-anchor question (13 vs 25 points) is untouched.
- Rollback: below this release, transformed documents become explicitly unreadable on R0 (they are refused, not lost). Keep the prior image recoverable.
