# FV12 brush tips and FV18 exact PNG export

Status: bounded slice committed, pushed, deployed and live verified1December2026. Whole FV12/FV18 remain open.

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

## Live delivery and Monitor

Source `4f930b41630538657a98b2670f532cbe4e7ffc65`, pushed branch `fix/full-version-continue-20261129`.
Image `roll-drauf-vtt-app:fv12-tips-exact-png-20261201-4f930b416`, identity
`sha256:01e39729bb39612d0de5664815fe60ee50f77dc47b78f65da166c38108adc3c6`, started08:52:49UTC.
The nine-file overlay inherits the checked prior image and original artwork unchanged.

Two normal live journeys pass: DM Chromium1440 DE/night and Player Firefox390 EN/paper,
default accent, using Dashboard ribbon → Maps. Both new tips draw; three Undo/Redo cycles
per tip preserve exact pixels/history, brush/eraser settings stay independent, v1 file
export/import and actual autosave reload/restore preserve exact pixels, and volatile tip
settings are absent from files and reset to round/0 on reload. Auth200,0pageerrors; no
response overrides, hidden entry or production app-state mutation. Four control/restore
screenshots reviewed; existing header/ribbon width work remains FV03.

Original Player attempts exceeded the30s initial readiness check and remain recorded. One
later attempt used expired synthetic QA credentials after a pause and is explicitly invalid
for acceptance; only those two QA sessions were refreshed. Passive startup diagnostics
reached ready/map-choice dialog50.71s after browser launch with0pageerrors, including a17MB
catalog download. Final Player QA explicitly waits for the real editor document after the
normal wrapper redirect, then applies the unchanged30s readiness and unchanged feature
checks. This corrects QA navigation setup; it does not claim a runtime startup fix. The
startup timing remains FV18 work. All original assertion functions/deadlines are preserved.

All406running source/rule files and9public files match the source commit;64rules inputs,
847names,147terms and6species descriptions are preserved. Other VTT service identities/start
times are unchanged; old.orig templates remain absent. Readable pre-release PostgreSQL
archive546410bytes, archive-list check passed, restore not exercised; no schema tables changed.
Release record and guarded rollback: `/srv/migration/2026-12-01/fv12-tips-exact-png/4f930b416/`.
Prior alias `roll-drauf-vtt-app:fv12-tips-exact-png-rollback-bcecad13b13e`, image
`sha256:bcecad13b13ee85be57656809553249703863982a5d7f506cc76c1606099ac44`.
Rollback syntax checked, not executed; existing two-file Compose and app-only activation.

Synthetic users187/188 and their2sessions removed, container/host credential manifests and
host private directory removed; post-cleanup healthOK. No server map project, campaign,
character, world, publication, real-user quota or original-artwork change.

Evidence: [full](proofs/fv12-brush-tips-2026-12-01/full-result.json),
[live roles](proofs/fv12-brush-tips-2026-12-01/live.json),
[startup diagnostic](proofs/fv12-brush-tips-2026-12-01/player-startup-diagnostic.json),
[QA entry synchronization](proofs/fv12-brush-tips-2026-12-01/live-navigation-synchronization.json),
[source](proofs/fv12-brush-tips-2026-12-01/running-source.json),
[release](proofs/fv12-brush-tips-2026-12-01/live-release.json),
[cleanup](proofs/fv12-brush-tips-2026-12-01/cleanup.json).

E05 is delivered. FV12 remains partial for E01fill/E06waves;7/18closed count is unchanged.
Next: independent fill/waves Apply handoff to actual Claude, while Codex verifies the isolated
sheet-core candidate. R0 recovery and campaign approval candidates remain unshipped.
