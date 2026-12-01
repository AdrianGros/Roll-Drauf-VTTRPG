# FV09 complete optional-property Undo: delivered and monitored

Status: bounded slice committed, pushed, deployed and live verified30November2026.
Permanent evidence. Input: [Apply](DADM_APPLY_FV09_OPTIONAL_UNDO_2026-11-30.md),
[worker implementation](DADM_DEPLOY_FV09_OPTIONAL_UNDO_2026-11-30.md).
Whole FV09 and FV18 remain open.

Undo now restores the complete item snapshot in place, including removal of optional own
keys absent before the edit. Adding a path name or explicit label font and undoing it
returns to the original absence, including after file save and autosave restore. Redo
restores the exact edited snapshot. Existing values/nulls, object identity, selection,
geometry, deep copies, invalidation and command/history accounting stay intact.

Source `df807a4bf4a292f8de09644ce3f84afa564c4847`, pushed branch
`fix/full-version-continue-20261129`. Image
`roll-drauf-vtt-app:fv09-optional-undo-20261130-df807a4bf`, identity
`sha256:bcecad13b13ee85be57656809553249703863982a5d7f506cc76c1606099ac44`,
started22:09:51UTC. Only updateItem.set in mapmaker/js/app.js is overlaid on the verified
5408db1e9/fdff3c27image. Numeric controls, species descriptions, palettes, permissions,
format v1 and all other shipped work are preserved. No schema or artwork change.

## Verification and acceptance

- Regression failed on the prior implementation. Final modern plain browser run9passed
  (494.381s), covering4new Chromium/Firefox paper/night DE/EN cases and5unchanged path/font/
  node/rotation regressions. Complete before/after snapshots, first-added optional keys,
  ordinary existing-value edits,3Undo/Redo cycles, IDs, selection, exact history steps,
  v1 file/server normalization, real autosave restore and personal-library second-device
  behavior are covered. Modern quick22passed; no test assertions or deadlines changed.
- Fresh default-base full GREEN on frozen fingerprint
  `ec7b9f7ba3b14c5a9151497745cd15da013866d7587b153d3f237fa3ce1ae6bd`:
  1917unitpassed/43approvedknownfailed/3skipped and435PostgreSQLpassed/12approvedknownfailed.
  Lint68changedPythonfiles green,0new/healed failures. All55approved baseline failures
  execute and their list is unchanged. The full browser suite was not run;9focused cases
  are a separate gate. Full recheck used the normal selection/workers/deadlines/verdict.
- Prior full was RED at T25 entered.wait(20), before the delivery callback:434PGpass plus
  the12approvedknown and1unapproved failure. It remains recorded. An external isolated
  diagnostic passed with entry3.8s and bothworkers7.8s; cause is unconfirmed. The unchanged
  fresh full passed with read-only sampling of its own disposable test-DB waits. This
  verifies the exact source; it is NOT a claimed T25 fix or closure of FV18 stability.
- Two normal live journeys pass: DMChromium1440DE/night, PlayerFirefox390EN/paper, both
  defaultaccent. Dashboard ribbon→Maps→blankmap→path/name inspector→3Undo/Redo cycles→
  existing-name edit and Undo twice→label/font inspector→3cycles→existing-font edit and
  Undo twice→File save→actual autosave reload/restore. Exact items/IDs/history are checked;
  name/font remain absent in the v1file and restored document; auth200 and0pageerrors.
  No hidden route, response override or app-state mutation was used.
- All405running source hashes and8publicJS/JSON hashes match the commit. Old.orig
  templates remain absent. Other VTT service identities/start times are unchanged.
  Desktopnight andphonepaper screenshots reviewed: affected controls/content are readable.
  Existing header/narrow-navigation width work remains FV03; these screenshots do not
  claim its closure. Maps use only a synthetic empty-map path and label.

## Recovery and cleanup

Readable pre-release PostgreSQL archive546410bytes, archive-list check passed; restore
not exercised. No schema tables changed. Release record and guarded rollback:
`/srv/migration/2026-11-30/fv09-optional-undo/df807a4bf/`.
Prior alias `roll-drauf-vtt-app:fv09-optional-undo-rollback-fdff3c273890`, image
`sha256:fdff3c273890d4b3fbf4320317449e45dc353ced892276cff92cdfe668800e40`.
Rollback syntax checked, not executed. Existing two-file Compose and app-only recreation.

Synthetic users185/186 and their2sessions removed. Container andhost credential manifests
and host private directory removed; post-cleanup health isOK. No server map project,
character, campaign, world, publication or real-user change. No generated art or generative
use of Ducky originals.

Evidence: [fresh full](proofs/fv09-optional-undo-2026-11-30/full-result.json),
[stage counts](proofs/fv09-optional-undo-2026-11-30/full-stage-results.json),
[prior red](proofs/fv09-optional-undo-2026-11-30/full-first-result.json),
[browsers](proofs/fv09-optional-undo-2026-11-30/modern-browser-result.json),
[live roles](proofs/fv09-optional-undo-2026-11-30/live.json),
[running/public source](proofs/fv09-optional-undo-2026-11-30/running-source.json),
[release/backup/rollback](proofs/fv09-optional-undo-2026-11-30/live-release.json),
[cleanup](proofs/fv09-optional-undo-2026-11-30/cleanup.json).

Residual scope: per-node curves/hardness, line styles/dashes/colors, path-place relations,
river-sea treatment, tracking and curved labels remain open. Full-version7/18closed count
is unchanged; FV09 is now partly delivered. Next: finish preserved brush/PNG candidate
regressions and private-menu diagnosis, then exact modern gates and live delivery for the
next functional slice. Sheet/approval source candidates remain isolated and unshipped.
