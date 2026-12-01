# DAD-M Apply DRAFT — FV14 campaign approvals for published homebrew

Phase: **Apply, DRAFT rework r2 for Root review**. Task: **FV14** (whole scope retained). Worktree
`/home/admin/projects/roll-drauf-vtt-fv16-declarations-20261130`, base `e5c3182cf`. The separate uncommitted
FV16 private-image candidate in this tree was not opened, edited or relied on. This is the only file written.

**Rework r2** answers `docs/DADM_APPLY_FV14_CAMPAIGN_APPROVALS_REVIEW_2026-11-30.md`:
- review item 1 (assignment lock): §8 E5, §10.2, §14 G;
- item 2 (transfer as a new selection): §4, §8, §11, §14 D;
- item 3 (lock freshness and lazy anchor): §10, §14 G;
- item 4 (target semantics and route variable): §4, §7, §12, §14 C.

The coordinator's resolved facts are adopted as given: the role boundary (§6), the migration mechanism (§5, §15),
the two feat pickers (§12) and Q1/Q2 (§17). No owner question remains open.

No code, test, tool, catalog, register or other doc was changed. Nothing was executed: no tests, commands, git,
DB, browser, network or production access. All facts below come from reading source at this base. "Verify at
Deploy" marks a source fact that Deploy must confirm against the actual integration base.

Current live is reported as `5408db1e9` (six species descriptions, no homebrew permission change). Deploy must
rebase on the integration base Codex names, not on this worktree.

Inputs read: `AGENTS.md`, `CLAUDE.md`, `dadm/framework/runtime/cards/apply-card.md`,
`docs/DADM_DISCOVER_FV14_HOMEBREW_APPROVALS_2026-11-30.md` (the Discover report),
`docs/DADM_DISCOVER_FV14_COORDINATOR_REVIEW_2026-11-30.md` (the coordinator review) and the handoff. The Discover
report's R7 is **rejected** as the coordinator ruled. Its other claims were rechecked against source below.

---

## 1. Design summary

1. **Approval record.** A campaign has an explicit allowlist of **exact immutable revision rows**: a Species
   (`ce_species_revisions.id`), Background or Feat (`ce_rule_revisions.id`). Each row is stored with its kind and
   its `profile_digest` at approval time. Only an authorized DM writes the allowlist, through the existing
   `_campaign_member(campaign_id, dm=True)` → `_is_dm` → `restrict_campaign_role` chain. The allowlist has an
   optimistic version.
2. **Approval narrows and never grants.** In campaign X, a homebrew revision is usable by user U only if
   `can_select(U,row)` (existing, unchanged) **and** `approved(X,row)`. Approval never makes a revision readable
   by anyone who could not already read it. This rule covers every non-SRD scope: global, campaign and personal.
3. **Campaign target early.** A draft gets an optional `campaign_id` target. It acts as a selection context only:
   it filters catalogs and produces blockers in the draft view. Server authority stays at the points where a
   character enters or acts in a campaign: finalize, assign and level-up. Every one of those re-checks
   approvals itself and does not trust the draft target.
4. **New selections vs. grandfathered pins.** Choices already stored on a finished character stay mechanically
   stable and always evaluate from their pins. They are never approval-checked while the character stays in its
   campaign; only a transfer into another campaign checks them (item 7). Every **new explicit selection
   occurrence** is checked against the current allowlist, even when the same revision is already pinned
   (repeat in a new slot, or re-selection after a level-down). The check compares occurrences at their paths,
   not a set difference of ids.
5. **One collector, one evaluator.** The existing `origin_profiles.selected_ids` walker (which already covers
   nested `featureChoices`, `origin_profiles.py:27-29`) is refactored into a single path-aware occurrence
   walker, and `selected_ids` is derived from it. Prerequisites, categories, repeatability and level/ability
   checks remain in `creator_rules.evaluate`. Approval only decides which revision rows enter the rules data.
6. **Progression gets a minimal resolver.** For an in-campaign character's level-up, only newly selected
   approved Feat revisions are added to `sheet_link.rules_data(char)` through the existing
   `origin_profiles.with_pins`. They are pinned on commit, in the same transaction.
7. **Transfer is a new selection.** Moving a finished character into a campaign checks each referenced pin
   against its current immutable row (access, approval, three equal digests). The character keeps evaluating
   from its own pins; nothing is re-evaluated from rows.
8. **One lock order.** Every enforcing writer locks **character → campaign rules row (shared)**. It then queries
   approvals fresh, and holds both locks until commit. Allowlist writes lock only the rules row (exclusive).
   Preview, catalogs and draft blockers are advisory and never grant authority.

## 2. Rechecked source facts (authority for this design)

