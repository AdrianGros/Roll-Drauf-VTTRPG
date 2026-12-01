# FV14 schema foundation: verified internal candidate

Status: isolated Deploy candidate; broad quick GREEN, no integration or delivery. Permanent.
Input: accepted FV14 Apply and the1December schema boundary. Codex implemented this part in
roll-drauf-vtt-fv14-approvals-20261130, base355d44cd4, after the occurrence collector part.

The approval model identifies one exact species/background/feat revision per campaign with
its immutable digest, approver and timestamp. It has a PostgreSQL identity primary key,
unique campaign/kind/revision constraint, campaign lookup index, campaign cascade and nullable
approver SET NULL. Campaign rules gain default/server-default0 homebrew_version; creator
drafts gain an optional campaign target with SET NULL and summary output. No approvals are
seeded and these unwired models enforce no selection policy yet.

The explicit migration tool imports no app factory. It requires the four existing baseline
tables and PostgreSQL, uses one explicit caller transaction with local5s lock timeout, adds
only absent schema, and verifies columns/types/nullability/default, identity/PK, exact-revision
uniqueness, unconditional lookup index and FK/delete behavior. A mismatch raises and rolls
back all additions. The CLI owns engine.begin and prints a bounded credential-free JSON proof.
The m82 SQL record matches the verified contract and is idempotent. m82 is free in this checkout;
its availability and actual live schema must be rechecked before coherent release.

Changed: new approval model/registration and export, campaign-rules/draft models, explicit
tools/migrate_fv14_campaign_homebrew_approvals.py, m82 SQL record and one new schema test file.
The schema file is ignored by inherited migration ignore rules; eventual integration must
explicitly include it. No API, evaluator, permissions, catalogs, UI, pins, artwork or live DB
change. Primary application source is untouched.

## Verification

- Final targeted run64passed44.311s:24new schema cases plus27collector and13unchanged origin
  publication cases. These overlap earlier collector evidence; do not sum them as104distinct.
- PostgreSQL16 on the gauntlet's own55432/55495 ports, per-case random schemas, then removed.
  Checks include existing state/version/ability-method preservation, old queries, generated
  IDs/model defaults, exact-revision uniqueness, empty approvals, FK rejection/cascades,
  nullable draft target, repeat execution, SQL/model schema parity, explicit transaction,
  malformed type/null/default/generator/unique/FK/index and transactional rollback.
- First targeted run62passed1failed: a timezone-bearing timestamp was incorrectly accepted
  because SQLAlchemy prints both timestamp variants as TIMESTAMP. The verifier now checks its
  timezone property explicitly; the original refusal assertion passes. A partial-index refusal
  case was added. No assertion, deadline, skip or known-list was weakened.
- Three new Python files pass full Ruff. The normal broader quick selected113unit files and
  22PostgreSQL files. Initial lint found one unexported registry import; that run was interrupted
  and retained, then the class was added to __all__. Rerun GREEN on fingerprint2f71034c:1006unit and329PostgreSQL passed,37approved known,0new/healed;lint8green. The targeted64 run preceded only this registry export change; the quick rerun
  covers the final candidate.

Proofs: docs/proofs/fv14-campaign-approvals-2026-12-01/. The initial immutable candidate and
final reviewed snapshot are retained under /srv/migration/2026-12-01/. No source commit,
default full, production migration, activation, live role journey or rollback rehearsal is
claimed. The SQL record itself is not covered by the gauntlet's vtt/tests/tools fingerprint;
its separate exact hash and real execution proof must travel with the coherent release.

## Remaining acceptance and handoff

The broader quick is complete. Next implement the single shared checker and atomic anchor,
all creator/transfer/progression paths, catalogs and distinct DM/Player controls under the
accepted contracts. PostgreSQL first-write/revocation/assignment/level-up ordering remains
unimplemented and unverified. Carry all schema/server/UI together through a modern full gate,
commit/push, readable backup, explicit verified migration, guarded app activation, normal live
role journeys and scoped cleanup. The old image can ignore these additive columns/table;
production rollback keeps the schema and restores the prior image. No live rollback ran here.
