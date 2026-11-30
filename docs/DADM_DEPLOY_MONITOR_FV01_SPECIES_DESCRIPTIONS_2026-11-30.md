# FV01 source-backed species descriptions · delivered and monitored

Status: bounded slice committed, pushed, deployed and live verified30November2026.
Permanent evidence. Input: [Apply](DADM_APPLY_FV01_SPECIES_DESCRIPTIONS_2026-11-30.md),
[worker handoff](DADM_DEPLOY_FV01_SPECIES_DESCRIPTIONS_2026-11-30.md).
The whole FV01 and FV18 packets remain open.

The selected Elf/Tiefling lineage note now uses one of six exact English Level1 table cells
when English rules are selected. The other rules mode keeps the canonical German text.
The Drow source zero-width space and original feet units are preserved. Each English entry
is bound to its own option label row in the64 pinned source inputs; Tiefling's actual table
anchor remains origins.species.human.table-1. Missing/unavailable overlays retain the honest
marked German fallback, and homebrew/user text stays literal. No canonical mechanics, IDs,
choices, evaluation, units preference, editor/permissions/schema or artwork changed.

Source `5408db1e9027c810128cb052825023b5f6fb42e6`, pushed branch
`fix/full-version-continue-20261129`. Image
`roll-drauf-vtt-app:fv01-species-descriptions-20261130-5408db1e9`, identity
`sha256:fdff3c273890d4b3fbf4320317449e45dc353ced892276cff92cdfe668800e40`,
started11:31:12UTC. Exactly two creator scripts and generated creator-display.json are
overlaid on numeric-grid imagec251c30. All847names/147terms/64pins and prior overlay fields
are unchanged apart from the six new descriptions and their resolved coverage entry.

## Verification and acceptance

- Six builder/API cases, source compiler generation/--check and JS syntax passed. Source
  rejection checks cover15 mapping mutations plus source drift. Only the two
  species browser expectations intentionally replaced by genuine English content changed;
  unavailable/unmapped fallback and literal homebrew assertions are preserved separately.
- Final modern focused browser run:26passed684.17s on frozen87a09414. Quick green with6cases.
- Fresh default-base full completed green11:23:59UTC on the exact unchanged fingerprint
  `87a09414e26e620d73a3117545148a7aef544c9599305ca05f38c780a7cf9606`:
  1917unit passed/43approved known failed/3skipped;435PostgreSQL passed/12approved known failed.
  Lint64changedPythonfiles green,0new/healed failures. All55baseline failures executed and
  their list was not changed. The full browser suite was not run;26focused cases are separate.
- The earlier06:52 full attempt lost its runner without a final result or PG evidence. It
  was unavailable, never green. The unchanged rerun used an independent transient test service
  and captured all stage results. Its disposable database was removed normally. Cause of
  the original runner loss remains unconfirmed; no source/assertion/timeout change was used.
- Two normal live journeys passed: DMChromium1440, DEsite/ENrules/night; PlayerFirefox390,
  ENsite/DErules/paper, default accent. Entry: dashboard→Play/characters→Create character→
  Guided steps→Fighter→Origin, then all six choices, Settings language switch and reload.
  Raw textContent/lang matches the exact source, canonical lineage IDs remain stable, and
  draft id/version/state/data/evaluation are identical across switching/reload. Site language
  and ft preference remain selected; auth200 and0pageerrors. Drafts are intentionally incomplete;
  existing validation findings are not described as browser errors or translated by this slice.
- All405running source hashes and7public JS/JSON hashes match committed source. Health healthy,
  obsolete.orig templates absent and other VTT services keep identity/start time. Desktop night
  and phone paper screenshots reviewed: changed note is readable within its card. The retained
  narrow navigation/layout audit and German validation prose are not claimed closed.

## Recovery and cleanup

Readable pre-release PostgreSQL archive546410bytes, archive list verified; restore not
exercised and no schema tables changed. Release record/guarded rollback:
`/srv/migration/2026-11-30/fv01-species-descriptions/5408db1e9/`.
Prior alias `roll-drauf-vtt-app:fv01-species-descriptions-rollback-c251c30f136d`, prior image
`sha256:c251c30f136d66f6acbf2549ff3c697b7c1ce841ecd45bed16db28f73dd165df`.
Rollback syntax checked, not executed. Existing two-file Compose retained; app-only recreation.

Both synthetic users183/184, their2drafts and2sessions removed. Host and container credential
manifests removed; tokens never entered Git. No final characters, campaigns, worlds, publication
or real-user changes. No generated artwork or generative use of Ducky originals.

Evidence: [full gate](proofs/fv01-species-descriptions-2026-11-30/full-result.json),
[stage counts](proofs/fv01-species-descriptions-2026-11-30/full-stage-results.json),
[live journeys](proofs/fv01-species-descriptions-2026-11-30/live.json),
[running/public hashes](proofs/fv01-species-descriptions-2026-11-30/running-source.json),
[release/backup/rollback](proofs/fv01-species-descriptions-2026-11-30/live-release.json),
[cleanup](proofs/fv01-species-descriptions-2026-11-30/cleanup.json).

Residual medium scope: remaining creator labels/validation, sheet/inventory/progression and
shared-view language remain open. Actual Claude returned a sheet-language Apply draft;
[coordinator review](DADM_APPLY_FV01_SHEET_LANGUAGE_REVIEW_2026-11-30.md) requires technical
rework before implementation. Next technical delivery is guarded function-only optional-property
Undo, while separate FV12/FV18 PNG and FV16 declarations candidates stay under verification.