| Fact | Source |
|---|---|
| Access is decided only by `can_select(user,row)`: personal = author, campaign = owner or active member of any role, global = everyone. | `vtt/characters/species_catalog.py:27-45` |
| Species catalog: latest revision per `(scope_kind, scope_id, lineage)`, keyed by user only. | `species_catalog.py:74-96` |
| Origin catalog: same filter. A background is dropped if its linked homebrew feat is not selectable. | `vtt/characters/origin_catalog.py:44-62` (`:56-60`) |
| Origin resolve walks `selected_ids` and follows a background's linked `featId`. | `origin_catalog.py:25-41` (`:38-40`) |
| `selected_ids` collects `background.id`, `species.choices.*`, `advancements[kind=feat].featId` **and nested `featureChoices.*.*`**. The R7 rejection is confirmed. | `vtt/rules_content/origin_profiles.py:15-30` |
| `SrdCreatorDraft` has no campaign column. Updates use a version CAS. | `vtt/models/srd_creator_draft.py:7-35`; `vtt/characters/srd_creator.py:252` |
| Save/evaluate run the access check through `_clean_state` → `species_catalog.resolve` and reject with 422. `_view` turns access problems into blockers. | `srd_creator.py:75-96,144-159,190,243` |
| Finalize: campaign comes from the body, then membership check, ability method, species binding, origin re-resolve and binding, pins, and draft CAS. | `srd_creator.py:281-345` (`:310-333,337-343`) |
| Assign is owner-only, runs `check_character_for_campaign`, and changes nothing while tokens or assignments exist. It reads the character **unlocked** (`_get_character_or_404` without `write_lock`) and writes `campaign_id` later. It has no archive refusal. | `vtt/characters/routes.py:282-318` (`:290,316`); `vtt/characters/srd_party.py:76-84` |
| `lock_character` = `db.session.get(Character, id, with_for_update=True, populate_existing=True)`; `_get_character_or_404(write_lock=True)` uses it. | `vtt/characters/writes.py:6-9`; `routes.py:90-98` |
| Level-up locks the character before it reads campaign, state or pins. Preview does not lock. | `srd_creator.py:653,725,743` |
| R6 asymmetry: the species binding passes a `None` target, but the origin binding rejects a campaign-scope pin for a `None` target. Both run over **all** stored pins. | `species_catalog.py:113-118`; `origin_catalog.py:65-70`; `srd_party.py:82` |
| `CampaignSrdRules`: `campaign_id` PK; `ability_methods` JSON `NOT NULL` with model `default=list`; `updated_at` model `default=utcnow`. `set_campaign_rules` inserts lazily without a lock. | `vtt/models/campaign_srd_rules.py:10-13`; `srd_party.py:52-57` |
| No engine `isolation_level` override, so PostgreSQL runs READ COMMITTED: each statement gets a fresh snapshot. | `vtt/config.py`, `vtt/extensions.py` (grep, none found) |
| The species and origin catalog routes have no route variable. The client omits `campaign_id` from the finalize body when no campaign is chosen. | `srd_creator.py:376,892`; `vtt/static/js/srd-creator.js:807`; `srd-creator-steps.js:887` |
| The progression feat pickers read the shared `srdCreatorData.feats` at **two** places. A third read is the chosen-feat name lookup. | `vtt/static/js/srd-progression-ui.js:505,630` (`:519`) |
| Import and duplicate always create `campaign_id=None`. | `vtt/characters/srd_export.py:196`; `vtt/characters/srd_manage.py:78` |
| The legacy `POST /characters` refuses SRD data. | `routes.py:50-62,204` |
| Level-up: owner-only, write-locked character. Rules data is SRD plus existing pins only. `build_state` appends advancements and locks feature choices that are already set. | `srd_creator.py:648-670,721-763`; `vtt/characters/sheet_link.py:42-44`; `vtt/rules_content/species_profiles.py:87-94`; `vtt/characters/srd_progression.py:272-350,353-396` |
| `apply_evaluation` never adds pins. | `srd_progression.py:399-416` |
| Evaluator: `feat-unknown` / `feat-repeat` (homebrew feats are `repeatable=False`), plus homebrew category, minLevel, ability and `feat-category` checks. | `vtt/rules_content/creator_rules.py:305-310,447-476,511-516`; `vtt/creation_engine/origins.py:82` |
| The DM-only campaign rules pattern: `_campaign_member(dm=True)` → `_is_dm`. | `vtt/characters/srd_party_routes.py:15-26,88-100` |
| `_is_dm` = owner or active DM/CO_DM/CODM, lowered by a carried Player context. | `vtt/socket_handlers.py:473-488`; `vtt/play/contexts.py:82-86` |
| HTTP guard: an invalid header gives 403 `table_context_required`; a context for another campaign than `view_args.campaign_id` gives 403 `context_resource_mismatch`. | `contexts.py:132-159` (`:152-157`) |
| The client sends `X-VTT-Context` only when `window.VTTTableContext` is set. | `vtt/static/js/auth.js:23` |
| Schema files are hand-written SQL; the latest is `m81`. No `m82` exists at this base. | `migrations/migration_m81_srd_campaign_rules.sql`; `migrations/` listing |
| Production must not use runtime `db.create_all()`. `create_all` runs only under `AUTO_CREATE_SCHEMA`, and the production default is `false`. | `migrations/README.md:31-32`; `vtt/__init__.py:310-312`; `vtt/config.py:286` |
| The release helper's `schema` step takes and checks a backup, then **creates only new tables** from model sources and verifies their columns. It never ALTERs existing tables. Columns on existing tables have an explicit transactional tool pattern (`engine.begin()`, `SET LOCAL lock_timeout`, inspector check, verify, fail closed). | `tools/release_committed_vtt.py:112-147`; `tools/migrate_discord_avatar_snapshot.py:11-34` |
| Throwaway PostgreSQL for tests is supplied through the gauntlet environment. | `tests/test_gauntlet.py:74-77`; `tests/test_feedback_b07_postgres_migration.py:10` |
| UI: creator catalogs are fetched without a campaign. The campaign is chosen only on the review step. The sheet loads SRD-only `/creator-data` into a shared `srdCreatorData`. The DM tools hold only awards and ability-method rules. | `vtt/static/js/srd-creator.js:798-821,839-846`; `vtt/static/js/srd-creator-steps.js:881-887`; `vtt/templates/character-sheet.html:1543,1852-1867`; `vtt/static/js/srd-party-ui.js:243-279` |

Not found at this base, so treated as absent: a campaign-ownership-transfer route (searched
`vtt/campaigns/routes.py`); a revision delete/unpublish route (Discover §3.1); a homebrew socket event (Discover §3.6).
Deploy re-greps these.

## 3. Solution boundary

**In scope (FV14):** the approval record and its version; the DM approval API and UI; campaign-aware catalogs;
the draft campaign target; approval blockers in draft view and evaluate; approval enforcement at finalize,
assign (locked, transfer as a new selection) and level-up preview/commit; pinning of new approved feats at
level-up; the rebuild draft target; read-only approved list for members; tests, including PostgreSQL ordering
tests; the additive schema change through an explicit migration tool (§5).

**Explicitly unchanged:**
- Global-publication policy and the CE publish routes (`species_routes.py`, `origin_routes.py`).
- `can_select` semantics, and the access rejection at save, import and rebuild.
- Pin schema, Eagle documents and the private CE sandbox (`homebrew_runtime.py`).
- The existing species/origin `campaign_problem` asymmetry for `None` (R6). It is untouched and kept separate
  from the approval check.
- Campaign-less characters: creation still uses all readable homebrew, and level-up still uses SRD plus pins.

**Not designed (by instruction):** a sharing-request workflow, a marketplace, approval of unreadable records, or a
lineage-following approval.

## 4. Definitions (normative for Deploy)

- **Publication identity:** `(kind, revision_id, profile_digest)`. `kind ∈ {species, background, feat}`. Species
  ids are `homebrew.species.<id>` (`species_profiles.py:18,31-41`); Background/Feat ids are
  `homebrew.<kind>.<id>` (`origin_profiles.py:7-12`). Revision rows are insert-only. An approval whose stored
  digest no longer equals the row's `profile_digest` counts as **not approved** (defense in depth).
- **Approved in X:** an allowlist row `(X, kind, revision_id)` exists **and** its digest matches the revision row.
  The allowlist is read by a fresh query; at a committing enforcement point that query runs only after the
  shared rules-row lock (§10).
- **Reference:** `(path, kind, revisionId, pinDigest)`. It is built from one walker occurrence (below).
  - `pinDigest` is `None` for a draft or level-up candidate.
  - For a finished character it is the `digest` of the character's own pin: the `speciesPin`, or the
    `rulePins` entry whose `revisionId` and profile kind match.
  - A homebrew occurrence on a finished character without a matching pin is a reference with a missing pin.
    It always fails.
- **Usable by U in X:** `can_select(U,row) ∧ approved(X,row) ∧ scope-compatible(row,X)`. `scope-compatible` is
  false for `campaign` scope Y ≠ X. This mirrors the existing binding at `srd_creator.py:318-322` and
  `origin_catalog.py:65-70`.
- **Selection occurrence:** a `(path, id)` pair produced by the one walker. Paths:
  - `species.id`
  - `background.id`
  - `species.choices.<choiceId>`
  - `advancements[<classKey>:<classLevel>].featId` (advancement entries carry `classKey` and `classLevel`,
    `srd_progression.py:304`)
  - `featureChoices.<classKey>.<choiceId>`

  The **linked origin feat** of a selected homebrew background is a derived occurrence at
  `background.id→featId`. It is followed exactly as `origin_catalog.resolve` follows it today (`:38-40`).
- **New explicit selection:** an occurrence in the candidate state that is not present, with the same path and
  the same id, in the stored state of the character being changed. Count with a multiset (Counter) of
  `(path,id)`, never with a set of ids. For finalize, every occurrence is new, because a new character row is
  created.
- **Passive grandfathered pin:** an occurrence that is unchanged at the same path on an existing character
  **that stays in its campaign**. Together with all `speciesPin`/`rulePins` already stored, it is evaluated from
  pins and never approval-checked.
