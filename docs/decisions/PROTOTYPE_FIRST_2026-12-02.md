# Owner decision: build v1, then inventory and simplify

Status: accepted from the owner's instruction of 2 December 2026. Scope: the VTT v1
prototype and retained FV01–FV18 work, not the Discord bot or other hosted services.

Build functional features to a good-enough prototype standard. Do not pursue ideal
architecture, exhaustive matrices or optimization for each feature. No retained feature
is silently removed; earlier content/art decisions still apply, including no generative
use of Ducky originals.

The release gate becomes a modified quick gauntlet, `--prototype`, plus focused acceptance
of the changed user flow. Compare with the last delivered source, run related tests and a
small always-on core set for authentication, Player/DM separation, private maps and saves.
Use real disposable PostgreSQL when selected tests require it. Keep test assertions,
failure history and the full runner intact; a prototype green is explicitly a narrower
verdict. The previous R0 full red and its unexplained T04 timeout are deferred broad-suite
findings, not fixed or newly added to the known-failure list. Changes to the kernel itself
still select its contention checks.

Permissions, privacy, preserving saved work, the changed feature's useful behavior, and
applicable migration checks remain blocking. A focused UI check and normal intended-role
journey are required; repeat full theme/width/engine matrices only when the change warrants
them. Keep delivery recoverable and preserve unrelated work. Existing site/Compose names
remain operational details; the owner now classifies this milestone as a prototype.

After the working v1 prototype, inventory features/entry points, code, dependencies, jobs,
schema/storage, assets, tests and known limitations. Consolidate duplicates, remove proven
dead/superseded paths and simplify interfaces. Run broad regression/security/browser and
performance/precision checks in that hardening phase. This is codebase simplification,
not minification. Do not optimize preemptively or discard behavior during consolidation.

Implementation handoff: add the explicit prototype profile/verdict and meaningful tests
for its selection, critical-check refusal and release validation; align agent rules/hooks
and the active R0 preparation helper. Validate the new gate, then resume feature delivery.
Keep records short and record which larger checks were deferred.
