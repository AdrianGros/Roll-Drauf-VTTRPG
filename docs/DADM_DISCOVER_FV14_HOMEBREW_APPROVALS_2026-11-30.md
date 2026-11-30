# DAD-M Discover — FV14 campaign homebrew approvals

Phase: **Discover only**. Task: FV14 (`docs/plans/VTT_NEXT_FULL_VERSION_2026-11-23.md:280-292`, JSON `:439-457`).
Worktree `/home/admin/projects/roll-drauf-vtt-fv05-discovery-20261129` at `010a867ce` plus the frozen uncommitted
candidates shown in git status. Only this file was written. Nothing was executed: no tests, commands, DB, browser,
network or production access. All statements come from reading source, docs and tests. "Unknown" means it was not
verified at runtime. This report does not choose an architecture, schema or contract, does not edit the register
and does not claim the packet is complete.

## 1. Input summary

- **FV14 acceptance:** an authorized DM approves *specific published* homebrew choices for a campaign through an
  explicit allowlist. Only approved published choices appear in that campaign and they use the existing
  creator/progression validation. Approval does not bypass prerequisites, does not authorize unpublished content
  and does not elevate a Player context. Tests must cover unauthorized changes, revocation, existing characters and
  creator/editor consistency. Depends on FV01.
- **N07 owner answer** (`docs/decisions/FEEDBACK_REMAINING_SCOPE_2026-11-13.md:9-11`): "the DM approves specific
  published homebrew options per campaign … explicit allowlist, not permission to bypass arbitrary prerequisites or
  to elevate a Player context. Design and test server authorization before delivery."
- **N07 card** (`docs/plans/FEEDBACK_CHARACTER_MAPMAKER_2026-11-13.md:80-86`): the example is "zusätzliche Talente
  über das Kampagnen-Dashboard". Still open for Apply: which options, which approving role, which scope and what
  visible rule deviation. Campaign ownership must not privilege a Player context.
- **B04 remainder** (`docs/plans/FEEDBACK_B04_UX_APPLY_2026-11-13.md:3-4,52`): N07 needs "einen eigenen Vertrag für
  serverseitige DM-Freigaben". The B04 facts (`:10-11`) say published CE backgrounds are already server-protected.
- **Role separation** (`docs/decisions/PLAYTABLE_ROLE_SEPARATION_2026-11-01.md:44-73`): a Player context gets no DM
  rights, a missing or invalid context never falls back to owner rights, and revoked membership takes effect.
- The N07 evidence pointer `vtt/static/js/srd-creator-steps.js:799` was **not re-read**. That file is a frozen
  uncommitted candidate and its line numbers may have shifted.

## 2. Current-state summary

1. **"Published homebrew" means three immutable, insert-only revision tables:** Species
   (`CeSpeciesRevision`) and Background/Feat (`CeRuleRevision`). Each revision has a scope of `personal`, `campaign`
   or `global`. The `ce_homebrew_*` sandbox is a separate private test adapter that "never writes VTT sheets"
   (`vtt/creation_engine/homebrew_runtime.py:1`, `store/homebrew_models.py:1-30`). It is not part of the creator path.
2. **Visibility is decided per user only.** A user sees and may choose global revisions, their own personal ones,
   and the campaign revisions of every campaign they own or are an active member of in any role. No campaign
   filter, approval record or allowlist exists for homebrew.
3. **The only per-campaign creator setting is the ability-method list** (`CampaignSrdRules.ability_methods`). The DM
   sets it, and it is enforced when a character is finalized into or assigned to the campaign.
4. **The campaign is known only at finalize/assign.** Drafts, evaluation and catalogs carry no campaign target.
   Campaign-scoped revisions bind the finished character to their campaign. Personal and global revisions carry no
   campaign binding.
5. **Progression does not resolve new homebrew.** Level-up evaluates with the SRD plus the revisions the character
   has already pinned. No code path adds a newly published feat at level-up.
6. **No revoke or unpublish exists for revisions.** "Revocation" today means losing scope access (for example
   membership removed). Finished characters keep evaluating from their immutable pins.

## 3. Inventory

### 3.1 Models and fields