- **Transfer reference:** when an existing character changes to a non-`None` campaign Y (assign), every
  **referenced** occurrence is a new selection for Y. It is checked against its current immutable row (§11). Its
  mechanical source stays the pin.
  - Referenced = the walker occurrences of the locked `block.state`, plus `species.id`, plus the linked feat of
    a referenced homebrew background (read from that background's pin).
  - A stored pin that no occurrence references (e.g. left after a level-down) is ignored **by the approval check
    only**. The existing binding check still sees every stored pin (§11, R6).
- **Effective campaign** (key presence, never `body.get`):

  | Finalize body | `draft.campaign_id` | Effective | Note |
  |---|---|---|---|
  | key missing | `None` | `None` | legacy, unchanged |
  | key missing | X | X | |
  | `"campaign_id": null` | `None` | `None` | legacy, unchanged |
  | `"campaign_id": null` | X | 409 `campaign_target_mismatch` | the target is cleared only by draft PUT under CAS |
  | `"campaign_id": X` | `None` | X | legacy, unchanged; the server enforces without the UI |
  | `"campaign_id": X` | X | X | |
  | `"campaign_id": Y` | X | 409 `campaign_target_mismatch` | nothing written |

  The draft target is re-read from the draft row in the finalize transaction; the existing finalize CAS
  (`srd_creator.py:337-343`) catches a target change racing the request.
  - Assign: the requested campaign (the key stays required, `routes.py:296-297`).
  - Level-up: `char.campaign_id` of the **locked** row.
  - Draft view/evaluate: the draft target or the request `campaign_id`. This is advisory and produces blockers.

## 5. Data contract and migration

**Mechanism.** Runtime `db.create_all` is not allowed (`migrations/README.md:31`). The release helper's additive
model path does not ALTER existing columns. FV14 therefore uses one explicit tool,
`tools/migrate_fv14_campaign_homebrew_approvals.py`. It follows the pattern of
`tools/migrate_discord_avatar_snapshot.py` and runs inside the existing deployment boundary:
1. Backup through the release helper's `schema` step.
2. Run the tool.
3. Only then `activate`.

No new framework or dependency.

The tool's `upgrade(connection)`:
- runs in one `engine.begin()` transaction (PostgreSQL DDL is transactional) with `SET LOCAL lock_timeout = '5s'`;
- requires `campaigns`, `users`, `campaign_srd_rules` and `srd_creator_drafts` to exist, otherwise it raises;
- applies the DDL below idempotently, guarded by inspector checks;
- **verifies** each new table, column, type, nullability and default, the unique constraint and the PK
  generator, and raises on any mismatch, so the whole transaction rolls back and activation stops;
- prints one JSON proof that Codex records in the release record.

`migrations/migration_m82_campaign_homebrew_approvals.sql` keeps the same PostgreSQL DDL as the reviewed schema
record. Deploy rechecks that `m82` is still free and inspects the actual live schema immediately before delivery.

```sql
CREATE TABLE IF NOT EXISTS campaign_homebrew_approvals (
    id INTEGER GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY, -- generator verified (cf. M71/B07 repair)
    campaign_id INTEGER NOT NULL REFERENCES campaigns(id) ON DELETE CASCADE,
    revision_kind VARCHAR(16) NOT NULL,                    -- species | background | feat
    revision_id INTEGER NOT NULL,                          -- ce_species_revisions.id or ce_rule_revisions.id
    profile_digest VARCHAR(80) NOT NULL,                   -- snapshot at approval
    approved_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    approved_at TIMESTAMP NOT NULL,
    CONSTRAINT uq_campaign_homebrew_approval UNIQUE (campaign_id, revision_kind, revision_id)
);
CREATE INDEX IF NOT EXISTS ix_campaign_homebrew_approvals_campaign ON campaign_homebrew_approvals (campaign_id);
ALTER TABLE campaign_srd_rules ADD COLUMN homebrew_version INTEGER NOT NULL DEFAULT 0;
ALTER TABLE srd_creator_drafts ADD COLUMN campaign_id INTEGER REFERENCES campaigns(id) ON DELETE SET NULL;
```

- `revision_id` has no cross-table FK because it points to one of two tables. Integrity is enforced in code by
  `revision_kind`, and the revision tables are insert-only with no delete route. A dangling id resolves to
  "not available", which is the same as today's `row is None` path (`origin_catalog.py:32-36`,
  `species_catalog.py:107-109`).
- Revocation is a hard row delete plus a version bump. No audit table: none was requested, and `approved_by` /
  `approved_at` cover the "who approved it" display.
- `CampaignSrdRules.homebrew_version` is the allowlist version and the lock anchor. The model gets
  `default=0, server_default='0', nullable=False`, matching the DDL. Only PATCH creates the row lazily (§10.1).
- Lazy-row defaults:
  - `ability_methods` is `NOT NULL` without a DB default (`m81`). The lazy insert writes it explicitly as `[]`
    (the model `default=list` gives the same value). The existing reader treats an empty list as "all methods"
    (`srd_party.py:37-41`), so behaviour is unchanged.
  - `homebrew_version = 0`.
  - `updated_by` = the approver.
  - `updated_at` comes from the existing model default `utcnow`.
- **Invariant:** approvals exist only if the rules row exists. PATCH creates the row and the approvals in one
  transaction, and the row is never deleted except by campaign cascade. So "no row" means "empty allowlist".
- Limits: at most **500** approvals per campaign and **100** changes per request. Over the limit → 422
  `approval_limit`.

Models:
- New `vtt/models/campaign_homebrew_approval.py`, registered in `vtt/models/__init__.py` like `CeRuleRevision`.
- `CampaignSrdRules.homebrew_version` column.
- `SrdCreatorDraft.campaign_id` column, plus `campaign_id` in `summary()`.

## 6. Role and authorization contract

| Action | Who | Check (server) | Failure |
|---|---|---|---|
| Change allowlist | Campaign owner or active DM/CO_DM/CODM, not lowered by a Player context | `_campaign_member(campaign_id, dm=True)`, i.e. `_is_dm` + `restrict_campaign_role`; the HTTP guard handles invalid or mismatched headers through the route variable `campaign_id` | Non-member, revoked or deleted campaign → 404; Player member → 403; owner carrying a Player context → 403; invalid header → 403 `table_context_required`; context for another campaign → 403 `context_resource_mismatch` |
| List candidates | Same as above | Same | Same |
| Read allowlist | Any active member | `_campaign_member(campaign_id, dm=False)` | 404 |
| Campaign catalogs `/campaigns/<int:campaign_id>/…-catalog` | Any active member | `_campaign_member(campaign_id, dm=False)`; guarded by the route variable | 404, with the same body as for an unknown campaign |
| Draft target X | Draft owner who is an active member of X | `_owned_draft` + `_validate_character_campaign` | 403/404 as today |
| Finalize / assign into X | Character or draft owner, active member | Existing checks + approval check | 422 (finalize) / 409 (assign) `homebrew_not_approved` |
| Level-up with new homebrew | Character owner (existing `write='owner'`) | Existing checks + approval check against `char.campaign_id` | 422 `homebrew_not_approved` |

Rules:
- **Approval needs read access first.** A DM may add a revision only if `can_select(approver,row)` **and** one of:
  - `global`
  - `campaign` with `scope_id == X`
  - `personal` with `scope_id == approver.id`

  Every other id gets the **same** 404 `revision_unavailable` body as a nonexistent id, so the endpoint cannot be
  used to probe for ids.
  A readable `campaign` revision of another campaign Y (the approver is a member of Y) gets 422
  `foreign_campaign_scope`. This discloses nothing new, because the approver can already read it.
- **Approving one's own personal revision is allowed.** It stays usable **only by its author** in X, because
  `can_select` is unchanged. Other members never see it in catalog, list or evaluation.
- **No elevation.** Approval changes no role. A DM's own character in X follows the same allowlist. Level-up stays
  owner-only, so a DM can never choose for a player. Approval reads never require or grant DM context.
