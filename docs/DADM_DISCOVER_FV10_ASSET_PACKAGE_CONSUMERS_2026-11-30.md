# FV10 own images and tileset packages: source and consumer inventory (independent Claude Discover)

Status: **Discover, source-only. Nothing was executed**: no tests, commands, git, network, browser,
database, production, credentials, private archives, artwork or image files. No source, test, tool,
catalog, register or other doc was changed. This report is the only file written. Nothing here has been tested.
Worktree: `/home/admin/projects/roll-drauf-vtt-fv05-discovery-20261129` at `010a867ce`, plus the
frozen FV05 numeric-grid and FV01 species candidates. `vtt/static/mapmaker/index.html`, `js/app.js` and `js/ui.js`
have uncommitted candidate edits. **The line numbers below refer to the working-tree state**, not to
pure `010a867ce`. FV10 is **not** completed by this report, and no register entry was changed.

## 1. Input summary

- Task FV10, phase Discover. Read: `AGENTS.md`, `CLAUDE.md`, the FV10 handoff
  (`docs/CLAUDE_HANDOFF_FV10_DISCOVERY_2026-11-30.md`) and the register entry
  (`docs/plans/VTT_NEXT_FULL_VERSION_2026-11-23.json:338–363`; `.md:211–228`; E24 `.json:759–765`;
  `review-web-existing-custom-asset-editing` `.json:986–992`; risk `.json:1135–1139`).
- Register acceptance (`.json:350–355`):
  1. Upload, crop and pixel creation stay available from the relevant tools, including tiles.
  2. Define the sheet/package format, grid metadata and errors, and enforce limits before expensive decoding.
  3. Editing an own image does not silently change unrelated references, and source/licence are kept.
  4. Import, edit, place, Undo, save, reload, library, Atlas, table, PNG and ZIP round trips keep
     pixels and provenance, and foreign projects cannot use cached private assets.
- Open input (`.json:360–362`): the owner must confirm the tileset package contract and the edit/revision behaviour.
  FV16 governs any public release.
- Linked reports. They were read and **not modified**. Facts are reused only where I re-checked the source:
  - FV05 grid/tile inventory: `docs/DADM_DISCOVER_FV05_GRID_TILE_ROTATION_2026-11-29.md` (§3.5 tile
    representation, §3.6 tile consumers, §5 format risks).
  - FV16 provenance trace: `docs/DADM_DISCOVER_FV16_PROVENANCE_CONSUMERS_2026-11-29.md` (consumer table
    C1–C24, risks).
- Scope note: the owner's deferral of unavailable rules content (FV16) **does not defer** FV10's
  technical package work.

## 2. Current-state summary

1. **Creating own images works. Editing an existing one does not exist.** Two creation paths both end in
   `Editor.addCustomAsset` (`app.js:1251–1280`):
   - upload with crop, scale and colour key (`asset-dialogs.js:145–407`)
   - a blank-canvas pixel editor (`asset-dialogs.js:413–616`)

   No code loads an existing own image into either dialog. The pixel editor's `reset()` always
   allocates an empty `ImageData` (`:478–488`). The only per-asset actions in the management list
   are "Verwenden" and "Entfernen" (`ui.js:430–437`).
2. **Identity is the content hash.** `id = "custom:" + sha256(PNG bytes)`. Both sides enforce it:
   client `document.js:47–50,386–387` and server `mapmaker_document.py:125–127`. Any pixel change
   produces a new id. Identical bytes reuse the existing entry, and the dialog's new metadata is
   ignored (`app.js:1254–1260`).
3. **"Crop" means two different things:**
   - **Upload crop is destructive.** Only the cropped, scaled and keyed canvas is re-encoded and kept
     (`asset-dialogs.js:357–375,395`). The original file is not stored.
   - **Sheet crop is a per-placement reference.** The "Ausschnitt wählen" dialog (`ui.js:1090–1220`)
     stores `crop:{x,y,w,h}` on the stamp item (`app.js:1415`; `document.js:464–471,482`;
     `mapmaker_document.py:259–264`; serialized at `document.js:631`). It is enabled for own images
     (`ui.js:1037`, `stamp.src || stamp.custom`).
