# FV09 optional item properties Undo · bounded Apply

Status: approved bounded Apply for retained technical goal;30Nov2026; permanent. Input:
DADM_DISCOVER_FV09_OPTIONAL_UNDO_2026-11-30.md and2actual expected before failures.
The primary FV05 relevant source is frozen for its independent full gate. No silent mixing.

## Target and boundary

An inspector property edit restored by Undo/Redo must reproduce the complete before/after
item snapshot, including presence/absence of optional own keys. Restore into the existing
item object so selection and pending references stay valid. Snapshot state before applying,
remove only existing own enumerable keys absent from that snapshot, then copy all snapshot
values. Preserve null versus absence, id, nested deep-copy semantics, invalidation before
and after, afterItemChange and existing command/byte accounting. Keep existing validators,
serialize shape, IDs, rendering, fields, labels, languages and permissions unchanged. No new
format, geometry, path style, source/artwork or dependency. This fixes existing name/font
Undo; the rest of FV09 remains separate work. Existing endpoint-join Undo is untouched.

Owned source: only updateItem.set function block in vtt/static/mapmaker/js/app.js.
Worker starts from446f81909; primary includes unrelated numeric additions elsewhere inapp.js.
Codex must integrate only this function block later, never the complete worker app.js.
New owned test tests/test_fv09_optional_property_undo_browser.py and bounded worker handoff
docs/DADM_DEPLOY_FV09_OPTIONAL_UNDO_2026-11-30.md. No other code edits.

## Acceptance and tests

Use normal UI to create a path without name / label without font; add via inspector and
commit once. Verify exact before/after items, intended new key/value, exactly one step,
Undo removes the added key and restores entire original item, Redo restores exact edited
item and sameID, repeated cycles remain stable. Cover Chromium/Firefox with approved default
palettes and DE/EN. Preserve an ordinary change to an already-existing property and ensure
other geometry/content stays identical. Check saved v1 file/server normalization and actual
autosave reload after Undo keep the optional key absent; no source-string tests or hidden
app-state edits. Use existing fixtures, no live/lane database, no new dependency, artwork or
weakened assertions/timeouts. Existing path/name/font/node/rotation tests remain unchanged.

Medium accidental field/identity loss risk is bounded by own-key snapshot restoration in
place and exact behavioral before/after/redo/ordinary-field/file/reload coverage. No public
API contract changes. Codex reviews, runs red-before/after/quick/defaultfull on final modern
integration, commits/pushes, reconciles actual live, deploys committed app-only overlay with
backup/rollback and verifies normal DM/Player Maps→object inspector→Undo/Redo/save/reload,
then scopes QA cleanup. Do not mark worker implementation or isolated tests delivered.

## Actual Claude handoff

Implement only the named scope in /home/admin/projects/roll-drauf-vtt-fv09-undo-20261130,
branchfix/fv09-optional-undo-20261130, base446f81909. Read AGENTS.md/CLAUDE.md/minimalDeploy
runtime and this Apply. File tools only, no commands/Bash/test/ruff/git/network/browser/DB/
production/credentials/privatearchives/art/images/agents. Existing Claude subscription only;
no API/extrausage/providerfallback. Codex owns execution and final-source proof. Worker may
write only functionblock/newtest/handoff. Test source must use module fixture registration
without F811 imported-name shadowing. Reserve turns for finishing within45turncap. Report
source edits truthfully; do not claim tests run, finalgreen, commit, integration or delivery.
