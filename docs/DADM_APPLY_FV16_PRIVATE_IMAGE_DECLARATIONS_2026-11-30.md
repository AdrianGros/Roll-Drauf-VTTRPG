# FV16 own-image declarations: private persistence foundation

Status: bounded Apply contract, accepted by coordinator for a file-only Deploy candidate
within the owner-authorized FV16 scope. No implementation or tests claimed. Permanent artifact. Input: FV16 retained scope,
owner AI-label plus existing-rights-confirmation decision, source-only image publication and
provenance consumer inventories29November. Current live numeric afc9047b2; the unrelated six
creator descriptions remain separately gated. No artwork is generated, opened or transformed.

## Boundary and target behavior

This slice captures and preserves an author's declarations for newly embedded own images.
It does not claim the full publication policy is enforced. Existing projects remain readable,
canonical PNG-byte IDs remain stable, and legacy omissions do not become evidence of human
origin or rights confirmation. Library/Atlas private document normalization must preserve new
fields. Required labels on publication, brush-raster provenance, metadata editing, stale
cross-document palette text and compact table credits require their separate retained contracts.

The owner's publication decision is already settled. No new content rights, anonymous public
asset scope, generated art or permission change is inferred from this technical slice.

## Optional document fields

An embedded own-image entry may carry these two independent optional fields:

| Field | Valid value | Meaning |
| --- | --- | --- |
| origin | exactly `human`, `ai` or `unknown` | Author-declared AI origin; `human` means the author declares no AI-generated content. It is not external verification |
| rightsConfirmed | strict boolean | An author statement that use of the image in their maps is permitted. `false` explicitly means not confirmed |

Presence is significant. If absent, omit on normalization/serialization so old normalized
objects retain their exact shape. Absent origin displays as unknown; absent rights displays
as not recorded. Do not infer origin from filename/source/license/PNG bytes, nor infer rights
from licence text. Present null, numbers, arrays, objects or unsupported strings are rejected;
Python bool validation must reject integers and the JS side must agree. Unknown extra metadata
keeps the existing normalization behavior. The format remains version1; all existing asset,
byte, pixel, count and text budgets remain unchanged. IDs continue SHA-256 of image bytes only.

Implement conditional preservation in client validateAssets and serialize (both data-URL and
binary modes), and server custom_assets. Materialize and project save must carry the fields
through their existing normalized-entry flow. Capture must remain synchronous with the rest
of serialize's snapshot, before asynchronous PNG encoding. Both fields are author statements
that can travel in editable files, never server-attested uploader identity or proof of rights.

## Capture and visible private management

Upload: keep the existing unchecked required rights confirmation and its wording. Add origin
select to the metadata section, default unknown. Choices describe declared no-AI, AI-generated,
and unknown origin without implying that unknown can later pass publication policy. New upload
entries record the selected origin and rightsConfirmed true only after that existing checkbox.
Reset both on every dialog open. Preserve existing crop/scale/color-key input and output pixels.

Pixel editor: its blank manual drawing starts origin human as an explicit editable declaration;
add the same required, initially unchecked rights confirmation before embedding. Reset on a new
editing session. Existing source/license defaults remain editable statements. This adds no
image generation/import capability or claim about real authorship. Empty-image errors and
pixel editor Undo/Redo continue to work before embedding.

The shared metadata reader may return origin; rights confirmation is read at the committing
dialog, not inferred in addCustomAsset. addCustomAsset accepts both optional fields and routes
them through the same validator. Imported legacy entries may still omit either field.

Identical PNG bytes retain the existing asset and all its existing metadata. Replace the
ambiguous duplicate toast with a clear authored statement that the existing attribution and
declarations were kept. Do not silently change another reference, invent an updated confirmation,
or introduce metadata editing in this slice. A duplicate with conflicting origin must be covered
behaviorally. FV10's later existing-image editing contract remains open.

The current-document own-image management list displays origin and whether rights confirmation
is recorded, using literal metadata and authored labels. It must read ed.doc.assets, not the
session palette cache. No claim is made that stale palette labels are fixed in this slice.
No new provenance assertions go into palette entries until that cache contract is handled.

