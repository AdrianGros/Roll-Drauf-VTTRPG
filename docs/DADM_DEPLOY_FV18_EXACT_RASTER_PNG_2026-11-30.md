# FV18 exact raster PNG serialization · Deploy handoff (worker candidate)

Phase: Deploy (implementation candidate). Task: FV18 exact raster PNG, the explicit dependency of
FV12 E05, per `docs/DADM_APPLY_FV18_EXACT_RASTER_PNG_2026-11-30.md` and its controlled Discover
`docs/DADM_DISCOVER_FV18_FIREFOX_RASTER_ROUNDTRIP_2026-11-30.md`. Worker: Claude, file tools only,
in `/home/admin/projects/roll-drauf-vtt-fv09-undo-20261130` on git base `446f81909` with the
numeric/species/Undo/tip candidates already present in the tree.
**Status: candidate source and test source only. Nothing was executed, linted, committed, pushed
or deployed. Nothing here is tested or delivered.** FV18 and FV12 both stay open. The E05 tests are
unchanged and still count as red until Codex runs them.

## Implementation summary

- New `vtt/static/mapmaker/js/raster-png.js` exports one function,
  `encodeRasterPng(canvas, { maxSide, maxPixels }) → Promise<Blob type "image/png">`.
  - **Input boundary.** It rejects before any pixel is read if the limits are missing or not
    positive integers (`TypeError "raster-png-limits"`). It also rejects if the canvas is
    missing, has a non-integral or zero side, or has a side or area above the limits passed in
    (`RangeError "raster-png-size"`). It defines no limit constants of its own.
  - **Readback.** The canvas is read with the default `getImageData` in row groups of
    `floor(1 MiB / (width·4))` rows, with a minimum of 1 row. That is at most 1 MiB of RGBA per
    group; at width 4096 it is 64 rows, so 256 groups. The helper rejects
    (`"raster-png-readback"`) unless the result is `Uint8ClampedArray` data of the expected
    length, and unless `ImageData.colorSpace` is `"srgb"` where the property exists. Each group
    is copied once into a buffer of `rows·(width·4+1)` bytes, with filter byte 0 (None) before
    each scanline. No full-map raw buffer is ever built.
  - **Compression.** Standard `CompressionStream("deflate")`, which uses the zlib envelope, not
    deflate-raw. It rejects with `"raster-png-compression"` if the API is missing. The producer
    runs `await writer.write(group)`, so at most one group is in flight, then
    `await writer.close()`. A separate consumer loop reads the compressed stream at the same
    time; without it, backpressure would stall the second write.
  - **Framing.** Output is signature, IHDR (width, height, 8, 6, 0, 0, 0), sRGB (intent 0), then
    one zlib datastream over consecutive IDAT chunks, then IEND. Lengths are big-endian.
    CRC-32 covers type plus data and uses a lookup table built the same way as in `zip.js`;
    `zip.js` and `credits.js` are not refactored. Compressed pieces are grouped into IDAT
    chunks of about 64 KiB (the first chunk that reaches 64 KiB closes it). The IDAT CRC is
    computed incrementally over the pieces, and the Blob is built from the parts without an
    extra concatenation copy. If there is no compressed output, it rejects with
    `"raster-png-stream"`, the same code used for a non-`Uint8Array` stream chunk.
  - **Failure safety.** When either side fails, `reader.cancel(error)` and
    `writer.abort(error)` run under `Promise.allSettled`. Cancelling the readable errors the
    writable and releases a write that is waiting on backpressure. Then both the producer and
    consumer promises are awaited under `allSettled`, and both locks are released in `finally`.
    Both sides have settled before the error is re-thrown, so `rasterBytesOf`'s `finally`
    cleanup can never race a late readback. Every promise created has a handler.
- `vtt/static/mapmaker/js/document.js`. Exactly two hunks, nothing else changed:
  1. Line 5: `import { encodeRasterPng } from "./raster-png.js";`
  2. Lines 576–584: the private `canvasToBlob(canvas)` is now `async`. It returns
     `encodeRasterPng(canvas, { maxSide: LIMITS.maxSide, maxPixels: LIMITS.rasterArea })` and
     turns every failure into `new Error(globalThis.VTTUi("PNG-Kodierung fehlgeschlagen"),
     { cause })`. There is no native `toBlob` fallback.

  `snapshotRaster`, `layerPngBytes`, `rasterBytesOf` (including its `finally` cleanup), the
  revision `encodeCache`, `serialize`, `materialize`, limits, format, custom-asset code and the
  renderer are byte-identical to the base. The other native `toBlob` users (whole-map
  `snapshot.js` and own-image `asset-dialogs.js`) are out of scope and unchanged. Every
  raster-layer save already goes through `serialize` or `layerPngBytes`: autosave,
  file/library, Atlas bridge and portable export.

Resource limits are unchanged. Per layer, the side is ≤ 4096 (`LIMITS.maxSide`). The area check
uses the existing `LIMITS.rasterArea`; any canvas that passes the side check is already below
it. Peak transient memory per layer is:
- the snapshot copy, which already existed;
- ≤ 1 MiB readback plus ≤ 1 MiB + rows of filtered data;
- one compressed chunk queued in the stream;
- the compressed parts plus the Blob copy, then `rasterBytesOf`'s `arrayBuffer` copy. The
  previous `toBlob` path also had the Blob plus `arrayBuffer` copies.

