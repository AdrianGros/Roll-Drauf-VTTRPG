# FV18 Firefox raster round trip: controlled finding

Status: Discover, reproducible source-independent diagnostic; no application/test-source fix.
Permanent evidence. Input: FV12 E05 candidate browser run4passed/2failed, both Firefox journeys
failing exact scene equality after importing a saved v1 project. Existing Undo/Redo assertions
had passed. Initial renderer/sample-only hypotheses are not established and must not be used
to weaken the test.

Two external diagnostic variants initially stopped before feature readiness at the unchanged
25s startup timeout while the full unit stage ran. The first additionally had an external
Playwright lifetime teardown mistake; the second reused the actual module launcher correctly.
After unit workers completed, that unchanged diagnostic ran2measurements successfully in127.77s.
These are measurements, not a green E05 acceptance result. Tests use disposable local SQLite;
all lane/live DB environment keys were absent and the testing config is SQLite in memory.

## Observations

- Existing round tip, roughness0: first saved vs imported/resaved terrain PNG has1184 changed
  RGBA channels. Scene sampling has763 changed channels, max difference1. Land/rivers unchanged.
- New polygon, roughness40:679 changed raster channels,536 scene channels, max scene difference1.
- Therefore the exact persistence failure is reproducible without choosing the new tip. Old
  zero-rough masks were independently unchanged in E05 engine tests. This does not establish
  the whole old application predates the issue: the measurement uses the E05 worker and a
  separate standalone browser control is the stronger isolation below.
- Standalone64x64 synthetic numeric RGBA pattern, no app imports: direct canvas-to-canvas copy,
  copy-composite and get/putImageData each give0 differences in both browsers. Native PNG round
  trip gives0 in Chromium and4966 changed channels in Firefox (max128 at very low alpha), with
  alpha unchanged. ImageBitmap alpha/color conversion options and HTMLImageElement decode do
  not remove it.
- Independent Pillow reading of Firefox native PNG versus its getImageData source:5089 RGB
  channels differ by exactly1 maximum; alpha identical. Native decoding can amplify these
  straight-alpha differences at low alpha.
- Encoding the same exact numeric getImageData source through an independent reference PNG
  writer, then decoding it in Firefox, gives0 differences for all three alpha options.
  This isolates native PNG serialization behavior in the tested Firefox setup; it is not an
  inference that a new brush mask or the renderer changed. No original artwork was used.

## Source and limits

Current document.js snapshotRaster takes a synchronous canvas copy before asynchronous
canvas.toBlob; materialize decodes validated PNG through createImageBitmap and drawImage.
The snapshot/revision cache prevents in-flight mutation leaks and must be preserved. All
raster dimensions, memory/Undo/file budgets, layer effects and project format remain required.
The existing frame/composite render path was not changed. No tolerance, skip, timeout or
known-failure update has been made. No new dependency or PNG architecture is chosen here.

The [HTML canvas standard](https://html.spec.whatwg.org/dev/canvas.html) explains finite
precision loss between premultiplied and straight alpha. The
[ImageBitmap specification](https://html.spec.whatwg.org/multipage/imagebitmap-and-animations.html)
defines alpha/color decode options. Neither citation proves the specific implementation cause;
that conclusion is limited to the measured pipeline in installed headless Firefox153.

Medium finding: exact new-mark persistence acceptance is blocked in Firefox. E05 remains red.
Next: bounded Apply must preserve synchronous snapshot identity/in-flight semantics and bounded
memory, prefer an evidenced small native workaround if available, otherwise explicitly design
and measure a deterministic PNG encoding boundary. Do not relax exact pixel assertions simply
to pass. Keep this work separate from the frozen species-description release.

Evidence: docs/proofs/fv12-brush-tips-2026-11-30/ contains both map measurements, standalone
summary controls and independent encoding comparison. Raw diagnostic source/logs are external
/tmp/fv18_alpha* and /tmp/fv12-pixel-probe*; no tokens or generated art are committed.
