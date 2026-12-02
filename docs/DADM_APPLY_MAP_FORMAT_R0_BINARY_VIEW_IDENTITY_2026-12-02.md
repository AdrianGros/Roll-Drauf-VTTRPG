# R0 exact binary-view identity

Bounded Apply correction to the accepted exact-record identity contract. No product-format, schema or permission change.

A source-backed Node control on the current candidate proves a gap: structured-cloned Uint8Array views with identical visible PNG bytes `[7,11,19,23]`, offset1/length4, but backing buffers `[99,7,11,19,23,88]` and `[98,7,11,19,23,87]` compare equal. IndexedDB retains those backing bytes. That equality must not justify deduplicating/deleting an opaque future record. Original proof: `/tmp/r0-binary-view-identity-before-20261202.json`.

Implement exact binary comparison over the retained backing buffer as well as the view shape. Different byte offsets, backing lengths or any backing byte prove difference. Require an ordinary ArrayBuffer backing; unknown/shared backing types remain uncomparable/protected. Include backing buffers in the existing alias/cycle guard; shared references remain conservatively unproven. Charge full backing bytes to the existing comparison budget, without copying them or changing that budget. This is a conservative implementation of the accepted all-binary-bytes rule, not a new project admission limit.

Add a native two-slot before/after control in both engines: hold the first record, write a second differing only outside the view, attempt hold/dedup, and prove occupied/protected refusal with both full buffers retained. It must fail on the archived/current-before implementation, then pass after correction. Retain the original Node red result. Repeat the affected native/storage module and final modern quick/default full/live gates; no release claim from a Node probe alone.

Separate new-test correction: ordinary protected rows offer download/discard and no Open button; only the held row has a disabled Open button. Correct the supplemental test to assert those actual actions, preserving the invariant that neither unsupported record can be opened. Existing tests and all byte/state assertions remain intact. The original supplemental gate result (2passed/1failed at the nonexistent ordinary-row button) is retained.
