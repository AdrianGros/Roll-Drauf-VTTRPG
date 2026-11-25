"""FV18: a click survives an autosave response that arrives while the pointer is pressed.

Live Firefox/390 (2026-11-24) showed lost clicks in the creator after rapid changes: a species
card stayed unselected and "Spezies-Text lesen" opened nothing. Cause per
docs/DADM_DISCOVER_FV18_INTERACTION_TIMING_2026-11-24.md: the save response rebuilds the whole
step body, so the control under a pressed pointer is replaced before pointerup and the click
never reaches it. These tests hold the save request deterministically and release it between a
real pointerdown and pointerup.
"""

import pytest

from tests.test_srd_creator_browser import site  # noqa: F401  (fixture)

DRAFTS = "**/api/srd-creator/drafts/*"
SETTLED = "() => !SrdCreator.app.dirty && !SrdCreator.app.saving"


def _open_species_step(page, origin):
    page.goto(origin + "/srd-creator")
    page.locator("#scNewGuided").click()
    page.get_by_role("button", name="Kämpfer", exact=False).first.click()
    page.wait_for_function(SETTLED)
    page.locator("#scSteps button").nth(1).click()
    page.wait_for_function(SETTLED)
    page.get_by_role("button", name="Goliath", exact=False).first.click()
    page.wait_for_function(SETTLED)
    page.locator("#scSpc-giant-ancestry").select_option("stone")
    page.wait_for_function(SETTLED)


def _press_while_a_save_lands(page, target):
    """Start a save, hold its PUT, press the pointer on `target`, release the PUT, then the pointer."""
    held = []

    def hold(route):
        if route.request.method == "PUT":
            held.append(route)
        else:
            route.continue_()

    page.route(DRAFTS, hold)
    page.locator("#scSpc-giant-ancestry").select_option("frost")
    page.wait_for_function("() => SrdCreator.app.saving")
    for _ in range(100):  # the route handler runs asynchronously after the request starts
        if held:
            break
        page.wait_for_timeout(50)
    assert len(held) == 1
    target.scroll_into_view_if_needed()
    box = target.bounding_box()
    assert box
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.mouse.down()
    held[0].continue_()
    page.wait_for_function("() => !SrdCreator.app.saving")
    page.wait_for_timeout(50)  # let the response's render run before the pointer is released
    page.mouse.up()
    page.unroute(DRAFTS, hold)


@pytest.fixture(params=[("chromium", 1440), ("firefox", 390)], ids=["chromium-1440", "firefox-390"])
def creator(site, request):  # noqa: F811
    from playwright.sync_api import expect, sync_playwright

    engine, width = request.param
    app, origin, info = site
    with sync_playwright() as p:
        options = {"args": ["--no-sandbox"]} if engine == "chromium" else {}
        browser = getattr(p, engine).launch(headless=True, **options)
        context = browser.new_context(viewport={"width": width, "height": 1000}, reduced_motion="reduce")
        context.add_cookies([{"name": "access_token_cookie", "value": info["token"], "url": origin, "httpOnly": True}])
        page = context.new_page()
        page.set_default_timeout(15000)
        expect.set_options(timeout=15000)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        yield page, origin
        assert not errors, errors
        browser.close()


def test_a_species_card_pressed_during_a_save_is_selected(creator):
    from playwright.sync_api import expect

    page, origin = creator
    _open_species_step(page, origin)
    card = page.get_by_role("button", name="Drachenblütiger", exact=False).first
    _press_while_a_save_lands(page, card)
    expect(page.get_by_role("button", name="Drachenblütiger", exact=False).first).to_have_attribute("aria-pressed", "true")
    page.wait_for_function(SETTLED)
    assert page.evaluate("SrdCreator.app.draft.state.species.id") == "character-origins.species.dragonborn"


def test_a_rule_text_button_pressed_during_a_save_opens_its_dialog(creator):
    from playwright.sync_api import expect

    page, origin = creator
    _open_species_step(page, origin)
    source = page.get_by_role("button", name="Spezies-Text lesen", exact=True)
    _press_while_a_save_lands(page, source)
    expect(page.locator("#scDialog")).to_be_visible()
    expect(page.locator("#scDialogTitle")).to_have_text("Goliath")
    # The ancestry chosen just before the press is saved, not lost to the deferred render.
    page.wait_for_function(SETTLED)
    assert page.evaluate("SrdCreator.app.draft.state.species.choices")
