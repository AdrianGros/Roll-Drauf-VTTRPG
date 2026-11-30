# FV09 optional item properties Undo · Deploy worker handoff

Status: worker source edits written 2026-11-30 by Claude in
`/home/admin/projects/roll-drauf-vtt-fv09-undo-20261130`, branch `fix/fv09-optional-undo-20261130`,
base `446f81909`. Input: `docs/DADM_APPLY_FV09_OPTIONAL_UNDO_2026-11-30.md` (approved bounded Apply)
and `docs/DADM_DISCOVER_FV09_OPTIONAL_UNDO_2026-11-30.md`.

**Not delivered.** The worker used file tools only. It ran no commands, tests, ruff, git, browser,
network or database, and made no commit, integration, push or deployment. Every verification
listed below is still open and belongs to Codex.

## Implementation summary

`Editor.updateItem`'s `set` closure used `Object.assign(item, snapshot(state))`. Assigning a
snapshot that has no `name`/`font` cannot delete a key added by the edit, so Undo left the new key
on the item. The closure now restores the complete snapshot into the same live object:

1. take `snapshot(state)` first (the existing JSON deep copy, so nested values are never shared),
2. invalidate the item with its current bounds (unchanged position in the sequence),
3. delete only the item's own enumerable keys (`Object.keys`) that the snapshot does not own
   (`Object.hasOwn`),
4. `Object.assign` all snapshot values (keeps `null` as distinct from absent, keeps `id`),
5. invalidate again and call `afterItemChange()` (both unchanged).

The item object's identity is unchanged, so `selection`, `pendingEdit.item` and layer arrays stay
valid. Command label, `bytes: 512`, the layer list passed to `commit`, `liveEdit`, `commitEdit`,
validators, serialization, rendering, fields, labels, languages and permissions are unchanged.
The endpoint-join Undo (`revert` in the connect-path block) is untouched.

## Files changed (worker)

| File | Change |
| --- | --- |
| `vtt/static/mapmaker/js/app.js` | only the `set` closure inside `updateItem(item, before, after, label)` |
| `tests/test_fv09_optional_property_undo_browser.py` | new browser test (owned) |
| `docs/DADM_DEPLOY_FV09_OPTIONAL_UNDO_2026-11-30.md` | this handoff |

The Discover/Apply docs and `docs/proofs/fv09-optional-undo-2026-11-30/` were already untracked in
this worktree; the worker did not edit them.

### The only integration unit (`app.js`, `updateItem`)

Integrate this function block only. Do not copy the worker's complete `app.js`: the primary
contains unrelated numeric additions elsewhere in that file.

Before (`446f81909`):

```js
        const set = (state) => {
            this.invalidateItem(item);
            Object.assign(item, snapshot(state));
            this.invalidateItem(item);
            this.afterItemChange();
        };
```

After:

```js
        const set = (state) => {
            // Restore the complete snapshot in place: optional keys absent from it (name, font, …) are removed.
            const next = snapshot(state);
            this.invalidateItem(item);
            for (const key of Object.keys(item)) if (!Object.hasOwn(next, key)) delete item[key];
            Object.assign(item, next);
            this.invalidateItem(item);
            this.afterItemChange();
        };
```

`Object.hasOwn` is already used in `vtt/static/mapmaker/js/document.js`, so browser support is unchanged.

## New test: `tests/test_fv09_optional_property_undo_browser.py`

One journey, parametrized `chromium-paper-de`, `chromium-night-en`, `firefox-paper-de`,
`firefox-night-en` at 1440 px. It uses the existing `site` fixture from
`tests/test_mapmaker_library_browser.py` (testing Flask app, disposable test DB, local storage in
`tmp_path`, theme/language through the existing `test_presentation_browser.preferences` hook) and the
existing `Editor` helper and Chromium executable/lib constants from `tests/test_mapmaker_browser.py`.

Fixture registration: `site = library_browser.site` is a module-level assignment after
`from tests import test_mapmaker_library_browser as library_browser`, so no imported name is
shadowed by a test argument (no F811/F401 `noqa`). The module's own `engines` fixture runs one
`sync_playwright()` manager per module and launches Chromium (same executable/`LD_LIBRARY_PATH`
logic as the existing `browser` fixture) or Firefox on first use.

Coverage, all through normal UI (tools, canvas pointer, inspector fields, Ctrl+Z /
Ctrl+Shift+Z on the focused canvas, file menu, cloud save, restore dialog, library list):

