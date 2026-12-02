# FV03 navigation outer surface

Phase: bounded Apply and Deploy. Owner request, 2 December: remove the white square around the navigation because it breaks the UI rules.

Discovery: the shared `.book-dashboard-topbar` paints an opaque `--vtt-paper-panel` rectangle and a bottom shadow in the settled-composition rule in `book-scene.css`. The night-theme override in `display-preferences.css` paints the same wrapper with `--ui-paper`. The rounded ribbon, account memo and settings button have their own surfaces. The existing book layout rule says the ribbon must feel embedded in the paper rather than like a web-app header.

Accepted implementation: make that outer wrapper transparent with no background image, blur or shadow, in both themes. Keep the rounded ribbon and its controls, account memo, focus indication, sticky positioning, sizing, handlers and permissions. Do not remove the running-head surface or recolor book content. This is a shared CSS correction, with no markup, JavaScript, schema, asset or dependency change.

Source boundary: dedicated branch off `d7e7b355d`, whose runtime is the delivered `4f930b416`. Pending R0, sheet, fill, declaration and approvals candidates stay outside this release.

Acceptance: capture the original opaque wrapper; verify the corrected actual character archive and sheet in Chromium/Firefox, 390/1440, paper/night and DE/EN, including keyboard settings access and visible account/navigation controls. Inspect screenshots. Run the required quick/default full gauntlet with the unchanged approved-known-failure list. Then commit/push, build a guarded overlay on the actual current image, preserve a rollback image and take a readable backup, activate the app only and verify normal live journeys and source hashes. A local CSS change is not a delivery.

Verification:16 real archive/sheet browser journeys pass across Chromium/Firefox,390/1440,paper/night,DE/EN; original opaque wrapper captured and four screenshots visually reviewed. Keyboard settings access, account memo and sticky layout remain usable. QuickGREEN; frozen default fullGREEN:1917unit+435PostgreSQL=2352passed, unchanged55approved known failures,3skipped, lint74green. Source fingerprint e284877a5b5775a318cf69536e8e3f1ac68598ae16ed07197d51017d8ea835a6; stage logs/JUnit retained. Three new delivery-proof Python helpers independently lint clean; no app/test/assertion/deadline/known-list change during the run.

Status: checked source candidate ready for commit/push and guarded app-only delivery; live acceptance remains pending.
