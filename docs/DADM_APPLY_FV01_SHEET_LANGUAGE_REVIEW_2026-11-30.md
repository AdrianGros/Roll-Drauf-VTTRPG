# FV01 sheet language draft: coordinator review

Status: Apply review, design returned by actual Claude; **not accepted for implementation yet**.
Input: `DADM_APPLY_FV01_SHEET_LANGUAGE_DRAFT_2026-11-30.md` (564 lines), current coordinator
source e5c3182cf with separately frozen description candidate87a09414. Permanent artifact.
Actual Claude completed59turns using file tools only; the execution trace confirms exactly
one Write/Edit path, the draft. No commands, tests, application changes or deployment by that worker.

The in-place leaf/attribute approach, identity-only overlay resolution, explicit literal user
text, stale-response checks and retained S5/S6/S7 scope are useful. The entire FV01 goal remains
retained. Six descriptions are a separate delivery and none of this review changes their source.

## Rework before Deploy

1. Medium, binding slots: `WeakMap<Element, Descriptor>` is underspecified for text plus several
   bound attributes on one element. Define independent descriptors per text/attribute slot.
   Include language/decorations in the resolved signature, not just locale+text. Identical text
   with different fallback language must still update its lang. Never double-own a text leaf
   through both data-ui-key and a dynamic binding.
2. Medium, safe options/leaf ownership: explicitly preserve option values, including options
   whose implicit value currently derives from text. Text rebinding must not change IDs or
   selected values. Leaf guards must also protect mixed text/icon children. Demonstrate actual
   browser behavior for focused controls; source-string assertions alone cannot establish this.
3. Medium, preview focus: a bubbling first focusout may only move focus to another descendant.
   Deferred replacement must re-check actual activeElement/relatedTarget and locale/sequence
   after focus settles, and must not swap while any descendant remains focused.
4. Medium, scroll contract: the draft promises exact window/nested scroll offsets yet proposes
   compensation from an island top delta. Above-viewport replacement can change height without
   changing that top. Choose and test one precise preservation rule consistent with the owner
   request, including browser scroll anchoring, nested scrollers and font/layout completion.
   Do not silently relax preservation or introduce destructive panel renders.
5. Medium, unknown-language diagnostics: the draft assumes every unknown API message, local
   result label and identity-backed variant is German. Mark de only for a proven canonical
   German source. Arbitrary server/user/imported strings must remain literal without an
   invented language assertion. Inventory aliases stay literal even with a known item ID.
6. Medium, verification: prefer behavioral catalog/language/identity/preservation checks.
   Do not add tests mirroring precise helper names, source strings or exact template layout.
   Catalog placeholder/coverage validation may reuse existing compiler checks. The language
   switch itself must cause no writes; already in-flight authorized writes may still complete.
   A9 must attribute requests to the switch rather than contradict that concurrency contract.
7. Medium, rollout: do not integrate/push the proposed four intermediate source commits before
   the required full verdict. The repo requires a fresh completed full on the actual integrated
   fingerprint, and same-cycle live delivery for an authorized functional slice. Internal
   file-only steps can remain reviewable without premature integration claims.
8. Low, source evidence: verify actual ability/coin/property key mappings before acceptance,
   not during Deploy as an unresolved contract. Reconcile all references with the eventual
   integration base and recheck anonymous shared-view permissions in its own Discover.

No new owner product decision is required to resolve these technical review items. Table-log
language and lb conversion are optional future scope; neither is added to this version by the
worker's suggestions. This review is not a permission request and does not interrupt the
current description gate or deployment.

Next: bounded Apply rework of these contracts, then coordinator acceptance and explicit file
ownership for a coherent sheet-language release. Creator diagnostics, anonymous shared-page
presentation and unavailable source-pinned terms remain visible FV01 work.