## Credits and consumer limits

Add truthful declaration lines for referenced own images to existing customAssetCredits rows:
AI-generated / author declares no AI / origin unknown, and confirmed / not confirmed / not
recorded. Preserve source/license verbatim, escape through existing text-safe consumers and
label all declarations as author statements. Continue accompanying text plus PNG metadata;
metadata alone is not advertised as a durable visible publication label.

Normal private saves retain all embedded images; referenced-only portable exports retain only
currently referenced entries, as before. This slice does not pretend image-brush raster pixels
are now referenced: that proven loss requires its own raster-provenance contract before full
FV16 acceptance. Likewise it does not close the server enforcement, Atlas restore publication,
caller-supplied credits or table600-character visibility gaps. Full publication-policy release
must cover those paths; a client declaration is never the server enforcement boundary.

## Planned ownership and verification

Owned functions/modules: document.js validateAssets/serialize; mapmaker_document.py custom_assets;
asset-dialogs.js metadata/upload/pixel confirmation; app.js addCustomAsset only; ui.js current
own-image list only; credits.js customAssetCredits only. Use a disjoint i18n task, regenerate
catalogs preserving all prior messages and the rules overlay. No models/schema/auth/permissions,
renderer/brush engine/asset registry/catalog manifests/original artwork changes.

New meaningful client/server parity tests: each origin, true/false, each omitted combination,
strict invalid values, idempotent file/binary normalization, unchanged image identity/bytes,
unchanged old normal forms and limits. Existing exact old-document tests stay unchanged.
Browser journeys: required upload and pixel rights check; explicit AI/unknown/manual selections;
reset/reopen; duplicate conflicting metadata retained and explained; place a synthetic code-drawn
stamp; file save/import, autosave, ZIP project/credits, library and Atlas private bundle round
trips keep declarations, source/license and PNG pixels. Cover DE/EN and390/1440 with default
paper/night palettes, Chromium/Firefox, foreign project denial and no CSP/browser errors.
Do not use Ducky originals or generated art as fixtures. Preserve all existing assertions.
The two positive pixel-save flows in test_review_maps_browser.py must check the new required
pixel rights box before saving; this is the documented new input requirement, not permission
to remove pixel/export/Undo assertions or weaken negative cases.

Coordinator runs quick during work, focused before/after and a fresh completed default full on
final modern source before integration/push/deploy. No weakening or known-failure expansion.
Live acceptance through intended DM/Player Maps UI, synthetic owned projects, exact source/image
and public hashes, readable backup/no schema, guarded app-only activation, recoverable prior
image and scoped QA cleanup. Record this as private declaration persistence only; whole FV16
stays open. Rollback uses prior image; later optional fields remain readable by older normalizers
but would be dropped on editing, a documented reason to preserve backups until rollout settles.

Next: bounded file-only candidate in a fresh e5c3182cf worktree, followed by coordinator review
and actual execution. Later integration must apply only named hunks, preserving newer Undo/tip
changes to app.js/ui.js; never copy those entire older worker files.
Publication/restore server enforcement and raster provenance follow in separate Apply work.

## Coordinator rework addendum: unique upload field ID

Confirmed by unchanged new browser capture assertion: legacy upload canvas and dynamically
created source/author input both use ownUploadSource, so strict field targeting fails. The old
CSS also gives the text input the canvas crosshair/touch-action rule. Within this existing upload
workflow, rename only the canvas to ownUploadCanvas and change only its paired mapmaker.css
selector. Keep metadata input ownUploadSource and all assertions unchanged. No other consumers
reference the canvas ID; source code retains its object reference and pointer handlers. This
adds mapmaker.css single-selector ownership. Codex applies this two-line source correction, then
reruns all14 focused browser cases on frozen corrected source. The original multi-case red run
was stopped after a standalone same-source case confirmed the shared cause; no partial run is
a green gate. No test/assertion/timeout/known-failure change.
