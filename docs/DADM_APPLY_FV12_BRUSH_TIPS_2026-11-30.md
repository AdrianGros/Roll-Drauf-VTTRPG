# FV12 triangle/polygon tips and roughness · bounded Apply

Status: approved bounded Apply30November2026, permanent, within retained fullversion goal.
Input: FV12 terrain inventory and coordinator qualifications. This slice implements E05 only;
closed-outline fill and coast-following waves remain explicit separate FV12 work. No phase
claim extends to those absent features. No application source edit is made by this Apply.

## Contract

Extend existing manual brush tips with triangle and random polygon, plus bounded0–100percent
edge roughness. Keep round/square/diamond/image choices. Triangle is an upward equilateral
base contour. Random polygon is a simple six-vertex radial polygon with deterministic seeded
radius/phase variation, stable for one stroke; it must differ visibly from round even at0
extra roughness. For manual tips, nonzero roughness perturbs a bounded contour (at most32
samples/vertices, radial support never beyond the existing dab radius). Roughness0 on the
existing round/square/diamond branches must retain their exact prior mask behavior and cache
identity. Use seeded shape generation once per stroke, reused as radius changes with pressure;
no fresh jitter per dab. Preview uses a fixed seed, through the same mask engine. This is
ordinary raster brush code, never AI art generation, and reads no new artwork.

Existing softness feathers the chosen contour, opacity composites once per stroke, pressure
and spacing remain unchanged. Preserve texture/material/custom-color/clip behavior. Image
brush rendering and original colors stay byte-equivalent; roughness is disabled for image
tips and does not alter the image mask. Brush and eraser each have independent shape/roughness
state, defaultroughness0; no preferences, project fields or format/version/permission/schema
changes. Painted pixels already persist in v1 files, autosave, library, PNG/ZIP and snapshots.
The existing circular cursor remains the diameter/extent indicator; actual new contour is
shown by the shared brush preview. No claim of exact jagged cursor outline is made.

Keep the existing tip-cache bound and half-pixel radius quantization. Include every mask-affecting
setting/seed in new-tip cache identity; do not introduce unbounded geometry, canvases or a full
map-sized buffer. Preserve the old stroke/Undo budget preflight and hidden-layer refusal.
No new tool enum, shortcut, radial-palette layout, coastline parameter or renderer change.

## UI and ownership

Add two choices in existing brushShape and a linked roughness range/output in the brush panel,
with a clear label. Its control follows ed.brush (independent eraser state); disabled for image.
Defaults and tool switching remain synchronized, no partially committed pointer input changes.
Keep panel controls reachable at390/1440px in DE/EN paper/night with accentdefault.

ActualClaude worker /home/admin/projects/roll-drauf-vtt-fv09-undo-20261130, gitbase446f81909,
functional baseline now includes exact archived numeric+species+Undo candidates. Before hashes
are recorded in /srv/migration/2026-11-30/fv12-tips-worker-baseline/baseline.json (worker must
NOT open that privatearchive). Root later compares the modern delivered source with those
hashes before integration. Main production acceptance proceeds independently.

Owned app files: vtt/static/mapmaker/js/brush.js (bounded masks/stroke seed), ui.js (only tip
control/preview wiring), index.html (only tip options/control), app.js (only the two brush/eraser
default objects). Preserve numeric code, updateItem snapshot fix and all other branches exactly.
New test tests/test_fv12_brush_tips_browser.py; handoff docs/DADM_DEPLOY_FV12_BRUSH_TIPS_2026-11-30.md.
No other writes. New app-authored literals are recorded in handoff; Codex owns locale task and
catalog generation, preserving3902 prior UI messages and847names147terms6descriptions64pins.

## Verification and delivery

Use meaningful alpha/pixel and actual UI input assertions: old manual masks atzero roughness
remain equivalent, triangle/randompolygon have their stated support, deterministic same-seed
masks and different-seed polygon variation, roughness changes contour while bounded, no per-dab
shape flicker, opacity/softness/pressure/clip respected, independent eraser state, image-brush
pixels unchanged and no roughness effect. Draw through normal UI, Undo/Redo exactpixels andone
step, save/reload/file/server normalization keep new marks asraster pixels and no transient
settings in project. Cover both browsers, both widths/languages/defaultpalettes as appropriate.
Keep existing tip, brush, image, clip, modifier shortcut and budget assertions unchanged.
No source-string tests, lowered timeouts, skip, known-list expansion or invented test outcomes.

Codex runs targeted before/after, quick and fresh default-base full on final modern relevant
fingerprint before commit/push/release. Committed-source overlay on actual checked live image,
readable backup/no-schema, guarded app-only activation, normal intended DM/Player Maps→brush
choices→draw→Undo/Redo→save/reload, source/image/hash/health/rollback and scoped QA cleanup.
No candidate or undeployed code is called delivered. Fill/waves and fullFV12 remain open.

## File-only worker execution boundary

ReadAGENTS/CLAUDE/minimalDeploy and this Apply. Existing actualClaude subscription only, file
tools Read/Write/Edit/Grep/Glob; no commands/Bash/test/ruff/git/network/browser/DB/production/
credentials/privatearchives/art/images/nestedagents/API/extrausage/providerfallback. Codexowns
execution and integration. Limit work to namedfiles. Report uncertainty honestly, preserve
all existing tests, and finish implementation+testsource+handoff within65turncap.
