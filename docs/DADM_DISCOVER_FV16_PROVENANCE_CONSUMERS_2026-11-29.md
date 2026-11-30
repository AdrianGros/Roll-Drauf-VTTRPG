# FV16 provenance consumer trace (independent Claude Discover)

Status: **Discover, source-only. Nothing was executed**: no tests, commands, git, network,
production, database, credentials, archives, artwork or image tools. No source, test, tool,
config or register file was changed. The only file written is this report. Not tested.
Worker: `/home/admin/projects/roll-drauf-vtt-fv05-discovery-20261129` at `010a867ce`. FV05
artifacts in this worktree were not touched. Retention: permanent.

## Input summary

- Task FV16, phase Discover. Read `AGENTS.md`, `CLAUDE.md`,
  `dadm/framework/runtime/cards/discover-card.md`, the FV16 register entry and owner decisions
  (`docs/plans/VTT_NEXT_FULL_VERSION_2026-11-23.json:504–527,1224–1255`; `.md:308–323`), the
  content-source note (`docs/DADM_DISCOVER_FV16_CONTENT_SOURCES_2026-11-24.md`) and Codex's
  preliminary findings (`docs/DADM_DISCOVER_FV16_IMAGE_PUBLICATION_2026-11-29.md`). The
  preliminary findings were checked as claims. They are not an approved design.
- Owner decisions in force:
  - Users may publish AI images, but an AI label is required, together with the existing
    rights confirmation.
  - Our development does not generate artwork and does not use Ducky's art generatively.
  - Ducky's originals are restricted to their source and are not automatically public. Anne's
    QR credit is not the uploader's credit.
  - Unavailable rules content is deferred.
  - Do not invent rights, official translations, a marketplace or an anonymous public scope.
- Register acceptance (`…json:516`): "Keep source/license information **and rights
  confirmation** through private editing and export."

## Current-state summary

1. **No AI-origin declaration exists anywhere.** Searches across `vtt/` for
   `ai_generated|aiGenerated|KI-generiert|KI-Bild|generated_by|ai label|C2PA|DigitalSourceType`
   found nothing. The only AI wording is statements about the reviewed catalogue
   (`vtt/static/mapmaker/ATTRIBUTIONS.md:28` "Keine KI-Bilder oder KI-Upscaling";
   per-pack text in `vtt/static/mapmaker/credits.html:18–22`) and a code comment
   (`asset-dialogs.js:4` "No AI cut-out").
2. **The rights confirmation is not persisted anywhere.** The upload checkbox
   (`vtt/static/mapmaker/js/asset-dialogs.js:183–185`) is reset when the dialog opens
   (`:206`). It is only checked at commit (`:390`). It is not part of `meta` (`:116–117,392`)
   or the `addCustomAsset` call (`:397`). `addCustomAsset` has no parameter for it
   (`app.js:1246`). Neither validator nor the serializer has a field for it
   (`document.js:389–399,671–677`; `mapmaker_document.py:138–143`).
3. **The pixel editor has no rights confirmation and pre-fills a provenance claim.**
   Defaults are source "Eigene Pixelgrafik (Kartenwerkstatt)" and licence "Eigene Arbeit"
   (`asset-dialogs.js:446`). The commit path has no confirmation step (`:600–608`). The editor
   can only start from a blank canvas (`:478–488`) and has no import, so the "manual" claim
   holds as far as the code goes, but the text can be edited freely.
4. Own-image metadata is limited to a fixed set: `label, style, perspective, source, license`
   plus `id/width/height/png`. Both validators drop unknown keys silently; they do not reject
   them (`document.js:389–399`; `mapmaker_document.py:138–143`).
5. Source and licence are free text written by the caller. Nothing verifies them.

## Consumer trace (writer → reader), with provenance loss points