4. **Preset sheet packs exist. A user tileset package import does not.**
   - Catalogue sheets are cut offline by a maintainer tool against pinned hashes
     (`tools/mapmaker_sheet_slicer.py:2–21,43–56`, with reviewed profiles in `tools/mapmaker_slices/`). They ship as
     static manifests with `sheet`, `grid` and `tiles` fields (`stamps.js:207–236`;
     `tools/mapmaker_catalog.py:14–27`).
   - Users can only add single images. Own images carry **no** sheet/grid metadata
     (`stamps.js:167–173`). The crop dialog's raster step for them falls back to 1 and is transient
     (`ui.js:1216`).
5. **Tile cells reference whole assets only.** There is no crop on tile cells: runtime
   `Map<cellKey, assetId>` (`document.js:434–461`), serialized palette and triples (`:641–656`),
   drawn stretched to `size×size` (`render.js:203`). A sub-cell of a sheet can only become a tile by
   being its own asset.
6. **Own-image creation is reachable only from the Stamp tool options.** The upload and pixel buttons
   sit inside `data-options="stamp"` (`index.html:212,232–236`). The Tile tool options
   (`index.html:253–275`) have no upload, pixel or crop entry, although square own images appear in
   the tile palette (`stamps.js:150,180`).

## 3. Inventory

### 3.1 Creation surfaces (current own-asset creation, not in-place editing)

| Surface | Input | Output | Evidence |
|---|---|---|---|
| Upload dialog | PNG/JPEG/WebP file, no SVG/URL | New PNG ≤2048 px per side. Crop, scale and optional colour key are baked in. Smoothing is off only when style = `pixel`. | `asset-dialogs.js:154,241–250,330–334,357–375,395–397` |
| Pixel editor | Blank square canvas, 16–256 px | New square PNG. Local 40-step undo, separate from the editor history | `asset-dialogs.js:12–13,478–488,589,600–608` |
| Sheet crop dialog | An existing catalogue or own image | **No new asset.** A `crop` on the placed stamp, plus a session size per crop key | `ui.js:1018–1056,1107–1112,1132–1139` |
| Image brush | A selected stamp (optionally its crop) or tile | Pixels rasterized into a raster layer. No asset reference survives (FV16 C6) | `ui.js:492–493`; `app.js:1997–2006`; `brush.js:140–146` |
| Tile as symbol | The selected tile asset | Stamp tool set to the same asset at grid size | `ui.js:1266–1269` |
| Management list | The current document's `assets` | Choose, or remove (blocked while referenced) | `ui.js:415–445`; `app.js:1282–1296` |

There is no copy, paste or duplicate action for items or assets. A search for
`duplicat|paste|clipboard|Kopie` under `mapmaker/js` found only a library delete text
(`library.js:270`).

### 3.2 Asset representation through each layer

| Layer | Fields | Evidence |
|---|---|---|
| Runtime entry | `{id,label,width,height,style,perspective,source,license,bytes}`. `bytes` is the immutable PNG. | `document.js:389–399,568–570` |
| Palette registry entry | Image bitmap + `w/h`, `pixelArt = style==="pixel"`, `tile = w===h`, plus label/source/licence/search. **First registration wins** (`:154,165`). | `stamps.js:152–175` |
| File / ZIP / library / Atlas | `png` data URL plus the 8 metadata fields. Draft: `pngBytes`. Portable ZIP keeps only referenced assets. | `document.js:669–677,702`; `app.js:1956` |
| Server normalized | The same fields, `png` stored byte-for-byte. **Unknown keys are dropped.** | `mapmaker_document.py:138–143` |
| Stamp item | `asset`, optional `crop` (integers, inside the source dimensions) | `document.js:473–489`; `mapmaker_document.py:256–264` |
| Place label | `symbol:{asset,size}` | `document.js:523–530`; `mapmaker_document.py:292–295` |
| Tile layer | `grid.size`, `palette[assetId]`, `cells[col,row,idx]` (see FV05 §3.5) | `document.js:434–461,641–656` |
| Catalogue (contrast) | `kenney:/kma:/color:` ids, manifest `sheet`, `grid` 1–128, `tiles`, `hidden`. `sha256`/`originalPath` appear in the credits catalogue. | `stamps.js:11,212–236`; `document.js:89`; `tools/mapmaker_catalog.py:14–27` |

