# Full-version status, 1 December 2026

Seven of eighteen packets are closed: six delivered and FV17 closed by the owner. Five are partly live. This count is not an estimate of weighted engineering completion. FV18 remains the integrated release gate.

The latest functional delivery is `4f930b41630538657a98b2670f532cbe4e7ffc65`: triangle/polygon brush tips, roughness and pixel-exact raster/map saves. It passed the default full gauntlet (2352 passed, unchanged 55 approved known failures, 3 skipped), two normal live DM/Player journeys, running/public source hashes and scoped QA cleanup. Final rendered image exports still use the existing encoder. See [delivery Monitor](DADM_DEPLOY_MONITOR_FV12_TIPS_EXACT_PNG_2026-12-01.md).

| Paket | Current state | Work remaining |
| --- | --- | --- |
| FV01 | Creator language/content partly live; sheet foundation verified, sheet core candidate under test | Complete sheet core acceptance, inventory, progression/preview and character management consumers; diagnostics/shared surfaces/gap review; coherent DE/EN release and live role journeys. |
| FV02 | Closed: creator modes delivered; unavailable rules additions deferred by owner | No retained feature work. Include existing background/mode workflows in final acceptance. |
| FV03 | Navigation, phone width, night-book and memo-response slices live | Dropdown behavior, Atlas/conversations layouts, narrow header/ribbon overflow, Back/Forward and startup composition checks. Retain the sheet menu pointer interception finding. |
| FV04 | Closed: layers/panels delivered | Integrated regression acceptance only. |
| FV05 | Reference grid, occupied-grid safety/new-layer workflow and numeric controls live | Owner's snap choice; native tile-cell rotation/flip and compatible format round trips. Shared R0 recovery must be delivered before future feature tokens. |
| FV06 | Closed: brush controls/quick palette delivered | Integrated regression acceptance only; retained terrain extensions are FV12. |
| FV07 | Closed: object list/label placement delivered | Integrated regression acceptance; relationships/text extensions remain FV09/FV13. |
| FV08 | Closed: path drawing/editing modes delivered | Integrated regression acceptance; curve/style/text extensions remain FV09. |
| FV09 | Optional-property Undo delivered | Per-node curves/styles, explicit relationships/tracking and curved path text; resolve legacy first-segment geometry and grapheme shaping, then compatible formats and rendering/export parity. |
| FV10 | Existing private images live; package extensions open | Asset cropping/edit/revisions, tileset/package contract and implementation, bounded imports and private-cache isolation; preserve current caps. |
| FV11 | Catalog source discovery reviewed | Metadata/filter defaults with honest unknowns, personal sets/hides and persistence; preserve IDs, credits and hidden-asset resolution; identify the reported clipped tree before claiming its repair. |
| FV12 | Tips/roughness delivered; fill source candidate returned by actual Claude | Review/test/integrate/deploy outline fill; design and implement coast waves with format/export parity. New waves numeric parity and first-token cache rollout remain gates. |
| FV13 | Open | Authorized world/campaign/map-place relationship design, multiple-campaign behavior, implementation and private-data/role checks. |
| FV14 | Apply accepted; collector/schema candidate has 64 targeted and 1335 broad quick passes | Approval API, enforcement, draft targeting, coherent DM/Player UI, deterministic lock/revocation/assignment races, migration delivery and live verification. Schema is not live. |
| FV15 | Closed: quota requests delivered | Integrated role/regression acceptance. Existing quota-count/enforcement inconsistencies remain FV18 triage. |
| FV16 | Private declaration candidate under verification; publication open | Final plain browser gate, provenance preservation and credits, required AI label plus rights enforcement on the decided publication surfaces. Missing rules additions are owner-deferred. Preserve original Ducky art; no generative use. |
| FV17 | Closed by owner scope decision | None. The unidentified old 0% report is disregarded; no control is reinterpreted. |
| FV18 | In progress | Complete R0 compatibility/recovery delivery and all retained packets; investigate startup/timing findings, combined role/browser/language/width journeys, physical German keyboard and external OAuth acceptance, final full gauntlet and recoverable release. |

New evidence this cycle:

- R0 recovery: **36 browser cases passed**, including native IndexedDB, real recovery UI, exact retention, conditional deletion, pending-hold retry and truthful refusal when a destructive comparison cannot be proven. The separate capability gate passed in both browsers; 108 server cases and ten legacy server byte comparisons already passed. This is an isolated candidate, not a delivery. [State and remaining gates](proofs/map-format-r0-2026-12-01/coordinator-state.json).
- The current delivered map client baseline passes all ten fixtures in each browser: exact serialized UTF8/PNG values and full materialized raster RGBA. A fixed clock is supplied equally to both writers because serialization writes the current modification time. The earlier unfrozen-clock harness result is retained as invalid baseline evidence. Post-integration comparison is still required.
- Sheet core: five cases passed before the Firefox native-disclosure precondition failed. The same first-pointer recipe failed in one of two delivered-baseline samples and passed in two of two candidate samples. These small diagnostics do not establish a cause or a fix; the complete 18-case gate is not green. Source and deadlines were unchanged. [Comparison](proofs/fv01-sheet-language-2026-11-30/pointer-baseline-comparison.json).
- Actual Claude returned the F1 fill source candidate successfully, using only the assigned file tools and paths, with no image reads. Codex archived it, restored the approved RGB tolerance from the proposed ±2 to ±1, corrected two lint findings and closed both message ports at each yield. The first plain Chromium engine gate is red: hard-ring RGB deviation2 exceeds approved1 (alpha deviation1); source unchanged during the run. No tolerance weakening. Actual Claude now reviews compositing/oracle arithmetic in a design-only, one-document task while Codex continues recovery. Runtime acceptance remains pending. [Tool/write audit](proofs/fv12-fill-implementation-2026-12-01/actual-claude-return.json).

Pending owner answers affect only their dependent scope: FV05 snap centers/intersections versus half-grid; FV16 the exact sharing surfaces for AI labels. Earlier unanswered questions remain unanswered. Routine technical work continues independently.