| # | Consumer | Evidence | What survives | Loss / reliance |
|---|---|---|---|---|
| C1 | Upload dialog | `asset-dialogs.js:235–272,336–385,387–406` | label, style, perspective, source, licence | The file is decoded (`:250`) and redrawn onto a canvas, then re-encoded as PNG (`:358–364,395`). Everything embedded in the original file (EXIF/XMP/text chunks or any origin data) is discarded. Source defaults to the **file name** (`:265`), which is a guess, not a declaration. The rights checkbox is discarded (state item 2). |
| C2 | Duplicate content reuse | `app.js:1249–1255` | the first entry's metadata | Identical bytes return the existing entry. The new dialog's metadata is ignored silently, with only a generic toast. There is **no later way to edit metadata** for own images: no code assigns `.source/.license/.label` (search over `mapmaker/js`). |
| C3 | Pixel editor | `asset-dialogs.js:446,600–608` | same five fields | Pre-filled "Eigene Arbeit"; no confirmation (state item 3). |
| C4 | Palette registry, tooltips, search | `stamps.js:152–175`; `ui.js:990` | — | The registry is shared across documents and keyed by content ID. `registerCustomAssets` skips an ID it already holds (`stamps.js:154,165`). Label, source, licence and search text can therefore **come from an earlier document in the same session**. The tooltip shows only `label · packName` (`ui.js:990`), never source, licence or origin. |
| C5 | Own-image management list | `ui.js:398–424` | label, size, style, licence (`:411–412`) | Reads the current document (correct), but does not show source. Removal is blocked only for referenced IDs (`:416–418`; `app.js:1281`). |
| C6 | Brush rasterization | `app.js:1992–2003`; `ui.js:475–476`; `brush.js:140–146,305–306` | — | An own image (`custom:` ID) can be chosen as an image brush. The stroke paints its pixels into a raster layer. Raster pixels carry **no asset reference**: `referencedAssetIds` counts only items, symbols and tiles (`document.js:56–68`). So: the image can then be removed (`app.js:1281`), the portable export drops it (`document.js:670–671`), and `customAssetCredits` leaves it out (`credits.js:9–10`). The raster branch of `creditsForDocument` lists only catalogue packs (`credits.js:36–37`; `CUSTOM_PACK` is never pushed into `packs`, `stamps.js:9,258,283`). **An own image painted with the brush leaves the map with no own-image credit at all.** |
| C7 | Client normalize / materialize | `document.js:249–325,365–401,550–571` | five fields; legacy defaults | Legacy input normalizes to label "Eigenes Bild", style `other`, perspective `top`, source and licence `""` (`:391–397`). No author or uploader identity exists in `meta` (`:263–270`). |
| C8 | Server normalize | `mapmaker_document.py:102–144,147–168,299–303` | the same five fields with the same defaults | The own-image PNG data URL is stored **byte-for-byte** (`:139`). A crafted file can therefore carry arbitrary PNG text chunks. Only the browser upload path re-encodes (C1). |
| C9 | Serialize (file, binary draft, library) | `document.js:669–704`; `app.js:1859,1885`; `library.js:212–215` | five fields | `meta.modified` is rewritten on every save (`:678`). The draft is validated again when restored (`app.js:154`). |
| C10 | File open / import | `app.js:1900–1926`; `ui.js:739` | whatever the file states | The file is untrusted, and its asset statements are adopted as they are. Credits still attribute them to "Kartenautorin bzw. Kartenautor" (`credits.js:15`). There is **no distinction between creator, uploader and importer** (compare the Anne QR rule). |
| C11 | Credits text | `credits.js:18–46` | catalogue pack credits + own-image rows | Own-image rows are **appended last** (`:44`). The prefixes "Quelle:"/"Lizenz:" and the header are hard-coded German, not run through `VTTUi` (`:12–15`). |
| C12 | Composed PNG (header metadata) | `credits.js:57–70`; `snapshot.js:62–77` | full credits as an iTXt `Credits` chunk | This is header metadata only and is not visible in the image. |
| C13 | Portable ZIP | `app.js:1946–1962` | referenced assets + `CREDITS.txt` (body text) | Inherits C6 (brushed own images are dropped). |
| C14 | Library ↔ editor | `library.js:212–215,245–247`; server validator C8 | five fields | No rights or origin field. |
| C15 | **Table snapshot (DM, session path)** | `snapshot.js:50–55,132`; `play-map-library.js:212`; `vtt/play/map_library.py:38,71,80–81,210–212` | PNG bytes stored as uploaded (`upload_security.py:156,183`), so the iTXt header survives | The visible description gets `creditSummary` only. It drops paragraphs 0–2, joins the rest and **cuts it to 600 characters** (`snapshot.js:54`). The server rejects anything longer than 600 (`map_library.py:38,71`). The full raster catalogue credit text is over 20,000 characters (`tests/test_feedback_b06_atlas_credits.py:15`). Whenever a raster layer exists, own-image rows, which come last, are therefore effectively **cut off the visible table description**. The credits field is optional (`:71`). The thumbnail is a newly generated JPEG (`:195`). |
| C16 | **Table snapshot (campaign path)** | `play-map-library.js:282–300` | generic asset upload + description written by the client | Credits go only into a client-composed `description`. The general upload stores no provenance (C17). |
| C17 | **Generic campaign asset upload** | `vtt/endpoints/assets.py:315–341,422–436` | none | Map, handout and image uploads need editor rights; token art can be uploaded by any member (`:320–341`). There is **no rights, source, licence or origin field at all**. `Asset.is_public` is the handout reveal switch (`assets.py:53–70`). `Campaign.is_public()` means "not deleted" (`models/campaign.py:55–57`). **Neither means internet-public.** |
| C18 | Atlas attach (author) | `atlas-author.js:68–71`; `atlas.py:187–197` | server-loaded document; caller PNG and caller credits | The document comes from the server-owned project (`:190–193`). **The PNG and credits are both caller-supplied** (`:193`). The server never checks that the PNG pixels match the document. |
| C19 | Atlas editor save | `atlas-bridge.js:37–39`; `atlas.py:223–230` | the same | The owner or **any editor** (`atlas.py:79–85,93–100`) can store arbitrary credits. Credits may be empty (`atlas_domain.py:30–34,101`). |
| C20 | Atlas bundle / PNG | `atlas_domain.py:84–107` | PNG re-encoded with a new `Credits` text chunk from the caller string | The browser's iTXt chunk is **replaced** by the re-encode (`:93–94`). The header then holds whatever the caller sent. Limit: 200,000 characters (`:16`). |
| C21 | Atlas publish (owner) | `atlas.py:244–251`; `atlas-author.js:78–79` | projection + PNGs | `confirm_visible_pixels` is a visibility consent. It is not a rights or origin statement. Per-map credits come from stored bundles (`atlas.py:127–130`). |
| C22 | Atlas reader (visible label) | `atlas_domain.py:109–121`; `atlas-reader.js:15,26`; `atlas.py:253–262` | `<pre class="atlas-credits">` with the full caller text (body); PNG header copy | Visible to world members only. Own-image rows sit at the end of a possibly very long block. |
| C23 | Atlas backup | `atlas.py:264–274` | full bundles, including own-image PNGs and metadata, plus the publication | Owner or editor (`write=True`). |
| C24 | **Atlas restore = second publication entry** | `atlas.py:284–303,305–342` | caller projection, credits, PNGs | An owner with the revision header can overwrite a world. The restore **installs a publication** that existing readers see immediately, **without `confirm_visible_pixels`** (`:339–341`). This is intentional and tested (`tests/test_atlas.py:167–175`). A new world restores with no members (`test_atlas.py:101`). |

