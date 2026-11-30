# FV09 optional item properties Undo · verified Discover

Status: bounded Discover complete30Nov; retention permanent. Input: realClaude FV09 source
inventory R2, current source010a867ce plus numeric/description candidates in separate worker.
No application source was changed for discovery. The primary numeric source stays frozen.

Actual normal local browser input created one path without name and one label without font,
then added a name/font using the normal object inspector. Each edit added exactly one history
step. Ctrl+Z removed that step but left the new name/font attached. Both exact-before item
assertions failed as expected; no browser/CSP errors,2failed37.30s. Original item IDs, geometry
and all other fields stayed equal. Proofs: docs/proofs/fv09-optional-undo-2026-11-30/.
No production or lane database, credential, artwork processing or generated image was used.

Source cause: updateItem.set in app.js uses Object.assign from the previous full snapshot;
assigning a snapshot without the new key cannot delete it. The existing endpoint-join Undo
already deletes keys absent from its snapshot. Inspectors call liveEdit/commitEdit/updateItem
and actual paths/labels omit optional name/font on initial creation. This is a confirmed
existing editor behavior defect, independent of the numeric-grid branch. General optional
future fields would inherit it; full FV09 formats/geometry remain separate.

Severity high for fidelity of Undo, not a security/privacy finding. Next bounded Apply:
restore the complete prior item snapshot, including removal of newly added keys, while
preserving the existing live object identity, invalidation before/after, inspector refresh,
command count, deep snapshots and Undo/Redo. No schema/format/renderer/tool changes. The
full FV09 report's owner-question list is Discover advice; routine technical decisions stay
with coordinator within the owner's retained scope. Only genuinely ambiguous product choices
need a focused question. Do not turn all source unknowns into new owner approval gates.
