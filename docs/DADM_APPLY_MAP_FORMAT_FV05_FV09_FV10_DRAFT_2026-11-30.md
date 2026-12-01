# DAD-M Apply DRAFT — shared map-format contract for FV05 / FV09 / FV10

Date: 2026-11-30 (coordinator update 2026-12-01 applied) · Phase: **Apply, draft for root review** ·
Packets: FV05 (native tile rotation/flip), FV09 (lines, nodes, relations, label geometry), FV10 (own-image
editing, tileset packages) · Author: Claude (file tools only).

**Status and boundary.** This is a design draft. Nothing is implemented. No command, test, lint, git,
browser, network, database, production or image access took place. I did not open or process any art or
image. The only file written is this one. No code, test, catalog, register or other document was changed.
Root reviews every decision here before any Deploy. Codex owns integration, test execution, push, deploy
and live acceptance. This draft makes no claim that anything is green, delivered or live.

Base: worktree `roll-drauf-vtt-fv09-undo-20261130` at `446f81909`, plus the uncommitted reviewed candidates
(numeric grid, species descriptions, optional-property Undo, FV12 brush tips, FV18 exact raster PNG, and
a test-only async-pause adapter). Coordinator facts that I did not verify myself:

- Live is `df807a4bf`, image `bcecad13`. It includes the numeric grid, the six descriptions and the
  optional-property Undo fix.
- Full gauntlet result on that source: 2352 passed, 55 approved known, 3 skipped.
- The earlier T25 entry deadline is still unconfirmed.
- Tips, exact PNG and the FV16 declaration fields are still candidates.

---

## 1. Inputs and source rechecks

Rules: `AGENTS.md` (Apply minimum output, `:44-65`), `CLAUDE.md`, handoff
`docs/CLAUDE_HANDOFF_MAP_FORMAT_APPLY_DRAFT_2026-11-30.md`.

Inventories, used as claims to recheck:
- `docs/DADM_DISCOVER_FV05_GRID_TILE_ROTATION_2026-11-29.md` (FV05-D)
- `docs/DADM_DISCOVER_FV09_LINE_TEXT_CONSUMERS_2026-11-30.md` (FV09-D)
- `docs/DADM_DISCOVER_FV10_ASSET_PACKAGE_CONSUMERS_2026-11-30.md` (FV10-D)
- `docs/DADM_DISCOVER_FV16_PROVENANCE_CONSUMERS_2026-11-29.md` (FV16-D)

Register: `docs/plans/VTT_NEXT_FULL_VERSION_2026-11-23.md:130-147` (FV05), `:194-211` (FV09),
`:213-229` (FV10), `:481` (format risk). JSON: FV10 decision input at `.json:377-379`, risk at `.json:1155-1159`.

Original product notes. These are paraphrased transcript rows; the transcript itself is not in the repository.

| Ref | Original note (German, as recorded) | File |
|---|---|---|
| N04 | "Zusätzlich an Ecken/Zwischenpositionen einrasten; Beispiel vier Ausgangsplätze plus neun Schnittpunkte." | `DADM_DISCOVER_EDITOR_CREATOR_FEEDBACK_2026-11-23.md:31` |
| N09 | "Native Kacheln drehen, etwa Dachanschlüsse in vier Richtungen." | `:36` |
| N14 | "Beschriftung entlang einer Biegung für Bergketten/Wälder." Note: "Kurvenumfang, Auswahlfläche, Schriftmetriken und Export vor Implementierung klären." | `:41` |
| N15 | "Schrift wählen und Buchstabenabstand separat vergrößern, ohne riesige Schriftgröße." Note: "Keine zweite Fontauswahl bauen." | `:42` |
| E13 | "Pro Knoten gerade/gekrümmt und Kurvenhärte" | `DADM_DISCOVER_MAPMAKER_REVIEW_2026-11-23.md:25` |
| E15 | "Feldweg/Straße/Waldweg und Stilpresets" | `:27` |
| E17 | "Wege benennen, nahe Orte/Sehenswürdigkeiten zuordnen" (relation part) | `:29` |
| E18 | "Fluss farblich an Meer anschließen, Wege mit eigener Palette färben". Note: "Meer hat zwei Verlaufsfarben … kein beliebiger einzelner Meerwert als fertige Lösung behauptet." | `:30` |
| E19 | "Gepunktete/gestrichelte Grenzen; Wege/Flüsse/Grenzen unter einem Linienkonzept" | `:31` |
| E24 | "Auffindbarer Custom-Tileset-Einstieg samt unterstütztem Format" | `:36` |
| Existing-asset editing gap | "The pixel editor only creates new images (editing an existing own image is not implemented)." | `docs/DADM_DEPLOY_REVIEW_MAPS_2026-11-18.md:76` |

Proposal context, not accepted: S7, S8, S10 and S11 in `docs/DADM_APPLY_CLAUDE_MAPMAKER_2026-11-23.md:164-168`.

**Rechecked in this worktree** (current line numbers):

- **Version gate.** Client `vtt/static/mapmaker/js/document.js:7-8,253`. Server
  `vtt/mapmaker_document.py:147-150`. The server always writes `version: 1` (`:158`).
- **Whitelist re-emission.** Assets: client `document.js:390-400`, server `mapmaker_document.py:138-143`.
  Tiles: client `document.js:436-463`, server `mapmaker_document.py:222-244`. Paths: client
  `document.js:492-512`, server `mapmaker_document.py:265-277`. Labels: client `document.js:514-548`, server
  `mapmaker_document.py:278-296`. Serializers: `plainItem`/`plainTiles`/`serialize` at
  `document.js:631-709`. Unknown keys are silently dropped on both sides.
- **Tile triples.** `len % 3` at `document.js:450` and `mapmaker_document.py:233`. Runtime cell value is an
  asset-id string (`document.js:460`). `drawTiles` stretches the asset to `size×size` with no transform
  (`render.js:188-221`).
- **Paths.** Path geometry is `pathShape`, a quadratic-midpoint chain (`render.js:97-106`). Hit test is
  `pathHit` (`:107-110`). Bounds are the control-point AABB plus `width/2+5` (`:89-95`). Casing and inner
  colours are hard-coded per material (`:112-125`).
- **Labels.** Tracking is style em × size (`render.js:18-23,37-42`) and is drawn only when
  `ctx.letterSpacing` exists (`:51,175`). Label bounds are a rotated AABB (`:54-72`).
- **Library storage.** Server `GET /projects/<id>` returns the stored JSON without normalizing it
  (`vtt/endpoints/mapmaker.py:136-142`). Save normalizes, stores the normalized bytes and returns only
  metadata (`:154-191`). An optimistic `check_revision` exists (`:94,173`).
- **Atlas.**
  - Attach and save re-normalize through `atlas_domain.bundle` (`vtt/atlas.py:193,228`;
    `vtt/atlas_domain.py:99-107`, 16 MiB).
  - Map GET returns the raw bundle (`atlas.py:201`).
  - **Backup dumps stored bundles raw** (`atlas.py:265-267`).
  - Restore re-normalizes every bundle (`:307-314`).