A user package cannot enter the catalogue namespace. Both validators accept only `custom:<64 hex>` for
own content (`document.js:45,89`; `mapmaker_document.py:181–186`).

### 3.3 Reference consumers of an own-asset id

| Consumer | Counted as a reference? | Evidence |
|---|---|---|
| Stamp `asset` (and its `crop`) | yes | `document.js:61`; crop bounds `document.js:469`, `mapmaker_document.py:263` |
| Place symbol `symbol.asset` | yes | `document.js:62`; credits `credits.js:22` |
| Tile cells / palette | yes | `document.js:64–65`; `render.js:196–203` |
| Image-brush pixels | **no** | `brush.js:140–146`; `credits.js:33–37`; FV16 C6 |
| Removal guard | uses `referencedAssetIds` | `app.js:1286`; `ui.js:433–435` |
| Own-image credits | referenced only, read from the document (not the registry) | `credits.js:8–16,44` |
| Tool state cleanup on document change | `assetAvailable`/`sanitizeAssetChoices` | `app.js:1208–1229` |
| Object list, eraser, selection, Undo, landmass tile output | see FV05 §3.6. These treat the id as an opaque string. | FV05 report §3.6 |

**Edit impact (fact, not a design):**
- A pixel edit yields a new id. Every row above that should follow the edit would have to be rewritten.
- A dimension change would make existing `crop` values fail both validators (`document.js:469`;
  `mapmaker_document.py:263`).
- A change from square to non-square removes the tile flag (`stamps.js:171`). The tile cell would still be
  accepted and stretched, because neither validator checks squareness (FV05 §3.5).

### 3.4 Storage, export and publication consumers

| # | Consumer | Asset behaviour | Evidence |
|---|---|---|---|
| S1 | Autosave draft (IndexedDB) | Binary bytes. Key per scope: `user:<id>` or guest. Re-validated on restore. | `storage.js:5–6,19–21,45–55`; `library.js:66–67,142`; `app.js:154–155,1864` |
| S2 | File save / open | Data URLs, all assets. File ≤50 MiB is checked before reading. | `app.js:1890,1908,1916–1917` |
| S3 | Portable ZIP | `referencedOnly: true` plus `CREDITS.txt`. Brushed-only own images are dropped (FV16 C6/C13). | `app.js:1956–1963` |
| S4 | PNG export | Client render plus an iTXt credits chunk. Max 64 Mi pixels. | `snapshot.js:10,62–77` |
| S5 | Personal library | All assets. Client 50 MiB check. Server checks Content-Length before JSON parse, normalizes, then stores the normalized JSON. | `library.js:212–215,245–247`; `endpoints/mapmaker.py:82–86,154–160` |
| S6 | Library thumbnails | One shared palette across projects; render ≤256 px | `thumbnails.js:36`; `snapshot.js:106–139` |
| S7 | Atlas attach | Copies the owner's library document into the world (**a snapshot copy**). PNG and credits come from the caller. | `atlas.py:188–193`; `atlas_domain.py:99–107` |
| S8 | Atlas editor save | `serialize(doc,'file')`, all assets, size must stay the same | `atlas-bridge.js:37–39`; `atlas.py:224–228` |
| S9 | Atlas backup / restore / publication | Full bundles incl. own-image PNGs (FV16 C21–C24) | `atlas.py:265–342` |
| S10 | Table snapshot | Browser-rendered PNG. The table never sees asset ids. Visible credits are capped at 600 characters. | `snapshot.js:50–55,101–139`; `play-map-library.js:172`; FV16 C15/C16 |

### 3.5 Budgets and order of checks (limits before decoding)

