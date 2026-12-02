# R0 transient draft-read failure

Bounded Apply clarification of the existing transient-failure retention contract; not a new format or recovery protocol.

Source review: startup catches a failed `DraftStore.load()` and marks autosave failed, then opens a new map without protecting the unread record. A later successful save may pass the cheap v1 header gate and replace that old readable draft. No successful load means no proven identity for moving/deleting the record. The existing generic image/materialization failure branch already protects its scope; apply the same conservative principle to a generic read failure.

Before changing the controller, inject a one-time native abort into the ordinary load's readonly IndexedDB transaction through a test-local storage-module response. Keep the actual stored valid v1 draft, app, next edit/autosave and reload real. Demonstrate whether the first edit overwrites the original. Record the original failed check; do not inject faults in production.

If confirmed, keep `AutosaveUnavailable` on its existing unavailable path. For a generic load failure, protect that store with the existing transient reason, show the existing translated preservation/paused-autosave message, and continue the new-map UI with writes to that scope paused. Do not move or reconstruct an unread draft, allocate another slot, change schema/version, alter account behavior or introduce a new message. A clean reload retries the preserved original. Explicit recovery discard remains subject to its existing exact conditional comparison.

Acceptance: after the fault and a real title edit plus3seconds, the ordinary record's entire value and savedAt are unchanged, nothing is held, the UI explains protection and autosave is paused. Remove the test fault, reload normally and restore the original. Run in both engines, retain all existing positive/refusal/native/format controls, then final modern quick/default full/live gates. No completion claim from source review alone. The currently running50case gate remains frozen; add this control and any correction only after it finishes.