- **Draft restore.** On a validation failure the editor shows an error and **loads an empty map**
  (`app.js:148-177`). Drafts live under one IndexedDB key per scope (`storage.js:5-6,45-55`).
- **Undo.** The live `updateItem` now deletes keys absent from the restored snapshot (`app.js:1304-1316`;
  `docs/DADM_DEPLOY_FV09_OPTIONAL_UNDO_2026-11-30.md:41-69`). The endpoint join already did this
  (`app.js:1147-1149`). History budget: 60 steps / 64 MiB, with `canFit` preflight and `strict` push
  (`history.js:5-6,37-63`).
- **Own images.** Content-hash identity (`document.js:49-51,387-388`; `mapmaker_document.py:125-127`).
  Budget check runs before storing (`app.js:1237-1245`). Duplicate bytes reuse the existing entry and
  ignore new metadata (`app.js:1255-1259`). The session registry is first-registration-wins, including
  `pixelArt` from `style` (`stamps.js:152-175`). The palette lists only the current document's own images
  (`stamps.js:177-181`). Tool sanitizing: `app.js:1209-1229`.
- **Static module.** The editor loads `js/app.js` without a version query (`index.html:15`). Browser and
  proxy caching of the static files were not checked (see §14).

**Taken from the inventories without a fresh check:** the per-consumer line references in FV05-D §3.6,
FV09-D §3.4, FV10-D §3.3-3.5 and FV16-D C1-C24. The test line references there are also unchecked.

---

## 2. Design summary (explicit decisions)

| # | Decision | Why (source) |
|---|---|---|
| **D1** | **One compatibility contract: "version 2 + required-feature tokens".** A document that uses any new field is written as `version: 2` with a sorted `requires` list naming the features it uses. A document that uses none is still written as **version 1, byte-identical to today**. Readers refuse any v2 document that names a token they do not implement, and say so. | Today's v1 readers (live and every rollback image) silently drop unknown keys. A pure optional-v1 extension would lose fields with no error. Version 2 turns every older reader into an explicit refusal. Tokens let the FV05/FV09/FV10 slices ship independently. |
| **D2** | **Freeze the v1 field set.** From R0 on, no new optional v1 field is added. Every new persisted field is token-gated. A v1 document that carries a token-gated key is refused. Unknown keys that are not tokens keep today's drop behaviour. | Prevents new silent-loss paths. Keeps all legacy documents and the existing "unknown keys dropped" tests valid. |
| **D3** | **Minimal version on write.** Client `serialize` and server `normalize_document` both compute `requires` from the normalized content, not from the input claim. A version 2 document with no used feature is re-emitted as version 1. | Maximizes readability by older readers. Keeps the normalizer idempotent. |
| **D4** | **R0 ships first and becomes the rollback floor.** It is a compatibility-gate release with no user-facing feature: v2/token parsing, explicit refusal texts, and quarantine of unreadable drafts. Every later slice may only be rolled back to an image that is at least R0. | The live client turns an unreadable draft into an empty map, and the next autosave can overwrite the draft (`app.js:168-177`). Only a client that quarantines unreadable drafts is a safe rollback target. |
| **D5** | **Each token ships whole in one release:** both validators, serializer, renderer, preview, hit/bounds and every consumer in §8. A token is never written by a release that cannot fully read, render and re-save it. | "No half-supported production data." |
| **D6** | **Tile transform = dihedral code 0–7, stored as a sparse side list.** The `cells` triples stay unchanged. The runtime value is a composite string. | Keeps `len%3`, `plainTiles`, legacy bytes and `test_mapmaker_browser.py:1790`. Opaque consumers (Undo, eraser, selection) carry the transform automatically. |
| **D7** | **Per-node roundness on interior points**, with a construction whose two extremes are exactly today's `curve:false` and `curve:true`. The whole-path `curve` flag stays and supplies the default for unset nodes. | E13 asks for local control. Register: "remain distinct from whole-path smoothing"; old appearance is preserved. |
| **D8** | **Line kinds extend `material`** to `road\|river\|trail\|border`. `dash` and `color` are independent optional fields. Feldweg and Waldweg are non-persisted presets of `trail`. | E19 asks for one line concept; E15 asks for presets. |
| **D9** | **River mouth:** the user explicitly marks one end. The mouth colour is derived at render time from the two-stop `doc.sea` gradient at that point and is never stored as a copy. | E18 says the sea has two colours and no single value may be claimed. This is the recommended reading; see open question Q4. |
| **D10** | **Place relation:** a path holds `places: [labelId]` pointing to document-local place labels. Every label/place removal cleans it up in the same Undo step. Dangling references are refused on read. | Register: "defined semantics; existing names and IDs remain valid". Atlas UUID places are FV13/N11 and stay out. |
| **D11** | **`tracking` (em) and `arc` (degrees) are independent label fields** with one shared glyph layout. Draw, bounds, hit, marquee, preview and export all use that layout. | Register: "matching preview, selection geometry and exported appearance". |
| **D12** | **Own images keep content-hash IDs.** A metadata edit keeps the ID. A pixel edit creates a new ID. The commit asks explicitly: **"as new image"** (the default, no reference changes) or **"replace uses"** (one Undo step that shows the count of affected references). | Register: "without silently changing unrelated references". Owner confirmation of the default is still registered as input (Q7). |
| **D13** | **A tileset is one own image with `sheet` grid metadata.** Tiles reference sheet cells as `asset@cell`. The package file `.rdtiles.json` carries the original PNG bytes unchanged, plus metadata. There is no splitting into many own images and no cap increase. | E24 and the register ask for a genuine package, not flattening. The existing 32 / 4 MiB / 12 MiB / 8 Mpx limits still hold. |
| **D14** | **Render-affecting own-image metadata is read from the rendered document.** The page-wide registry keeps only decoded bitmaps keyed by content ID. | FV10-D medium risk: stale `pixelArt` across documents. Needed for cross-document isolation. |

Routine technical choices inside these decisions are recommendations. Deploy may refine them only within the
stated contract; a deviation goes back to root.

---

## 3. Solution boundary

**In scope (contract level):**
- the persisted format and versioning
- both validators and the serializer
- runtime shapes and the renderer
- geometry: bounds, hit, marquee, culling, dirty regions
- history
- storage, export and copy consumers
- the own-image edit and tileset-package flows
- cross-document isolation
- rollout and recovery

**Kept, not redesigned:**
- FV04 layer targeting
- the delivered FV05 slices (reference grid, occupied-grid refusal, numeric grid)
- FV06 brush/radial and the FV12 tips candidate
- FV07 object list, preview and rotation presets
- FV08 node drafting and the edit switch
- FV18 exact raster PNG encoding
- the live optional-key Undo fix

