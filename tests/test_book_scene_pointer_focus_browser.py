"""A visible phone button must receive its first click; keyboard focus must stay readable."""
from playwright.sync_api import expect, sync_playwright

from tests import test_srd_creator_api as creator_fixtures
from tests import test_srd_sheet as sheet_fixtures
from tests.test_srd_inventory_browser import _character
app = creator_fixtures.app
client = creator_fixtures.client
data = creator_fixtures.data
site = sheet_fixtures.site


def test_phone_pointer_click_does_not_scroll_its_target_before_release(site, data):
    app, origin, info = site
    char_id = _character(app, info, data)
    with sync_playwright() as playwright:
        browser = playwright.firefox.launch(headless=True)
        context = browser.new_context(viewport={"width": 390, "height": 1000}, reduced_motion="reduce")
        context.add_cookies([{"name": "access_token_cookie", "value": info["token"], "url": origin, "httpOnly": True}])
        page = context.new_page()
        page.set_default_timeout(15000)
        page.goto(f"{origin}/character-sheet?id={char_id}&mode=edit")
        page.locator("#sfTab-inventory").click()
        page.locator("#srdInvCustomName").fill("Ein Klick reicht")
        button = page.get_by_role("button", name="Eigenen anlegen", exact=True)
        # A fully visible button in the bottom focus margin reproduces the lost
        # press/release pair without forcing a click or replacing any handler.
        button.evaluate("node => node.scrollIntoView({block:'end',inline:'nearest',behavior:'instant'})")
        page.wait_for_function("""() => {
            const node = [...document.querySelectorAll('.srd-inv-add-row button')].at(-1);
            const r = node.getBoundingClientRect();
            return r.top >= 0 && r.bottom <= innerHeight + 1 && r.bottom > innerHeight - 12;
        }""")
        with page.expect_response(lambda response: response.request.method == "POST" and response.url.endswith("/inventory")) as saved:
            button.click()
        assert saved.value.status == 200
        expect(page.locator(".srd-inv-item-title > strong", has_text="Ein Klick reicht")).to_have_count(1)

        # Tab into the same edge position: keyboard focus still scrolls clear of
        # both the sticky header and the viewport edge.
        quantity = page.locator("#srdInvCustomQty")
        quantity.focus()
        button.evaluate("node => node.scrollIntoView({block:'end',inline:'nearest',behavior:'instant'})")
        quantity.press("Tab")
        expect(button).to_be_focused()
        page.wait_for_function("""() => {
            const r = document.activeElement.getBoundingClientRect();
            const bar = document.querySelector('.book-dashboard-topbar');
            return r.top >= (bar ? bar.getBoundingClientRect().bottom : 0) + 12 && r.bottom <= innerHeight - 12;
        }""")
        browser.close()