| Stage | Check, in order | Evidence |
|---|---|---|
| Upload input | 1. File ≤32 MiB<br>2. MIME `png/jpeg/webp` and no `.svg(z)` name<br>3. **Header-only dimensions** from ≤256 KiB (PNG IHDR, JPEG SOF, WebP VP8/VP8L/VP8X; animated WebP refused)<br>4. ≤8192 px per side and ≤16 M px<br>5. Then `createImageBitmap`, with the bitmap size checked again | `asset-dialogs.js:8–11,15–75,241–260` |
| Upload output | ≤2048 px per side (`targetSize`) | `asset-dialogs.js:330–334` |
| Before storing | count+1 ≤32, side ≤2048, ≤4 MiB, total ≤12 MiB, ≤8 M px total; history `canFit(bytes+512)` | `app.js:1236–1245,1261–1263` |
| Client validator | 1. Data-URL length ≤4 MiB **before base64 decode**<br>2. Declared dimensions and the pixel sum<br>3. PNG header dimensions must equal the declared ones<br>4. id must equal the hash<br>Decoding happens later, in `registerCustomAssets`, with a size check. | `document.js:345–362,365–401`; `stamps.js:152–164` |
| Server validator | 1. Data-URL length cap<br>2. Declared dimensions and the pixel sum<br>3. b64 decode, then the byte caps and the hash<br>4. PIL header size and frame count<br>5. `verify()`, then `load()` | `mapmaker_document.py:41,102–137` |
| Project | 50 MiB (client file and library; server request and normalized output) | `document.js:10`; `endpoints/mapmaker.py:83`; `mapmaker_document.py:24,302` |
| Atlas map | ≤16 MiB **encoded bundle** (document + composed PNG + credits); backup 64 MiB | `atlas_domain.py:13–16,85,106` |
| Undo | 64 MiB history budget | `history.js:6,37` |
| Tile model | ≤256 palette entries per layer, ≤65 536 tiles per map, grid 8–256 | `document.js:16–18`; `mapmaker_document.py:25–26,225–243` |

**Budget interaction (arithmetic from the cited constants):** own images at their 12 MiB cap are about
16 MiB as base64 data URLs alone (4/3 × 12 MiB). That already matches the Atlas map bundle cap before
the document and composed PNG are added. The library allows 50 MiB. Such a document is refused with a
413 at Atlas attach or save (`atlas_domain.py:106`). The refusal is explicit, not silent. Not run.

### 3.6 Cache, isolation and read permission (controls as they exist)

- **Client, rendering/tool layer.** This is not an authorization boundary and is not claimed as one.
  - The page-wide palette keeps own images by content id across documents (`stamps.js:5–6,152–175`).
  - Validation resolves `custom:` ids only against the document's own list (`document.js:327–337`). A
    foreign id is rejected (`tests/test_review_maps_browser.py:241,251`).
  - Tools accept only own ids that are embedded in the current document (`app.js:1208–1229`).
  - The palette lists only the current document's images (`stamps.js:176–181`).
  - The registry has **no eviction path**. The only writers are `stamps.set` at `stamps.js:167,197,280`.
- **Server.**
  - Own ids resolve only against the document's own list (`mapmaker_document.py:181–186`).
  - Library reads and writes are filtered by `owner_id` and return 404 for others
    (`endpoints/mapmaker.py:75–78,121–137`).
  - Atlas attach requires the actor to own the source project (`atlas.py:190–191`).
  - Atlas roles are owner/editor/reader (FV16 report).
  - Atlas storage keys and quota are under the world owner (`atlas.py:63,110`), including content saved by
    editors. This is a fact; whether it is wanted is a question.
- **Drafts.** IndexedDB records are keyed per account scope or guest (`storage.js:19–21`;
  `library.js:66–67`). All guests on one browser profile share the guest key.

### 3.7 Tests read (none executed, no pass claimed)

- `tests/test_review_maps_browser.py`:
  - `:62` SHA-256 parity
  - `:81–170` pixel image through file, ZIP, draft and filters
  - `:173–220` upload crop/colour key/rejections
  - `:223–256` client/server limit parity and foreign-id isolation
  - `:259–288` snapshot credits
  - `:518–541` crop comparison on a synthetic alpha map. It only opens and cancels the dialog on the default stamp.
- `tests/test_review_maps_upload_bounds.py:47,76,87,115`: header bounds before the decoder, real formats,
  and stale/out-of-order decode handling.
