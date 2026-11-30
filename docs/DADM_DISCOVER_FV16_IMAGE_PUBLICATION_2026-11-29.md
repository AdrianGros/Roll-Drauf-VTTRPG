# FV16 image provenance and publication: source discovery

Status: bounded source discovery; no implementation or new permission grant. Input: full-version
FV16, the owner's 24 November AI-label/rights-confirmation decision, rules-content deferral,
and prohibition on generated artwork or generative use of Ducky's originals. Source010a867ce
(the separate FV03 await changes shared navigation only). Retention: permanent.

## Current state and inventory

Own images live inside a private map project. Upload accepts bounded PNG/JPEG/WebP, performs
ordinary crop/scale/colour-key processing locally and embeds a finished PNG. The UI requires
`ownUploadRights` before commit (`asset-dialogs.js:182–185,387–400`). This checkbox states that
the uploader may use the image in their maps. It is a user statement, not verification of
copyright or a grant to generate art. It is not currently passed to `addCustomAsset` or stored.

`app.js:1246–1275` identifies the PNG by its byte hash, reuses an identical existing image,
and validates/records label, dimensions, style, perspective, source and licence. There is no
declared AI-origin field in that contract. Duplicate bytes return the existing entry before
reading replacement metadata; any future provenance edit must account for this deliberately.
The pixel editor currently creates new manual drawings and uses the same metadata contract
(`asset-dialogs.js:600–608`). There is no image-generation capability to extend here.

Both validators enumerate the metadata fields they preserve: client
`document.js:364–400`, server `mapmaker_document.py:102–144`. Unknown proposed provenance fields
would be dropped today. The file format remains rd-mapmaker version1; adding a field without
updating every normalizer/serializer would lose it. IDs derive from PNG bytes and must remain
stable when only metadata changes. Existing bounds are32 assets,4MiB each,12MiB total,
2048px per side and8million pixels; this packet does not justify increasing them.

Client `document.js:669–703` serializes the same metadata. Ordinary project save keeps all
embedded own images; portable export keeps referenced images. References include stamps,
place symbols and tile palettes/cells (`document.js:56–67`). `credits.js:8–17` emits used own
image label/source/licence, but no AI declaration. `app.js:1930–1958`, `snapshot.js:67–76` and
`credits.js:56` carry composed-map credits into PNG metadata and ZIP CREDITS.txt. Raster
catalogue attribution deliberately preserves a broader source collection when individual
pixels cannot identify an asset (`credits.js:33–44`); it must not be replaced by guesses.

The private library uses the shared server document validator. Existing tests assert exact
legacy normalization, metadata bounds, private ownership and library/Atlas round trips
(`tests/test_review_maps_server.py:59–88,175–208`). These are useful invariants, not proof of
the new policy; no such policy tests have been run in this discovery.

Atlas copies a private library project into a world (`atlas.py:190–196`), retaining its
normalized document plus composed PNG and credits. Its bundle validator normalizes the
document and re-encodes the PNG with supplied Credits (`atlas_domain.py:89–107`). Supplied
credits are currently caller text; a later AI-label requirement cannot rely exclusively on
the browser sending an honest, nonempty credits string.

Atlas publication is a separately stored, immutable reader snapshot for authorized world
members, not an anonymous public asset catalogue. Owner permission, revision comparison and
`confirm_visible_pixels is True` are required (`atlas.py:244–251`). Publication returns only
reader-visible map/place projection and PNG images; the original editable document is not
exposed there. The projection includes per-map dimensions/credits through its map-info input
(`atlas_domain.py:109–120`). Reader PNG access still checks world membership and publication
version (`atlas.py:253–262`). Existing visibility consent is not a recorded upload-rights
statement. Neither consent nor labelling grants rights to an original artwork.

The shipped credits page's no-AI statement describes the reviewed catalogue. Any explanatory
wording for user-uploaded declarations must distinguish that collection from user images
without changing artist manifests, claims or licence permissions. Ducky discovery preserves
50 unique originals in the protected archive with creator/uploader distinctions (including
Anne's QR credit); no unrestricted publication licence was inferred. See the existing
[Ducky discovery](DADM_DISCOVER_DUCKY_ASSETS_2026-11-24.md). This pass neither opens nor processes
those files. Unavailable rules additions remain explicitly owner-deferred.

## Dependencies, risks and open evidence

- Medium: a UI-only AI flag would be lost on client/server normalization, save/reload,
  private library, Atlas editing or export. Inventory every reader/writer before Apply.
- Medium: browser-supplied credits alone cannot enforce an in-platform declaration label.
  Publication/reader rendering, backup/restore and composed PNG metadata must be traced
  together. An editable document can carry self-declarations; pixels do not prove origin.
- Medium: treating absent legacy metadata as a verified human-created image or historic
  rights confirmation would invent evidence. Existing projects must remain readable.
- Medium: identical PNGs can have conflicting declarations and mutable source/licence text.
  The existing content-ID/deduplication rule must be preserved while defining edit semantics.
- Medium: shared-map reader publication and anonymous global asset publication are different
  access scopes. Preserve server ownership/membership, private lore, budgets and revision
  checks; do not add an asset marketplace or public URLs to satisfy a labelling request.
- Low: a label printed only inside PNG metadata may disappear in third-party image hosts.
  Preserve accompanying human-readable credits and expose declarations on platform views.
- No new owner content decision is needed for the established AI-label policy. The exact
  metadata/legacy/confirmation contract remains Apply work. Ducky's no-generation restriction
  is already explicit; do not reinterpret a checkbox or AI label as an exception.

## Next bounded step

Complete the provenance consumer trace (palette, upload/deduplication, serialization,
PNG/ZIP, library, Atlas author/reader and backup/restore), then define a bounded Apply for
self-declared image origin, truthful legacy handling, required labels and preserved rights
confirmation. Use only synthetic code-drawn test fixtures, never generated art or Ducky
originals. Keep any catalogue-asset selection and unavailable rules content separate. The
present source findings do not close FV16 or claim a delivered policy.