- **Existing boundary (resolved by the coordinator).** The owner decision
  `PLAYTABLE_ROLE_SEPARATION_2026-11-01` explicitly does not replace global account and campaign management.
  - A normal campaign-management request resolves the role through `_campaign_member` → `_is_dm`, exactly like
    the DM-only `PUT /campaigns/<campaign_id>/rules` and `POST /award`.
  - A carried Player context lowers the role. An invalid context gets 403. A context for another resource gets
    403.
  - This is the accepted non-table boundary. FV14 adds no missing-header shortcut. Any table-originating FV14
    request carries its context, and the client already sends it whenever `window.VTTTableContext` is set
    (`auth.js:23`).
  - The tests exercise the actual header cases (§14 A).
- **Route variable.** Every new campaign-scoped route names its variable exactly `campaign_id`
  (`/campaigns/<int:campaign_id>/…`). Only then does `install_http_guard` see it in `request.view_args` and
  apply the 403 `context_resource_mismatch` check (`contexts.py:155-157`).
  Campaign ids in a JSON body (draft target, finalize, assign, evaluate) are not seen by the guard. They grant
  nothing through a context: they need only active membership, never `_is_dm`.

## 7. API contracts (all on `srd_creator_bp`, prefix `/api/srd-creator`)

All campaign-scoped routes below use the route variable `<int:campaign_id>` (§6).

1. `GET /campaigns/<int:campaign_id>/homebrew-approvals`, for members:
   `{version, canEdit, approvals:[{approvalId, kind, revisionId, id, name, revision, scope:{kind,label}, author, approvedAt, stale:bool, newerRevisionAvailable:bool}], hidden:[{approvalId, kind}]}`
   - `approvals` lists only rows the viewer can `can_select`.
   - `hidden` is filled only when `canEdit`, so a co-DM can revoke another DM's personal approval without seeing
     its name or revision id. For other viewers it is `[]`.
   - `stale` means the digest differs or the row is missing.
   - Response header: `Cache-Control: private, no-store`.
2. `GET /campaigns/<int:campaign_id>/homebrew-approvals/candidates?kind=&q=`, DM-only. Returns the latest revision per lineage
   in the approvable scopes (§6), plus every currently approved revision, capped at 200 per kind, with the same
   entry shape plus `approved:bool`. A candidate list is display only and grants nothing.
3. `PATCH /campaigns/<int:campaign_id>/homebrew-approvals`, DM-only, `60 per hour`:
   - Body: `{expectedVersion:int, add:[{kind, revisionId}], remove:[approvalId]}`.
   - Every `add` is re-validated inside the locked transaction (§10.1), never taken from a candidate list.
   - 200 → the payload of (1) with `version+1`.
   - 409 `approval_version_conflict` → fresh payload, nothing written. This includes the lazy-row first-write
     conflict.
   - 404 `revision_unavailable` or 422 `foreign_campaign_scope` / `invalid_kind` / `approval_limit` → nothing
     written (the whole request is one transaction).
   - Adding an already-approved revision or removing an absent `approvalId` is a no-op inside a valid request.
   - **Background with a linked homebrew feat:** the linked feat must be approved already or in the same request,
     and it is validated the same way. Otherwise → 422 `linked_feat_not_approved`. Removing a feat that an
     approved background links to is allowed; that background then simply becomes unusable (rule in §8).
     Nothing cascades silently.
4. `GET /campaigns/<int:campaign_id>/species-catalog` and `GET /campaigns/<int:campaign_id>/origin-catalog`
   (new routes; they replace the earlier `?campaign_id=` query idea so the HTTP guard applies):
   - The result is every usable-in-X revision, **not** filtered to "latest per lineage", because an exact older
     approved revision must stay listable.
   - Each entry adds `approvalVersion`.
   - The existing `GET /species-catalog` and `GET /origin-catalog` stay byte-for-byte unchanged.
   - A non-member gets 404.
5. Drafts (key presence decides, never `body.get`):
   - `POST /drafts`: key missing or `null` → no target; an int → `_validate_character_campaign`, then set.
   - `PUT /drafts/<id>`, under the existing `version` CAS (`srd_creator.py:233-257`):
     - key missing → target unchanged;
     - `null` → target cleared (the only way to clear it);
     - an int → `_validate_character_campaign`, then set;
     - another type → 400 `campaign_id must be a positive integer or null` (existing message).
   - `summary()` and `_view` return `campaign_id` and approval blockers.
6. `POST /evaluate` accepts optional `campaign_id` (membership required) and then adds approval blockers.
7. `POST /drafts/<id>/finalize`: effective campaign per the §4 table, then the approval check (§8 E4).
   Legacy bodies (key missing, or an int, with a draft that has no target) behave as today.
8. `POST /characters/<id>/level-up/preview` and `POST /characters/<id>/level-up`: the request body is unchanged.
   New 422 `homebrew_not_approved`, with `problems:[{path, message}]`.
9. `PUT /characters/<char_id>/campaign`: new 409 `homebrew_not_approved` with `problems:[{path, name}]`.
   - `name` comes only from the character's **own pin**. No row name, author, scope label or approver is
     returned.
   - One uniform message covers every failure cause, so a missing, unreadable, drifted or unapproved row
     cannot be told apart.

New blocker code: `homebrew-not-approved`, severity `error`, path = occurrence path. The message is localized
through the existing UI catalog flow (§12).

## 8. Enforcement points (complete consumer inventory)

| # | Consumer | Today | FV14 change |
|---|---|---|---|
| E1 | `species_catalog.catalog` / `origin_catalog.catalog` (`:74-96` / `:44-62`) | readable, latest per lineage | Optional `campaign_id`: usable-in-X set. Background dropped if its linked homebrew feat is not usable in X (extends `:56-60`). |
| E2 | `_clean_state` (save/create/evaluate) `srd_creator.py:91-96` | Access rejection (422) | **Unchanged.** Approval is never a save rejection, so a revocation cannot brick a draft. |
| E3 | `_view` `:75-84`, `POST /evaluate` `:144-159` | Access blockers | Plus approval blockers for the draft target or request `campaign_id`, via `fresh(lock=False)` + `check`. Advisory only. |
| E4 | Finalize `:281-345` | Membership, ability method, binding | Effective campaign per the §4 table, then `_validate_character_campaign`, ability method and the existing bindings (unchanged order). When the effective campaign is not None and a homebrew reference exists: shared rules lock and a fresh approval query (§10.3), then `check` over **all** references, including the linked feat and `species.id` → 422 `draft_incomplete` with blockers. Runs before the character insert, in the same transaction as the insert and the draft CAS. |
| E5 | Assign `routes.py:282-318` via `check_character_for_campaign` `srd_party.py:76-84` | Unlocked read, ability method, binding | **Lock the character first** (§10.2), then recheck everything on the locked row. When the target is not None and differs from the locked `campaign_id`: the existing checks unchanged (ability method, species/origin binding over **all** pins incl. R6, party stash, assignments/tokens), then the shared rules lock, a fresh approval query and `check` over the **transfer references** (§4, §11) with their pin digests → 409 `homebrew_not_approved`. Unreferenced stale pins are ignored by this check only. |
| E6 | Level-up preview/commit `srd_creator.py:721-763`, `srd_progression.preview/level_up` | SRD + pins | §9 resolver; for an in-campaign character only. Commit: character lock (existing) → shared rules lock → fresh approvals → `check`. Preview: unlocked, advisory. |
| E7 | Rebuild to-draft `srd_creator.py:829-851` | Access refusal 409 | Access refusal unchanged. The new draft gets `campaign_id = char.campaign_id`, so approval problems show as blockers and are finally decided at finalize. |
| E8 | Import `srd_export.py:142-196`, duplicate `srd_manage.py:66-78` | `campaign_id=None` | Unchanged; entering a campaign later goes through E5. |
| E9 | Legacy `POST /characters` `routes.py:190-241` | SRD refused (`_srd_write_guard`) | Unchanged (verify at Deploy). |
| E10 | Sheet/rolls/party/export: `sheet_link.rules_data`, `get_srd_character` `:348-373` | Pins | **Unchanged.** Passive pins only. |
| E11 | CE publish routes | n/a | Unchanged. No auto-approval on publish. |
| E12 | Socket handlers | No homebrew events (Discover §3.6) | None. Deploy re-greps to confirm. |