- `tests/test_mapmaker_browser.py`:
  - `:1538–1590` catalogue colour-sheet crop through file and ZIP
  - `:1593–1615` crop validation
  - `:1618–1660` edge crops for every catalogued asset; the whole sheet stays available
- `tests/test_c27_mapmaker_browser.py:174` session size per asset and crop. `tests/test_review_map_palette.py:5`
  checks the dialog palette. `tests/test_feedback_b06_browser.py:51,82` covers the image brush.
- Server: `tests/test_review_maps_server.py` (see the FV16 list) and `tests/test_mapmaker_tiles_server.py:29–64`
  (see the FV05 list).
- **Coverage not located:**
  - a stored `crop` on a `custom:` asset
  - an own image in a tile layer through library or Atlas
  - the same bytes with different metadata across documents in one tab
  - the Atlas 16 MiB refusal with own images
  - a tile-tool entry to own-image creation
  - editing or revising an existing asset (there is nothing to test yet)
- Fixtures are synthetic canvases or PIL images drawn in code. That fits the no-artwork rule.

## 4. Dependencies

- **FV05** (`depends_on`, `.json:356–359`): the tile cell model, the `len%3` invariant, the server dropping
  unknown tile fields and the `version===1` gate (FV05 §5, High rows). Package grid metadata and any
  cell-level reference meet the same constraints. The two validators must change in lockstep
  (`mapmaker_document.py:3`).
- **FV04** (delivered): layer targeting around tile and stamp writes (FV05 §4).
- **FV16**: rights confirmation, AI label, provenance through brush, Atlas and table (FV16 risks). FV10 metadata
  edits must not invent declarations. A public release goes through FV16.
- **FV11**: catalogue and personal sets, kept distinct from per-map own images. **FV13**: world/campaign sharing
  depends on FV10 (`.json:429–433`). **FV18**: verification of every consumer in §3.3–3.4.

## 5. Risks (severity-rated)

| Sev. | Risk | Basis |
|---|---|---|
| **High** | **Edit vs. content-addressed identity.** Any pixel edit changes the id, so stamps, crops, place symbols and tile palettes either keep the old image or must all be rewritten. A dimension change breaks stored crops in both validators. Choosing silently would break acceptance 3. A decision is required (register `.json:361`). | §3.3; `document.js:48–50,469`; `mapmaker_document.py:125,263` |
| **High** | **Silent loss of new asset or package fields on the server.** `custom_assets` re-emits only 8 fixed fields, and the tile layer keeps only `grid.size/palette/cells`. A client-only package, grid or revision field survives file and draft but is lost on library, Atlas save, copy and restore. | `mapmaker_document.py:138–143,244`; FV05 §5 |
| **High** | **No representation for a user tileset.** Tile cells cannot carry a crop, and own images are capped at 32 per map. A tileset would have to become ≤32 separate own images, or the format would have to change. Either path involves format decisions under the v1 gate. | `document.js:30,434–461`; `render.js:203`; FV05 §3.5 |
| Medium | **Stale session metadata alters pixels.** The registry's first registration fixes `pixelArt` (from `style`), which controls image smoothing in the editor, PNG, thumbnails and the table/Atlas render. The same bytes registered earlier with another style render differently. Any future metadata edit would also not reach the registry. | `stamps.js:154,165,171,305`; `render.js:202` (unobserved) |
| Medium | **Budget mismatch** between own images (12 MiB), the library (50 MiB) and an Atlas map (16 MiB encoded). A package workflow could make the Atlas step fail predictably. | §3.5 |
| Medium | **Acceptance 1 is unmet for tiles.** Creation buttons exist only in the Stamp options. The pixel editor makes squares only, and a non-square upload never becomes a tile. | `index.html:212,232–236,253–275`; `asset-dialogs.js:12`; `stamps.js:171` |
| Medium | **Upload is destructive.** The original and the out-of-crop pixels are discarded, so a later "re-crop" of an upload cannot recover them. | `asset-dialogs.js:357–375,395` |
| Medium | **Brush-rasterized own images** carry no reference, so an edit or revision cannot reach them, and they can be removed or exported without credit (FV16 C6). | `brush.js:140–146`; `document.js:56–68` |
| Medium | **Duplicate reuse ignores new metadata**, and there is no metadata edit (FV16 C2). Label and licence stay as first created. | `app.js:1254–1260` |
| Medium | **Atlas maps are copies.** Library edits never propagate to them, so revision semantics must define library-vs-Atlas divergence explicitly. | `atlas.py:188–193,224–228` |
| Low | The registry grows for the page lifetime across projects (editor, thumbnails, table library, Atlas author). Not measured. | `stamps.js:167,197,280`; `thumbnails.js:36`; `play-map-library.js:172` |
| Low | Own images have no persisted grid/sheet metadata, and the crop raster step is transient. | `stamps.js:167–173`; `ui.js:1216` |
| Low | `sheetAlpha`/`sheetDefaultCrop` read full-size pixel data (≤4096²; own images ≤2048²). A future large package sheet needs its own preflight. | `ui.js:1155–1165,1188–1204` |
| Low | The working-tree line numbers include uncommitted candidates, so they may shift after integration. | git status snapshot |

