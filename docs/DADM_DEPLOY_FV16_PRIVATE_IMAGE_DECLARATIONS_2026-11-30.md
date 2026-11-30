# FV16 own-image declarations: Deploy candidate handoff (file-only)

Status: **Deploy candidate, source only. Nothing was executed.** No tests, ruff, gauntlet,
git, network, browser, database or production access. No result below is a run result.
Worker: actual Claude (existing subscription), worktree
`/home/admin/projects/roll-drauf-vtt-fv16-declarations-20261130` at base `e5c3182cf`.
Contract: `docs/DADM_APPLY_FV16_PRIVATE_IMAGE_DECLARATIONS_2026-11-30.md` (accepted).
This is private declaration persistence only. **FV16 as a whole stays open**, and nothing is
delivered until Codex runs the gates, integrates, deploys and verifies it live.

## Input summary

Read `AGENTS.md`, `CLAUDE.md`, `dadm/framework/runtime/cards/deploy-card.md`, the Apply, the
assignment handoff and both inventories (`DADM_DISCOVER_FV16_IMAGE_PUBLICATION_2026-11-29.md`,
`DADM_DISCOVER_FV16_PROVENANCE_CONSUMERS_2026-11-29.md`). No other worktree, asset/image
directory, archive, artwork or credential was opened. Test fixtures are solid rectangles drawn
with PIL/canvas and strokes drawn with the pointer.

## Implementation summary (named hunks for later integration)

Integrate only these hunks. Newer Undo/tip work in `app.js`/`ui.js` must be kept; do not copy
whole files.

| File | Hunk | Change |
| --- | --- | --- |
| `vtt/mapmaker_document.py` | constant after `ASSET_PERSPECTIVES` (`:39–40`) | `ASSET_ORIGINS = ("human", "ai", "unknown")` |
| `vtt/mapmaker_document.py` | `custom_assets` (`:138–158`) | `origin`/`rightsConfirmed` are kept only when the key is present. Origin must be `str` and in the tuple; rights must satisfy `type(...) is bool` (ints and `None` rejected). They are spread after `license`. |
| `vtt/static/mapmaker/js/document.js` | export after `ASSET_PERSPECTIVES` (`:43–44`) | `ASSET_ORIGINS = ["human", "ai", "unknown"]` |
| `vtt/static/mapmaker/js/document.js` | `validateAssets` (`:391–413`) | Same rules. Presence is `Object.hasOwn && !== undefined`, because `undefined` cannot travel in JSON. `null`, numbers, arrays, objects and unsupported strings are rejected. |
| `vtt/static/mapmaker/js/document.js` | `serialize` (`:690–692`) | Copies both fields only when defined. They are captured in the synchronous asset map, before any PNG encoding, in `file` and `binary` mode and in `referencedOnly` mode. |
| `vtt/static/mapmaker/js/asset-dialogs.js` | import (`:5`), `ORIGIN_NAMES` (`:96–97`), `metadata` (`:99–127`) | Origin select `#{prefix}Origin` in the shared metadata fieldset. Its default comes from `defaults.origin`, `reset()` restores it and `read()` returns it. |
| `vtt/static/mapmaker/js/asset-dialogs.js` | `rightsCheck`, `embed` helpers (`:129–145`) | The same checkbox markup as the old upload checkbox. `embed` detects a duplicate by entry identity. |
| `vtt/static/mapmaker/js/asset-dialogs.js` | `UploadDialog` constructor and `commit` | Default origin `unknown`. `#ownUploadRights` keeps its wording, id, unchecked reset in `open()` and commit gate. `rightsConfirmed: true` is passed only after that gate. The success toast is skipped for a duplicate. |
| `vtt/static/mapmaker/js/asset-dialogs.js` | `PixelEditor` constructor, `open`, `commit` | Default origin `human` (editable). New `#pixelRights` is unchecked and reset in `open()`. The commit checks it **after** the existing empty-image check. Undo/Redo is untouched. |
| `vtt/static/mapmaker/js/app.js` | `addCustomAsset` only (`:1247–1266`) | Accepts `origin` and `rightsConfirmed` and passes both through `validateAssets`. A duplicate returns the existing entry unchanged, with a new, explicit toast. |
| `vtt/static/mapmaker/js/ui.js` | `refreshCustomAssets` only (`:430–439`) | Adds an `.mm-own-declaration` line from `ed.doc.assets`. `data-origin` is `human/ai/unknown/absent`; `data-rights` is `true/false/absent`. Text goes through `textContent`. |
| `vtt/static/mapmaker/js/credits.js` | `customAssetCredits` only (`:14–19`) | Each referenced own-image row gets an origin statement and a rights statement. Label, source and licence are kept verbatim. |