**Explicitly out of scope:**
- **The FV05 snap pattern.** The owner choice between 13 points (cell centres + intersections) and 25
  points (half grid) is pending. This draft does not choose it or set a default. Snapping is transient tool
  state, and stamp `x/y` are already free numbers, so neither option needs a format change for stamps. If
  the chosen option requires *tiles* to sit off the cell lattice, that needs its own token, designed after
  the decision (Q1). Nothing below depends on it.
- **FV05 N06/N07 remainders** (occupied-content rescale, field-count/map resize). They need no format
  change. A later rescale must carry tile transforms with the cells (§5.1).
- **Atlas world/place graph links (N11/FV13).** Mid-path crossing or junction objects are not defined by
  any source; the existing explicit endpoint join is only extended (§5.5).
- **FV16 publication policy.** The AI label and rights apply on publication, but which sharing surfaces
  count is still pending. I design no generic upload, table or Atlas publication enforcement. Candidate
  origin/rights fields are carried truthfully (§5.9).
- Also out: AI image generation or generative artwork use; new rules, DSA or system content; the closed
  FV17 0 % item; any new dependency, framework, provider or marketplace; sharing policy; catalogue (FV11);
  the table grid.

---

## 4. Compatibility and version contract (core)

### 4.1 Wire shape

```text
{ "format": "rd-mapmaker",
  "version": 1 | 2,
  "requires": ["asset-sheet", "label-arc", ...],   // only when version == 2; sorted, unique, 1..16 tokens
  "meta": …, "size": …, "sea": …, "layers": [...], "assets"?: [...] }
```

- **Token grammar:** `^[a-z][a-z0-9-]{0,31}$`.
- **Initial registry** (each one is introduced by its own slice, §9):

  | Token | Section |
  |---|---|
  | `tile-transform` | §5.1 |
  | `path-style` | §5.2 |
  | `path-nodes` | §5.3 |
  | `path-mouth` | §5.4 |
  | `path-places` | §5.5 |
  | `label-tracking` | §5.6 |
  | `label-arc` | §5.7 |
  | `asset-sheet` | §5.8 |
  | `asset-revision` | §5.9, optional |

  If root accepts the FV16 declaration candidate's persisted asset fields, they get their own token
  (working name `asset-declaration`; see §5.9).
- `requires` is a set of capabilities, not a version history. A token's fields are defined in §5.
  A token's meaning never changes after release. An incompatible change needs a new token.

### 4.2 Reader rules (client `validateDocument` and server `normalize_document`, identical)