Header vs body vs visible label (kept distinct):

- **PNG header text chunk**: composed PNG (C12), table session PNG (C15, the client header
  survives), Atlas PNG (C20, the server rewrites it with caller text).
- **Accompanying body text**: `CREDITS.txt` (C13), the `.rdmap.json` asset fields (C9), Atlas
  `bundle.credits` (C19).
- **Visible in-platform labels**: the table map description (C15/C16, ≤600 characters), the
  Atlas reader credits block (C22), the editor's own-image list (C5), and the palette tooltip
  (C4, which shows no provenance).

## Limits and ownership guards (verified)

- **Own images:** 32 per map, 4 MiB each, 12 MiB total, 2048 px per side, 8 million pixels
  (`document.js:30–37`; `mapmaker_document.py:30–35`). Upload input before processing:
  32 MiB, 8192 px per side, 16 million pixels (`asset-dialogs.js:8–10`).
- **Text limits:** label 80, source 200, licence 120 characters.
- **Credits limits:** Atlas 200,000 characters, Atlas map 16 MiB, backup 64 MiB
  (`atlas_domain.py:14–16`); table 600 characters (`map_library.py:38`).
- **Library:** owner only; another account gets 404 (`tests/test_review_maps_server.py:191–193`).
- **Table snapshot:** DM context and operator role required; ownership alone does not lift
  Player mode (`map_library.py:130–133,140`).
