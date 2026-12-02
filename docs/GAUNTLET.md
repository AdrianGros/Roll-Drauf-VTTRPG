# Prototype and full test gauntlets

The owner changed the release policy on 2 December 2026: build the working v1 prototype
first, then inventory, simplify and harden the codebase. The [owner decision](decisions/PROTOTYPE_FIRST_2026-12-02.md)
supersedes the November requirement for a full run before every functional commit/release.

## Normal prototype workflow

```sh
/home/admin/.venvs/vtt-gauntlet/bin/python tools/gauntlet.py --prototype
# Add specific feature checks where import/name matching is insufficient:
/home/admin/.venvs/vtt-gauntlet/bin/python tools/gauntlet.py --prototype --test tests/test_mapmaker_library.py
# With the existing Playwright dependencies available, select a focused UI case:
/home/admin/.venvs/vtt-gauntlet/bin/python tools/gauntlet.py --prototype --browser-test tests/test_fv05_numeric_grid_browser.py
```

The prototype profile is `tools/gauntlet/prototype.json`. Its base is the last delivered
source, updated after verified delivery. `--base` can support working comparisons, but a
release verdict must match the configured delivered base and current source fingerprint.

The gate runs:

- Related tests for changed files, plus explicitly requested `--test` checks.
- A small critical set for authentication, Player/DM separation, private project ownership,
  save/load round trips and refusing stale/failed saves. Every selected parameter must pass;
  missing, skipped or known-red critical checks block the prototype.
- Sensitive checks when their subsystem changes, including charge contention for kernel work.
- Bug-finding lint (`E9,F,B`; tests `E9,F`) on changed Python. Complexity/architecture polish
  is deferred until the post-v1 inventory.
- Disposable PostgreSQL only for selected database tests. Live/lane DB environment variables
  are scrubbed, UTC is used, and the temporary database is removed afterwards.
- Only explicitly selected `--browser-test` cases, serially after the other stages. Without
  those, the verdict says browsers were not run; focused browser/live acceptance stays a
  separate required part of feature delivery.

Choose checks for useful behavior: the changed flow and a consequential refusal/error;
round-trip preservation for save/import work; both authorized and unauthorized roles for
permission changes; applicable forward/repeatable migration checks for schema changes. An
ordinary UI change needs a practical browser journey, not the entire engine/theme/width
matrix. Reuse unchanged evidence by its affected source hashes; do not rerun it for paperwork.

`--prototype --no-postgres` is refused. Use `--browser-test` rather than the broad `--browser`
flag with this mode. If a changed subsystem needs coverage beyond name matching, add its
explicit tests or a small profile rule. The selected files/nodes are recorded in the verdict.

## Verdicts and failure history

Exit 0 = green for the named scope; 1 = red; 2 = unavailable. A release must have a current
accepted verdict from `tools.gauntlet.release_verdict()`, plus its relevant UI acceptance.
Agent Stop hooks use the prototype policy while the profile is active.

`.gauntlet/last-prototype.json` is separate from `last-full.json` and `last-quick.json`.
A prototype green does not turn a red or unrun full suite green. The earlier R0 full red and
T04 worker timeout remain recorded; they are deferred broad-suite work for this Mapmaker
slice, not claimed fixed. Kernel changes still select the relevant contention checks.

Existing test assertions and `tools/gauntlet/known_failures.txt` stay intact. Selected new
failures block. Known passes are recorded for later list cleanup without blocking a
prototype; the historical full/quick modes retain their existing healed-entry ratchet.
Never change an assertion or hide a result merely to obtain green.

## Broad hardening after v1

```sh
/home/admin/.venvs/vtt-gauntlet/bin/python tools/gauntlet.py
/home/admin/.venvs/vtt-gauntlet/bin/python tools/gauntlet.py --browser
```

The full runner remains available, with its normal lint ratchet, all unit tests and serial
PostgreSQL tests. It is not the routine prototype release gate. `--quick --base HEAD` also
remains available as a working diagnostic.

After v1: inventory the repository and delivered behavior; consolidate duplicates and proven
dead code; investigate deferred failures; repair obsolete test contracts while keeping their
valid invariants; run broader role/browser/regression, precision and performance checks.
Keep the rules in `AGENTS.md` and the owner's original art/content decisions throughout.
