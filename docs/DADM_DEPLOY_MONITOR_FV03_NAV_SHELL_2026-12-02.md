# FV03 navigation surround — delivered, 2 December 2026

The white rectangle around the shared book navigation is removed on the live VTT. The outer sticky header is transparent and has no shadow; the rounded ribbon, account controls and keyboard focus remain usable in paper and night themes. The running-head surface is unchanged.

Source: `d12e2acba2f2198800bb1438e8dda3112a567067`, pushed on `fix/fv03-nav-shell-20261202`. Only `book-scene.css` and `display-preferences.css` change at runtime. Image: `sha256:c50a4d427782e88d029004fd77abd59dbb4ac74294a7070d218c3287938cfa80`, activated `2026-12-02T07:24:42.425240601Z`.

Sixteen real local archive/sheet journeys pass across Chromium/Firefox,390/1440,paper/night,DE/EN; original opaque surfaces and corrected screenshots are recorded. QuickGREEN and default fullGREEN:1917unit+435PostgreSQL=2352passed, unchanged55approved baseline failures,3skipped, no new failures or healed-known mismatch. Source fingerprint `e284877a5b5775a318cf69536e8e3f1ac68598ae16ed07197d51017d8ea835a6` remained frozen. Full lint74green; the three new delivery-proof Python helpers also pass E9,F,B,C901 independently. No application test assertion, timeout or known-failure list changed.

Two normal live journeys pass: DM Chromium1440 DE/night and Player Firefox390 EN/paper. Dashboard → Play/Characters menu → archive → own character's Open sheet button → keyboard settings access → reload. Header transparency, lack of shadow, sticky positioning and viewport bounds pass on all four surfaces. Character response hashes remain unchanged;0pageerrors. Four live screenshots reviewed.

The first QA attempt read a detached header during dashboard hydration (empty computed style and zero bounds); the second targeted an anchor where the archive renders a button. Both original failures and their cleanup receipts remain in the proof directory. The final QA uses an atomic read of a connected laid-out header and the actual `data-dashboard-href` button. All feature assertions and deadlines remain unchanged; no production timing/handler fix is claimed. Existing startup/navigation composition findings remain FV03/FV18 work.

All406running source/rules files and3public assets match;64pinned rules and the delivered brush/PNG code remain intact. Public CSS responses revalidate (`Cache-Control: no-cache`). The app alone restarted; the other three VTT services retained their container identities and start times. Readable backup546410bytes; no schema tables changed; restore not exercised.

Release and syntax-checked rollback: `/srv/migration/2026-12-02/fv03-nav-shell/d12e2acba/`. Prior image alias `roll-drauf-vtt-app:fv03-nav-shell-rollback-01e39729bb39`; rollback not executed. The existing two-file Compose configuration is retained.

All six synthetic QA users, six characters and six sessions across the three attempts are removed. Container/host credential manifests and private directories are removed; final healthOK. No real account, campaign, publication, quota or original-artwork change.

Evidence: [browser](proofs/fv03-nav-shell-2026-12-02/browser.json), [full](proofs/fv03-nav-shell-2026-12-02/full.json), [live](proofs/fv03-nav-shell-2026-12-02/live.json), [source](proofs/fv03-nav-shell-2026-12-02/running-source.json), [release](proofs/fv03-nav-shell-2026-12-02/live-release.json), [cleanup](proofs/fv03-nav-shell-2026-12-02/cleanup.json).

FV03 remains partial for its other navigation/layout findings. Seven of eighteen whole packets remain closed. R0 recovery, sheet, fill, declarations and approval candidates were excluded from this release and remain explicitly unshipped.