Small additions outside the named functions, each required by the contract:
- the two `ASSET_ORIGINS` constants, needed so client and server share one parity source;
- `ORIGIN_NAMES`, `rightsCheck` and `embed`, which are private helpers of the owned
  metadata, upload and pixel-confirmation code.

No other application file changed. In particular there are no models, schema, auth,
permissions, palette cache (`stamps.js`), renderer, brush, snapshot, Atlas, catalogue,
format-version or artwork changes.

## Data contract as implemented

- `origin`: exactly `human | ai | unknown`. `rightsConfirmed`: strict boolean.
- Absent fields stay absent through normalize, serialize, materialize, library, Atlas bundle,
  autosave, file and ZIP. Legacy entries keep their exact old key set.
- Display rules: absent origin shows as unknown; absent rights shows as "not recorded".
- Nothing is inferred from the file name, source, licence or bytes. The upload's existing
  file-name source default is unchanged and stays free text.
- The ID is still `custom:` + SHA-256 of the PNG bytes. Format version is 1 and every limit is
  unchanged.
- **Duplicate bytes:** the first entry's metadata and declarations win. This includes a legacy
  entry with no declarations, which is not upgraded by a later confirmed upload. No history
  step is added. There is no metadata editing (FV10 contract remains open).
- Declarations are author statements that travel in editable files. They are not
  uploader-attested and not proof of rights. The server is not an enforcement boundary for
  publication in this slice.

## New authored literals (Codex: locale task / catalogue regeneration)

UI, routed through `VTTUi` (catalogue keys):

| German source | Proposed English |
| --- | --- |
| `KI-Herkunft (eigene Angabe)` | `AI origin (your own statement)` |
| `Ohne KI erstellt` | `Made without AI` |
| `KI-generiert` | `AI-generated` |
| `Unbekannt – keine Angabe zur KI-Nutzung` | `Unknown – no statement about AI use` |
| `Angabe: KI-generiert` | `Stated: AI-generated` |
| `Angabe: ohne KI erstellt` | `Stated: made without AI` |
| `KI-Herkunft unbekannt` | `AI origin unknown` |
| `Nutzungsrecht bestätigt` | `Right of use confirmed` |
| `Nutzungsrecht nicht bestätigt` | `Right of use not confirmed` |
| `Nutzungsrecht nicht erfasst` | `Right of use not recorded` |
| `„{label}“ ist bereits in dieser Karte. Die bisherigen Angaben (Name, Quelle, Lizenz, KI-Herkunft und Rechtebestätigung) bleiben unverändert; die neuen Angaben wurden nicht übernommen.` | `“{label}” is already in this map. Its existing details (name, source, licence, AI origin and rights confirmation) stay unchanged; the new details were not applied.` |

The following are reused unchanged and need no new keys: `Ich darf dieses Bild in meinen
Karten verwenden.` and `Bitte bestätigen, dass du dieses Bild verwenden darfst.`

The literal `Dieses Bild ist bereits in der Karte vorhanden.` is no longer used by the source.
Keep it in the catalogue ("preserve all prior messages").

Not routed through `VTTUi`, matching their neighbours exactly. Report these, but no catalogue
key is created by this change:
- **Validator errors.** These are raw German `fail()`/`require()` text like the existing ones:
  - client: `Bildherkunft: unbekannter Wert.` (Image origin: unknown value.) and
    `Rechtebestätigung: Ja/Nein-Wert erwartet.` (Rights confirmation: yes/no value expected.)
  - server: `Ungültige Angabe zur Bildherkunft.` (Invalid image-origin statement.) and
    `Ungültige Rechtebestätigung eines eigenen Bilds.` (Invalid rights confirmation of an own
    image.)
