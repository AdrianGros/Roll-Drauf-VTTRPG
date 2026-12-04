# FV05 prototype grids and native tile transforms

Status: **delivered and verified for v1,4 December2026**. Source `9c8b39eaf3abb676df3195e2ec825b8b76ef083b`, image `sha256:81ece6ddb8fe6f869a1137c90fd3e973ce54cb924cf1c6cce5f27a6e129c7d45`, pushed branch `fix/full-version-continue-20261129`, site https://vtt.roll-drauf.de. Accepted boundary: [Apply](DADM_APPLY_FV05_PROTOTYPE_GRIDS_2026-12-03.md). Permanent evidence; FV09 follows in owner packet order. Whole FV01–FV18 goal remains open.

## Delivered behavior

Normal dashboard → Maps / Kartenwerkstatt → New empty map size offers pixel dimensions or exact columns × rows × pixels per field. Defaults remain2400×1600; field mode creates a standard tile layer at the chosen8–256px grid. Validation precedes allocation and rejects fractions, out-of-range sides/counts and the existing three-raster area cap. Unsaved replacement Cancel preserves the current map. Existing maps retain their dimensions; numeric controls and the explicit occupied-layer/new-layer offer remain.

Native tile paint has transient quarter-turn/reflection controls in a full-width row. Selected native cells rotate/reflect in place, each as one Undo command. Moving, deleting, Undo/Redo, grouping, credits and image lookup preserve orientation and base asset identity. Rendering stretches an original image into its existing square cell, then applies the documented transform. No original artist bytes were edited, regenerated or supplied to AI image tools.

Only `tile-transform` is enabled: tile-layer `transforms:[col,row,t,…]`, t1–7 on occupied, unique cells. Palette/cell asset IDs are unchanged. JS/Python validators agree; undeclared fields are refused before decoding. Writers emit minimal v2 only while a nonzero transform exists; untransformed documents retain v1. The actual prior R0 app image refuses the new token without decoding or modifying its input. Older R0 rollback readers retain transformed files but need the newer reader to open them.

Implementation:12 runtime files covering sizing, app/UI/index, JS/Python validation/serialization, shared renderer, asset preload/credit consumers and28 DE/EN messages; catalog4197 sources. No dependencies, schema, auth, quota or storage-provider behavior changed. The actual Claude subscription CLI prepared an isolated file-only native candidate; coordinator verified exactly13 permitted paths, merged reviewed hunks over independent sizing and owns all checks/releases. Its original unverified handoff remains historical input.

## Verification

| Source / scope | Unit passed | PostgreSQL passed | Browser passed | Recorded baseline failures |
| --- | ---: | ---: | ---: | ---: |
| Main feature `f96211aeb` | 238 | 12 | 17 | 13 |
| Heading `99aaea116` | 94 | 9 | 2 | 13 |
| Phone controls `9c8b39eaf` | 59 | 9 | 4 | 0 selected |

Every release prototype gate is GREEN with no new failures or missing critical checks. The55-entry known-failure file remains unchanged (`e6e76ec8b5a6994f97a73935f507ee369d0a9badb4db6fa2b2344e44b4b3a960`); earlier failures were not cleared or relabeled passing. Broad suites remain deferred under the owner policy. JS syntax, changed Python bug-finding lint and catalog compile/check pass.

Shared fixtures cover accept/refuse parity, before-decode gates, minimal-version downgrade and legacy bytes. An independent four-colour2×2 geometry fixture checks all eight orientations and world-axis composition without artist content. Real editor journeys verify placement, selected transforms, Undo/Redo, deletion/movement with Undo, library save/reload, file save/reopen and PNG/ZIP crop equality with the editor composite. Existing occupied-grid and R0 held-draft recovery checks pass.

Final-source live journeys both pass: DM Chromium1440 DE/night and Player Firefox390 EN/paper enter from the normal dashboard, create50×70 fields at32px (1600×2240), paint/transform/Undo/Redo, save, reopen library and file, export matching PNG/ZIP pixels and credits, and delete their own QA project. Original IDs survive; no document overflow or page errors. A separate final phone check naturally clicks all four paint controls, resets to0 and writes no remote map. Desktop night and phone paper visuals were reviewed. Synthetic proper-role session cookies were used; no real OAuth exchange is claimed.

All407 shipped source files,15 main-release public assets and5 final-release public assets match their commits. The64 pinned rule sources,847 names,150 terms and6 species descriptions remain unchanged.

## Findings and retained red evidence

Two real UI defects were reproduced and fixed before closure: the generic stacking-order translator overwrote the new transform heading, and five shrinking controls in one nonwrapping row let the size dropdown intercept phone rotate/reset clicks. The translator now targets actual order rows; the new orientation group occupies its own full-width row. DE/EN heading and desktop/phone natural-click regressions pass without forced clicks or deadline changes.

Initial harness corrections remain recorded: keep Playwright alive until shared contexts close; share the module engine; target interior cell centres and assert canvas hits. First sizing functional calls passed despite teardown errors; the corrected lifecycle passes. The live PNG script originally read Pillow metadata before loading the final iTXt chunk. Loading the image proves embedded credits exactly match bundled CREDITS.txt; the metadata assertion remains required. Interrupted/incomplete runs are not claimed as passes.

Main evidence: [sizing/native/gates](proofs/fv05-prototype-grids-2026-12-03/), [heading](proofs/fv05-transform-heading-2026-12-04/), [final source/live/cleanup](proofs/fv05-paint-controls-2026-12-04/). Original red results and screenshots are retained.

## Deployment, cleanup and boundary

App-only overlays inherit the checked images and artwork. The same two Compose files remain; every other VTT service retains identity/start time. Final readable PostgreSQL backup547363bytes, archive listing verified, no tables added; restore was not exercised. Guarded rollback `/srv/migration/2026-12-04/fv05-paint-controls/9c8b39eaf/rollback.sh` is syntax-checked, unexecuted; prior image `sha256:f6a1c1216b4db5172822f9263d6bb3fd3b74fe262a30ea70cbf6de78a185abba` is retained.

Across the three live batches,4 QA projects were deleted through their owning UI, provider prefixes and usage verified empty, and6 QA users/characters/sessions plus12 inventory rows removed. All container/host credential manifests were removed. Final cleanup verifies0 project rows,0 provider objects and0 usage for both final QA accounts before account deletion. Real users, campaigns and other projects were not modified.

The unanswered snap-anchor/half-grid preference stays recorded. Existing tile-cell/stamp-intersection defaults and visible controls remain; no13/25-point scheme was invented. Exact pixel/scroll polish and broad browser/performance matrices follow v1. Atlas/table use the shared renderer/snapshot path; their complete permission/navigation journeys remain in FV13/FV18. This closes the retained independent FV05 prototype build and advances to FV09; codebase inventory/compression follows v1.
