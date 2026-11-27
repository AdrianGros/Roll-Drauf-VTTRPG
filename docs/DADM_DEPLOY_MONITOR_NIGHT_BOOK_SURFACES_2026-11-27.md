# Night palette on the book and its parchment surfaces: Deploy and Monitor

Status: delivered and live verified on 27 November 2026 (Claude, owner-approved Codex lockout week). Part of FV03 ("both palettes") and FV18.

## Owner requirement

27 November: the palettes are fixed. Paper is purple, parchment and gold; night is dark gray, silver and purple, with no green. Night mode must apply its colors to the background image and to the book itself, not only to menus.

The green in earlier screenshots came from the probes and repository tests choosing the opt-in "Petrol" (teal) accent; the default accents match the palette. All checks below use the default accent.

## Inventory

Night screenshots of 13 pages at 1440 and 390 px (Chromium) and a scan for light fills (backgrounds, gradients and pseudo-elements) found:

- **The book on phones.** Below 768 px `book-scene.css` flattens the book onto `#book`. Its parchment page edges, purple/gold spine (`::before`) and tan right edge (`::after`) had no night rule; night only recolored the desktop `.book-pages`, `.book-cover` and `.book-back`. Visible on dashboard, characters, campaigns, character sheet, login, register and signup.
- **Parchment surfaces:** the login's paper highlights and Discord card with its tags; the register/signup note and password rules; the campaigns calendar days; the character sheet's identity cards, empty portrait and bookmark; the account box's "Profil" button.
- **Unreadable night text** on these pages: 146 texts below WCAG contrast (4.5:1, 3:1 for large text), for example the login welcome copy (2.1:1) and the register/signup values (1.5:1).

## Fix

Commit `641ff6419`, `vtt/static/css/display-preferences.css` only; every rule is scoped to `html[data-vtt-theme=night]`.

- Phones: `#book` takes the night `.book-pages` edge gradient; the spine becomes night purple with a silver line where paper has gold; the right edge becomes Ink.
- The parchment surfaces use the night panel (`--ui-soft`) with natural text and a gray line. Selected calendar days, today and met password rules keep their states in night tokens. Login paper highlights become a faint purple.
- Ledger values, the note link, the widget tag and the login welcome texts get readable night colors (the login selectors needed `#login-content` to outrank the page's own rules).

The generic secondary-button fill in `components.css` (the source of the light calendar days and profile button) is not overridden globally, because that would restyle button families across the app.

## Verification

- `tests/test_night_book_surfaces_browser.py`: at 390 px night, `#book` and its pseudo-elements, the profile button, calendar days, Discord card, note and password rules carry no light fill on characters, campaigns, login and signup. It fails on the base in Chromium and Firefox and passes after.
- Text contrast on campaigns, character sheet, characters, login, register and signup (390/1440): 146 failing texts before, 4 after. The remaining 4 are emoji placeholders, which render in color.
- Paper theme: 13 pages at 1440 (Chromium) and 390 (Chromium, Firefox) are pixel-identical before and after. Repeated runs show that the remaining differences (map editor loading spinner, compendium) also vary between runs of the same code.
- 27 browser test files that exercise the night theme: 25 of 149 fail on the base and 26 with the fix. The two fix-only failures pass on recheck in both versions; the base-only one is likewise intermittent.
- [Test gauntlet](GAUNTLET.md) quick mode: green, only the 24 listed known failures.
- [Before/after at 390 px](proofs/night-book-surfaces-2026-11-27/night-390-before-after.png).

## Release

Overlay image `roll-drauf-vtt-app:night-book-surfaces-20261127-641ff6419` (`sha256:29a5a17fd569…`) on top of the live FV03 width image `sha256:d83512dbb390…`; it carries only `vtt/static/css/display-preferences.css`. The release verified 403 baseline and 403 built source files with no mismatches, needed no schema change and left other VTT services unchanged. The database archive (546,410 bytes) is readable; restore was not exercised. Rollback `/srv/migration/2026-11-27/night-book-surfaces/641ff6419/rollback.sh` is syntax checked, not executed. Activated 2026-11-27 19:32 UTC with 0 open app connections; health OK, and the live site serves the new stylesheet. [Release summary](proofs/night-book-surfaces-2026-11-27/release.json).

## Live acceptance

[Three live combinations pass](proofs/night-book-surfaces-2026-11-27/live.json): Chromium 390, Firefox 390 and Chromium 1440, night, default accent. A QA Player opened the character archive and campaigns; a signed-out visitor opened login and signup. All 18 checked surfaces per combination carry no light fill, the page theme is night, and there were no browser errors. Night screenshots at 390 px are in the proof folder.

[Cleanup passes](proofs/night-book-surfaces-2026-11-27/qa-cleanup.json): only the `qa_feedback_night_` user, its character and login session were removed; no QA users remain.

## Not covered

- Pages outside the 13 inventoried and the play table were not scanned in this pass.
- The opt-in "Petrol" accent remains available in the display settings; whether it stays is the owner's decision.
- Subtle 8% gold glows on the character sheet pages remain; they are not visible as parchment.