| Model | Location | Relevant fields / facts |
|---|---|---|
| `CeSpeciesRevision` | `vtt/creation_engine/models.py:54-86` | `scope_kind`/`scope_id` (personal = user id, campaign = campaign id, global = 0; docstring `:57-61`), `lineage`, `revision_number`, `profile`, `profile_digest`, `source*`, `supplement`, `report`, `published_by`, `published_at`. Unique `(scope_kind, scope_id, lineage, revision_number)` `:66`. "Rows are only ever inserted" `:57`. |
| `CeRuleRevision` | `vtt/models/ce_rule_revision.py:6-32` | Same scope/lineage/revision columns plus `kind` (`background`/`feat`) `:17`. Unique constraint `:9`. |
| `CampaignSrdRules` | `vtt/models/campaign_srd_rules.py:7-13` | `campaign_id` PK (FK cascade), `ability_methods` JSON, `updated_by`, `updated_at`. No homebrew field. |
| `CeEagleDocument` (unpublished editor source) | `vtt/creation_engine/models.py` (summary `:48-51`), lookup `routes.py:114-117` | Mutable Eagle document with `revision`. The creator never reads it. Only the revision tables reach players. |
| Revoke/status on revisions | none | No `revoked`/`withdrawn`/`status` column on either revision model (field lists above). |

### 3.2 Publication and listing APIs (CE blueprint)

Blueprint gate: `CE_AUTHORING` per request (`vtt/creation_engine/routes.py:41-46`). User: JWT plus `account_usable`
(`routes.py:60-74`, `capability.py:6-8`).

| Route | Location | Server check |
|---|---|---|
| `POST /api/ce/authoring/species/check` | `species_routes.py:91-111` | `CE_PLAYABLE_SPECIES` (`:51-52`). Source read via `resolve_world` (`:35-47`). |
| `POST …/species/publish` | `species_routes.py:114-158` | Target `global` maps to `("global", 0)`. Any other target goes through `resolve_world` (`:126-127`). Insert next revision per `(scope, lineage)` (`:139-151`). Same digest is a no-op (`:142-143`). |
| `GET …/species/publications` | `species_routes.py:161-166`, `_publications` `:77-88` | Led scopes plus own global publications. |
| `POST …/origins/check`, `/publish`, `PUT /draft` | `origin_routes.py:42-111` | `CE_PLAYABLE_ORIGINS` (`:21`). Global as above (`:63-64`). A linked origin feat must be in the same or a wider audience (`:66-68`). Draft edits only the Eagle document (`:83-111`). |
| `resolve_world` / `leads_campaign` | `routes.py:77-104` | Personal, or a campaign the user leads (owner, or active member with role DM/CO_DM/CODM). Otherwise "only the campaign's game masters can create its homebrew". |

**Fact:** in both publish handlers the `global` branch has no role, admin or owner check beyond authentication and
the source read (`species_routes.py:126-127`, `origin_routes.py:63-64`). Global lineage gets an author prefix
(`species_routes.py:61-63,139`; `origin_routes.py:69`). Whether this is intended product policy is **unknown**.
Defaults: `CE_AUTHORING=False`, `CE_PLAYABLE_ORIGINS=True`, `CE_PLAYABLE_SPECIES=False` (`vtt/config.py:50-54`).
Production values are **unknown**.

### 3.3 Selection and visibility (server)

| Function | Location | Behaviour |
|---|---|---|
| `_campaign_ids(user)` | `vtt/characters/species_catalog.py:27-33` | Owned campaigns plus campaigns with an active membership in **any role**. Deleted campaigns are excluded. |
| `can_select(user,row)` | `species_catalog.py:36-45` | personal: author only. campaign: any campaign from `_campaign_ids`, including Players. global: everyone. |
| `species_catalog.catalog(user)` | `species_catalog.py:74-96` | Latest revision per `(scope_kind, scope_id, lineage)` (`:88-90`). Takes `user_id` only. |
| `origin_catalog.catalog(user)` | `vtt/characters/origin_catalog.py:44-62` | Same scope filter. Drops a background whose linked feat is not selectable (`:56-60`). |
| `species_catalog.resolve(user,state)` | `species_catalog.py:99-110,125-129` | Re-checks the homebrew Species id and then calls `origin_catalog.resolve`. Returns combined problems. |
| `origin_catalog.resolve(user,state)` | `origin_catalog.py:25-41` | Resolves ids from `origin_profiles.selected_ids` (`vtt/rules_content/origin_profiles.py:15-26`: `background.id`, `species.choices.*`, `advancements[].featId`). |
| `campaign_problem` (species) | `species_catalog.py:113-118` | Problem only if the pin is campaign-scoped **and** `campaign_id is not None` and differs. |
| `campaign_problem` (origins) | `origin_catalog.py:65-70` | Problem if the pin is campaign-scoped and `scope.id != campaign_id`, **including `None`** (test `tests/test_origin_publications.py:143`). |

Visibility matrix today (no allowlist):

