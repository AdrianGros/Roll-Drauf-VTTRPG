# FV09 prototype: current source boundary

Status: bounded Discover complete; technical Apply follows. Permanent evidence. Live source `9c8b39eaf`, planning checkpoint `d4c9c0071`. FV05 is closed; FV09 is the lowest open packet.

The older [consumer audit](DADM_DISCOVER_FV09_LINE_TEXT_CONSUMERS_2026-11-30.md) remains useful for rendering/editing consumers but its v1-only claims are historical: current validators implement required-feature gating and only `tile-transform`. The existing optional-property Undo fix is delivered and restores complete item snapshots, including removal of newly added fields. There is no shipped candidate for the retained path/label feature work.

Paths currently accept only road/river, whole-path `curve`, width, relative points and optional name. Client/server validators and `plainItem` whitelist that shape. Binary road/river assumptions occur in render colors/casing, app command labels, inspector/object-list names/chips and both material selects. Draft/freehand creation has two constructors in tools.js. Preview, picking, dirty bounds, thumbnail, file/ZIP, library, table and Atlas reuse the central geometry/renderer and serializer; server Atlas uses the same normalizer. Endpoint join requires the same layer/material and preserves the selected path's width/curve; object/layer/history commands carry full snapshots.

The compatibility registry currently has two-part scope/key rows and scans labels, assets and tile layers before decoding. A new material enum needs an explicit bounded enum gate as well as gates for optional dash/color keys; ordinary v1 road/river must remain readable. The capability fixture and native-transform registry assertions intentionally need updating when a complete second token ships.

Later FV09 risks remain explicit: medium, the old draft's node-roundness first segment is not legacy-equivalent (coordinator review finding5); medium, per-glyph label shaping/graphemes/Bad Script joins need a compatible contract (finding6). Relations need cleanup at every removal site; river-mouth joins need endpoint semantics. These do not block an independent whole path-style token. No new dependency, schema, asset generation, snap semantics or higher packet is needed.

Next: Apply a coherent first slice for presets/materials/dashes/colors with its whole token and focused save/load/role acceptance. Then finish nodes, river treatment, relations and label spacing/arc inside FV09 before FV10. Broad matrices/compression follow v1.