- **Atlas:** owner/editor/reader roles; publishing requires the owner (`atlas.py:71–85,246`).
  The reader PNG requires membership and the current publication version (`:258–262`).
- **Asset IDs:** SHA-256 of the PNG bytes on both sides (`document.js:48–50`;
  `mapmaker_document.py:125–127`). A metadata change must not change an ID.

## Corrections and additions to the preliminary report

1. **Correct:** the rights checkbox is UI-only and not stored (`asset-dialogs.js:183–185,390,397`).
   **Missing:** the pixel editor has **no** confirmation and pre-fills "Eigene Arbeit"
   (`:446`). "Uses the same metadata contract" is true for the fields but not for the
   confirmation.
2. **Correct:** duplicates return early (`app.js:1250–1255`). **Missing:** no edit path for
   own-image metadata exists at all. The session palette also keeps stale metadata by content
   ID (`stamps.js:154`).
3. **Incomplete:** "References include stamps, place symbols and tile palettes/cells." The
   **image brush is a consumer that is not counted as a reference** (C6). The comment in
   `credits.js:33–35` covers catalogue sources only, not own images.
4. **Line drift:** "`credits.js:56`" is a blank line. `embedCredits` is at `credits.js:57–70`.
   The export range is `app.js:1928–1962`.
5. **Imprecise:** Atlas attach "retaining its … composed PNG and credits". Both the PNG and
   the credits are caller-supplied at attach (`atlas.py:193`), and the PNG is never checked
   against the document. The browser header chunk does not survive; the server rewrites it
   (`atlas_domain.py:93–94`). Empty credits are accepted (`:101`).
6. **Incomplete:** publication "requires … `confirm_visible_pixels is True`". **Restore is a
   second publication entry without it** (`atlas.py:339–341`; `tests/test_atlas.py:167–175`).
7. **Omitted entries:** the table snapshot (C15/C16) with its 600-character visible
   truncation, and the generic campaign asset upload (C17) with no provenance fields. The
   preliminary report traced only Mapmaker and Atlas.
8. **Omitted:** the upload re-encode discards any origin metadata embedded in the original
   file (C1). The source field defaults to the file name (`asset-dialogs.js:265`).
9. **Terminology risk not flagged:** `Asset.is_public` and `Campaign.is_public()` are not
   public-access scopes (C17).
10. Confirmed without change: the validators and limits, IDs derived from bytes, the
    serializer fields, the catalogue no-AI statements, the reader projection and membership
    checks, and the tests cited at `test_review_maps_server.py:59–88,176–207`.

## Relevant tests and fixtures (inventory only; none run)

- `tests/test_review_maps_server.py:59–68` keeps legacy documents in their exact form. Any
  new optional field must preserve this.
- `:70–88` covers bounds and legacy defaults. `:105–123` covers rejection cases. `:176–193`
  covers the library round trip and foreign 404. `:196–207` covers the Atlas bundle.
- `tests/test_review_maps_browser.py`:
  - `:81–170` pixel image through file, ZIP, `CREDITS.txt`, draft and removal guard.
  - `:173–220` upload: the rights checkbox blocks commit (`:195–198`) but persistence is never
    asserted.
  - `:223–256` client and server limit parity.
  - `:259–288` credits: asserts only the **full** `creditsForDocument`, on a map with **no
    raster layer**. The 600-character `snapshot.credits` truncation is not covered.
- `tests/test_feedback_b06_atlas_credits.py:12–20`: the full catalogue credits are over
  20,000 characters and fit an Atlas bundle and PNG header.
- `tests/test_atlas.py`:
  - `:28,110,119,158` attach uses credits `'Kenney CC0'` or `''`, so empty credits are an
    accepted state today.
  - `:39–61` immutable reader projection and membership.
  - `:92–105` backup/restore without grants.
  - `:129–141` foreign access denied.
  - `:167–175` restore installs a modified publication without consent.
