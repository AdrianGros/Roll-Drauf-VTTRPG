# Prototype-first gate implemented

Status: owner2December policy implemented and verified. Working features come first;
repository inventory, simplification and broad hardening follow v1. This supersedes the
November full-per-change gate, not the retained functional scope or art restrictions.

`tools/gauntlet.py --prototype` selects related tests against the delivered source plus
critical auth/Player-DM/private-map/save checks. Explicit `--test` and `--browser-test`
add feature acceptance. Missing/skipped/failed critical checks block; selected database
checks use the existing throwaway DB. Bug-finding lint remains; complexity polish is
post-v1. Scope/selection/fingerprint are recorded separately from full/quick verdicts.
Hooks and the active R0 preparation helper use this gate; previous full red stays intact.

Verification:30tool tests passed, including original verdict logic and new profile,
critical-check refusal, source/base validation and retained-full-red behavior. Current
prototype run:209unit+12PostgreSQLpassed,13unchanged known failures, no new/healed failures,
critical checks all passed; lint14changedPythonfiles green. Stages overlapped at81seconds;
workspace fingerprinting is additional overhead. No browser stage was requested in this
run; R0's affected browser receipts remain valid by unchanged source hashes and normal
live role journeys still follow delivery. [Receipt](proofs/prototype-gate-2026-12-02/result.json).

The superseded broad recheck was stopped and only its own throwaway container removed;
partial output is not a verdict. The earlier full red/T04timeout remains deferred and
unresolved, not added to the known list. No assertion/deadline was changed.

Decision/rules: `docs/decisions/PROTOTYPE_FIRST_2026-12-02.md`, `AGENTS.md`, `CLAUDE.md` and
`docs/GAUNTLET.md`. Updating the profile's delivered baseline follows normal verified
releases. The workflow tool itself needs no VTT app activation. Next: finish R0delivery,
then coherent features; perform the repository-wide inventory/simplification after v1.

After verified R0 delivery, the configured baseline advanced to5016dacba. Its metadata-only
prototype recheck passed42unit+9tool/PostgreSQL-stage tests (51total), test stages29seconds,
no known/new failures selected. The earlier full red remains a separate record.
