# FV14 schema foundation: internal implementation boundary

Status: bounded Deploy part of the accepted FV14 Apply, permanent. Input: the revised
campaign-approval draft and coordinator acceptance dated30November. The occurrence collector
part is verified40targeted/quick green and remains isolated. Undo is now live df807a4bf;
primary application code is outside this boundary.

Own only the new CampaignHomebrewApproval model/registration, CampaignSrdRules.homebrew_version,
SrdCreatorDraft.campaign_id and summary, the explicit migration tool, m82 SQL schema record,
new schema tests and an honest handoff. m82 is free in this checkout; recheck before release.
Implement exactly the accepted identity/unique/index/FK/default/nullability contracts. The
migration runs only on PostgreSQL, requires the four existing parent/baseline tables, uses
the caller's single transaction and a5s local lock timeout, verifies all additions and fails
closed on mismatches. It never uses the application factory, create_all or implicit backfills.
Its CLI owns engine.begin and prints a bounded JSON proof without connection credentials.

Tests use only a gauntlet-owned disposable PostgreSQL16 on55432/55495, never a lane/live URL.
Cover idempotence, existing row preservation/defaults, generated IDs, uniqueness/FK/delete
behavior, malformed existing schema and transactional rollback. No assertion/deadline/known-list
change. No API, evaluator, permissions, catalogs, UI or approval seeding yet. The future API
enforces all kind/digest/readability/approval limits; these additive models alone grant nothing.

This is not a standalone release. Complete enforcement, atomic anchor/locking and all DM/Player
consumers together, then final modern quick/default full, commit/push, backup/migration/app-only
activation, normal live role journeys and scoped cleanup. No migration or source integration
against production is authorized by this internal candidate step. Existing full-version delivery
authorization still applies when the coherent accepted release is verified and ready.
