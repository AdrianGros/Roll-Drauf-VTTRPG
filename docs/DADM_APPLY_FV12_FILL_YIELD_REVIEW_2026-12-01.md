# FV12 F1 yield and first-source review

Phase: bounded Apply clarification followed by Deploy review. Authority: [F1 acceptance](DADM_APPLY_FV12_FILL_ACCEPTANCE_2026-12-01.md). No new feature or owner product decision.

The actual Claude source candidate uses a MessageChannel macrotask between bounded analysis slices. Accept this implementation of the existing cooperative-yield contract subject to real-browser cancellation, responsiveness and timing checks. Only one yielded continuation exists per analysis at a time; it checks ownership/cancellation before touching the next slice. Cancelled old analyses release their private field when resumed and cannot change editor status/history/pixels. This does not authorize an unbounded microtask loop or new worker/protocol.

Root review found that the candidate closed port1 but left port2 open. Close both ports on delivery and on postMessage failure. Preserve the existing setTimeout fallback. Test wrappers remain test-side only. Measure before claiming performance; the agent's estimate about timer clamping is not measured acceptance evidence.

The original proposed RGB tolerance of ±2 was not authorized by the approved ±1 criterion and had no runtime measurement. Archive the original candidate unchanged, restore ±1 before execution and investigate actual failures. Do not loosen a test to obtain green. Two unused new-test local bindings can be renamed/removed without changing assertions or deadlines.

Archived original: `/srv/migration/2026-12-01/fv12-fill-first-source-candidate/`. All preassigned nonowned runtime file hashes match. Only the five owned runtime files differ, with the new fill module, task, tests and Deploy report confined to their assigned paths. No image reads, command/network tools, generated catalogs, schema or server changes occurred in the Claude run. Full runtime verification and integration remain pending.
