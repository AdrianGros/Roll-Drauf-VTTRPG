# FV18 exact raster PNG serialization

Status: completed bounded Apply, coordinator accepted for a candidate within the retained
FV18 consistency scope. No implementation or tests run under this Apply yet. Permanent artifact.
Input: controlled Firefox raster-roundtrip Discover and its numeric/reference PNG evidence.
This is an explicit dependency of FV12 E05 exact persistence acceptance, not a renderer change.
Species descriptions remain separately frozen/gated; do not touch their coordinator source.

## Contract and boundary

Raster project PNGs encode the immutable snapshot's exact standard8-bit sRGB getImageData
RGBA values. This avoids the evidenced native Firefox encoder's one-unit straight-alpha
rounding, which is amplified on decode. Canvas copies, ImageBitmap options, DOMImage decode,
dataURL encoding, OffscreenCanvas and a willReadFrequently copy did not eliminate it. The
independent reference PNG encoder gave exact native decode in Firefox. Retain exact E05
assertions; do not change their stroke, colors, timeout, expected pixels or scene oracle.

Add one small `vtt/static/mapmaker/js/raster-png.js` helper exporting an async PNG encoder for
an immutable canvas snapshot. document.js imports it and its private canvasToBlob wrapper
uses it. Keep snapshotRaster, revision cache, call-time snapshot capture, rasterBytesOf finally
cleanup and all other code unchanged. No browser decoder, renderer, image upload/pixel editor,
whole-map PNG export, custom asset bytes/IDs, format version, permissions, schema or artwork
changes. This is ordinary pixel encoding, no AI generation or generative use of any artwork.

Output is valid non-interlaced PNG: signature, IHDR8-bit RGBA/colorType6, an sRGB intent0 chunk,
one zlib datastream split over IDAT chunks, IEND, correct unsigned CRC32/type+data and big-endian
lengths. No new PNG decoder, server request, WASM/library/download or third-party dependency.
Use standard CompressionStream('deflate'), not deflate-raw, for the zlib envelope. A small
lookup-table CRC follows the existing zip.js/credits.js convention without refactoring them.

Read the snapshot in bounded row groups (uncompressed RGBA readback <=1MiB per group, plus
one scanline-filter byte each row). Filter0/None is a deliberate simple baseline: same pixels,
bounded work; compression/size must be measured on actual supported map patterns. Never build
a second full-map raw RGBA buffer. Read/compress with proper stream backpressure and concurrent
consumption, then frame compressed chunks. Release stream readers/writers on success/failure;
no unhandled rejected promises or deadlocked writer waiting on an unread stream. Blob/image
memory remains bounded by existing map limits plus compressed output and the bounded row data.

Require a valid nonzero integral canvas size and existing raster-side/pixel limits at the
public helper boundary. The normal application already supplies validated canvases. No increase
to accepted resource limits. Unsupported compression/readback failure rejects through existing
PNG-Kodierung fehlgeschlagen handling; do not silently choose the known-lossy native fallback.
CompressionStream is supported in both installed acceptance engines and is documented Baseline
May2023. Record browser compatibility; add no provider or dependency approval flow.

## Verification

New behavior tests use synthetic numeric pixels only, independent Python Pillow/zlib/CRC parsing
and actual browser native decode. Cover alpha0..255, varied RGB, opaque/transparent/non-square
canvases, row/chunk boundaries, exact source RGBA vs encoded PNG, valid chunks/CRC/dimensions,
Chrome/Firefox native decode equality, deterministic pixels after repeated roundtrips. Do not
compare compressed bytes across engines or require exact compression layout.

Preserve existing document snapshot/cache/in-flight behavior: begin serialize/layerPngBytes,
change source pixels+revision before async encoding resolves, prove the first result retained
its call-time snapshot and the next save reflects the new revision. Unchanged cache hits reuse
valid bytes; serialization errors do not poison later saves or leak the immutable snapshot.
Keep v1 binary/file/library/Atlas contracts and every current assertion intact.

Measure a maximum4096-side synthetic layer, ordinary empty layers and representative existing
map patterns: elapsed time and output size are evidence, not arbitrary new flaky timeouts.
Instrument readback group size as a meaningful resource-bound assertion; full raw map buffers
are forbidden. If filter0 causes an actual unacceptable file-size or latency regression, reopen
Apply and measure a bounded filter strategy before implementation; do not silently change budgets.

Run the new tests, all six E05 browser cases unchanged (still red until proven), preserved
brush/image/clip/shortcut/budget and old document roundtrip tests; then candidate quick. Archive
exact owned file/hunks with review. Fresh modern quick/default-full after guarded integration,
commit/push, guarded app-only live delivery and normal DM/Player Maps->draw->Undo/Redo->file
save/import/reload acceptance. Exact image/source/public hashes, backup/no-schema, rollback
and synthetic QA cleanup are required. Whole FV18 and FV12 stay open.

## Ownership and rollout

Worker `/home/admin/projects/roll-drauf-vtt-fv09-undo-20261130` has numeric/species/Undo/tips
candidates; no other writer currently owns its document.js. Own only new raster-png.js,
document.js import+canvasToBlob wrapper, new tests/test_raster_png_browser.py and the exact
Deploy handoff. Do not edit E05 tests or any other source. Coordinator owns execution and
later applies only these hunks; FV16 separately owns validation/serialization metadata in a
fresh checkout and must not be overwritten by a complete older document.js.

Rollback restores the prior app image. PNG format and stored project shape are unchanged;
newly encoded layers remain readable by the prior decoder. Rollback reintroduces the measured
native save rounding, which is recorded rather than hidden. Old custom image byte hashes are
not touched by this raster-only encoder.

Sources: [PNG specification](https://www.w3.org/TR/png/) (RGBA chunks/zlib/CRC),
[CompressionStream constructor](https://developer.mozilla.org/en-US/docs/Web/API/CompressionStream/CompressionStream)
(deflate is zlib and current browser availability). Source observations and proof limits remain
in the controlled Discover, not inferred from those specifications.
