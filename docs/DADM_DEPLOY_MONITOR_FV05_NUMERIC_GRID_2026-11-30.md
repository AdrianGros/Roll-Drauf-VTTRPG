# FV05 numeric tile-grid controls · delivered and monitored

Status: bounded slice committed, pushed, deployed and live verified on30November2026.
Permanent evidence. The whole FV05 packet and FV18 release gate remain open.
Input: [Apply](DADM_APPLY_FV05_NUMERIC_GRID_2026-11-29.md),
[worker implementation and coordinator gates](DADM_DEPLOY_FV05_NUMERIC_GRID_2026-11-29.md).

## Delivered behavior

Tile-tool and tile-layer panels accept whole-number sizes8–256px and retain the five presets.
Valid nonpreset values such as40/70 show one labelled current-value option and a synchronized
numeric field. Empty-layer changes remain one Undo command. Occupied layers retain every cell,
size, position, layer and history step; only the explicit new-layer offer creates the requested
empty layer. Both controls and the ordinary next-layer default retain the effective old size
on refusal. Invalid values are visibly refused without rounding/clamping or domain mutation.

No map dimensions, origin, snapping, native rotation, serialization version, cell triples,
server validator, schema, permissions or artwork changed. Existing reference-grid, hidden-layer,
brush/palette, object/path, creator/seat/phone/night and memo deliveries are preserved.

Source `afc9047b2422ffd49c0e98c2e3f2c2da43b3b881`, pushed branch
`fix/full-version-continue-20261129`. Image `roll-drauf-vtt-app:fv05-numeric-grid-20261130-afc9047b2`,
identity `sha256:c251c30f136d66f6acbf2549ff3c697b7c1ce841ecd45bed16db28f73dd165df`,
started30Nov06:17:52UTC. App overlay contains exactly3 mapmaker files and3 compiled UI catalogs,
on memo image2f91b4f62ce4. Locale task and regression test remain source-only. All3899 previous
UI messages and847 names/147 terms/64 rule-source pins are unchanged;3 new UI messages added.

## Checks

- A reproduced default-state defect was red in two cases before the worker correction:
  rejecting a layer-entry resize of imported40/70 incorrectly left32 as next-layer default.
  Both expected failures are recorded; assertions/timeouts were not weakened.
- Current modern source:20 targeted browsers passed in one299.86s run (17new plus3 unchanged
  occupied/reference/file roundtrip cases). JS syntax and catalog --check green (3902 sources).
- Quick gauntlet green:57 passed,13 approved baseline failures. Default-base full green at
  06:14:12UTC on frozen0867593541f89ecaacf4c4fb9dfa7464463d77cb13d8f8d9794f76af59bd81f9:
  1915 unit passed/43 known failed/3 skipped;435 PostgreSQL passed/12 known failed; lint green
  on57 changed Python files; no new or healed-known failures, unchanged55-entry known list.
  All baseline failures execute. Full browser suite was not run.
- Four normal live journeys passed: DM Chromium1440/de/night, Player Firefox390/en/paper,
  DM Firefox1440/en/paper, Player Chromium390/de/night; default accent throughout. Entry is
  dashboard→Maps, then new blank map→Tiles→40px stroke→layer70 request/refusal→explicit offer,
  Undo/Redo→invalid70.5 refusal→file save→actual autosave reload. Both controls remain synchronized
  and inside their panels; exact old tile/layer state, v1 cell triples and authentication200 hold.
  No page errors, response mutation, publication, remote project or real-user data change.
- Public5 JS/JSON file hashes and all405 running source files match the committed source.
  Live health is healthy; every other VTT service keeps its identity/start time.
  Mobile paper and desktop night screenshots reviewed for the changed controls. This is
  bounded panel/canvas acceptance, not a claim to close the retained global FV03 layout audit.

## Proof-only coordinate correction

The first desktop live journey passed. The first mobile Firefox run stopped on a click at
map640,640, exactly the boundary of40px cells. The diagnostic recorded requested CSS106.8,308.8
but actual pointer106,308 at zoom0.1575, correctly selecting15,15. A cell-center click660,660
selects16,16 with0 errors. Only that proof click changed; every exact cell/history/refusal/
persistence assertion and timeout stayed. All four live journeys then passed in one rerun.
This is not an application fix or a hidden failure suppression. Initial evidence is retained.

## Recovery and cleanup

Readable pre-release PostgreSQL archive546410bytes; no tables changed. Archive list verified,
restore not exercised. Release record and guarded rollback under
`/srv/migration/2026-11-30/fv05-numeric-grid/afc9047b2/`. Prior image alias
`roll-drauf-vtt-app:fv05-numeric-grid-rollback-2f91b4f62ce4`, identity
`sha256:2f91b4f62ce46fcfe69c9872faf4b1366a1275cb05f4ab39086ccd1f1f4f8334`.
Rollback syntax checked, not executed. App-only recreation retained the two Compose files.

Both qa_feedback_fv05grid_ users and their2 sessions removed. No campaigns or remote maps were
created. Container and host credential manifests removed; credentials never entered Git.

Evidence: [gates](proofs/fv05-numeric-grid-2026-11-29/release-gates.json),
[live journeys](proofs/fv05-numeric-grid-2026-11-29/live.json),
[image/hash/backup/rollback](proofs/fv05-numeric-grid-2026-11-29/live-release.json),
[coordinate probe](proofs/fv05-numeric-grid-2026-11-29/mobile-boundary-probe.json),
[cleanup](proofs/fv05-numeric-grid-2026-11-29/cleanup.json).

## Residual work and next action

FV05 remains open for field-count/new-map sizing, snap-anchor semantics and native tile
rotation through every format consumer. The pending13-versus25 snap-pattern question is
unanswered; no dependent snapping code was written. The earlier worker startup timeout
remains an FV18 timing observation despite the later clean20-case modern run.
Next: separately integrate the immutable FV01 six-description candidate onto this delivered
base, then final-source quick/full/browser/live gates. Undo is another separately verified
worker candidate. Claude is implementing only the bounded FV12 tip/roughness contract;
closed-outline fill/coast waves remain separate. No whole packet completion is implied.
