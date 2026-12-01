# FV18 exact PNG: preserve asynchronous persistence regression gates

Status: completed bounded Apply addendum, coordinator accepted30November2026. Permanent.
Input: exact-PNG Apply and existing tests/test_mapmaker_browser.py HOLD_TO_BLOB helper.
This changes only the test fault-injection adapter, never a product acceptance assertion.
Primary Undo source/proof Python stays frozen under its independent full.

Discover facts: exact PNG serialization intentionally no longer calls native canvas.toBlob.
Two existing persistence tests only pause that callback. On the unchanged combined worker
candidate, both actually failed at their original15s _wait_until(window.__held.length>0),
not a file/pixel/dirty/autosave assertion; test sourceSHA25671776e93985dea5b1b23e49c2b26c610f3929b9edd3ff181f554da4ddde03eee.
Log/result/JUnit /tmp/fv18-exact-raster-async-legacy-control-20261130.* remain retained.
All14 new PNG/tip cases have passed across the first10 and unchanged four-case retry.

Target: keep both tests, every assertion, scene, pixel oracle, timeout and normal UI journey
byte-identical. Extend only HOLD_TO_BLOB's injection so it pauses either encoder before its
result completes. Preserve the existing native callback wrapper unchanged. Also wrap the
native CompressionStream constructor (when present): for a deflate instance created while
__hold is true, queue one resume callback in the SAME __held queue and gate its readable
output through a TransformStream that awaits that single promise before forwarding chunks.
Keep the native writable/backpressure. __release sets __holdfalse and releases every queued
instance once; later instances run normally. Native formats/behavior remain unchanged.
No helper-only passing substitute, skip, weakened assertion, timing increase or known-list edit.

Owned write: only the HOLD_TO_BLOB block and its comment in worker tests/test_mapmaker_browser.py.
No application change and no primary-source edit while Undo runs. This explicitly supersedes
the prior exact-PNG handoff's test-file-unchanged boundary for this one injection block.
Codex can implement this small test adapter; actual Claude owns independent sheet source.

Acceptance: unchanged two persistence cases pass against the new encoder; a controlled old
native-wrapper run with the SAME adapted helper and unchanged test assertions still passes,
proving compatibility. Source-code comparison must show all test functions/assertions and
all other helpers byte-identical. Existing direct snapshot/cache and new codec failure/
resource tests stay required. Retain the old red result honestly as injection incompatibility,
not an app regression or startup failure. Archive the exact adapter diff as a separate addon
to the immutable nine-file candidate. Meaningful browser regression, working quick, final
modern full and same-cycle committed live delivery remain mandatory and pending.

Risk low: the fake compressor is test-local and a fresh page owns it. A single shared release
queue preserves the original concurrency barrier and ensures future encodes are not held.
No schema/format/provider/dependency/permissions/artwork or publication-policy change.
Next: implement the isolated adapter, run unchanged behavioral tests and old-native control.