- **Credits text.** It is German-only like the existing `Quelle:`/`Lizenz:` prefixes and
  header (inventory C11):
  - `laut Angabe KI-generiert` (AI-generated, as stated)
  - `laut Angabe ohne KI erstellt` (made without AI, as stated)
  - `KI-Herkunft unbekannt`
  - `Nutzungsrecht laut Angabe bestätigt` (right of use confirmed, as stated)
  - `Nutzungsrecht laut Angabe nicht bestätigt`
  - `Nutzungsrecht nicht erfasst`

  Localizing credits is a separate decision.

## Tests written (source only, not run)

- `tests/test_fv16_image_declarations.py` (server/contract):
  - all 12 origin×rights combinations including omissions: exact key sets, ID/PNG identity,
    idempotence;
  - exact legacy form, with no inference from source/licence text that reads like a
    declaration;
  - strict rejection lists `BAD_ORIGINS`/`BAD_RIGHTS` (null, ints, bools, floats, arrays,
    objects, case/whitespace variants);
  - same bytes keep one ID, and a duplicate entry with different declarations is still
    rejected;
  - unchanged budgets and text bounds;
  - version 1 with stamp/symbol/tile references;
  - library API: POST/GET/PUT round trip, malformed PUTs rejected with the stored document
    unchanged, foreign account 404;
  - Atlas private `atlas_domain.bundle`: kept, omitted and idempotent, with malformed values
    raising `AtlasError`.
- `tests/test_fv16_image_declarations_browser.py`:
  - one module Playwright manager running real Chromium **and** Firefox. Display preferences
    use `vtt.display.v1`, and checks assert `lang`, `data-vtt-theme` and `data-vtt-accent`.
    CSP probe and console/page errors are checked through `assert_clean`.
  - `COMBOS` covers chromium 1440 de/paper, chromium 390 en/night, firefox 390 de/night and
    firefox 1440 en/paper. `WIDE` covers chromium de/paper and firefox en/night at 1440.
  - `test_capture_reset_required_confirmation_and_current_document_list`:
    - upload: option values and texts, default `unknown`, required box blocks the save, choose
      AI, reopen resets both;
    - pixel editor: default `human`, the empty error still comes first, then the unchecked box
      blocks the save, Undo/Redo still work, a second session resets, explicit `unknown`;
    - saved file declarations, upload pixels equal to the synthetic source, server
      normalization equal;
    - own-image list attributes and text in the active locale, fit within 390/1440, `<i>`/`<b>`
      shown as text, no horizontal overflow;
    - in EN rows, all new literals must be translated.
  - `test_duplicate_bytes_keep_existing_declarations_and_explain`:
    - a conflicting origin, label and licence leave the entry identical, with the explicit
      toast and no history step;
    - a legacy entry with no declarations stays undeclared after a confirmed duplicate upload.
  - `test_file_legacy_omissions_autosave_and_zip_credits_round_trip`:
    - a placed synthetic stamp;
    - mixed omissions (origin only / neither) survive load, list and resave, with the exact
      legacy key set and unchanged pixels;
    - autosave reload/restore;
    - the ZIP holds only the referenced entry, and the exact CREDITS.txt row includes the
      declarations.
  - `test_client_validator_serializer_and_credits_match_the_server`:
    - the JS validator rejects exactly the shared bad lists, and the server gives the same
      outcome on the client's own file;
    - all 12 combinations through materialize → file / portable / binary / re-file;
    - the server's normalization of the client file equals the client entry;
    - binary key sets and bytes are unchanged;
    - the `customAssetCredits` row text matches;
    - LIMITS parity, and `undefined` counts as absent.
  - `test_personal_library_keeps_declarations_on_another_device_and_denies_foreign_accounts`
    (Flask `site` fixture, both engines):
    - pixel image with an AI declaration, placed and saved to the library;
    - the stored API document keeps both fields;
    - a second device of the same account at 390 shows them;
    - a foreign account lists nothing and gets 404.