- `tests/test_c04_map_library.py`:
  - `:48–53` credits form fixture.
  - `:62–77` the description contains credits; `is_public` is False.
  - `:93–99` Player-mode refusal.
  - `:119–131` field rejections. No case covers credits over 600 characters or own-image
    rows.
- `tests/test_mapmaker_browser.py:1460–1482` covers the credits page.
  `tests/test_mapmaker_static.py:102–142` covers catalogue licence evidence.
- **Fixtures are synthetic and drawn in code** (PIL/canvas solid colours or noise). That
  meets the no-artwork rule; later acceptance should keep this pattern.
- **Missing coverage:**
  - persistence of the rights confirmation
  - any AI declaration
  - credits for an own image used as an image brush
  - a duplicate upload with different metadata
  - stale palette metadata across documents
  - restore and editor-save paths carrying labels
  - generic campaign uploads

## Risks (severity-rated)

- **High:** rights confirmation is not persisted, and the pixel path has none. The register
  acceptance (`…json:516`) cannot be met on the current contract, and an AI label "with the
  existing rights confirmation" has nothing to attach to.
- **High:** an own image painted through the image brush loses all own-image credit and can be
  removed or dropped from exports (C6). Any required label could be bypassed silently.
- **High:** visible table label truncation (C15). On maps with raster layers, own-image
  statements do not reach the visible description.
- **Medium:** every stored or visible credit on the Atlas and table paths is a string sent by
  the caller (C15, C18–C20, C24). Credits may be empty, and the PNG is not tied to the
  document. Enforcing a required label only in the client would not hold.
- **Medium:** restore publishes without visibility consent (C24). This is intended and tested,
  so any label requirement must cover this path explicitly instead of assuming publish is the
  only entry.
- **Medium:** duplicate reuse with no edit path (C2), plus stale session metadata (C4).
- **Medium:** generic campaign uploads and token art (C17) carry no provenance. Whether these
  table surfaces count as "publication" under the AI policy is **not decided** in the
  sources.
- **Medium:** legacy and imported assets. Defaults of `""` must not be presented as "not AI"
  or as "rights confirmed". Imported statements are attributed to the current author (C10).
- **Low:** a file-name source guess (C1). Hard-coded German credit prefixes (C11). Header text
  chunks are lost on third-party hosts and in JPEG thumbnails. Tooltips show no provenance
  (C4).
- **Low:** `is_public` naming could be misread as a public scope (C17).

Assumptions: the deployed source matches `010a867ce` (not verified, by design). No runtime
behaviour was observed.

## Open questions (owner/Apply, not decided here)

1. Which in-platform surfaces count as "publication" for the AI label: the Atlas reader only,
   or also the table snapshot and generic campaign or token uploads?
2. How should existing own images with no declaration be shown (an explicit "unknown"
   state)? This must not invent a declaration.
3. How should duplicate content with conflicting declarations be handled, given that IDs must
   stay derived from bytes?
4. Must restore and editor saves re-state or re-validate labels, or may they carry stored
   values?
5. Does the label requirement apply to brush-rasterized own images, and how should that
   provenance be retained?

## Next step: smallest bounded Apply

Write `docs/DADM_APPLY_FV16_IMAGE_PROVENANCE_<date>.md`, a design only and limited to own
images in the Mapmaker, library and Atlas. It should define:

- (a) where a self-declared origin and the existing rights confirmation are captured: upload
  **and** pixel editor;
- (b) how both survive C7–C14 and C18–C24 under both validators, with legacy documents
  normalizing unchanged and an explicit unknown state;
- (c) duplicate and edit semantics with stable content IDs;
- (d) retention of brush-rasterized own-image provenance;
- (e) which server-side guard makes the visible label not depend only on caller credits at
  attach, save, publish and restore;
- (f) visible-label rules for the Atlas reader and, if the owner includes them, the table
  description within the 600-character limit, kept separate from header metadata.

Answer open question 1 with the owner before including C15–C17. Acceptance uses only
synthetic fixtures drawn in code; there is no generated art and no Ducky material. Catalogue
manifests, artist claims and the deferred rules content stay out of scope. FV16 is **not**
closed by this report.
