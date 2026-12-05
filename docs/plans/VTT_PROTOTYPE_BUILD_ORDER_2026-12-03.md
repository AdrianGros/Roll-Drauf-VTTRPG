# V1 prototype: build and ship in packet order

Owner direction, 3 December 2026: work from low index to high index. Reuse completed work and existing candidates; ship coherent features, then advance. Keep the prototype gate and relevant role/data checks. Broad testing, inventory, code compression and optimization follow v1.

**Current:** 10/18 closed for v1 (nine delivered, FV17 owner-closed). FV01, FV03 and FV05 are delivered and verified; current source `6f1ba8355`. FV09 is active: path styles and per-node controls are delivered; label layout is next. Packet counts do not estimate weighted engineering completion.

| Paket | State | Build / ship now | Prototype exit |
| --- | --- | --- | --- |
| FV01 | Delivered for prototype | No new build. Creator, sheet, inventory, level-up/manage, readable diagnostics, available canonical labels and anonymous-reader language/settings are shipped, including the long-name viewport fix. Recorded literal fallbacks remain explicit. | Create → open sheet → inventory → level up/manage → share; the selected rules language works, user text/IDs/choices stay intact, and reload preserves the character. |
| FV02 | Delivered | No new build. Keep guided/full-form creation and the existing approved backgrounds. | Reuse delivery evidence; check mode/background behavior when FV01 changes those flows. |
| FV03 | Delivered for prototype | No retained v1 build. Phone navigation/groups/account/settings fit; editor controls stay above the canvas, user headings wrap, document styles follow the palette, and normal history works. Unreproduced sightings and broad polish stay recorded. | Normal navigation through the affected pages works on a phone and desktop, with one header, reachable controls and stable history. |
| FV04 | Delivered | No new build. Keep layer targeting, filtering, visibility and the safe occupied-grid/new-layer behavior. | Reuse delivery evidence; retain Undo and selected-layer behavior in later map work. |
| FV05 | Delivered for prototype | No retained independent v1 build. Field-count/pixel sizing and native tile rotation/flip are shipped; existing snap defaults stay until the recorded anchor/half-grid preference is settled. | Calibrate → place/rotate/flip → Undo/Redo → save/reload/export; old maps retain their appearance. |
| FV06 | Delivered | No new build. Keep reusable colors, opacity/size/material controls and the temporary quick palette. | Existing controls still work during FV12 integration. |
| FV07 | Delivered | No new build. Keep the object list, label preview and rotation presets. | List/map selection and Undo still agree when later path/text work lands. |
| FV08 | Delivered | No new build. Keep freehand/click-node modes and explicit drawing/editing controls. | New paths can be edited, undone and reloaded during FV09 acceptance. |
| FV09 | Partial delivery | Delivered styles/presets/dashes/colors and per-node corners/curves/hardness. Build label spacing/arcs, river-to-sea treatment and explicit place relations. Keep the delivered Undo fix. | Draw/edit a styled linked path and curved label → Undo → save/reload → PNG/ZIP/library/Atlas/table appearance agrees. |
| FV10 | Build | Finish discoverable own-image upload/crop/pixel tools, edit/replace revisions and bounded tileset-package import/export. Keep provenance and private document/cache ownership. | Import package/image → edit/place → Undo → save/reopen/export; unrelated references and another user’s private images remain protected. |
| FV11 | Build | Ship tile/stamp filter parity with honest unknowns, personal named sets and hide/unhide for catalog assets. Use confirmed per-user local storage, including Atlas, without changing map IDs or resolvers. | Find/filter assets → create/use a set → hide/unhide → reload under the same account; another account’s choices do not appear. Saved maps and credits are unchanged. |
| FV12 | Build | Ship active-layer outline fill from the existing candidate, then coastline waves. Keep delivered triangle/polygon tips and roughness. | Fill a closed outline / add waves → Undo/Redo → save/reload/export, preserving sea, other layers and saved pixels. |
| FV13 | Build | Connect Atlas/worlds, campaign maps and map places through the existing editor; support several campaigns using one world with explicit sharing/read/edit authority. | Link a world/map/place to the intended campaigns and navigate it as authorized DM/Player/Reader; private sources and DM geometry remain private. |
| FV14 | Build | Finish approval API and DM controls, campaign-aware creator/level-up choices, enforcement, assignment/revocation handling and the existing migration/collector foundations. | DM approves a published revision → eligible player can use it in that campaign; unapproved/private/wrong-revision choices are refused and existing-character rules are clear. |
| FV15 | Delivered | No new feature. Keep the quota-request → authorized approval workflow. Fix a confirmed capacity/counting blocker if the normal flow exposes one. | Request → approve → use the resulting capacity; a request cannot grant itself quota. |
| FV16 | Build | Finish provenance/rights round trips and credits; enforce the existing required AI label plus rights confirmation on actual publication/share routes. Use approved original assets only. | Private editing/import/export preserves declarations; publication visibly labels AI and refuses missing rights confirmation. |
| FV17 | Closed by owner | Nothing to build. The unidentified old 0% report was explicitly disregarded. | Preserve the owner closure; do not reinterpret a different control as the report. |
| FV18 | Prototype acceptance | Run a small set of complete creator/character/campaign and map/Atlas/share journeys using intended roles; fix reproduced blockers, verify the prototype gate, deploy and keep rollback/cleanup evidence. | Every retained functional packet is delivered or has its existing explicit disposition, and the main DM/Player workflows work on the prototype site. |