**One collector, one checker, one evaluator.**
- **Collector:** the pure path-aware walker in `origin_profiles` (no DB reads, `origin_profiles.py:1`).
  `selected_ids` is derived from it.
- **Checker:** `campaign_approvals.check(campaign_id, user_id, refs, approvals)` is the only approval decision.
  For each homebrew reference it:
  1. loads the immutable row by kind (`CeSpeciesRevision` / `CeRuleRevision`, identity-map reuse is fine,
     because the rows are insert-only);
  2. requires the row to exist, `row.kind` to match and `can_select(user_id,row)` (the existing function, no
     second access rule);
  3. requires scope-compatible with the campaign, an approval present in `approvals`, and
     `approval.digest == row.profile_digest`;
  4. when `pinDigest` is set, also requires `row.profile_digest == pinDigest`.

  Every failure yields the same `{path, message}` problem. Callers map problems to blockers (E3), 422 (E4/E6) or
  409 (E5).
- `approvals` comes from `campaign_approvals.fresh(campaign_id, lock)` (§10.3). The checker never queries
  approvals itself, so a caller cannot skip the lock by accident.
- `creator_rules.evaluate` stays the only rules evaluator. The checker only decides whether a reference may
  enter; mechanics come from rows for new selections (E4/E6) and from pins for existing characters (E5/E10).

## 9. Minimal progression resolver (no second rules engine)

All changes are inside the existing preview/level-up flow:

1. `srd_progression.preview(char, data, payload, resolve_new=None)`:
   1. After `build_state` (`:363`) and **before** `sanitize_state`/`evaluate`, call
      `resolve_new(old_state, candidate)`. It returns `(data_plus, new_rows, problems)`.
   2. If `problems` → raise `ProgressionError('homebrew_not_approved', …, 422, problems=…)`.
   3. Otherwise continue with `data_plus` for sanitize, evaluate, blockers and needs. This is the same evaluator.
2. `resolve_new`, supplied by `srd_creator.py` only when the **locked** `char.campaign_id` is set:
   1. Take the multiset difference of occurrences (§4) between `block.state` and `candidate`.
   2. Build references with `pinDigest=None` for the new homebrew occurrences.
   3. Approvals:
      - commit: `fresh(char.campaign_id, lock=True)`, taken after the character lock (§10.3);
      - preview: `fresh(…, lock=False)`, advisory only.
   4. Call `check(char.campaign_id, char.user_id, refs, approvals)`. It covers existence, kind `feat`,
      `can_select`, scope and approval digest. There is no second access path.
   5. If the revision is **not yet pinned**, add it with `origin_profiles.with_pins(data,[pin_for(row)])`.
   6. If it **is already pinned**, the approval check still runs, but no data change and no new pin are needed.
   7. Species and background cannot change at level-up (`build_state` has no such field). A changed homebrew id
      at those paths is rejected as a new unapproved occurrence.
3. `level_up(…, resolve_new=…)`: after `apply_evaluation`, append the pins of `new_rows` that are not yet in
   `rulePins` (dedupe by `revisionId`), then call `flag_modified`, in the same transaction. The character is
   already write-locked (`srd_creator.py:653,743`), before any state, pin or campaign read. The shared rules lock
   follows inside `resolve_new`. Both are held until the route's single commit (`:751`). On any
   `ProgressionError`, `_progression_failure` rolls back state, XP and pins together.
4. Campaign-less characters get `resolve_new=None`, which is the current behaviour: an unknown homebrew feat
   gives `feat-unknown`.
5. Level-down adds no selection and therefore needs no approval check. Pins stay (harmless; E5 ignores
   unreferenced pins).
6. Re-sending an unchanged locked `featureChoices` value (`srd_progression.py:316-318`) is the same `(path,id)`.
   It counts as passive and is allowed after revocation.

## 10. Concurrency, staleness and locking

All rules below are for PostgreSQL READ COMMITTED (§2). Nothing commits early: each request has exactly one
commit, at its end, and every failure path calls `db.session.rollback()` before answering.

**10.1 Allowlist writes (`PATCH`), one transaction:**
1. `row = db.session.get(CampaignSrdRules, X, with_for_update=True, populate_existing=True)`. This is the
   exclusive anchor lock. It waits for every shared holder (§10.3) to commit.
2. If `row is None`, lazy anchor:
   - add `CampaignSrdRules(campaign_id=X, ability_methods=[], homebrew_version=0, updated_by=user.id)`
     (`updated_at` from the model default) and `flush()`;
   - a concurrent first writer makes the flush raise `IntegrityError` (the PK). The handler calls
     `db.session.rollback()` and answers 409 `approval_version_conflict` with a fresh payload, never 500.
     Nothing is written, and no anchor is committed on its own.
3. If `row.homebrew_version != expectedVersion` → rollback, 409 with a fresh payload.
4. Re-validate every `add` against its immutable row (§6 rules, linked-feat rule) inside this transaction.
   Delete the removed rows, insert the added rows, `homebrew_version += 1`, `updated_by`. Then commit once.

`PUT /rules` (`set_campaign_rules`) stays as it is. Its unlocked lazy insert can at worst conflict with a first
PATCH, and that conflict is answered as above.

**10.2 Assign (E5), new order:**
1. Validate the user and the body: `campaign_id` key required (400, unchanged).
2. `_get_character_or_404(char_id, write_lock=True)` → `lock_character` (`FOR UPDATE`, `populate_existing`).
   This happens **before** any read of the current campaign, state, pins or approvals.
3. On the locked row, recheck: deleted → 404; owner → 403; then `_validate_character_campaign`.
   - Archive: the base has no archive refusal on assign, and FV14 adds none. Any archive read uses the locked
     row.
4. If the locked `campaign_id` equals the target → 200, unchanged.
5. Existing checks in their existing order: party stash 409, `check_character_for_campaign` (ability method,
   species/origin binding incl. R6), then assignment/token 409.
6. Only if the target is not None and a homebrew transfer reference exists: shared rules lock, fresh approvals,
   then `check` → 409 `homebrew_not_approved`.
7. Write `campaign_id` and commit once. On any refusal: rollback; no campaign, state or pin write.

**10.3 Enforcement reads (E4 finalize, E5 assign, E6 level-up commit):**
- `fresh(campaign_id, lock=True)`:
  - first `db.session.get(CampaignSrdRules, X, with_for_update={'read': True}, populate_existing=True)`
    (PostgreSQL `FOR SHARE`, identity map refreshed);
  - then a **new** column-tuple query
    `SELECT revision_kind, revision_id, profile_digest FROM campaign_homebrew_approvals WHERE campaign_id=X`.
    It returns no ORM objects, so no stale identity-map values. In READ COMMITTED it sees every revocation
    committed before the lock was granted.
- Row absent → empty allowlist, by the §5 invariant. Every homebrew reference fails closed. No row is created
  by an enforcement point.
- SRD-only requests (no homebrew reference) skip `fresh` entirely, take no rules lock and stay unaffected.
- The shared lock is held until the single commit of the request.
- Lock order is always **character → rules row**:
  - E5 and E6 lock the character first;
  - E4 has no existing character row and locks only the rules row;
  - PATCH locks only the rules row and never a character, so no cycle exists;
  - award (`srd_party.py:154-164`) locks characters and never the rules row.