## Literals and catalogue

No new user-facing literal. The existing `PNG-Kodierung fehlgeschlagen` (`u_bef7ae165c29`, refs
`document.js`) is reused in the same `globalThis.VTTUi(...)` form. The helper's error messages
are machine codes, not UI text:
- `raster-png-limits`
- `raster-png-size`
- `raster-png-compression`
- `raster-png-context`
- `raster-png-readback`
- `raster-png-stream`

They match `scan-ui.cjs`'s non-human `^[a-z0-9_-]+$` filter, and users never see them. No
catalogue, inventory or known-list file was written. `raster-png.js` contains no URL, no
`innerHTML`, no `eval`/`new Function` and no `createObjectURL`, so it should pass the existing
`test_mapmaker_static.py` rules. That has not been run.

## Browser compatibility

`CompressionStream("deflate")` is Baseline since May 2023, as recorded in the Apply. From
memory, not re-checked in this run: Chromium 80, Firefox 113, Safari 16.4. `Error` `cause`
(Chromium 93, Firefox 91) is ignored by older engines without failing. Both installed
acceptance engines, Chromium headless shell and Firefox, are exercised by the new tests. No
dependency, provider, WASM, server request or approval flow was added.

## New test source: `tests/test_raster_png_browser.py` (not run)

The module uses the repository conventions:
- the `library_browser.site` fixture (testing Flask app, production CSP, disposable SQLite);
- a module-scoped `engines` launcher copied from E05;
- `library_browser.clean` (no page errors, no CSP violations).

Pixels are synthetic numeric RGBA only: modular ramps covering every alpha level, xorshift
noise, opaque ramps and empty canvases. No artwork or images are involved. Each test is
parametrized over `chromium` and `firefox`, giving 8 cases.

1. `test_exact_rgba_survives_save_and_native_decode` covers ten canvases: 64×64, 257×5, 3×700,
   1×1, opaque 300×200, transparent 256², 4096×1, 1×4096, 4096×129 (crosses two 1 MiB group
   boundaries) and noise 1031×300 (odd stride; its zlib stream is > 1 MiB). For each one:
   - The test checks that the source really has all 256 alpha levels and coloured low-alpha
     pixels.
   - It runs three save/open rounds: encode, decode through `materialize`, encode again.
   - Every PNG is checked independently in Python: chunk walk, big-endian lengths, CRC-32 per
     chunk, the IHDR/sRGB/IDAT…/IEND order, IHDR fields, one complete zlib datastream (header,
     Adler-32, `eof`, no trailing data), scanline count and valid filter types. Pillow then
     verifies the file, and its RGBA, mode, size and `srgb == 0` are checked.
   - Pillow's pixels must equal the browser's source `getImageData` bytes exactly.
   - The browser's own decode must equal the source exactly in every round.
   - Instrumented `getImageData` on the snapshot must show every readback ≤ 1 MiB, with the
     sum equal to exactly width·height·4.
   - Compressed bytes are never compared across engines, and no exact layout is required.
     The only layout check is that a zlib stream over 1 MiB is split over at least 2 IDAT
     chunks.
2. `test_size_and_limit_boundaries_reject_before_reading` checks inputs that must reject with
   zero pixel reads: a zero side, 4097 wide or tall, missing limits, a pixel limit one below the
   area, a fractional size, and no canvas. It checks that 4096×1, 1×4096 and an exact pixel
   limit are accepted. It also checks that `layerPngBytes` on a 4097-wide canvas rejects with
   the existing message.
3. `test_document_snapshot_cache_and_failure_behavior_is_kept` covers the document layer:
   - **In flight.** `layerPngBytes` is called, then pixels and revision are changed before it
     resolves. The first result decodes to the call-time pixels and the second to the new
     ones.
   - **Cache hit.** An unchanged revision returns the identical bytes object with zero
     readback.
   - **serialize.** A file-mode save and a binary-mode save are started with an edit in
     between. Each is imported through the real `validateDocument` + `materialize` and must
     match exactly. A later unchanged call is a cache hit.
   - **Server path.** The v1 file goes through server `normalize_document`, which must keep
     the PNG unchanged. Python CRC/zlib/Pillow checks must equal the call-time pixels.
   - **Failures.** Five cases are covered: CompressionStream missing, the compressor erroring
     on the second group, the compressor emitting non-bytes (consumer failure while the
     producer waits on backpressure), a readback throwing on the second group, and
     `serialize` with no CompressionStream. Each must reject with the existing message and
     leave its snapshot copy at 0×0.
   - **Recovery.** After the failures, a save of the new revision is exact. It is not the stale
     cached revision, and later calls and `serialize` hit the cache. No `unhandledrejection`
     events occur, and native `toBlob` is called 0 times.
