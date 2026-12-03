# FV01 S6: shared-sheet rules language

Status: accepted bounded technical Apply, 3 December 2026. The owner authorized finishing FV01 before advancing. Existing sharing authorization, read-only fields and pinned creator overlay are the boundary; no new product decision is needed.

Current: `srd_party.find_shared` checks the existing secret, deletion, archive and SRD state. `shared_view` deliberately omits owner/campaign/notes/backstory and inventory costs. The existing token endpoint returns `no-store`; the browser sends no credentials and keeps the token in the URL fragment. The anonymous template currently lacks the site's language infrastructure, and the renderer receives names without their canonical identities.

Keep the existing endpoint and response fields. Add a bounded presentation member:

```
display: {schemaVersion: 1, canonicalHash, locale: 'en',
          names: {selectionSlot: {de: string, en: string|null}},
          terms: {kindAndKey: {de: string, en: string|null,
                              deAbbreviation?: string, enAbbreviation?: string|null}}}
```

Selection slots identify the already-shared species/background, class/feat/spell list positions and optional canonical equipment reference names. These are presentation slots, not persisted rule or character IDs. Resolve selected canonical identities from the existing trusted state/evaluation and approved base creator data; include only verified canonical entries, never a private/homebrew catalog or source pin. Include only the ability/skill/coin terms needed by the existing view. English values come exclusively from `load_creator_display`, which checks its existing source pins; a display failure yields canonical German plus an honest fallback. Copy scalar strings, never the whole overlay or arbitrary object members. User names, stored equipment names and unknown/homebrew values remain literal. Existing inventory costs and omitted private fields stay omitted.

The anonymous page loads the existing UI catalog and display preferences, provides the normal Settings control and rules-language scope, and binds authored labels through `VTTI18n.module()`. A page-local resolver reads only the returned presentation slots/terms; it never fetches authenticated creator data or a full anonymous overlay. Render once after the authorized token response; language changes refresh labels/references and fallback notice. Equipment keeps its stored name, with a separate optional canonical reference. No editing controls, writes, token regeneration or changes to the character. Preserve the existing source/license link and make its authored copy readable in both languages.

Owned paths: `vtt/characters/srd_party.py` (shared DTO/presentation helper only), `vtt/templates/shared-sheet.html`, `vtt/static/js/srd-shared-ui.js`, a disjoint `tools/i18n/tasks/fv01-shared-sheet.json`, focused API/browser tests, and this slice's short delivery record. No schema, new route, permission, dependency or artwork change. S5's consumer files remain separate.

Acceptance:

1. Valid anonymous link exposes only selected canonical presentation names and needed terms; no owner/campaign/private text, private identifiers, full catalog, item costs or token in the response.
2. Invalid, revoked, regenerated, deleted and archived links retain the existing denial behavior and expose no presentation data. Existing sharing tests remain blocking.
3. English/German rules labels and canonical names follow the reader's settings independently of site chrome; character/equipment/user text stays exact. Switching performs no non-GET request and preserves the token.
4. Missing/mismatched overlay still opens the read-only sheet with German canonical names and an honest notice. Unknown/homebrew values remain literal.

Medium privacy risk: accidentally copying a whole overlay or private origin; mitigate by an explicit selected-field builder and negative API assertions. Medium identity risk: translating stored text by name; mitigate by state/evaluation identities and separate equipment references, with literal fallback. Missing context never triggers a guessed match. Low compatibility risk: the response addition is additive and existing response fields/authorization are unchanged.

Deploy handoff: implement these paths after the S1–S4 checkpoint, run targeted sharing/privacy and language checks plus the prototype gate, then deliver through the existing owner's Share view link and an anonymous browser. Retain source/image, normal UI acceptance, cleanup and rollback evidence. Broad browser/theme matrices and exact scroll polish follow v1. This closes the shared-reader language gap; S5 and source-backed term gaps remain separately accounted for.

Implementation clarification: the shared section of `srd-party.css` uses the existing display-preference color tokens, and the template loads that existing stylesheet. This lets the newly available Settings control use both approved themes without introducing a palette or changing campaign-party styles.

Live visual review found a bounded reader-layout defect: a long unbroken character name forces the flex header wider than the phone; focusing Settings then scrolls horizontally away from the sheet. Keep FV01 open. Wrap the existing header, allow the identity block to shrink and wrap long literal names, and use the same theme token on its titlebar. Extend the existing reader journey with a long name and viewport-containment checks before/after Settings in Chromium and Firefox 390. Preserve the failing live screenshot and functional evidence; this is ordinary reachability, not deferred pixel precision. Ship this small correction from the current `1a5e00e99` image, then repeat the normal anonymous phone journey and scoped cleanup before closure.