- No cached preview, candidate list, catalog, draft blocker or client version grants authority. Preview and draft
  views use `fresh(…, lock=False)` and are advisory.

**10.4 Resulting orders (each one is a PostgreSQL test in §14 G):**

| First | Second | Outcome |
|---|---|---|
| revoke F commits | finalize / assign / level-up using F | the second sees F missing → 422 / 409 / 422, nothing written |
| finalize / assign / level-up holds `FOR SHARE` | revoke F | PATCH waits; the enforcement commits; F is then a grandfathered pin; PATCH commits |
| assign X→Y holds the character | level-up with F approved only in X | level-up waits, reads `campaign_id=Y` on the locked row → 422 |
| level-up holds the character, appends F (X only) | assign X→Y | assign waits, reads the new state with F, transfer check → 409; `campaign_id` stays X |
| first PATCH creates the anchor | second first PATCH | second → 409 `approval_version_conflict`, nothing written |

- **Client staleness:** catalogs and the list carry `approvalVersion` and `version`. A stale client is never
  trusted, because finalize, assign and level-up always re-check. The DM UI reloads on 409.
- **Draft target:** set under the existing draft `version` CAS (`srd_creator.py:233-257`).

## 11. Revocation, deletion, existing characters, transfer

- **Revocation:** blocks new occurrences only:
  - draft blockers
  - finalize 422
  - assign 409
  - level-up 422 for a new slot, even when the revision is already pinned

  Finished characters in X are unaffected: their evaluation, sheet and rolls come from pins (E10). Their unchanged
  occurrences stay passive (§9.6).
- **Revision row missing or digest drift:** treated as not approved and as unavailable for every **new**
  selection, including a transfer. Existing pins still evaluate, and characters that stay in their campaign are
  unaffected.
- **Membership loss of a player:** existing `can_select` and `_validate_character_campaign` behaviour, unchanged.
  The approving DM losing their role does not remove approvals; approvals belong to the campaign. Remaining DMs
  can revoke them, including hidden ones by `approvalId`.
- **Campaign soft-delete:** existing 404 on every campaign entry. Hard delete cascades the approvals, and the
  draft target becomes `NULL`.
- **Transfer (character between campaigns) is a new campaign selection** (E5, §10.2):
  - For each transfer reference `(path, kind, revisionId, pinDigest)` on the locked character, `check` loads the
    **current immutable row**. It requires all of:
    - the row exists and its kind matches;
    - `can_select(char.user_id,row)` (the requester is the owner);
    - scope-compatible with Y;
    - an approval `(Y, kind, revisionId)` exists;
    - `approval.digest == row.profile_digest == pinDigest`;
    - otherwise a missing pin, a missing row, an unreadable row, a foreign campaign scope, digest drift or a
      missing approval → 409 `homebrew_not_approved`.
  - The answer uses one uniform message per path, named only from the owner's own pin. It exposes nothing about
    another user's content: no row name, author, scope, approver, or which condition failed.
  - The row is used **only** for access, approval and digest matching. The character's mechanics keep coming
    from its pins: no `with_pins` from rows, no re-evaluation, no `character_data` change. Assign writes only
    `campaign_id`.
  - Unreferenced stale pins are ignored by this approval check only. `check_character_for_campaign` keeps
    running both bindings over **all** stored pins, so the recorded R6 behaviour is preserved:
    - species: `None` target passes;
    - origin: a campaign-scope pin blocks `None` and any other campaign.
  - Existing passive characters that stay in their campaign are never checked against rows (E10).
  - X→`None`: no approval check; existing behaviour, including R6.
  - `None`→Y and X→Y: E5.
  - Import or duplicate followed by assign: E5.
  - No campaign-ownership-transfer route exists at this base. `_is_dm` is recomputed per request.
- **Lineage update:** a new revision of an approved lineage is **not** approved automatically. The DM UI shows
  `newerRevisionAvailable`.

## 12. UI entries (role-separated)

- **Party page, DM tools** (`srd-party-ui.js`, next to `rulesSection` at `:243-279`): a new
  `homebrewSection()`, mounted only when `isDm`/`canEdit`.
  - Lists candidates grouped by kind, with scope label, revision, author and approved state, plus
    "neuere Fassung verfügbar".
  - Saves through PATCH with `expectedVersion`. On conflict it reloads with a message.
  - Personal entries are labelled "nur für dich nutzbar".
- **Party page, members:** a read-only list of approved choices they can use. No DM handlers or candidates
  request are mounted.
- **Creator:**
  - The campaign choice moves to the first step (or the start), using the existing `SC.loadCampaigns`. It is
    stored as the draft target through `PUT /drafts/<id>` with `version`.
  - With a target, catalogs load from `/campaigns/<campaign_id>/species-catalog` and `/origin-catalog`. Without
    one, the existing routes are used.
  - `SC.refreshOrigins` keeps retaining chosen ids (`srd-creator.js:130-145`); the server blockers explain them.
  - The review step (`srd-creator-steps.js:881-887`) preselects the target.
    - If the user picks a different campaign or "none" there, the client first changes or clears the draft
      target by PUT (CAS), then finalizes.
    - `SC.finalize` (`srd-creator.js:798-808`) sends `campaign_id` only when it equals the stored target, and
      never sends `null` against a target. A stale tab therefore gets 409 `campaign_target_mismatch` instead of
      a silent target switch.
- **Sheet progression:** for an in-campaign character where `canLevelUp`:
  - fetch `/campaigns/<char.campaign_id>/origin-catalog`;
  - build one **progression-local** projection: the shared feats plus the approved feats, and plus the entries
    of the character's own `rulePins` so that already chosen pinned feats stay nameable;
  - **both** real feat pickers, `srd-progression-ui.js:505` and `:630`, read this projection, as does the
    chosen-feat lookup at `:519` in the same flow;
  - the shared SRD `srdCreatorData` (`character-sheet.html:1852-1853`) is not mutated;
  - a campaign-less character uses the shared data unchanged.
- **Copy:** all new strings go through the existing VTTUi catalog (`ui.de.json`, `ui.en.json`, `ui-catalog.js`).
  See the file-ownership conflict in §13.

## 13. Bounded files (Deploy ownership request)

Server:
- `migrations/migration_m82_campaign_homebrew_approvals.sql` (new; the number is rechecked at Deploy)
- `tools/migrate_fv14_campaign_homebrew_approvals.py` (new explicit migration tool, §5)
- `vtt/models/campaign_homebrew_approval.py` (new)
- `vtt/models/__init__.py`
- `vtt/models/campaign_srd_rules.py`
- `vtt/models/srd_creator_draft.py`
- `vtt/characters/campaign_approvals.py` (new service: list, candidates, change, `fresh`, `check`)
- `vtt/rules_content/origin_profiles.py` (occurrence walker refactor; `selected_ids` derived from it)
- `vtt/characters/species_catalog.py`
- `vtt/characters/origin_catalog.py`
- `vtt/characters/srd_creator.py`
- `vtt/characters/srd_progression.py`
- `vtt/characters/srd_party.py`
- `vtt/characters/srd_party_routes.py`
- `vtt/characters/routes.py` (`assign_character_campaign` only: the locked order of §10.2)

Client:
- `vtt/static/js/srd-party-ui.js`
- `vtt/static/js/srd-creator.js`
- `vtt/static/js/srd-creator-steps.js`
- `vtt/static/js/srd-progression-ui.js`
- `vtt/templates/character-sheet.html`
- i18n: `vtt/static/i18n/ui.de.json`, `vtt/static/i18n/ui.en.json`, `vtt/static/js/ui-catalog.js` and a new
  `tools/i18n/tasks/fv14-campaign-approvals.json` (if the catalog workflow requires one)

