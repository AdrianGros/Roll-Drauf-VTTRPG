# FV14 internal occurrence collector: implementation boundary

Status: authorized internal Deploy part of accepted campaign-approval Apply. Permanent.
Input: DADM_APPLY_FV14_CAMPAIGN_APPROVALS_ACCEPTANCE_2026-11-30.md and revised draft.
Codex source execution while actual Claude is subscription-limited; no paid/provider fallback.
Fresh worktree roll-drauf-vtt-fv14-approvals-20261130 from355d44cd4. Primary source remains
frozenec7 under its unchanged full recheck; no primary app/test/Pythonproof edits.

Own only vtt/rules_content/origin_profiles.py collector refactor, new
tests/test_campaign_homebrew_occurrences.py and an honest candidate handoff. No model/API/
permissions/evaluator/UI/schema/catalog/other-source change yet. Implement one pure
selected_occurrences(state) walker over the accepted rule-bearing paths, including species.id,
background.id, species.choices, classKey/classLevel-stable feat advancement slots and nested
featureChoices. It returns every (path,id) occurrence, preserving repeated IDs in distinct
slots and malformed-prefix diagnostics for current callers. No prose or arbitrary recursion.
Derive existing selected_ids from that same walker, filtering background/feat prefixes, with
its exact prior order and deduplication. Never add a second collector. Existing species
resolver remains separate; selected_ids must not start returning species IDs.

Test actual path/identity/order/duplicate/repeated-feat/structural-ignore and existing
origin-publication behavior on disposable fixtures. No claim that an unwired collector
enforces approvals or fixes a production bug. The whole FV14 release still requires all
accepted server/UI/schema/role/race/progression checks and coherent same-cycle live delivery.
No intermediate integration commit/push/deploy before a final modern green default full.
No known-list/assertion/deadline weakening, no artwork or content generation.