| Input | Result |
|---|---|
| `version` is not 1 or 2 | Refuse (today's wording, extended to "1 oder 2"). |
| v1 | Today's behaviour unchanged, **plus** refuse if any token-gated key from §5 is present. Message names the key and says a newer document version is required. |
| v2 and `requires` missing, not an array, too long, or a token is malformed | Refuse. |
| v2 and a token is not implemented by this reader | Refuse **naming the token(s)** (sanitized, ≤3 shown) and say that a newer editor version is required. Refuse before decoding any image. |
| v2 and a token-gated key is present whose token is not declared | Refuse ("inconsistent document"). |
| v2 and a token is declared but no field uses it | Accept, then drop the token on re-emission. It carries no data. |
| v2 and after normalization no token is used | Emit `version: 1` without `requires`. |
| Unknown keys that are not token-gated (any version) | Dropped, as today. |

Order of checks: format, version and tokens come first (cheap). The existing size, count and
data-URL-length checks follow before any base64/PNG decode (`mapmaker_document.py:106-117`;
`document.js:355,369-386`). New field checks come next. Decoding comes last.

### 4.3 Writer rules

- Client `serialize` builds the plain document, then computes `requires = requiredFeatures(plain)` from the
  emitted keys. It sets version 2 only if the result is non-empty.
- The server computes the same set from its normalized output.
- A single rule table per token (which keys it covers) exists once per side.
- A parity fixture set (§10, A-R0-4) runs the same JSON cases through both validators.
- Serialization emits each optional field only when it differs from the default. Absent always means
  today's behaviour.

### 4.4 Behaviour across stale clients, servers, writes, reloads and rollback

Client and server live in the same image, so a deploy or rollback switches both together. Stale code
exists only in open tabs (the module is loaded once per page) and in caches of unknown lifetime (§14).

| Situation | Behaviour under D1–D5 | Silent loss? |
|---|---|---|
| Legacy v1 document, any reader | Read, normalized and saved byte-identical to today. A v2-aware writer keeps writing v1 until a new field is used. | No |
| Pre-R0 tab (live today) opens a v2 document (file, library GET raw, Atlas GET raw, draft) | Refused: "Nicht unterstützte Version 2." | No (explicit) |
| Pre-R0 tab restores its own v2 draft (only possible after a rollback below R0) | Error, then an empty map. A later autosave may **overwrite the draft**. | **Yes, draft only.** This is why D4 forbids rolling back below R0 once v2 data may exist. A rollback below R0 needs explicit owner acceptance of this draft risk. |
| R0+ tab meets an unknown token in a draft | Draft moved to a per-scope quarantine key before any autosave. The message says it is kept and readable by a newer version. | No |
| R0+ tab meets an unknown token in a file, library or Atlas document | Explicit refusal naming the token. Stored bytes are untouched (GET does not normalize). | No |
| Stale tab (image N-1) saves to an image-N server | Writes only tokens it knows. The server accepts them. If the stored project or map changed meanwhile, `check_revision` or the Atlas revision/lease refuses (`endpoints/mapmaker.py:94,173`; `atlas.py:226-227`). | No |
| Stale tab (image N) saves after a rollback to N-1 ≥ R0 | The server refuses unknown tokens with a 400 / Atlas error that names them. The local draft and file remain. | No (explicit) |
| Library document stored by N, server rolled back to N-1 | Bytes stay in storage. GET returns them raw. The N-1 client refuses them explicitly. Re-deploying N restores access. | No |
| Atlas backup on N-1 containing token-N bundles | Backup dumps bundles raw (`atlas.py:265-267`). Restore on N-1 refuses explicitly (`:314`). Restore on N works. | No |
| Table snapshot or Atlas publication | PNG only. Frozen images keep their look (FV09-D R12). | n/a |
| Two tabs on one account writing the same draft key | **Existing** last-writer-wins race between tabs. Not format-specific and not changed here. | Existing residual risk (§11) |

**Recovery without migration.** No stored document is rewritten by a deploy or rollback, and there is no
DB schema change. Documents are opaque JSON blobs in storage (`endpoints/mapmaker.py:180-188`). A failed
slice is rolled back to the previous image (≥R0). Its documents become explicitly unreadable until the fix
is redeployed. Production inventory is therefore not a safety prerequisite. It remains useful evidence (Q11).

### 4.5 Why not the alternatives

- **Optional v1 fields** (the precedent for `curve`, `font`, coast fields and `assets`). Older readers and
  rollback images strip the fields silently (FV09-D R1; FV05-D and FV10-D High). That is the exact
  failure this contract must remove.
- **Linear versions 2, 3, 4… per packet.** This forces a global order on independent slices, and a reader
  for v4 must implement everything in v2 and v3. Tokens let any subset ship. A document stays readable by
  every reader that knows the features it actually uses.
- **One big v2 release with all fields.** That is the "giant release" the brief rules out. Every packet
  would wait for the slowest open question (Q3–Q8).

---

## 5. Field contracts per token

Notation: client = `document.js`, server = `mapmaker_document.py`. "Same" means the same bounds, defaults
and error class on both sides. All numbers are finite. Rounding to 0.01 follows the existing `round()`
(`document.js:663-665`). The server keeps the values the client sent.

### 5.1 `tile-transform` (FV05 N09: native per-cell rotation and flip)

- **Field.** Tile layer: optional `transforms: [col, row, t, …]`, a flat triple list.
  - Only cells with `t ≠ 0`.
  - `t` is an integer 1..7: quarter turns clockwise = `t & 3`; horizontal mirror applied before the
    rotation = `t & 4`.
  - Each `(col,row)` must be an occupied cell of the same layer, with no duplicates.
  - Length ≤ 3 × occupied cells (≤ 65 536 tiles per map, unchanged).
  - Written in row-major order. Accepted in any order. Absent or empty means all cells untransformed.
- **Unchanged.** `grid`, `palette`, `cells` and their `len%3` checks stay exactly as they are.
- **Runtime.** The cell value stays a string: `asset` when `t=0`, otherwise `asset#t`. With §5.8 it can
  also be `asset@n` or `asset@n#t`. `#` and `@` are outside `ASSET_RE` (`document.js:90`), so parsing is
  unambiguous.
  - One helper pair: `tileRef(value) → {asset, cell, t}` and `tileValue(ref)`.
  - Every consumer that reads an asset from a cell uses `tileRef(...).asset`:
    - `referencedAssetIds` (`document.js:58-69`)
    - `ensureDocumentImages` (`stamps.js:182-193`)
    - credits
    - object-list grouping
    - tile-as-symbol
    - `drawTiles`
    - preview
    - the `summary()` test hook
  - Opaque consumers keep copying values: Undo `put`, eraser, selection pick/move/delete, and the
    `setTile` before/after comparison.
- **Square-ness.** Validators keep accepting non-square palette assets (today's behaviour). Any asset,
  square or stretched, is first stretched to the `size×size` cell and then transformed about the cell
  centre. The UI offers rotation and flip only for tiles in the tile palette, which lists squares only.
- **Tools.** A transient `tileOpts.turn` (0..7) applies to newly painted cells. Rotating existing cells uses
  the selection or a per-cell click as one tile command. The landmass generator writes `t=0`.
- **Object list and eraser filters** group by asset and ignore `t`. Rotated variants are the same tile
  (FV05-D Q4).
- **Flip.** The source (N09) names four rotation directions only. Flip is in the format because the
  coordinator brief lists rotation/flip. Exposing flip in the UI is Q2.

### 5.2 `path-style` (FV09 E15/E18/E19: kinds, dash/dot, free colour)

- **`material`** gains `trail` and `border`, making the enum `road|river|trail|border`. Under v1 it stays
  `road|river`, so this enum change is itself gated by the token.
- **`dash`** (optional): `"dashed"|"dotted"`. Absent means solid.
- **`color`** (optional): `#rrggbb`, lower-cased like the server `color()` (`mapmaker_document.py:74-76`).
  It sets the inner stroke. The casing is derived from it by one fixed, documented function (Deploy picks
  the function, golden-reviewed). Absent means today's constants for road/river exactly
  (`render.js:118-121`). Trail and border get fixed defaults from a single material table.
- **Border** has no casing. Its width bounds are unchanged (2–80).
- **Presets** (Straße/Feldweg/Waldweg/Fluss/Grenze) are tool shortcuts that write material, width, dash and
  colour. They are not persisted (E15 "Stilpresets"). Q5 asks whether Feldweg and Waldweg must be
  distinct persisted kinds.
- **Consumers of `material`** must be table-driven, not binary:
  - render colours and widths
  - Undo labels (`app.js:976`)
  - object names (`ui.js:1809`, per FV09-D)
  - the join's same-material rule (`app.js:1117`)
  - both enums
  - the UI selects

### 5.3 `path-nodes` (FV09 E13: per-node corner/curve and hardness)

- **Field.** `points[i].round`, a number 0..1, only on interior points (1..n−2). It is refused on the first
  and last point. Absent means the node takes the whole-path default: `curve ? 1 : 0`.
- **Geometry.** For an interior node `p` with neighbouring midpoints `m1` and `m2`:
  - the segment is a line `m1→a`, then a quadratic `a→b` with control `p`, then a line `b→m2`;
  - `a = lerp(p, m1, round)` and `b = lerp(p, m2, round)`.
  - `round = 1` gives exactly today's quadratic-midpoint chain. `round = 0` gives a sharp corner through
    `p`, which is today's polyline.
  - So every legacy path draws identically, and a node edit changes only its own neighbourhood.
- **Whole-path `curve` stays a separate control.** Toggling it changes only nodes without `round`.
- **UI.** "Ecke/Kurve" per node plus a "Kurvenhärte" slider that maps onto `round`. Which slider direction
  counts as "harder" is a UI label choice in Deploy.
- **Bounds.** The construction stays inside the control-point hull, so `pathBounds` (`render.js:89-95`)
  still contains it. Hit test reuses `pathShape`.
- **Point operations:**
  - Node-0 drag re-basing keeps per-point data on the same points.
  - Freehand decimation applies only to new freehand paths, which have no node data.
  - Node insert/delete is not requested by any source and is out of scope.
- **Join.** Each point keeps its node data. Join does **not** add node data: the selected path's `curve`
  wins as today. If the other path had different smoothing, its look changes exactly as it does today.
  That is deliberate and undoable.
- **History.** A node edit is one `updateItem` with a byte estimate of `1024 + 40 × points` (§6).

### 5.4 `path-mouth` (FV09 E18: river into the two-colour sea)

- **Field.** Only for `material: "river"`: `mouth: "start"|"end"`. Absent means no blending (today's look).
- **Render.** Over the last stretch of the river (length proportional to width; Deploy fixes the constant),
  the inner and casing colours blend towards `seaColorAt(mouthPoint)`. That is the colour of the
  `doc.sea` gradient (`render.js` `buildSea`, from (0,0) to (0.25w,h), top → bottom) at that map point,
  evaluated at render time.
  - Changing `sea.top` or `sea.bottom` updates every mouth. No sea colour is copied into the path.
  - No raster sampling and no automatic water detection.
- **Join.** A mouth on an endpoint that would become the join point refuses the join with a message.
  Otherwise the mouth is carried and re-expressed as start/end of the merged path.
- **Changing the material away from river** removes `mouth` in the same Undo step.
- This interpretation is Q4. The slice can wait for the answer without blocking any other token.

### 5.5 `path-places` (FV09 E17: explicit path–place relation and cleanup)

- **Field.** Path `places: [id, …]`: 1..16 unique IDs (cardinality is a bound I chose, Q6). Each ID must be
  a **label item with non-null `place` in the same document** (any layer). Otherwise refuse on read, both
  sides. Absent or empty means no relation.
- **ID space.** Document-local item IDs only (`ID_RE`). Atlas UUID places are not referenced. Library copy
  and Atlas copy keep item IDs (FV09-D §3.3), so relations stay valid inside a copy.
- **Cleanup is part of every command that would invalidate a target, in the same Undo step:**
  - deleting a label (selection delete, object-list delete, any eraser or item-removal path)
  - deleting a labels layer
  - setting a label's `place` to null
  - any future item-removal path

  Deploy must list every removal site found by search and route each through one helper.
- **Join** unions both paths' `places`. More than 16 refuses the join with a message.
- **Visible in** the inspector and object list only. Not projected into the Atlas reader or publication.
- Crossings still connect only on the explicit endpoint action. No junction concept is added.

### 5.6 `label-tracking` (FV09 N15: letter spacing independent of size)

- **Field.** Label `tracking`, a number 0..1, in em. It **replaces** the style default em factor when
  present (`render.js:18-23`; defaults 0.02–0.22 lie inside the range). Absent means the style default,
  exactly as today, including today's browser-dependent omission when `ctx.letterSpacing` is missing.
- Em is recommended so that resizing keeps the proportion. The control is separate from the size control,
  and there is no second font picker (N15).
- **Explicit tracking renders the same with or without `ctx.letterSpacing`.** Without native support, the
  shared glyph layout (§7.3) places glyphs one by one. This is new behaviour only for labels that carry the
  field.

### 5.7 `label-arc` (FV09 N14: label along a bend)

- **Field.** Label `arc`, a number −180..180, in degrees: the angle subtended by the text baseline. Positive
  bends ∩, negative bends ∪. Absent or 0 means straight, as today.
- `rot` (including the FV07 presets) rotates the arc's chord. Pin and symbol offsets stay as they are.
  The replaced-title rule (`render.js:128-135`) is unchanged.
- Glyphs are placed one by one on the arc through the shared layout (§7.3), each with its own halo stroke.
  Cursive Bad Script may lose its joins (R-9).
- Q3: the source does not say whether "along a bend" means a single arc or following a drawn path. An arc
  is the recommended minimal primitive. Following a path would need a cross-item reference and is not
  designed here.

### 5.8 `asset-sheet` (FV10 E24: tileset/sheet package)

- **Asset field.** Own-image entry `sheet: {cell, margin, spacing}`:
  - `cell`: integer 8..256 (square cells, matching the tile grid bounds)
  - `margin`: integer 0..256
  - `spacing`: integer 0..64
  - Derived: `cols = floor((width − 2·margin + spacing) / (cell + spacing))`, rows likewise. Both must be
    ≥ 1, otherwise refuse.
  - The check runs on the declared dimensions **before** any decode.
- **Tile palette entry** may be `"<customId>@<n>"`:
  - the asset must be an own image with `sheet`;
  - `0 ≤ n < cols·rows`;
  - the palette stays ≤ 256 entries per layer and stays unique.
- **References and copies:**
  - `referencedAssetIds` strips `@n`, so the removal guard, portable ZIP `referencedOnly` and credits
    count the sheet once.
  - Stamps keep using the existing `crop`. The crop dialog's raster step comes from `sheet` instead of the
    transient 1 (`ui.js:1216`, per FV10-D). No new stamp field.
- **Changing `cell`, `margin` or `spacing`** while any `@n` reference exists is refused. The user can fork
  instead. This follows the occupied-grid refusal precedent and stops silent index remapping.
- **Render.** `drawImage(image, sx, sy, cell, cell, dx, dy, size, size)` with the source rectangle from the
  sheet grid. Smoothing comes from the document's `style` (D14). Bleeding across neighbouring cells under
  smoothing is a runtime unknown (R-10).
- **Package file `.rdtiles.json`** (import and export). It mirrors the `.rdmap.json` style, so no ZIP
  reader and no new dependency are needed.

  ```text
  { "format": "rd-tileset", "version": 1,
    "label", "style", "perspective", "source", "license",      // same bounds as own images
    "sheet": {"cell","margin","spacing"},
    "png": "data:image/png;base64,…" }                          // original bytes, not re-encoded
  ```

  FV16 declaration fields are carried only if root accepts them (§5.9).
- **Import checks, in this order:**
  1. File size ≤ data-URL cap + 64 KiB, checked **before reading**. The data-URL cap is
     `len(prefix) + 4·ceil(4 MiB/3)` (`mapmaker_document.py:41`).
  2. JSON parse.
  3. Format and version.
  4. Data-URL length.
  5. Base64 decode.
  6. Bytes ≤ 4 MiB.
  7. PNG IHDR dimensions within the first 256 KiB, ≤ 2048 per side.
  8. An `acTL` chunk before `IDAT` is refused, for parity with the server's `n_frames == 1`.
  9. Grid check.
  10. Document budget: count + 1 ≤ 32, total ≤ 12 MiB, pixels ≤ 8 M (`app.js:1237-1245`).
  11. `history.canFit`.
  12. Hash.
  13. Only then decode, with the decoded size checked against the header.
- **Plain PNG import** goes through the same dialog: a PNG file (≤ 4 MiB) plus grid fields, the same checks
  from step 7 on, and the **bytes kept as uploaded**. JPEG and WebP still go through the existing re-encoding
  upload dialog; they can then be given `sheet` metadata as a metadata edit.
- **Error vocabulary** (each its own message): file too large; not a tileset file; unsupported tileset
  version; PNG missing or invalid; animated PNG; dimensions too large or not matching; grid gives no cells;
  per-map image limit; total bytes; total pixels; history too large; decode failed.
- **Duplicate bytes** with different metadata: explicit choice between "keep existing" and "update metadata"
  (a §5.9 metadata edit). Never silent (FV16-D C2).
- **Export** is an own-image list action, offered for entries with `sheet`. It writes the stored bytes
  unchanged plus metadata.
- **Byte preservation.** Original PNG bytes may contain text chunks. The server already stores own-image
  bytes unchanged (FV16-D C8). That stays, and it is documented.
- **Entry points.** The upload, pixel and tileset-import buttons are also reachable from the Tile tool
  options (`index.html` tile section, FV10-D §2.6) and reuse the same dialogs.

### 5.9 Editing existing own images (FV10) and provenance

- **Metadata edit** (label, style, perspective, source, licence; `sheet` per §5.8; FV16 fields if
  accepted):
  - The ID stays the same. The doc asset entry is updated in place as one Undo command that deletes absent
    optional keys like `updateItem`.
  - Needs no token unless it adds `sheet` (`asset-sheet`) or FV16 fields.
- **Pixel edit:**
  - The pixel editor opens an existing own image when the image fits its bounds (`asset-dialogs.js:12`:
    16–256; square only today). Accepting non-square sizes up to 256 inside the pixel editor is a
    recommended small extension.
  - Larger images are re-processed by feeding their stored bytes into the existing upload pipeline (crop,
    scale, colour key). The upload is destructive, so cropped-away pixels of earlier uploads cannot be
    recovered (FV10-D Medium).
  - The result is new bytes with a new `custom:` ID.
  - **Commit choice (D12):**
    - **"Als neues Bild"** (default): adds an asset and changes no reference.
    - **"Verwendungen ersetzen"**: one command rewrites the old ID to the new one in all stamps, place
      symbols and tile palettes of this document. The dialog first shows the count per kind. The old
      asset is kept, so the user can remove it later through the existing guarded removal.
  - Replace is refused while any affected stamp `crop` or any `@n` reference would fall outside the new
    dimensions or sheet grid. Crops are never clamped or dropped.
- **Metadata carry-over.** An edit copies all metadata of the original. The pixel editor's "Eigene Arbeit"
  prefill (FV16-D C3) is **not** applied to edits of existing images.
- **Optional `asset-revision`.** Entry field `derivedFrom: "custom:<hash>"` (one ID, no integrity
  requirement: it is history, not a reference). It keeps the edit chain truthful when the text fields are
  changed later. Root may drop this token; the rest of §5.9 does not depend on it.
- **FV16 declarations.** I could not read the FV16 declaration candidate in this worktree. If it persists
  new asset keys under v1, it re-creates the silent-strip risk for rollback and stale readers. Recommend
  re-basing it onto R0 as token `asset-declaration`.
  - Under this contract: legacy and no-declaration entries show an explicit "unknown" state and never
    "not AI" or "rights confirmed".
  - Edits, forks, packages and imports copy declarations and never invent them.
  - The image brush still drops own-image references and credits (FV16-D C6). That dependency is **not
    solved** here, and nothing in this draft claims publication enforcement.
- **Library vs Atlas vs table** (FV10-D Q3). Atlas maps and table snapshots stay independent copies. A
  library edit never propagates to them. This is today's copy behaviour (`atlas.py:193`), stated rather
  than changed.

### 5.10 Cross-document and private-cache isolation (FV10)

- Validation resolves `custom:` IDs only against the document's own list, on both sides (unchanged:
  `document.js:332-338`; `mapmaker_document.py:181-186`). This is the isolation boundary. The registry is
  not one.
- **D14.** For `custom:` IDs, render smoothing and the tooltip, search, credit and label metadata are read
  from the rendered document's asset entry. The registry keeps only `{image, w, h}` per content ID.
  Renderers for thumbnails, table snapshot and Atlas each pass their own document. Same bytes with different
  `style` in two documents in one tab must render according to each document.
- Tools keep sanitizing choices (`app.js:1214-1229`). Package import and edit dialogs work on the current
  document only.
- Drafts and quarantine are keyed per account scope. The shared guest key on one browser profile is
  existing behaviour and stays unchanged.
- **Eviction** (Low, optional): release bitmaps not used by any open document when a document is switched.
  Isolation does not depend on it.

---

## 6. History contract

- **Snapshots are complete.** Every command restores complete snapshots and deletes keys absent from the
  restored state. This is the live `updateItem` pattern (`app.js:1304-1316`) and the join pattern
  (`:1147-1149`). It applies to item fields, nested `points[i].round` (the points array is replaced as a
  whole), asset entry metadata and tile-layer runtime maps.
- **Preflight before mutation.** Each new command computes `bytes`, calls `history.canFit(bytes)`, and on
  failure refuses with a message without mutating. The fixed-cost estimates below keep the 60-step /
  64 MiB budget (`history.js:5-6`) and do not raise it.

| Command | Byte estimate |
|---|---|
| Tile rotate/flip | `512 + changed × 48` (same as the tile gesture, `app.js:637`) |
| Path style/property edit | 512 (unchanged) |
| Path node edit | `1024 + 40 × points` (`updateItem` gets an optional `bytes` argument, default 512) |
| Label/layer delete with relation cleanup | existing estimate + `64 × touched paths` |
| Asset metadata edit | `512 + 2 × text length` |
| Fork / package import | `bytes.length + 512` (as `addCustomAsset`, `app.js:1263,1277`) |
| Pixel edit with "replace uses" (adds the new asset and rewrites references in one command) | `bytes.length + 512 + 48 × rewritten references` |

- **Grouping.** Each user action is one Undo step: relation cleanup with its deletion, mouth removal with
  its material change, replace with its asset addition.

---

## 7. Geometry and render contract

### 7.1 Tiles
- One `drawTileCell(ctx, stamp, ref, x, y, size, smoothing)` is used by `drawTiles`, the tool-preview
  overlay and every snapshot.
- Transforms happen inside the cell square, so culling (`render.js:190-219`), dirty regions, marquee and
  selection stay cell-based and unchanged.

### 7.2 Paths
- `pathShape` implements §5.3. `drawPath` reads one material table (inner, casing, casing extra width,
  default dash), applies `color`, dash patterns (length scaled by width, round caps) and the mouth blend.
- **Bounds contract:** the control-hull AABB plus pad, with pad ≥ casing half-width + 2. Today
  `width/2 + 5` ≥ `(width+4)/2`, so this is unchanged. Dash and round caps stay inside it.
- Hit = `pathHit` on the same shape. Inner width plus tolerance stays as today (FV09-D R13, Low).
- Node handles stay at the nodes (control points).

### 7.3 Labels
- **One `labelLayout(item, measureCtx)`** returns glyph positions and angles, the text box(es), the
  pin/symbol boxes and the AABB. `drawLabel`, `labelBounds`, hit test, marquee, culling, the FV07 preview
  and the snapshots use only this function.
- **Legacy labels** (no `tracking`, no `arc`): the layout returns exactly today's box and drawing calls
  (`render.js:54-72,157-185`). That includes the browser-dependent `letterSpacing`, so legacy appearance is
  unchanged per browser.
- **Labels with `tracking` or `arc`:** glyph-by-glyph placement using measured advances plus spacing.
  - Centring excludes the trailing spacing, so straight tracked text is centred on its glyphs.
  - Hit test = point in any rotated glyph box (with halo pad) or in the pin/symbol box. Not the AABB, so
    curved labels are not selected through their empty inner area.
  - Marquee keeps AABB intersection, as today for every kind.
- **Fonts.** Layout uses the same font string (`labelFont`, still via `VTTUi`; FV09-D R11). Table and Atlas
  snapshots must finish loading the existing faces before layout (`snapshot.js` font loading,
  FV09-D §3.4). No new font is added.

---

## 8. Consumer matrix (every consumer, all tokens)

"V+S+R" = goes through `validateDocument` + `serialize` + `Renderer`, so a token is supported once those
three implement it.

| Consumer | Path | Contract |
|---|---|---|
| File save/open | `serialize(file)` / `validateDocument` | V+S+R. 50 MiB unchanged. Refusal texts per §4.2. |
| Autosave draft | `serialize(binary)`; restore `app.js:148-177` | V+S. R0 quarantine on an unknown token or version. |
| Personal library save/load/copy | client + server `normalize_document`; GET raw | Server token parity. Quota from normalized length. Save response unchanged. |
| Library thumbnails | `snapshot.js` | V+R. Per-document metadata (D14). |
| PNG export / ZIP | `renderExport`; `serialize(file,{referencedOnly})` | R. `referencedOnly` strips `@n`/`#t`. CREDITS unchanged. |
| Table snapshot (DM) | browser-rendered PNG | V+R. Fonts loaded before layout. Server unchanged (PNG only). |
| Atlas attach/save/restore | `atlas_domain.bundle` → `normalize_document` | Server token parity. 16 MiB / 64 MiB unchanged. Backup stays raw. |
| Atlas publication/reader | PNG + projection | Unchanged. `places` is not projected. |
| Object list / places panel / inspector | `ui.js` | Material table names. Tile grouping by asset. Relations visible. |
| Selection / eraser / Undo | opaque cell values; item snapshots | Unchanged mechanics plus §6 cleanup. |
| Landmass generator | writes cells | Writes plain values only. |
| Credits / own-image list | `credits.js`, `ui.js` | Sheet credited once. Brush loss unchanged (FV16 C6). |
| Test hook `summary()` | `app.js` | Adds `turn`/`cell` only when non-default. |
| Atlas places graph | `atlas_domain.py:46-82` | Unchanged. No link to map label IDs. |

---

## 9. Slices, rollout and recovery

| Slice | Content | Writes v2? | Depends on |
|---|---|---|---|
| **R0** | Version-2/token reader and writer machinery with an empty token registry. Explicit messages. Draft quarantine. Parity fixtures. No user-facing feature. | No (R0 never writes v2) | — |
| S-T | `tile-transform` | yes | R0 |
| S-PS | `path-style` | yes | R0 |
| S-PN | `path-nodes` | yes | R0 |
| S-PM | `path-mouth` | yes | R0, S-PS (material table), Q4 |
| S-PP | `path-places` | yes | R0 |
| S-LT | `label-tracking` + shared `labelLayout` | yes | R0 |
| S-LA | `label-arc` | yes | S-LT layout, Q3 |
| S-AE | Own-image metadata edit + pixel edit fork/replace + D14 isolation + Tile-tool entry points | no for metadata/fork. `asset-revision` only if accepted. | R0, Q7 |
| S-AS | `asset-sheet` + `.rdtiles.json` import/export | yes | R0, S-AE (D14), Q8 |

**Rules:**
- R0 must be live and recorded as the rollback reference before any token slice goes live.
- Token slices may ship in any order allowed by the table. Each one ships whole (D5).
- Each slice records the usual evidence: user journey/entry, roles, source commit, image, targeted checks,
  live verification and rollback image.
- **Recovery:**
  - A failing slice N is rolled back to the image before it (≥ R0).
  - Its documents stay stored and are refused explicitly until redeployed.
  - Quarantined drafts become readable again after redeploy.
  - A rollback below R0 needs owner acceptance of the draft risk (§4.4).

---

## 10. Acceptance criteria (Codex executes; nothing run here)

**R0**
1. Every existing legacy fixture normalizes byte-identically on the server and client. Covered by
   `test_review_maps_server.py:59-68` and `test_mapmaker_library.py:91` (both cited, not run), and
   `test_mapmaker_browser.py:1790` keeps its exact triples.
2. A v2 document with an unknown token is refused, naming the token:
   - by file open, draft, library GET → open, and Atlas GET → open in the client;
   - by library save, Atlas attach/save/restore on the server;
   - before any image decode.
3. A v1 document carrying a token-gated key is refused. A v2 document with an undeclared gated key is
   refused. A declared-but-unused token is dropped. A v2 document with no used token is emitted as v1.
4. One shared JSON case table gives the same accept/refuse/normalized result in pytest and the browser.
5. Draft quarantine: an unreadable draft survives an empty-map start and later autosaves under its own
   per-scope key, and is offered again by a newer client. Tested with a synthetic token.
6. Unknown non-token keys are still dropped, as in the existing tests.

**Each token slice**, in addition to its own field and bound cases on both sides:
- Undo/Redo of first-time added and removed fields leaves no stale key.
- Each command preflights its byte estimate.
- Round trip through file, draft, library, Atlas bundle (attach, save, backup, restore), ZIP, PNG,
  thumbnail and table snapshot keeps the fields (where persisted) and gives the same pixels as the editor
  for a golden fixture.
- Removing the feature from a document writes v1 again.
- Rollback rehearsal: the previous image refuses the document explicitly and keeps it stored.

Feature-specific criteria:

- **S-T:**
  - Four rotations and the mirror of a synthetic asymmetric square tile render in the editor, preview and
    export with pixel-exact cell placement.
  - Selection move, eraser and Undo carry the transform.
  - Object-list counts are unchanged.
- **S-PS:**
  - Absent fields give pixel-identical golden renders of today's road/river at `curve` true and false.
  - All four materials and the dash variants have goldens.
  - The join refuses different materials.
- **S-PN:**
  - All-unset nodes reproduce both legacy modes pixel-identically.
  - A single corner node changes only the neighbouring segments.
  - Bounds contain the stroke. Hit follows the shape.
- **S-PM:**
  - Changing the sea colours changes the mouth colour.
  - The mouth is removed with a material change in one Undo step.
  - Joining at a mouth is refused.
- **S-PP:**
  - Each removal site cleans up in one Undo step.
  - Dangling references are refused on read.
  - Library and Atlas copies keep valid relations.
- **S-LT:**
  - Legacy labels are unchanged per browser.
  - Explicit tracking gives the same glyph positions with and without `letterSpacing` support (forced in a
    test).
  - Bounds, hit, preview and export match.
- **S-LA:**
  - Arc labels are selected by glyph area and not through the empty inner area.
  - Marquee uses the AABB.
  - Snapshots render after fonts have loaded.
- **S-AE:**
  - Metadata edit keeps the ID and is undoable.
  - Fork changes no reference.
  - Replace shows the counts and rewrites exactly those references; it is refused when crops would break.
  - Provenance is copied and never prefilled.
  - Same bytes with different style in two documents render according to each document.
  - A foreign document cannot use a cached private image.
  - Creation is reachable from the Tile tool.
- **S-AS:**
  - The checks run in the order in §5.8, each case before decode. Oversize, animated and zero-cell inputs
    are refused with their own message.
  - Import → paint `@n` tiles → save/reload/library/Atlas/ZIP → export `.rdtiles.json` reproduces the
    original bytes exactly (hash).
  - A grid change with references is refused.
  - All caps are unchanged.

All fixtures are synthetic and drawn in code. No artwork.

---

## 11. Risks and tradeoffs

| ID | Sev. | Risk | Handling |
|---|---|---|---|
| R-1 | High → contained | Silent strip by old readers or rollback | D1–D5. The remaining exposure is a rollback below R0 (drafts only), which needs owner acceptance. |
| R-2 | Medium | Parity drift between the two validators | Shared case table (A-R0-4). One rule table per side. Lockstep per slice. |
| R-3 | Medium | Stale cached `app.js` lifetime unknown (no version query, `index.html:15`) | Explicit refusal covers correctness. Cache headers to be recorded by Codex. |
| R-4 | Medium | Composite runtime tile string missed by an asset-reading consumer | Helper `tileRef`. Deploy greps every `cells.get`/`.values()`/`palette` use. Covered by the S-T acceptance. |
| R-5 | Medium | Missed label-removal path leaves a dangling relation, which then refuses on reload | One cleanup helper. The removal-site list is a Deploy deliverable. The read-side refusal makes a miss loud, not silent. |
| R-6 | Medium | Explicit-tracking or arc layout differs between Chromium and Firefox | Goldens per browser. Legacy labels unaffected. |
| R-7 | Medium | Version flapping (v2 → v1 after a feature is removed) surprises users of stale readers | Intended: maximal readability. The message names the tokens. |
| R-8 | Medium | Atlas 16 MiB is below the own-image budget as data URLs (FV10-D §3.5) | Unchanged explicit 413. No cap change. |
| R-9 | Low-Medium | Bad Script glyph joins break on arcs | Accepted visual tradeoff. Golden review. |
| R-10 | Low-Medium | Sheet-cell bleed under smoothing | Runtime check with a synthetic contrast sheet. If it bleeds, Deploy uses an inset source rectangle. That is a render detail, not a format change. |
| R-11 | Low | Two tabs share the draft key (existing) | Unchanged. Documented. |
| R-12 | Low | Original PNG text chunks kept in sheets | Existing server behaviour (FV16-D C8). Documented. |

Tradeoff: the token mechanism adds a small fixed amount of code to both validators. In return, no slice
waits for an unrelated open question.

---

## 12. Open questions (precise; none blocks R0)

| # | Question | Blocks |
|---|---|---|
| Q1 | FV05 snap pattern: 13 vs 25 points. Pending owner decision. Not chosen here. If tiles must sit off the cell lattice, design a separate token afterwards. | Only that later token |
| Q2 | N09 names rotation only. Should flip be exposed in the UI? The format carries it either way. | S-T UI |
| Q3 | N14 "entlang einer Biegung": single arc (recommended) or following a drawn path? | S-LA |
| Q4 | E18: is the explicit mouth end with colour derived from the `doc.sea` gradient right, or is automatic detection against painted water wanted? | S-PM |
| Q5 | E15: are Feldweg and Waldweg presets of `trail` (recommended) or distinct persisted kinds? | S-PS preset list only |
| Q6 | E17: are place labels only (doc-local), with at most 16 per path, enough? | S-PP |
| Q7 | Register `.json:378`: confirm the edit/revision behaviour, default "new image" plus an explicit "replace uses". | S-AE |
| Q8 | Register `.json:378`: confirm the package contract (square cells, margin/spacing, PNG or `.rdtiles.json`, original bytes kept). | S-AS |
| Q9 | Will the FV16 declaration candidate re-base onto R0 as `asset-declaration`? Which surfaces count as publication is still pending and is not designed here. | FV16 merge only |
| Q10 | Root: keep or drop the optional `asset-revision` (`derivedFrom`). | Nothing else |
| Q11 | Codex evidence: production count of library and Atlas documents by feature use. Not a safety prerequisite. | — |

---

## 13. Deploy handoff (per slice; integrate by hunk, never by copying whole older files)

**Files owned per slice** (each slice also gets its own test files):

- **R0:**
  - `vtt/mapmaker_document.py` (version/token gate, `required_features`)
  - `vtt/static/mapmaker/js/document.js` (same, plus `serialize` version)
  - `vtt/static/mapmaker/js/app.js` (draft-restore quarantine branch only)
  - `vtt/static/mapmaker/js/storage.js` (quarantine key)
  - `atlas-bridge.js` / `library.js` (message passthrough only, if needed)
  - New tests: `tests/test_map_format_compat_server.py` and `tests/test_map_format_compat_browser.py`
- **S-T:** `document.js`, `mapmaker_document.py`, `render.js` (`drawTiles`/`drawTileCell`), `app.js`
  (tile tool, preview, summary), `ui.js`/`index.html` (tile tool control), `stamps.js`/`credits.js` (via
  `tileRef`).
- **S-PS / S-PN / S-PM / S-PP:** `document.js`, `mapmaker_document.py`, `render.js` (`pathShape`,
  `drawPath`, material table), `app.js` (join, cleanup helper, `updateItem` bytes), `tools.js` (node edit),
  `selection.js` (delete cleanup), `ui.js`/`index.html` (inspector/presets).
- **S-LT / S-LA:** `document.js`, `mapmaker_document.py`, `render.js` (`labelLayout`), `app.js`
  (hit test), `ui.js`/`index.html`, `snapshot.js` (font-ready ordering only, if needed).
- **S-AE / S-AS:** `asset-dialogs.js`, `app.js` (asset commands), `stamps.js` (registry without metadata;
  D14), `render.js` (smoothing source, sheet source rectangle), `document.js`, `mapmaker_document.py`,
  `ui.js`/`index.html` (own-image list actions, tile-tool entries), `credits.js`.

**Literals and process:**
- New app-authored literals go through Codex's locale task and catalog generation
  (`ui.de.json`/`ui.en.json`).
- Each slice: Apply review by root, then a bounded Deploy, then the full gauntlet (`docs/GAUNTLET.md`), then
  push, deploy and live acceptance with a rollback reference, all owned by Codex.
- Red means not done. No test is weakened.

---

## 14. Limitations and disclosures

- **Not run:** no test, browser or runtime check of any kind. All behaviour statements come from source
  reading.
- **Not verified:**
  - the live image against this worktree;
  - HTTP caching of the editor's static modules (stale-tab lifetime);
  - `ctx.letterSpacing` support and glyph-run rendering in the acceptance browsers;
  - `drawImage` source-rectangle bleed;
  - production document inventory.
- **Not available:** the FV16 declaration candidate and the transcript. Line references for consumers
  outside §1 come from the inventories and were not re-checked.
- **Stated but not re-checked:** coordinator facts (live `df807a4bf` / `bcecad13`, gauntlet numbers).
- The S2–S11 proposals remain proposals. This draft does not change any register status.