- freehand path without `name` → `#selPathName` typed + Enter: exactly `{**before, name}`, exactly
  one step; three Undo/Redo cycles: Undo gives the exact original item without `name`, the same
  step count, selection kept and an empty inspector field; Redo gives the exact edited item, same id.
- ordinary change of the now existing name (`QA Weg`), Undo back to `QA Route`, Undo to the original.
- label without `font` → `#selFont` = `badscript`: the same checks and cycles; ordinary change to
  `literata` and back; the path stays identical through all label edits.
- final state (both optional keys absent) after the real autosave (`#saveStatus[data-state=saved]`),
  page reload and `#restoreYes`; then the downloaded v1 file (`format`/`version`, keys absent,
  file shape); then `#cloudSave`, a project row in the test DB and the copy opened in a second
  context through `#libraryList`. Optional keys must be absent at each of these points, and all
  other content must equal the original items.
- no page errors and no CSP reports on both pages (`library_browser.clean`).

Waits are the existing ones: the 15 s autosave expectation, the 25 s page default and a 20 s
deadline for the library copy. The test reads app state only through `window.rdMapmaker.summary()`,
does not check source strings and does not edit hidden app state. Language-neutral selectors are
used throughout, because EN replaces the German button and status texts.

Comparison note: file/import values are rounded by `document.js` `round()` (2 decimals). The
persisted checks therefore compare `stored(...)` on both sides. This helper mirrors `plainItem`
plus the documented import normalization that makes an absent label `symbol` explicitly `null`.
The raw key-absence assertions are made separately on the unnormalized items. The in-session
checks compare raw summary items exactly.

## Open verification for Codex (none run by worker)

1. Red before: run the new test against `446f81909` without the block change. It should fail at
   the first Undo, matching the Discover proofs.
2. Green after, ruff on the new test, `tools/gauntlet.py --quick`, then the default full gauntlet
   on the final integration of the primary branch.
3. The existing path/name/font/node/rotation tests are unchanged and must stay green (e.g.
   `tests/test_fv07_fv08_mapmaker_browser.py`, `tests/test_mapmaker_browser.py`).
4. Assumptions the worker could not check by running anything:
   - Firefox can drive the editor canvas in this environment. `test_c04` uses Firefox only for the
     Player table.
   - A reload in the `site` context offers `#restoreDialog` for the same account. The existing
     account-scope test only shows that a different account gets no dialog.
   - The freehand path is selected after drawing (`build_scene` in fv07 relies on this) and the
     label is selected after placing (as `tools.js` does).

   If any of these fails, report it. Do not weaken an assertion or a timeout.
5. Integrate only the `updateItem.set` block and the new test; commit and push; reconcile the live
   source/image; deploy the committed app-only overlay with backup and rollback. Live: DM/Player
   Maps → Kartenwerkstatt → object inspector → name/font → Undo/Redo → save/reload. Then scope the
   QA cleanup.

## Acceptance checklist (worker view)

- [x] Source change limited to the `updateItem.set` block
- [x] New owned test and this handoff; no other files edited
- [x] No new format, geometry, path style, dependency, artwork or fixture data
- [ ] Red-before / green-after run (Codex)
- [ ] Quick and default full gauntlet (Codex)
- [ ] Commit, push, live deployment and live verification (Codex)

## Residual risk

Medium (accidental field or identity loss), bounded as the Apply requires. Only own enumerable keys
missing from the target snapshot are removed. The object is kept, and the test asserts exact
before/after/redo items, an ordinary field change, the other object's stability and the
file/autosave/server round trips. Every `updateItem` caller at base passes full item states, so
removing keys that the target state does not own matches the Apply's "complete snapshot" contract:

- `app.js` `commitEdit`: `liveEdit`'s `snapshot(found.item)` before and `snapshot(edit.item)` after.
- `tools.js:461` path node move: `orig` is `JSON.parse(JSON.stringify(selected))`, after is the same.
- `tools.js:466` legacy `drag`: before and after are `{ ...done.item }` spreads.

Edge: only a key whose value is `undefined` (which JSON snapshots drop) would also be removed on
Undo/Redo. `serialize` never writes such values, so the stored document is unaffected. Codex
should keep the existing node-move and drag Undo tests in the gauntlet as regression cover for
these callers.
