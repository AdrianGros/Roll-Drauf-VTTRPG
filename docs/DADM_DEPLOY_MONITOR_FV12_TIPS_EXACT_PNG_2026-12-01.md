# FV12 brush tips and FV18 exact PNG export

Status: implementation and release gates green; live delivery pending. Whole FV12/FV18 remain open.

Apply: [brush tips](DADM_APPLY_FV12_BRUSH_TIPS_2026-11-30.md) and [exact PNG](DADM_APPLY_FV18_EXACT_RASTER_PNG_2026-11-30.md). Actual Claude implemented the bounded candidates; Codex reviewed, integrated and verified them.

Triangle and seeded six-vertex polygon tips, with 0–100 inward roughness, are available through the existing Maps brush controls. Each stroke uses one fixed seed; preview and bounded stamp caches remain deterministic. Brush and eraser retain separate volatile settings. The existing round/square/diamond zero-roughness masks, image brush, v1 document format, permissions and original artwork are preserved.

Raster snapshots now encode the standard 8-bit getImageData RGBA values as PNG with native streaming deflate, RGBA8 IHDR, sRGB intent, CRCs and bounded row groups. No native canvas encoding fallback can silently change saved pixels. The document change is limited to the encoding wrapper/import; snapshot ownership, cache, inflight and cleanup contracts remain intact. This is pixel-preserving serialization, with no generated artwork or generative use of Ducky assets.

## Verification

- Preserved brush/image/clip/gesture/history/resource/file regressions:16 passed,519.51s. Final modern plain browser gate:16 passed,735.93s, including14 feature/codec cases and2 existing async-save regressions. The async test gate now covers both native canvas and CompressionStream; all prior functions, assertions and deadlines remain unchanged, and the same two cases also pass the native-encoding control.
- Modern quick green:57 passed,13 approved known failures, lint green. The worker and modern candidate compare byte-identical across421 runtime files. All3902 prior DE/EN messages are unchanged; three labels bring the catalogs to3905.
- Default full green on frozen fingerprint `3ff8e52c2acf36ace6b0ada4a1bedabd9f16809643a2f7bae56d7b520febd9da`:1917 unit +435 PostgreSQL passed,55 unchanged approved failures,3 skips,74 Python files lint green; no new/healed failures. The full browser suite was not run; focused browser gates are separate. No selection, assertion, deadline or known-failure change was made.
- The original Firefox native-encoder document regression failed with101949 changed channels/max128 before this encoder. Exact PNG checks cover Chromium/Firefox, transparent alpha, brush/file/autosave equality and bounded4096px encoding. Timings and sizes are retained in the prior codec evidence; one measured Firefox land sample is about1.9% larger.

## Delivery boundary

Commit/push then overlay only nine reviewed runtime files on the verified live `df807a4bf`/`bcecad13b13e` image. Preserve the existing two Compose files and other service identities/start times. Take a readable PostgreSQL archive with no schema changes; keep a guarded rollback to the prior image.

Normal live entry: Dashboard ribbon → Maps → blank map → brush controls → triangle/polygon and roughness → Undo/Redo → File export/import → actual autosave reload/restore. Required roles: DM Chromium1440 DE/night and Player Firefox390 EN/paper, default accent. Live source/public hashes, screenshots, health and exact scoped QA cleanup must be recorded before delivery is complete.

[Proof directory](proofs/fv12-brush-tips-2026-12-01/) contains reviewed integration, browser/quick/full results, stage counts and the guarded release/QA scripts. The release excludes sheet, campaign approval, private declaration and map-recovery candidate code.

Residual scope: land fill, coastline waves, future format capabilities, the remaining FV18 stability/hardware checks and combined acceptance stay open. This slice does not change the7/18 closed packet count.
