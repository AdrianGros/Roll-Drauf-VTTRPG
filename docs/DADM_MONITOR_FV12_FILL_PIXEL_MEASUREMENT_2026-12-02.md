# FV12 fill pixel measurement: proposed oracle correction is insufficient

Status: measured diagnostic; F1 remains unshipped and not accepted. Durable Monitor evidence for the approved read-only measurement. Both engines ran the unchanged original synthetic engine body, then the additive measurement body. Every original non-timing metric is identical between them, all source hashes unchanged; no test, source or threshold was altered. This is not a real-UI/performance/full release gate.

All five rings in Chromium have original RGB deviation2; Firefox has3. Masks, outside pixels and opaque pixels are exact, and material/stroke interior parity has maximum0. Empty-source interior equals the observed fill operand exactly. Fill alpha is230 in both engines.

The proposed stored-premultiplied ±1 remedy is insufficient in Firefox: ring residuals reach1.97647, operand residual1.96078 and readback-reconstruction residual1. Chromium's corresponding maxima are below1, with reconstruction0.5. Firefox's hard-ring worst original pixel at194,126 has before[0,0,0,2], fill[141,164,101,230], result[140,161,100,230], material[142,165,102,255]; original expected green164, actual161. These actual measurements supersede a generic arithmetic counterexample as evidence about this candidate.

Do not adopt the proposed test-only change or claim the existing pixel contract passed. The root cause/engine rounding decomposition and a source correction or explicit accepted composition contract still need review. Any change must retain exact masks/outside/opaque/interior and all existing behavioral assertions; no silent ±2/±3 tolerance increase. This finding is separate from delivered brush tips and exact document PNG encoding.

[Full measurements and source identities](proofs/fv12-brush-tips-2026-12-01/fill-pixel-measurement-20261202.json). Next bounded step: source-grounded F1 composition review using these actual Firefox operand/result bytes, then meaningful unchanged-oracle checks. No extra owner decision, altered test contract or implementation is inferred by this Monitor record.