4. `test_maximum_side_layers_measured_with_bounded_readback` measures four layers: an empty
   256² layer, an empty 4096² layer, 4096² soft/rough strokes from the shipped `StrokeEngine`
   (flat colours, texture 0), and a 4096² opaque fill with strokes and soft eraser strokes. For
   each it reports, through `record_property` and stdout (use `-s`):
   - exact-encoder ms and bytes;
   - native `toBlob` ms and bytes, as a size and latency comparison only;
   - decode ms, alpha statistics and readback count/max/total;
   - the user agent.

   It asserts exact striped decode equality, readback ≤ 1 MiB per group with the total equal
   to size²·4, partial alpha present where expected, and the Python PNG structure for outputs
   up to 16 MiB. **It asserts no time limit.**

The tests patch page prototypes (`getImageData`, `toBlob`, `CompressionStream`,
`document.createElement`) only inside their own probe and restore them in `finally`. Every test
uses a new browser context.

## Verification

**Not run** (no commands were allowed). Suggested order for Codex, per the Apply:
1. `python -m pytest tests/test_raster_png_browser.py -v -s`
2. The six E05 cases, unchanged: `tests/test_fv12_brush_tips_browser.py`
3. The preserved tests:
   - `tests/test_mapmaker_browser.py` (old document roundtrip, brush/image/clip/shortcut/budget)
   - `tests/test_mapmaker_library_browser.py`
   - `tests/test_fv09_optional_property_undo_browser.py`
   - `tests/test_c04_mapmaker_browser.py`
   - `tests/test_review_maps_browser.py`
   - `tests/test_feedback_b06_browser.py`
   - `tests/test_atlas_browser.py`
   - `tests/test_mapmaker_static.py`
4. `tools/gauntlet.py --quick`

Ruff has not been run on the new test file.

## Acceptance checklist

- [x] Owned files only: new `raster-png.js`, two `document.js` hunks, new test module, this
  handoff. The E05 tests, masks, snapshot/cache/revision code, custom assets, renderer, old
  tests, timeouts and known list are untouched.
- [x] PNG contract implemented as source: IHDR 8-bit RGBA, sRGB intent 0, split zlib IDAT, IEND,
  CRC, `CompressionStream("deflate")`, filter 0, ≤ 1 MiB readback groups, backpressure,
  cancel/abort/release on failure, existing failure message, no native fallback.
- [ ] New tests green in Chromium and Firefox. Not run.
- [ ] All six E05 cases green, unchanged. Not run; currently red per the Discover.
- [ ] Preserved mapmaker/library/Atlas tests and `--quick` gauntlet green. Not run.
- [ ] Measurements reviewed against native size and latency (filter-0 reopen criterion). Not run.
- [ ] Hunk-only integration over FV16, full gauntlet, commit/push, guarded app-only deploy, live
  DM/Player Maps→draw→Undo/Redo→file save/import/reload acceptance, hashes, rollback reference,
  synthetic QA cleanup. All of this is Codex-owned and still open.

## Residual risks and reopen points

- **Medium: the sRGB chunk under Firefox colour management.** Firefox colour-manages tagged
  images by default. If the transform from the sRGB chunk to the output profile is not an
  exact identity in headless Firefox, test 1 or 3 will fail on Firefox decode while the Python
  and Pillow checks pass. The chunk set the Discover's reference writer used is not recorded
  in this worktree; `docs/proofs/fv12-brush-tips-2026-11-30/` is absent here. In that case,
  reopen the Apply's sRGB-chunk clause and do not drop it silently.
- **Medium: filter-0 size and latency.** Native encoders use adaptive filters, so filter-0
  output may be larger for smooth soft-alpha paint. Test 4 records exact vs native bytes and
  ms per engine. The Apply requires reopening with a measured, bounded filter strategy if the
  regression is unacceptable. No budget was changed.
- **Low/medium: main-thread work.** Encoding and CRC run on the main thread, yielding
  between groups. In an accelerated Firefox canvas, per-group `getImageData` may be expensive.
  Measured by test 4; unknown until run.
- **Low:** peak transient memory is about 3× the compressed size per layer (parts, Blob,
  `arrayBuffer`). This is bounded by the existing limits, as described above.
- **Low:** cross-engine pixel identity is not claimed. Each engine keeps premultiplied canvas
  storage. The tests prove exact source↔PNG↔decode within each engine, and Pillow exactness
  for both.
- **Low:** the measurement probe uses the E05 `StrokeEngine` settings API from this same tree;
  a later brush API change would need the probe updated.
- **Low:** older engines in which `reader.releaseLock()` throws while reads are pending are not
  affected. Locks are released only after both sides have settled.

## Rollback

Restore the prior app image, or revert the two `document.js` hunks and delete `raster-png.js`.
The PNG format and stored project shape are unchanged, and newly saved layers stay readable by
the prior decoder. Rollback brings back the measured Firefox native-save rounding (recorded in
the Discover). Custom image bytes and hashes are not touched by this raster-only encoder.

## Next step

Codex runs the new tests, then E05 and the preserved tests, then `--quick`. On green, Codex
archives these hunks and merges only them onto the FV16 checkout. If Firefox decode is not
exact, or the filter-0 measurements show an unacceptable regression, reopen the Apply with the
measured evidence.