## 6. Assumptions

- The deployed source matches `010a867ce` plus the frozen candidates. This was not verified, by design.
- No runtime behaviour was observed. The browser behaviour of `createImageBitmap` and of smoothing is
  inferred from the source.
- The tile palette lists only square own images (`stamps.js:180`). Import paths can still reference a
  rectangular image in a tile layer (FV05 §3.5).

## 7. Unknown runtime checks (Codex-owned, read-only, none run here)

1. An Atlas attach/save with own images near 12 MiB: confirm the 413 and record the actual encoded size.
2. One tab, two projects with identical own-image bytes but different `style`: compare the export
   smoothing (Medium risk, stale metadata).
3. Palette memory after scrolling a large library thumbnail list.
4. Production inventory, which needs owner-granted read access: how many stored library and Atlas documents
   use own images, a `crop` on `custom:` assets, own images in tile layers, or counts near 32 assets or 12 MiB.
5. Whether the live image exposes the same Stamp-only entry points (`index.html:232–236`).

## 8. Open questions (owner / Apply, not decided here)

1. **Package contract:** accepted inputs, the meaning of the grid metadata (cell size, margin, spacing,
   offset), whether a package becomes separate own images or a sheet with cell references, and the error
   vocabulary.
2. **Edit/revision behaviour:** after a pixel edit, do existing references keep the old image (fork),
   follow the new one (replace), or does the user choose? Is a metadata-only edit (id unchanged) wanted?
   How are crops that fall out of bounds treated?
3. Must Atlas copies or table snapshots ever follow a library edit, or do they stay independent copies?
4. Are the 32-asset, 12 MiB and 16 MiB-Atlas budgets kept for packages, or does a package have its own budget?
5. Which tools need direct access to creation and editing (Tile tool, place symbol picker)?

## 9. Next step: minimum bounded Apply

Write `docs/DADM_APPLY_FV10_OWN_ASSETS_PACKAGES_<date>.md`. It is a design only. Scope: own images in the
Mapmaker document, file, ZIP, draft, library, Atlas and table snapshot. It excludes the catalogue (FV11),
public release and provenance fields (FV16), and the table grid (FV05 §3.7). It must:

- (a) record the owner's answers to questions 1–2 before choosing a format, a version strategy or a revision
  architecture
- (b) define the package and grid metadata contract and its error states, ordered so that all budgets
  (§3.5) run before any decode, with server/client parity
- (c) define edit semantics under content-addressed ids for every reference consumer (§3.3), including
  crops, tiles, brush rasters and Undo within 64 MiB
- (d) define the entry points, including the Tile tool
- (e) give a consumer acceptance matrix for S1–S10 under both validators, where legacy v1 documents
  normalize unchanged (`test_review_maps_server.py:59–68`; `test_mapmaker_library.py:91`)
- (f) state the isolation acceptance: foreign documents cannot resolve registry images, and the server
  checks stay authoritative
- (g) coordinate any format change with the FV05 Apply

Acceptance fixtures stay synthetic and drawn in code.
