# FV18 map-editor startup timing: bounded discovery

Status: Discover, no startup implementation or raised acceptance limit. Permanent evidence.
Input: normal map browser cases stopped at their existing20/25second readiness deadlines;
source is355d44cd4 plus the guarded optional-property Undo candidate, relevant fingerprintec7b9f7b.
The live app remains species5408db1e9/imagefdff3c27, healthy and QA-cleaned.

## Facts and measured boundaries

The first modern Undo run completed5cases and failed4before feature readiness. A controlled
repeat still encountered failure without concurrent test jobs and was stopped for profiling;
it is not a green run. FV16 declarations had11pass/3fail (two hidden Save menu items and one
startup timeout); the raster/brush candidate had10pass/4startup timeouts. No assertion, timeout
or known-failure change was made. Do not equate any of these with a demonstrated Undo/codec
logic failure, nor claim startup or menu timing fixed merely after an unchanged retry.

A passive visibility sample at a failed wait found a visible, focused page, appdata-state ready
and a1440x900 app box by the follow-up read. This does not establish when the readiness deadline
was crossed. A separate menu-event diagnostic completed with normal menu open/save/close events.
Its instrumentation was never counted as release acceptance; no menu root cause is established.

After an owner continuation, live source and worktree were reconciled unchanged. One local
Chrome case completed all actual Undo assertions with timing-only JS response instrumentation.
No test assertion or deadline was changed, and no production response was modified. That case
is diagnostic evidence only. Two pages in that journey measured:

- Palette loading7.60/8.35seconds.
- Initial palette UI construction0.38/0.34seconds.
- Font wait0.51/0.62seconds (the existing fallback race is2.5seconds).
- Library initialization0.72/0.70seconds.
- On the second page, createEmptyMap plus loadDocument took5.21seconds. This includes engine
  setup, renderer.setDocument, fit and panel refresh; it does not isolate renderer CPU time.
- The large LPC pack took2.10/4.93seconds including response parsing, entry validation and
  registry insertion. Follow-up source inspection finds31catalog descriptors totaling21,661,737
  metadata bytes and91,060raw rows; the largest LPC palette is17,148,218bytes/80,007rows.
  These are metadata row counts, not a count of unique original artwork.

Source loadPalette awaits the base pack (38eager stamp images and2textures), then reads valid
additional descriptors sequentially to preserve registration order. Additional manifests
include10textures. UI stamp rendering is paginated64at a time; tile rendering is also paginated.
Do not invent an unbounded thumbnail-DOM explanation. No original artist image was opened or
processed in this source/metadata count; normal browser QA used the existing shipped UI.

## Risks and next evidence

Medium: startup latency can block otherwise relevant acceptance journeys. Current observations
bound a shared timing issue; host/browser load, catalogue parsing/registration, sequential IO and
initial document work remain possible contributors. No single cause is proven. Preserve current
catalogue IDs/order, source credits, unknown classification/filter counts, lazy images, private
asset boundaries and every readiness assertion. Do not discard catalogue entries to get green.

Next: complete the fresh plain nine-case run without instrumentation/other test jobs. A future
startup Apply must use measured subphases and preserve visual output, catalogue/error behavior,
resource limits and private data. If a smaller verified bottleneck exists, design it explicitly
before source edits. This remains retained FV18 work even when a bounded feature passes.

Evidence: docs/proofs/fv09-optional-undo-2026-11-30/startup-profile-20261130.json;
external raw profiling script /tmp/vtt_boot_profile_20261130.py. Visibility/menu diagnostics
are /tmp/vtt-focus-diagnostic*; they contain only synthetic local test state and no credentials.

## Continuation 1 December

The later plain nine-case Undo run passed494.381s; the exact candidate then passed the normal full gate and was delivered at source df807a4bf/image bcecad13. This supersedes the earlier next-step/live snapshot above without claiming a startup fix. The FV16 second-resave case also passed with a strictly passive event trace: three normal menu open/save/close cycles, no readiness/continuation/timeout override. Instrumented success is diagnostic only; the final plain FV16 browser gate remains pending. Both startup and menu causes remain unconfirmed.
