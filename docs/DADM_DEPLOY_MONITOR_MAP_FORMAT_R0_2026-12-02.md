# Map recovery delivered under the prototype policy

Status: delivered, pushed and verified on 2 December 2026. Source `5016dacbaaf6d1480d4116455d2d1ea5b5df29ac`; image `sha256:1ff5c0432f87a395b83cac82b70f41c8653621305705528d355a4bdf4518ab60`.
This closes the R0 foundation, not the remaining functional scope of FV05/FV09/FV10/FV18.

Maps now keeps unsupported local drafts for download or explicit deletion, protects unread
or uncomparable records from autosave, and checks every save atomically. Readable kept maps
can open; only a successful matching save releases their hold. Production supports no new
feature token and still writes v1. Atlas retains its own authorized save path without a
personal draft database. Existing nav, tips/PNG, rules, permissions and original art remain.

Release gate: owner-authorized prototype GREEN,209 unit + 12 PostgreSQL passes, 13 unchanged known
failures, all critical checks passed. Existing affected-source evidence includes20 legacy
client comparisons,52 recovery / 2 Atlas browser cases,12 affected UI reruns and14 preserved workflows.
The earlier full red/T04 timeout remains deferred and unclaimed; no assertions/deadlines or
known-list entries changed. [Gate](proofs/prototype-gate-2026-12-02/result.json).

Normal acceptance: Dashboard→Maps→File→Kept draft, DM Chromium 1440 DE/night and
Player Firefox 390 EN/paper. Both passed exact future-JSON download, ordinary restore precedence,
conditional deletion and refused import without map/history changes, with 0 page errors. Only
synthetic records in the two QA browser profiles were seeded; no server-response overrides.
Phone recovery dialog was visually checked: actions fit and are readable. Its static heading/
help still use German in EN mode; translated actions/errors work. That copy polish is retained
for the prototype UI language pass, not reported complete.

All 406 running source/rule hashes and 9 public assets match;64 rules pins preserved; other VTT
services unchanged. Readable backup of 546,410 bytes; no schema changes; restore not exercised.
QA users 195/196 and their 2 sessions removed, protected credential files gone, health OK.
[Proofs](proofs/map-format-r0-2026-12-01/live.json).

Release/rollback: `/srv/migration/2026-12-02/map-format-r0/5016dacba/rollback.sh`, syntax checked,
not executed; prior image `c50a4d427782` retained. The first future-token writer still needs its
focused stale-reader/cache fence. Next: finish coherent functional packets with prototype
checks; inventory/simplify and perform broad hardening after v1.