Tests:
- `tests/test_campaign_homebrew_approvals.py` (new)
- `tests/test_campaign_homebrew_approvals_browser.py` (new)
- `tests/test_campaign_homebrew_approvals_postgres.py` (new; uses the throwaway PostgreSQL that the gauntlet
  supplies and skips visibly without it. A SQLite pass never counts as its result.)

Ownership conflict:
- **The three i18n files are modified by the uncommitted FV16 candidate in this worktree.** FV14 Deploy needs a
  separate worktree on an integration base that already contains (or excludes) FV16, as Codex decides.
- `srd-creator-steps.js` was a frozen FV01 candidate in an earlier worktree (Discover §1). Codex confirms its state
  at the FV14 base.

## 14. Acceptance tests (to write at Deploy; none exist or were run)

**A. Authorization**
- A1: owner without a header → PATCH 200, version +1.
- A2: DM and CO_DM members → 200.
- A3: Player member → 403. Non-member, revoked member and deleted campaign → 404.
- A4: the actual header cases on every new `/campaigns/<int:campaign_id>/…` route:
  - an owner with no header → the role comes from `_is_dm` (the accepted non-table boundary);
  - an owner carrying a valid Player `X-VTT-Context` for X → 403 on PATCH and candidates; reads stay allowed;
  - a DM context for campaign Y → 403 `context_resource_mismatch`, which proves the route variable is named
    `campaign_id`;
  - an invalid or expired header → 403 `table_context_required`.

  Never a fallback, and no missing-header shortcut.
- A5: candidates for a Player → 403.
- A6: PATCH without `expectedVersion` → 400.

**B. Private records and id probing**
- B1: another user's personal revision id, and a nonexistent id → identical 404 body; nothing written.
- B2: a campaign-Y revision when the approver is not in Y → the same 404. When the approver is in Y → 422
  `foreign_campaign_scope`.
- B3: a DM approves their own personal revision.
  - The Player catalog `/campaigns/X/…-catalog` omits it.
  - The Player list omits it.
  - A Player draft with that id → the existing access 422.
  - A co-DM sees only `{approvalId, kind}` and can revoke it.
- B4: kind mismatch (feat id sent as background) → 404.
- B5: `/campaigns/Y/species-catalog` and `/campaigns/Y/origin-catalog` from a non-member → 404. The existing
  catalogs without a campaign stay byte-identical.

**C. Selection and finalize**
- C1: the campaign catalog returns exactly approved ∩ readable, including an approved **older** revision, and
  excludes an unapproved newer one.
- C2: target X with an unapproved readable global feat → save 200 with blocker `homebrew-not-approved`. Finalize
  into X → 422. Finalize with no campaign → 201 (unchanged).
- C3: no draft target, but body `campaign_id` X with an unapproved choice → 422. The server enforces this
  without the UI.
- C4: every row of the §4 finalize table, through key presence:
  - no target and key missing → `None`, the legacy body is unchanged;
  - no target and `null` → `None`;
  - targeted finalize (key missing, target X) → X with the approval check;
  - body X with target X → X;
  - body Y with target X → 409 `campaign_target_mismatch`;
  - `null` with target X → 409.

  Both 409s write nothing, and the draft stays `draft`.
- C4b: explicit clear. `PUT /drafts/<id>` with `campaign_id: null` and the right `version` clears the target.
  - A stale `version` → 409 `version_conflict`, and the target is unchanged.
  - A PUT without the key leaves the target unchanged.
  - A target change racing a finalize → the finalize CAS gives 409.
- C5: nested `featureChoices.<class>.<choice>` with an unapproved homebrew feat → blocked through the single
  walker (creator/editor consistency). No duplicate collector, approval checker or evaluator exists: grep and
  code review (one walker, one `check`, `creator_rules.evaluate`). A `selected_ids` parity test proves the same
  order and dedupe.
- C6: a homebrew feat in `species.choices` → gated. A background approved without its linked feat → PATCH 422.
  When the linked feat is revoked later, the background disappears from the catalog and finalize → 422.
- C7: approval does not bypass prerequisites. An approved feat below its minLevel → `homebrew-prerequisite`.
  The ability prerequisite and the general-feat category for advancements still apply.
- C8: Species kind:
  - approved global or personal (author) species → finalize OK;
  - unapproved → 422;
  - an approved campaign-X species finalized into X → OK, and into Y → the existing binding refusal.
- C9: SRD-only characters in X with an empty allowlist → unaffected.

**D. Assign and transfer**
- D1: `None`→Y with all referenced pins approved → 200. With one unapproved → 409, and `campaign_id` is
  unchanged.
- D2: X→Y with pins approved only in X → 409.
- D3: X→`None` behaves exactly as before (snapshot, including the R6 case: species passes, a campaign-X origin
  pin → 409).
- D4: an unreferenced stale pin after a level-down does not block the **approval** check. A stale
  campaign-scope pin of another campaign still blocks through the existing binding (R6 kept).
- D5: import and duplicate → `None`, then assign is gated.
- D6: transfer into Y with a referenced pin whose revision row is missing → 409.
- D7: digest drift → 409 with one message, and `campaign_id` is unchanged. Covers: row digest ≠ pin digest,
  approval digest ≠ row digest, and approval digest ≠ pin digest.
- D8: scope cases.
  - A pin of the owner's own personal revision approved in Y → 200.
  - Another user's personal revision → 409. A foreign campaign-Z scope → 409. A campaign scope the owner can no
    longer read → 409.
  - In every case the response body names only the owner's own pins and is identical across causes; no row name,
    author, scope label or approver appears.
- D9: transfer vs passive. After a successful transfer the character's evaluation, `character_data` and pins are
  byte-identical, and only `campaign_id` changed.
  - An X character that stays in X while the row drifts or its approval is revoked → evaluation unchanged, no
    refusal.
- D10: an assign refusal (ability method, binding, stash, token or assignment, approval) leaves `campaign_id`,
  state and pins unchanged. A party-stash or token refusal keeps its existing code and order.

**E. Progression and repeated feats**
- E1: an in-campaign approved new feat in an advancement → preview evaluates it with the same evaluator, and the
  commit appends the pin exactly once.
- E2: an unapproved new feat → 422; no state, XP or pin change.
- E3: **repeat.** The character already pins feat F; F is revoked; level-up puts F in a new advancement slot →
  422 `homebrew_not_approved`. This must not be skipped by set difference. With F approved and non-repeatable →
  the evaluator's `feat-repeat` error remains.
- E4: a level-down removes an F advancement; F is revoked; re-level-up with F → 422. The remaining F occurrences
  stay valid.
- E5: re-sending an unchanged locked `feat-category` value after revocation → allowed (passive).
- E6: a DM or another member cannot level up the player's character (existing owner-only rule). A DM with a Player
  context gains nothing.
- E7: a campaign-less character with a new homebrew feat → still `feat-unknown` (explicitly unchanged).

**F. Revocation and existing characters**
- F1: revoking an approval leaves existing characters in X with byte-identical evaluation and unchanged sheet,
  rolls and party view.
- F2: an open draft with a revoked choice → blocker. Other fields still save, and finalize → 422.
- F3: rebuild of an X character with a revoked choice → draft target X with blocker; the old character is
  unchanged. An access loss is still refused with 409.

