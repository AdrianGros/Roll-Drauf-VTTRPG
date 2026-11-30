"""Normal creator navigation and pinned descriptions on synthetic DM/Player drafts.

Credentials remain outside Git. No response mutation, publication or artwork processing.
"""
import hashlib
import json
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from tests.test_creator_species_descriptions_browser import ENGLISH, expect_note, german


ROOT = Path(os.environ["PROOF_ROOT"])
PRIVATE = Path(os.environ["FV01_PRIVATE_CREDENTIALS"])
ORIGIN = "https://vtt.roll-drauf.de"
COMBOS = [("chromium", "dm", 1440, "de", "en", "night"),
          ("firefox", "player", 390, "en", "de", "paper")]


def saved(page):
    page.wait_for_function("() => !SrdCreator.app.dirty && !SrdCreator.app.saving")


def snapshot(page):
    return page.evaluate("() => {const a=SrdCreator.app;return {id:a.draft.id,version:a.draft.version,state:a.draft.state,data:a.data,evaluation:a.evaluation}}")


def run_combo(playwright, fixture, combo):
    engine, role, width, ui, content, theme = combo
    label = f"{role}-{engine}-{width}-{ui}-{theme}"
    browser = getattr(playwright, engine).launch(
        headless=True, **({"args": ["--no-sandbox"]} if engine == "chromium" else {}))
    context = browser.new_context(viewport={"width": width, "height": 1000}, reduced_motion="reduce")
    prefs = {"schema": 1, "language": ui, "contentLanguage": content, "unit": "ft",
             "theme": theme, "accent": "default"}
    context.add_init_script("if(!localStorage.getItem('vtt.display.v1'))localStorage.setItem('vtt.display.v1',"
                            + json.dumps(json.dumps(prefs)) + ");")
    auth = fixture["users"][role]
    context.add_cookies([
        {"name": "access_token_cookie", "value": auth["token"], "url": ORIGIN, "httpOnly": True, "secure": True},
        {"name": "csrf_access_token", "value": auth["csrf"], "url": ORIGIN, "secure": True}])
    page = context.new_page()
    page.set_default_timeout(30000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(ORIGIN + "/dashboard")
        group = page.locator(".book-dashboard-ribbon:visible .vtt-nav-play")
        group.locator("summary").click()
        group.locator('a[href="/characters"]').click()
        page.get_by_role("button", name="Held anlegen" if ui == "de" else "Create character", exact=True).click()
        page.locator("#scNewGuided").click()
        page.get_by_role("button", name="Fighter" if content == "en" else "Kämpfer", exact=False).first.click()
        saved(page)
        page.locator("#scSteps button").nth(1).click()
        page.wait_for_function("() => ['canonical','ready'].includes(SrdCreator.app.localeState)")
        current_species = None
        seen = []
        for (species, option), english in ENGLISH.items():
            saved(page)
            if current_species != species:
                button = page.get_by_role("button", name=species, exact=False).first
                button.click()
                expect(button).to_have_attribute("aria-pressed", "true")
                current_species = species
                saved(page)
            page.locator("#scSpc-lineage").select_option(option)
            saved(page)
            expect_note(page, english if content == "en" else german(species, option), content, False)
            assert page.evaluate("SrdCreator.app.draft.state.species.choices.lineage") == option
            seen.append({"species": species, "option": option, "lang": content, "exact_source_text": True})
            if option == "drow":
                page.screenshot(path=str(ROOT / f"drow-{label}.png"), full_page=True)
        assert current_species == "Tiefling"
        before = snapshot(page)
        assert before["state"]["species"] == {
            "id": "character-origins.species.tiefling", "choices": {"lineage": "infernalisch"}}
        page.screenshot(path=str(ROOT / f"infernal-{label}.png"), full_page=True)
        other = "de" if content == "en" else "en"
        page.locator("#vttDisplayOpen").click()
        page.locator("#vttDisplay-contentLanguage").select_option(other)
        page.locator("#vttDisplayApply").click()
        page.wait_for_function("(state) => SrdCreator.app.localeState===state",
                               arg="ready" if other == "en" else "canonical")
        expected = ENGLISH[("Tiefling", "infernalisch")] if other == "en" else german("Tiefling", "infernalisch")
        expect_note(page, expected, other, False)
        assert snapshot(page) == before
        page.reload()
        expect(page.locator("#scSpc-lineage")).to_have_value("infernalisch")
        expect_note(page, expected, other, False)
        saved(page)
        assert snapshot(page) == before
        expect(page.locator("html")).to_have_attribute("lang", ui)
        expect(page.locator("html")).to_have_attribute("data-vtt-accent", "default")
        assert page.evaluate("VTTDisplay.get().unit") == "ft"
        assert page.evaluate("fetch('/api/auth/check',{credentials:'include'}).then(r=>r.status)") == 200
        assert not errors, errors
        page.screenshot(path=str(ROOT / f"reloaded-{label}.png"), full_page=True)
        return {"status": "pass", "engine": engine, "role": role, "width": width,
                "ui_language": ui, "initial_rules_language": content, "switched_rules_language": other,
                "theme": theme, "accent": "default", "normal_creator_entry": True,
                "six_descriptions": seen, "literal_text_and_lang": True,
                "draft_id_version_state_data_evaluation_preserved": True, "saved_reload": True,
                "unit_preference_preserved": True,
                "state_sha256": hashlib.sha256(json.dumps(before["state"], sort_keys=True).encode()).hexdigest(),
                "browser_errors": errors}
    except Exception:
        page.screenshot(path=str(ROOT / f"failure-{label}.png"), full_page=True)
        raise
    finally:
        browser.close()


def main():
    expect.set_options(timeout=30000)
    fixture = json.loads(PRIVATE.read_text())
    proof = {"status": "running", "origin": ORIGIN, "journeys": [], "response_mutation": False}
    with sync_playwright() as playwright:
        for combo in COMBOS:
            proof["journeys"].append(run_combo(playwright, fixture, combo))
            (ROOT / "live.json").write_text(json.dumps(proof, indent=2) + "\n")
    proof["status"] = "pass"
    (ROOT / "live.json").write_text(json.dumps(proof, indent=2) + "\n")
    print(json.dumps({"status": "pass", "journeys": len(proof["journeys"])}))


if __name__ == "__main__":
    main()
