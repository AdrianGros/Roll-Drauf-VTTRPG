# Sheet-core candidate: correct two new browser-test selectors

Status: bounded test-authoring correction within accepted S1 acceptance. Permanent. No app fix
or delivery claim. The first plain18-case selection was interrupted after5reported failures;
its source was unchanged. Keep that red run and its actual counts.

Four locale cases passed their scope/site-settings/tab assertions, then timed out looking for
the static template's data-book-route=/characters. The existing BookScene ribbon renderer
replaces it with data-dashboard-route=/characters (book-scene.js573–591). Target that actual
visible navigation control, with the SAME expected site-language Characters text and30s wait.

The next case preserved its input/focus/caret/file/select/tab/details state but compared the
first bdi anywhere in the facts grid to Wizard. The first fact is species, correctly Halfling;
the actual class fact is separately labeled Klasse/Class (template2295–2300). Locate the class
fact by that authored localized label, then assert the SAME canonical Wizard/Magier identity
and language. Apply the same semantic class lookup in the fallback and independent-locale cases.

Only the new tests/test_sheet_core_rules_locale_browser.py is owned by this correction. No
existing test, product source, expected label/state/value, assertion count, timeout, skip or
known-failure entry changes. No app capability is claimed fixed. Rerun all18 plain cases after
the current primary brush/PNG browser gate; retain any new failures for separate diagnosis.


Follow-up: the data-dashboard-route correction alone still targeted a collapsed Characters
link. The clean first-failure trace is empty innerText versus expected Charaktere. Existing
vtt-main-nav.js134–161 renders the Play/Characters details/summary and a[href=/characters]
child. The new test now opens that normal visible group, verifies the SAME Characters
label in the site language, and closes it. No expected label/value/deadline or assertion
count changes. Archive `/srv/migration/2026-12-01/fv01-sheet-core-test-menu-addon/` captures
before38b42446/after9e43c6b8 and56assertions. The initial corrected run was interrupted in
fixture setup, causing a pytest cleanup error and incomplete summary; the clean diagnostic
supplies the actual assertion. All18cases are now rerunning without interruption; current
failures remain untriaged until the complete report. No sheet/runtime fix is claimed.
