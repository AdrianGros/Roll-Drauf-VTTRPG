# FV05 bounded Apply: numeric tile-grid sizes

Status: approved bounded Apply for the retained technical goal; implementation must use the
separate modern worker after its FV16 source-only trace finishes. The FV03 coordinator stays
frozen until its release gates end. Input: [FV05 source inventory](DADM_DISCOVER_FV05_GRID_TILE_ROTATION_2026-11-29.md),
base010a867ce and the existing live occupied-grid/new-layer contract. Retention: permanent.
This is one FV05 subscope; field-count/new-map sizing, snap anchors, occupied-content
transformation and native tile rotation remain separate work.

## Boundary and behavior

Expose numeric integer tile sizes8–256px in the tool panel and tile-layer properties, matching
the format's existing bounds. Keep the five convenient presets. Each preset selector shows
the actual active value: when a valid imported/current value has no preset, add one clearly
labelled current-value option rather than showing an empty selection. A linked numeric input
allows changing that value. Do not add249 preset options or alter native popup behavior.

The preset and numeric controls use the same commit path and stay synchronized after import,
selection, Undo/Redo and layer creation. Commit the numeric control on normal change/Enter;
do not mutate document content on each partially typed character. Invalid, blank, fractional,
nonfinite or out-of-range input is refused before tool/document/history changes and is visibly
explained; restore the effective value. Do not silently round or clamp70.5 to70. Use existing
error/status patterns and translated labels. Input width must fit both390/1440px panels.

When no tile target exists, a valid change updates only the transient tile-tool default,
matching the existing preset behavior. For an empty target, use the existing undoable
grid-size command. For an occupied target, preserve every existing cell, pixel position,
layer and history count; show the existing explicit new-layer offer at the requested size.
Both displayed controls and the ordinary tool default continue to show the effective size
of the retained target. Only accepting the offer creates a new empty layer at the requested
size, in one reversible command. Cancelling/ignoring an offer never changes occupied content.
Apply the same rule from the layer-properties entry. Preserve FV04 selected/hidden-layer
rules, count/budget guards and all FV06/FV07/FV08 behavior.

Keep map dimensions, grid origin, cell anchors, snapping and reference-grid visibility
unchanged. A size not dividing the map side keeps the current clipped partial edge cells.
Do not migrate old projects, rescale/translate tiles, introduce rotation or change the
rd-mapmaker version/cell triple format. This needs no schema/dependency/permission change,
new assets or artwork processing. The2×2 snap question is independent of numeric calibration.

## Interfaces and owned implementation

Owned application files: `vtt/static/mapmaker/index.html` (two numeric controls plus labels),
`vtt/static/mapmaker/js/ui.js` (shared commit/synchronization and current-value option), and
only the grid-size branch in `vtt/static/mapmaker/js/app.js` if needed to validate the
document-facing command before mutation. Preserve all other code. Reuse existing8–256 bounds
from `document.js`; do not add another document representation or alter the server validator.

New meaningful tests: `tests/test_fv05_numeric_grid_browser.py`. Use existing disposable/static
fixtures with the default approved accent; no source-string assertions, production/lane DB,
new dependency, art or broad assertion rewrites. Existing preset tests retain their controls
and invariants. Locale source additions and generated catalogs are coordinator-owned and
must preserve all current847 name/147 term display entries; Claude records new strings but
does not run generators or overwrite generated files. Worker handoff:
`docs/DADM_DEPLOY_FV05_NUMERIC_GRID_2026-11-29.md`.

## Verification and acceptance

1. Load a valid v1 document with40/70px tiles; both controls report the actual size and its
   existing tiles keep their coordinates and serialized triple data. Preset32 still works.
2. Apply70 to an empty tile layer from both entries; exactly one Undo step per actual size
   change, and Undo/Redo restore synchronized controls and original layer data.
3. Apply70 to an occupied32px layer from both entries; verify unchanged cells/history/size,
   effective-value controls, explicit new70px layer, Undo and no mutation of the old layer.
4. Reject blank,7,257,fractional and nonfinite/invalid values without state/history changes.
   Verify8/256 bounds, normal keyboard commit and no accidental extra layer or duplicate step.
5. Save/reload and file/library/server normalization retain the existing v1 shape; preserve
   the original affected tile/grid/reference/hidden-layer tests. Verify390/1440px, DE/EN,
   approved paper/night and no unintended page/canvas displacement.

Run focused browser/API checks, quick and default-base full gauntlet on the final fingerprint;
never weaken/skip/delete tests or expand known failures to get green. The current FV03 full
run is unrelated evidence and cannot authorize this later source state. After review and
commit/push, reconcile the actual live source/image, preserve it, back up, deploy the exact
related slice, verify normal signed-in Maps entry/controls/save/reload for intended roles,
record image/source/rollback and remove only scoped QA. Do not label an undeployed result done.

## Resolved risks and residual scope

Medium UI/parser mismatch is addressed by the shared strict integer boundary and current-value
option. Medium silent-movement risk stays addressed by the already delivered refusal and
explicit empty-layer path, tested from both entries. Medium format-loss risk is avoided by
making no format change. Invalid/transient input never becomes authoritative grid data.
The whole FV05 packet remains open for its independently designed remaining features.

Next: Claude implements only this contract in the assigned worker once source-only reading
there finishes; Codex owns test execution, modern-source integration and live delivery.