| Revision scope | Who sees/selects | Campaign binding of the finished character |
|---|---|---|
| personal | its author only | none: can be finalized into any campaign the author is an active member of |
| campaign X | owner plus all active members of X (any role) | must be finalized/assigned into X (`srd_creator.py:319-322`, `:330`; `srd_party.py:82`) |
| global | every authenticated user | none |

### 3.4 UI entries

- Creator: `vtt/static/js/srd-creator.js:838-846` appends `/species-catalog` and `/origin-catalog` to the creator
  data with no campaign filter. `SC.refreshOrigins` (`:130-142`) keeps already chosen older revisions and states that
  the server re-validates them.
- CE publication UIs: `vtt/static/js/ce-species-publish.js:153`, `ce-origin-publish.js:74,146`.
- Campaign rules: `vtt/templates/party.html:51` loads `srd-party-ui.js`. `rulesSection` (`srd-party-ui.js:243-269`)
  edits only `attributeMethods` via `PUT /campaigns/<id>/rules`.
- Progression UI: feat lists come from `srdCreatorData.feats` (`vtt/static/js/srd-progression-ui.js:505,630`). It has
  no `/origin-catalog` call. Where `srdCreatorData` is populated in the sheet context was **not traced**.

### 3.5 Dataflow: how a published choice enters validation

1. **Draft save / view / evaluate:** `_clean_state` → `species_catalog.resolve(user.id, state)`
   (`vtt/characters/srd_creator.py:91-96`). `_view` (`:75-84`) and `POST /evaluate` (`:144-159`) evaluate with the
   resolved data. **User only, no campaign.**
2. **Rule engine:** `creator_rules.evaluate` applies homebrew feat checks at `vtt/rules_content/creator_rules.py:447-471`.
   These cover the general-feat category for advancements (`:456-457`), the minimum level (`:466-468`) and ability
   prerequisites (`:469-471`). Feature-choice `feat-category` validation is at `:458-462`, `:511-516`.
3. **Finalize** (`srd_creator.py:281-345`): `campaign_id` comes from the request body (`:310`). Then
   `_validate_character_campaign` checks for an active membership in any role (`vtt/characters/routes.py:117-127`).
   After that come the ability method (`srd_party.py:60-73`), the species campaign binding (`:318-322`), origin
   re-resolve plus binding (`:327-332`), and finally the pins are written to `srd.speciesPin` / `srd.rulePins`
   (`:325-326,333`).
4. **Assign an existing character to a campaign:** `PUT /api/characters/<id>/campaign` is owner-only
   (`routes.py:285-318`) and runs `check_character_for_campaign` (ability method plus species/origin binding,
   `srd_party.py:76-84`).
5. **Rebuild to draft:** `srd_creator.py:829-851` re-checks access through `species_catalog.resolve` (species plus
   origins) and refuses with 409 if access is lost. The existing character stays unchanged.
6. **Export/import:** this path re-resolves against the importing user (`srd_export.py:134-139,155-157`). A foreign
   importer is refused (test `tests/test_origin_publications.py:66-68`).
7. **Progression:** level-up preview/commit (`srd_creator.py:721-760`) is owner-only (`:668`) and uses
   `sheet_link.rules_data(char)` (`sheet_link.py:42-44`), which is `rules_data_for_block`
   (`species_profiles.py:87-93`): SRD plus pinned species plus pinned rule pins. `srd_progression.py` has no
   catalog/resolve call (search showed none). `apply_evaluation` (`srd_progression.py:399-416`) does not add pins.
   **So newly published homebrew feats have no existing server path into level-up validation.**

### 3.6 Permission per entry path (server checks only)

| Entry | Check today | Notes |
|---|---|---|
| Creator HTTP (draft/evaluate/finalize) | JWT, draft owner (`srd_creator.py:64-68`), membership at finalize | No role distinction: a Player member can finalize with campaign-scoped homebrew. |
| Sheet / level-up HTTP | `_progression_character` (`srd_creator.py:648-670`) | Level-up is owner-only. XP management is `_is_dm` or the owner when there is no campaign. |
| Campaign rules HTTP | GET for members, PUT requires `_is_dm` (`srd_party_routes.py:15-26,79-100`) | Existing DM-only pattern with tests (`tests/test_srd_party.py:77-110`). |
| `_is_dm` | `vtt/socket_handlers.py:473-488` | Calls `restrict_campaign_role` first (`vtt/play/contexts.py:82-86`), so a carried Player table context lowers DM helpers. |
| CE `leads_campaign` | `routes.py:77-81` | Owner or DM membership. Does **not** call `restrict_campaign_role`. |
| Table context installation | `contexts.py:132-159` | Installed only for session/legacy paths or when an `X-VTT-Context` header is sent. Without a header, non-table HTTP has no table context. Whether the party/CE pages ever send it is **unknown**. |
| Socket | `contexts.py:162-268` | No homebrew-selection socket event was found in the traced code. Creator, progression and campaign rules use HTTP only. |
| Revoked/missing context | `contexts.py:32-58` (`validate`) | Revoked or expired contexts, revoked logins and lost roles invalidate the context. Membership loss removes `can_select` for campaign scope (test `test_origin_publications.py:145-146`). |