**G. Staleness and races**
- G1: a stale `expectedVersion` → 409 with a fresh list; nothing written.
- G2: two DMs PATCH concurrently → exactly one 200.
- G3: concurrent first PATCH (lazy row) → 409, not 500. The winner's anchor has `ability_methods=[]` (the
  campaign rules still return all methods), `homebrew_version=1` and `updated_at` set. The loser wrote nothing.
- G4: no anchor and a homebrew reference → finalize, assign and level-up fail closed and create no row. No anchor
  and SRD only → unaffected, no lock taken.
- G5: a digest drift on an approved row (test fixture) → treated as unapproved; existing pins unaffected.
- G6: freshness. A session that loaded the rules row and the approvals into its identity map before a revocation
  commits still refuses after `fresh(lock=True)`. A preview or candidates response obtained before a revocation
  grants nothing at commit.

**G-PG. Deterministic PostgreSQL ordering** (`tests/test_campaign_homebrew_approvals_postgres.py`; two
connections, the first holds its lock at an explicit barrier, the second is observed waiting, then released):
- G-PG1–3: revoke-first, then each of finalize, assign and level-up → refusal, nothing written.
- G-PG4–6: each of finalize, assign and level-up holds `FOR SHARE` first, then revoke → PATCH waits; the
  enforcement commits; the result is grandfathered; then PATCH commits.
- G-PG7: assign X→Y first, level-up with an X-only feat second → level-up 422 on the locked `campaign_id=Y`.
- G-PG8: level-up appending an X-only feat first, assign X→Y second → assign 409; `campaign_id`, state and pins
  hold exactly the level-up result.
- G-PG9: two first PATCHes → exactly one 200 and one 409.
- G-PG10: no deadlock across the mix: award, level-up, assign and PATCH on the same campaign.

These results count only when they run on PostgreSQL. Codex records them as Deploy evidence.

**M. Migration tool**
- M1: on a throwaway PostgreSQL copy with the m81 schema, `upgrade` creates the table and both columns in one
  transaction and prints a pass proof. Run twice, it is idempotent.
- M2: a pre-existing column with the wrong type or nullability → the tool raises, and nothing changes.
- M3: existing `campaign_srd_rules` rows get `homebrew_version=0`, and existing drafts get a `NULL` target. The
  old image's queries keep working against the migrated schema.

**H. Browser and role separation**
- H1: the DM party page mounts `homebrewSection`. The Player party page mounts no DM handlers and does not
  request candidates.
- H2: the creator with a target lists only approved choices, and the review step preselects the target.
- H3: the sheet progression of an in-campaign character offers approved feats in **both** pickers (the category
  picker at `srd-progression-ui.js:505` and the feature-choice picker at `:630`) and names a chosen one (`:519`).
  The shared `srdCreatorData.feats` is unchanged afterwards, and a campaign-less sheet shows no homebrew feats.
- H4: in the creator, picking "none" or another campaign on the review step clears or changes the draft target
  by PUT before finalize. A finalize request never carries `null` against a target.

Regression:
- `tests/test_origin_publications.py` and `tests/test_srd_party.py` stay green, unmodified.
- The full gauntlet is the verdict (`AGENTS.md`).

## 15. Rollout and rollback

1. Schema, inside the existing release boundary:
   1. the release helper's `schema` step (backup plus archive check);
   2. then `tools/migrate_fv14_campaign_homebrew_approvals.py` in the app environment, with its JSON proof;
   3. then `activate`.

   Never runtime `create_all`. The old image ignores the new table and columns: the draft column is nullable,
   and `homebrew_version` has a server default.
2. One image with API, enforcement and UI together. No dormant flag: enforcement without the DM UI would strand
   campaigns.
3. Live acceptance (Codex):
   - a test campaign: the DM approves a global feat, and the player creates a character with it;
   - an unapproved feat is blocked;
   - a Player context gets 403 on PATCH;
   - level-up with an approved feat;
   - revocation leaves the existing character unchanged.
4. Rollback = the previous image. The tables stay and are inert. Pins appended by level-up use the existing pin
   schema, so the old code still evaluates them (`species_profiles.py:87-94`). After a rollback, campaign
   restriction returns to today's readable-scope behaviour, which is the documented rollback semantics. Migration
   down (optional, after backup): drop the table and the two columns.

## 16. Risks and tradeoffs

| # | Sev | Risk / tradeoff | Mitigation in design |
|---|---|---|---|
| T1 | Medium | The empty initial allowlist (decided, §17) means new homebrew selections in live campaigns (finalize, assign, new level-up picks) need a DM approval first. Existing finished occurrences stay stable. Live revision counts are unknown. | DM UI ships together with enforcement; clear blocker copy. |
| T2 | Medium | `FOR SHARE` / `FOR UPDATE` semantics differ on SQLite. | §14 G-PG on throwaway PostgreSQL. A SQLite pass is no substitute. |
| T6 | Low | Assign now holds a character row lock for its checks, so a concurrent level-up of the same character waits briefly. | It is the same lock level-up already takes. The checks are bounded (≤ pins of one character). |
| T3 | Low | The occurrence-walker refactor touches a shared function used by `origin_catalog.resolve`. | `selected_ids` output must be unchanged: same order and dedupe. Existing tests plus a parity test. |
| T4 | Low | `hidden` approvals reveal that a private approval exists (count and kind) to co-DMs. | No name, revision id or profile; needed so it can be revoked. |
| T5 | Low | i18n file overlap with the FV16 candidate. | Separate worktree; sequencing by Codex (§13). |

## 17. Owner and coordinator decisions (no open owner question)

Resolved by the coordinator review as consequences of the already assigned scope:

- **Q1 — no auto-seeded or inferred approvals.** The initial allowlist is empty for **new** selections, as the
  explicit DM-approval requirement demands. Existing finished character occurrences stay stable (pins, §11). A
  seed would be new, unrequested behaviour and is not designed.
- **Q2 — approval never grants private read access, and there is no sharing workflow.**
  - A DM can approve only what they can already read (§6).
  - A player's personal revision therefore remains usable by that player outside campaigns.
  - Inside a campaign it is usable only where the existing rules already allow it: the author's own approved
    personal revision (§6), or a publication the author deliberately makes in an authorized scope through the
    existing UI.
  - This design recommends no republishing of private material, globally or otherwise, and adds no publish
    path.

Also decided, so not reopened: exact immutable revision approval; explicit DM-only approval with no
Player-context elevation; the non-table role boundary (§6); existing evaluator authority; no unpublished content;
no global-policy change; private visibility; grandfathered existing characters.

Routine choices recommended here (no owner approval needed):
- no lineage following;
- approving one's own personal revision;
- the linked-feat rule;
- revocation by hard delete;
- the limits;
- no auto-approve on publish;
- campaign-less behaviour unchanged.

## 18. Deploy handoff (after Root review only)

Preconditions:
- Root accepts or adjusts this r2 draft. No owner answer is pending (§17).
- Codex names the integration base, worktree and file ownership (§13). It rechecks `m82` numbering and the actual
  live schema immediately before delivery, and confirms the explicit migration tool path (§5, §15).
- Deploy re-greps:
  - every writer of `characters.campaign_id` and of `campaign_srd_rules`, which must follow the §10 lock order;
  - no ownership-transfer, revision-delete or homebrew socket route;
  - no engine `isolation_level` override.

Deploy then implements §5–§12 as specified, writes the §14 tests (including G-PG and M) and records the gauntlet
and PostgreSQL results. It does not change the global publication policy, `can_select`, the pin schema, the R6
bindings or campaign-less behaviour. It adds no second collector, checker or evaluator.

Codex retains test execution, integration, push, deployment, live acceptance and rollback.

**Status:** Apply draft rework r2 only, for Root review before any code. Nothing implemented, tested, integrated
or delivered. FV14 remains open in full.