## Completed FV01/FV03/FV05; next FV09

1. **Delivered 3 December:** coherent sheet/inventory/progression/preview/manage language and the pointer-focus correction on `70830c612`.
2. **FV01 prototype complete:** code-keyed diagnostics, readable provenance, shared-reader language/settings and source-backed weapon terms on `1a5e00e99`, with long-name reader wrapping on `f78b866d5`. Final normal DM1440/night and Player390/paper owner/anonymous journeys passed; both themes visually checked; QA data and credentials removed. See `docs/DADM_DEPLOY_MONITOR_FV01_LANGUAGE_COMPLETION_2026-12-03.md` for limits and evidence.
3. **FV03 prototype complete:** main navigation/layout source `157d70147`, shared document styles `c18aa081b`, night Atlas action `31da21ab0`. Local populated chat/Atlas/editor journeys and normal live DM/Player navigation, Atlas save/reload/delete, native selection and history pass. Both themes visually checked; all QA removed. See `docs/DADM_APPLY_DEPLOY_FV03_PROTOTYPE_NAV_2026-12-03.md`.
4. **FV05 prototype complete,4 December:** field-count/pixel new-map sizing and native tile-cell rotation/flip on `9c8b39eaf`. Format/geometry, Undo, file/library and PNG/ZIP checks pass; final normal DM/Player journeys and all four natural phone controls pass. Two confirmed heading/layout defects were corrected; QA projects/provider files/accounts/credentials removed. See `docs/DADM_DEPLOY_MONITOR_FV05_PROTOTYPE_GRIDS_2026-12-04.md`.
5. **FV09 S1 delivered:** presets/materials/dashes/colors on `6186ea730`; exact legacy rendering, optional-field Undo, format gates and normal DM/Player file/library/PNG/ZIP acceptance pass. QA fully cleaned. Node controls are also delivered on `6f1ba8355`: both-engine/role node edit, metadata-preserving drags/joins, Undo and draft/file/library/exports pass, QA cleaned. Label spacing/arcs are next; river treatment and relations remain. See `docs/DADM_DEPLOY_MONITOR_FV09_PATH_NODES_2026-12-05.md`. See `docs/DADM_DEPLOY_MONITOR_FV09_PATH_STYLES_2026-12-04.md`. Whole FV09 remains open.

Exact scroll offsets, subtle pixel precision, exhaustive browser/theme/width matrices and general refactoring are post-v1 polish. Normal controls, chosen values, saved data and access rules must work now. Existing strict tests remain in the repository; deferred cases are not reported as passed.

## Inputs and limits

- FV05’s snap-anchor/half-grid question remains open. Preserve current defaults until settled; independent transforms/calibration can be built. This does not block FV01.
- FV11’s clipped tree cannot be claimed fixed without an asset ID/context. Unknown catalog traits remain explicitly unknown; no invented tagging or generated artwork.
- FV16 uses the existing owner decision: AI publication requires a label and rights confirmation. Identify and cover actual publication routes in that packet; no new publishing platform is implied.
- Unavailable rules content remains deferred. No generative use of Ducky originals.

## After v1

Inventory features/entry points, source, dependencies, jobs, schema/storage, assets, tests and known limitations. Consolidate duplicates, remove proven dead/superseded paths, simplify and optimize measured bottlenecks. Run broad hardening then; do not turn it back into a prerequisite for each prototype feature.