No permission bug is claimed from a missing client control. The server checks are as listed above.

### 3.7 Existing allowlist mechanisms vs absence

- **Present:** the DM-only per-campaign setting `CampaignSrdRules.ability_methods`. It is enforced at finalize
  (`srd_creator.py:315`) and at assign (`routes.py:309`), and existing in-campaign characters are untouched (test
  comment `tests/test_srd_party.py:96`). Campaign-scoped publication is limited to DMs (`resolve_world`) and binds
  characters to that campaign.
- **Absent:** a per-campaign list of approved revisions or lineages, an approval record or audit, catalog filtering
  by target campaign, a campaign target on drafts (the to-draft constructor at `srd_creator.py:848` passes none;
  the draft model fields were not inspected), approval of personal, global or foreign-campaign revisions, a
  revocation route, and resolution of new homebrew at level-up.

### 3.8 Stored-character behaviour

- **Revised content:** a new revision is a new row and id. The catalog shows only the latest revision per lineage,
  but an older revision id remains selectable while its scope access holds (`can_select` only checks scope). Finished
  characters keep their pin (test `test_origin_publications.py:60-63`).
- **Unpublished content:** Eagle drafts never reach the creator. Only revision rows are resolvable (§3.5).
- **Revoked access:** drafts, evaluate, finalize, rebuild and import fail, but finished characters still evaluate
  from their pins. A disabled flag also keeps pinned evaluation (`config.py:51-52`; test
  `test_origin_publications.py:101-108`).
- **Derived observation (not runtime-verified):** assigning `campaign_id: None` to a character with a
  campaign-scoped *feat/background* pin would hit `origin_catalog.campaign_problem(…, None)` and return 409. The
  species equivalent returns no problem.

### 3.9 Relevant tests (read, not run; no pass claimed)

- `tests/test_origin_publications.py:44-71` (pin, rebuild, import, foreign import, global linked-scope refusal),
  `:89-98` (CAS/immutability), `:101-108` (flag off keeps pins), `:124-128` (foreign author), `:131-149` (campaign
  publication, Player member selection, binding, membership removal).
- `tests/test_srd_party.py:77-110` (campaign rules are DM-only, validated and enforced at assign/finalize).
- **Not found** by search under `tests/` (`species/publish`, `CE_PLAYABLE_SPECIES`, `homebrew.species`,
  `CeSpeciesRevision`): no species-publication or species-catalog tests. They may exist elsewhere (unknown). Also not
  found: tests for global-publish authorization, catalog filtering per campaign, homebrew at level-up, or a
  Player-context header on campaign rules.

## 4. Dependencies and consumers

- **Producers:** `species_routes.py`, `origin_routes.py`, CE publish UIs.
- **Consumers of visibility/resolve:** `srd_creator.py` (`_view`, `_clean_state`, evaluate, finalize, to-draft,
  catalogs `:376-385,892-900`), `srd_export.py`, `srd_party.py` (`check_character_for_campaign`, `party`),
  `characters/routes.py` (assign), `creation_engine/origin_routes.py:35` (linked feat), and `srd-creator.js`.
- **Consumers of pins:** `sheet_link.rules_data`, `srd_progression`, the party view, the sheet, export.
- **Rule engine:** `creator_rules.py:447-471,511-516` (prerequisites). These must stay authoritative. No canonical
  mechanics change is required by Discover.
- **FV01:** homebrew names and labels flow through the creator display/locale. The frozen FV01 candidates
  (`creator-display.json`, `srd-creator-locale.js`, `ui.*.json`) were not read or touched. The 847 names, 147 terms
  and 64 pins are unaffected by this report.
- **FV13:** world/campaign sharing may change what "campaign scope" means for CE worlds (dependency to reconcile).

## 5. Risks (severity-rated)