- `tests/test_review_maps_browser.py`: only `page.locator('#pixelRights').check()` was added
  before each of the two positive `#pixelSave` clicks (`make_pixel_asset`, and
  `test_pixel_editor_image_survives_file_bundle_draft_and_filters`). No assertion was changed
  or removed. `test_c27_mapmaker_browser.py` uses the patched helper.
  `'Roter Turm – Quelle: Test – Lizenz: CC0 1.0' in credits` still holds because declarations
  are appended after it.

## Verification run

None. This worker had file tools only. Proposed for Codex:
1. **Focused, before and after:**
   - `tests/test_fv16_image_declarations.py`
   - `tests/test_fv16_image_declarations_browser.py`
   - `tests/test_review_maps_server.py`
   - `tests/test_review_maps_browser.py`
   - `tests/test_review_maps_upload_bounds.py`
   - `tests/test_review_map_palette.py`
   - `tests/test_c27_mapmaker_browser.py`
   - `tests/test_mapmaker_library.py`
   - `tests/test_mapmaker_library_browser.py`
   - `tests/test_atlas.py`
   - `tests/test_atlas_browser.py`
   - `tests/test_feedback_b06_*`
   - `tests/test_c04_*`
2. `tools/gauntlet.py --quick` while working, then a fresh full default gauntlet on the final
   source before integration.
3. The locale task for the literals above. EN browser rows fail until the catalogue has them.

## Acceptance checklist (Apply → state)

- [x source] Strict optional `origin`/`rightsConfirmed` on client and server, with omissions
  preserved, the legacy shape exact, and IDs, limits and version unchanged.
- [x source] Serialize file/binary/referenced carry them synchronously. Materialize, library
  and Atlas normalization carry them through the existing flow.
- [x source] Upload: origin select defaults to unknown, the existing unchecked required
  confirmation is kept and reset per open, and the confirmation is recorded only when checked.
- [x source] Pixel editor: editable `human` default, required unchecked confirmation reset per
  open, empty-image error first, Undo/Redo unchanged.
- [x source] Duplicate keeps everything and explains it; no metadata editing.
- [x source] Own-image list reads `ed.doc.assets` and shows the declarations.
- [x source] Referenced-own credits rows show truthful author-statement lines.
- [ ] Not run: every test above, gauntlet, catalogue, review, integration, deploy, live check.

## Residual risks, uncertainties and gaps (not closed here)

- Unverified test assumptions:
  - The canvas PNG re-encode is deterministic per browser session, so the duplicate test sees
    the same bytes.
  - At 390, `#tab-tool` reveals the own-image controls/list.
  - `click_doc(600, 600)` places on a new empty map, as in existing tests.
  - Firefox autosave/restore and downloads behave as in Chromium.
- Credits are longer per own image. The table description is still cut to 600 characters
  (C15). Own rows remain likely to be truncated there. Not addressed.
- Still open, intentionally:
  - the brush-raster provenance loss (C6);
  - the session palette cache with stale labels and no provenance in tooltips (C4);
  - server publication/restore enforcement (C18–C24) and caller-supplied credits;
  - generic campaign uploads (C17);
  - the existing-image editing contract (FV10).
- Atlas is covered at domain level (`atlas_domain.bundle`) and by the shared validator. There
  is no new Atlas HTTP or browser journey in this slice.
- The pixel editor resets its declarations on `open()`, not on `#pixelNew` within one session.
  This matches the existing metadata reset behaviour.
- Rollback: redeploy the prior image. Older normalizers read files that carry the new fields
  but drop them on save/edit, so keep backups until rollout settles.

## Live acceptance proposal (Codex)

Role: map author (DM or player with library access) in Kartenwerkstatt, via Maps → Editor.
1. Upload a synthetic image: the save is blocked until the box is checked. Choose AI and save.
2. Pixel editor: the save is blocked until the box is checked. Save.
3. Check the list lines.
4. Upload the duplicate and check the toast.
5. Library save and reopen on a second device.
6. ZIP CREDITS.txt.
7. A foreign account is denied.

Record the exact source/image/public hashes, a readable backup with no schema change, guarded
app-only activation and scoped QA cleanup. Record the result as "private declaration
persistence" only.
