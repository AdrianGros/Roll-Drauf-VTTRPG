# FV03 optional account response errors · delivered and monitored

Status: bounded functional slice delivered, pushed and live verified on30November2026.
Retention: permanent. The whole FV03 packet and FV18 full-version verification remain open.
Input: [Apply](DADM_APPLY_FV03_MEMO_RESPONSE_ERRORS_2026-11-29.md),
[worker Deploy and coordinator gates](DADM_DEPLOY_FV03_MEMO_RESPONSE_ERRORS_2026-11-29.md).

## Result and boundary

An optional account memo whose successful HTTP response body later rejects now reaches
getMemo's existing null fallback. The change awaits response.json inside its original
try/catch. It preserves successful memo/profile counts,401 refresh, cache and non-OK
behavior, authentication/cookies and domain error reporting. There is no global rejection
filter or auth production change. Existing creator click timing, table seat order, phone
width and night-book deliveries are preserved. Artwork is inherited unchanged; no image
was generated or used generatively.

Source `ec390f2cb75eefaaead7d4c23d1c34fdfbabd716`, pushed branch
`fix/full-version-continue-20261129`. Only application change:
`vtt/static/js/vtt-main-nav.js`. The commit also carries the meaningful browser regression
and the separately documented test-only auth clock correction, with all13 malformed cases
and exact refusal reasons retained. The production image inherits641ff6419/image29a5a17fd569,
changes only that JS file, and matches403 checked source files, including64 rules pins and
847-name/147-term display data.

Live image `roll-drauf-vtt-app:fv03-memo-body-20261130-ec390f2cb`, identity
`sha256:2f91b4f62ce46fcfe69c9872faf4b1366a1275cb05f4ab39086ccd1f1f4f8334`,
started30Nov05:32:42UTC. Existing two-file production Compose configuration retained.
App-only recreation; every other VTT container identity/start time is unchanged.

## Verification

- Four controlled body-rejection cases were red before the fix. Genuine streamed memo
  cancellation reproduced the exact Firefox message/buildAccount stack; Chromium is the
  control. Current-source new10 plus existing3 navigation cases passed.
- Focused quick on final506877f3 fingerprint passed59 auth cases plus10 new memo cases;
  lint green. Default-base full completed green30Nov05:28:47UTC on the same frozen source:
  1915 unit passed,43 approved known failed,3 skipped;435 PostgreSQL passed,12 approved
  known failed; no new/healed-known failures and unchanged known list. All55 approved
  failures still execute. This is not a full browser-suite claim.
- Four normal live journeys passed: Player Chromium390/de/night; DM Firefox1440/en/paper;
  Player Firefox390/en/night; DM Chromium1440/de/paper. Every journey uses default accent.
  Normal UI entry: dashboard account profile, then ribbon→Atlas→conversations→compendium,
  two Back/two Forward, reload and direct Atlas. Each destination settled with exactly one
  visible ribbon, username/count/profile, authenticated200 and retained cookie. Own profile
  zero-count display passed, with0 application pageerrors. No production response mutation.
- Mobile night and desktop paper screenshots visually reviewed. The narrow ribbon remains
  a separate retained FV03 layout task; this slice does not claim a layout redesign.
- Public navigation JS returned200 and SHA256
  `67d951b7d393697036bfb4b86ce2a05714a213f06e6a16828c6c3a6ff6c77d0a`, identical to committed
  source. Health healthy, obsolete .orig templates still absent.

Proofs: [release gates](proofs/fv03-navigation-errors-2026-11-29/release-gates.json),
[live journeys](proofs/fv03-navigation-errors-2026-11-29/live.json),
[image/hash/backup/rollback](proofs/fv03-navigation-errors-2026-11-29/live-release.json),
[cleanup](proofs/fv03-navigation-errors-2026-11-29/cleanup.json).

## Recovery and cleanup

Readable pre-release PostgreSQL archive546410bytes; no schema tables changed. Archive list
verified; restore not exercised. Release record and guarded rollback script:
`/srv/migration/2026-11-30/fv03-memo-body/ec390f2cb/`.
Rollback target `roll-drauf-vtt-app:fv03-memo-body-rollback-29a5a17fd569`, prior image
`sha256:29a5a17fd5691ade663c243791b227df03ef9d3142d0898d85a0d9c7f74778c8`.
Rollback script syntax checked, not executed. All credentials stayed outside Git.
Both synthetic qa_feedback_fv03nav_ users and their2 sessions removed; no campaigns/worlds
created. Protected container and host credential manifests removed.

## Residual risks and next action

Medium historic attribution risk is bounded: this closes only demonstrated optional memo
body rejection. The separate rapid-history login detour and old sightings without stacks
remain unproven and are not claimed fixed. FV03 also retains conversations/Atlas consistency,
narrow ribbon, native dropdown distinction and remaining night inventory.

FV18 retains the one historicalT25 full-run failure: the unchanged case passed isolated and
in this final full run, but its original cause is unconfirmed. The independent queue-order
probe is a hypothesis, not a shipped fix. No tests/timeouts/known failures changed forT25.
Full-version remaining packets and previously recorded startup/hardware/OAuth gaps remain.
Next: integrate the independently reviewed FV05 numeric-grid candidate onto this delivered
base, then its modern-source quick/full/browser/live gates. FV01 six source descriptions
remain a separate worker candidate; sheet/editor language and validation remain open.