| # | Sev | Risk | Evidence |
|---|---|---|---|
| R1 | High | Global-scope publication has no role gate in source. Global revisions are selectable by everyone and carry no campaign binding, so an allowlist that "only approved choices appear in that campaign" must decide how global and personal revisions are treated, or it is bypassed. Product intent is unknown. | `species_routes.py:126-127`; `origin_routes.py:63-64`; `species_catalog.py:43-44` |
| R2 | High | Catalog, resolve and evaluate are keyed by user only, and drafts have no campaign target. Enforcement in "that campaign" is possible only where a campaign is known (finalize, assign, progression of in-campaign characters) unless Apply introduces a target. | `species_catalog.py:74,125`; `origin_catalog.py:25,44`; `srd_creator.py:310` |
| R3 | High | Progression cannot add a newly approved homebrew feat. Server data is SRD plus existing pins, no pin is added, and the UI lists `srdCreatorData.feats`. "Existing progression validation" exists only for already-pinned feats. | `sheet_link.py:42-44`; `species_profiles.py:87-93`; `srd_progression.py:399-416`; `srd-progression-ui.js:505` |
| R4 | Medium | Campaign-scope publications are already visible to every active member, Players included. This is a de facto campaign-wide approval that overlaps or conflicts with explicit approval semantics. | `species_catalog.py:27-45` |
| R5 | Medium | No revoke field or route exists, and pins are immutable. Apply must define the effect of an allowlist change on existing characters, drafts, rebuild, assign, import and level-up. The existing ability-method pattern leaves in-campaign characters untouched. | §3.8; `tests/test_srd_party.py:96` |
| R6 | Medium | Species and origin `campaign_problem` differ for `campaign_id=None`. Finalize compensates for species only. A new check layered on top could inherit the inconsistency. | `species_catalog.py:116`; `origin_catalog.py:68`; `srd_creator.py:319` |
| R7 | Medium | A homebrew feat in `featureChoices` is not in `selected_ids`, although the creator UI collects it (`srd-creator.js:137`). The behaviour is unverified at runtime (it probably fails as an unknown feat). This is a creator/editor consistency gap relevant to the FV14 tests. | `origin_profiles.py:22-26`; `creator_rules.py:458-462` |
| R8 | Low | CE `leads_campaign` ignores `restrict_campaign_role`, while `_is_dm` honours it. No leak is claimed. An approval route must use an entry check that honours a Player context. | `routes.py:77-81`; `socket_handlers.py:473-476` |
| R9 | Low | The name "homebrew" also refers to the private CE sandbox. Scope confusion is possible in Apply and tests. | `homebrew_runtime.py:1` |
| R10 | Low | Species publication and catalog tests were not found in `tests/`, so regression coverage for half of the choice kinds is unclear. | §3.9 |

## 6. Unknown runtime evidence

- Production values of `CE_AUTHORING`, `CE_PLAYABLE_SPECIES`, `CE_PLAYABLE_ORIGINS`, and whether global or campaign
  revisions exist live.
- Whether the party page or CE requests send `X-VTT-Context`.
- How `srdCreatorData` is populated for the sheet's progression UI.
- `SrdCreatorDraft` model fields (no campaign was seen in use).
- Runtime result of R6 and R7. Location of any species-publication tests.

## 7. Open questions (owner / Apply decisions; not answered here)

1. Which kinds can be approved: Species, Background, Feat, or a subset? N07's example is feats.
2. Granularity: one exact revision, or a lineage that follows new revisions?
3. Which sources can be approved: a player's personal revisions, global revisions, other campaigns' revisions? Does
   own-campaign scope still need approval?
4. Does the allowlist **restrict** what currently appears (global, personal, campaign scope) in that campaign, or
   only **add** to it?
5. Approving roles: owner plus DM/CO_DM via an `_is_dm`-style check that honours Player contexts?
6. Revocation effect on finished characters, open drafts, rebuild, assign, import and level-up.
7. Must level-up be able to pick a newly approved feat (this needs a new resolve/pin path), or is creation-time
   selection enough?
8. Is global publication by any authoring user intended?
9. How does the creator know the target campaign before finalize?

## 8. Minimum bounded next Apply

One FV14 Apply that answers §7 explicitly and then specifies, without implementing anything:

- the approval record and the endpoint's authorization. Reference pattern: the DM-only `PUT /campaigns/<id>/rules`
  with `_is_dm` and its tests.
- the exact enforcement points: campaign-aware catalog, draft/evaluate, finalize, assign, to-draft, import, and
  level-up preview/commit. Each must keep `creator_rules` prerequisites authoritative and never resolve an Eagle draft.
- revocation and existing-character semantics, consistent with immutable pins.
- treatment of global and personal scopes (R1, R4) and the species/origin `None` asymmetry (R6).
- a test matrix: unauthorized changes (Player, Player-context header, non-member, revoked membership), revocation,
  existing characters, creator/editor consistency (including `featureChoices`, R7), species and origin kinds, and
  progression.

Codex owns review, test execution, integration and delivery.
