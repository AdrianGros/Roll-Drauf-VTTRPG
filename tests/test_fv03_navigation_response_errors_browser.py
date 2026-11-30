"""FV03: a rejected optional account-memo body read settles to the existing fallback.

Apply: docs/DADM_APPLY_FV03_MEMO_RESPONSE_ERRORS_2026-11-29.md. Before evidence:
docs/proofs/fv03-navigation-errors-2026-11-29/ (an unhandled buildAccount/scan rejection in
Chromium and Firefox for a rejected memo body; the real Firefox "The operation was aborted."
when leaving a page whose memo body is still streaming).

The tests use the disposable SQLite site fixture only. Faults are local to the test browser
or to this test server's WSGI pipeline; nothing filters errors globally, and an intentional
non-memo control error must stay observable.
"""

import json
import re
import threading

import pytest

from tests import test_srd_sheet as srd_sheet

# Reuse the existing disposable SQLite site fixture by registering it under its own name.
site = srd_sheet.site

MEMO_PATH = "/api/dashboard/navigation"
MEMO_FAULT = "Controlled FV03 memo body rejection"
CONTROL_THROWN = "FV03 control uncaught error"
CONTROL_REJECTED = "FV03 control unhandled rejection"
USERNAME = "sheet-reader"  # created by tests.test_srd_sheet.site

# Existing catalog labels (vtt/static/i18n/ui.{de,en}.json); no new catalog entries.
LABELS = {
    "de": {"guest": "Gast", "sign_in": "Anmelden", "account": "Konto",
           "sessions": "0 Sessions gespielt", "characters": "Charaktere",
           "atlas_failed": "Atlas-Anfrage fehlgeschlagen. Bitte erneut versuchen."},
    "en": {"guest": "Guest", "sign_in": "Sign in", "account": "Account",
           "sessions": "0 sessions played", "characters": "Characters",
           "atlas_failed": "Atlas request failed. Please try again."},
}

ENGINES = [
    ("chromium", 390, "de", "night"),
    ("firefox", 1440, "en", "paper"),
]


def _observer_script(fault):
    """Record unhandled rejections and optionally reject only the memo's JSON body read.

    The memo fetch itself is real and authorized; only Response.json for that one URL is
    replaced, so this exercises the body-read path and not the already-caught fetch failure.
    """
    return """(() => {
      const fault = %s;
      const state = window.__fv03 = {jsonCalls: 0, unhandled: []};
      window.addEventListener('unhandledrejection', event => {
        const reason = event.reason;
        state.unhandled.push({name: reason && reason.name, message: String(reason && reason.message || reason)});
      });
      if (!fault) return;
      const original = Response.prototype.json;
      Response.prototype.json = function () {
        if (new URL(this.url, location.href).pathname === %s) {
          state.jsonCalls += 1;
          return Promise.reject(new DOMException(%s, 'AbortError'));
        }
        return original.call(this);
      };
    })();""" % ("true" if fault else "false", json.dumps(MEMO_PATH), json.dumps(MEMO_FAULT))


def _open(playwright, engine, width, language, theme, origin, token, fault=False):
    browser = getattr(playwright, engine).launch(
        headless=True, **({"args": ["--no-sandbox"]} if engine == "chromium" else {}))
    context = browser.new_context(viewport={"width": width, "height": 1000}, reduced_motion="reduce")
    context.add_cookies([{"name": "access_token_cookie", "value": token, "url": origin, "httpOnly": True}])
    # Owner palette decision 27 Nov (paper=purple/parchment/gold, night=dark gray/silver/purple,
    # no green): new acceptance uses the default accent.
    prefs = {"schema": 1, "theme": theme, "language": language, "accent": "default"}
    context.add_init_script(f"localStorage.setItem('vtt.display.v1', {json.dumps(json.dumps(prefs))});")
    context.add_init_script(_observer_script(fault))
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append({
        "message": str(error), "stack": str(getattr(error, "stack", "")), "url": page.url,
    }))
    memo_statuses = []
    page.on("response", lambda response: memo_statuses.append(response.status)
            if response.url.split("?", 1)[0].endswith(MEMO_PATH) else None)
    return browser, context, page, errors, memo_statuses


def _memo(page):
    memo = page.locator(".vtt-account-memo")
    return (memo, memo.locator(".vtt-account-name"), memo.locator(".vtt-account-count"),
            memo.locator(".vtt-account-profile"), memo.locator(".vtt-account-action"))


def _expect_signed_in_memo(page, labels):
    from playwright.sync_api import expect

    memo, name, count, profile, action = _memo(page)
    expect(memo).to_have_count(1)
    expect(name).to_have_text(USERNAME, timeout=15000)
    expect(count).to_be_visible()
    expect(count).to_have_text(labels["sessions"])
    expect(profile).to_be_visible()
    expect(action).not_to_have_attribute("data-signed-out", "true")


def _wait_for(page, predicate, attempts=60):
    for _ in range(attempts):
        if predicate():
            return True
        page.wait_for_timeout(100)
    return predicate()


@pytest.mark.parametrize("engine,width,language,theme", ENGINES)
@pytest.mark.parametrize("path,landmark", [
    ("/atlas", "#atlasRoot h1"),
    ("/conversations", "#privateConversations"),
])
def test_rejected_memo_body_settles_to_fallback_without_unhandled_rejection(
        site, engine, width, language, theme, path, landmark):
    from playwright.sync_api import expect, sync_playwright

    _, origin, info = site
    labels = LABELS[language]
    with sync_playwright() as playwright:
        browser, context, page, errors, memo_statuses = _open(
            playwright, engine, width, language, theme, origin, info["token"], fault=True)
        page.goto(origin + path)
        expect(page.locator(landmark).first).to_be_attached(timeout=15000)
        memo, name, count, profile, action = _memo(page)
        expect(memo).to_have_count(1)
        # Existing null-memo rendering, now reached instead of staying on provisional text.
        expect(name).to_have_text(labels["guest"], timeout=15000)
        expect(action).to_have_text(labels["sign_in"])
        expect(action).to_have_attribute("data-signed-out", "true")
        expect(count).to_be_hidden()
        expect(profile).to_be_hidden()

        state = page.evaluate("window.__fv03")
        assert state["jsonCalls"] == 1, state  # the fault ran exactly on the real memo body
        assert 200 in memo_statuses, memo_statuses  # the authorized memo fetch itself succeeded
        assert state["unhandled"] == [], state
        assert not errors, errors

        # Optional metadata does not revoke authentication or redirect the page.
        assert re.search(re.escape(path) + r"$", page.url.split("?", 1)[0]), page.url
        assert "access_token_cookie" in {cookie["name"] for cookie in context.cookies(origin)}
        status = page.evaluate("fetch('/api/review-web/profile', {credentials: 'include'}).then(r => r.status)")
        assert status == 200
        if path == "/atlas":
            expect(page.locator("#atlasRoot h1")).to_have_text("Atlas")
            expect(page.locator("#atlasWorlds")).to_be_attached()
            expect(page.locator('#atlasRoot [role="alert"]')).to_have_count(0)
        browser.close()


@pytest.mark.parametrize("engine,width,language,theme", ENGINES)
def test_successful_memo_and_own_profile_are_unchanged(site, engine, width, language, theme):
    from playwright.sync_api import expect, sync_playwright

    _, origin, info = site
    labels = LABELS[language]
    with sync_playwright() as playwright:
        browser, _, page, errors, memo_statuses = _open(
            playwright, engine, width, language, theme, origin, info["token"])
        page.goto(origin + "/atlas")
        expect(page.locator("#atlasRoot h1")).to_have_text("Atlas", timeout=15000)
        _expect_signed_in_memo(page, labels)
        assert memo_statuses and set(memo_statuses) == {200}, memo_statuses

        _, _, _, profile, _ = _memo(page)
        profile.click()
        dialog = page.locator("#reviewOwnProfile")
        expect(dialog).to_be_visible()
        expect(dialog.locator("#reviewOwnProfileTitle")).to_have_text(USERNAME, timeout=15000)
        stats = dialog.locator("dl.review-profile-stats")
        expect(stats.locator("dt").first).to_have_text(labels["characters"])
        expect(stats.locator("dd")).to_have_text(["0", "0", "0"])
        assert page.evaluate("window.__fv03.unhandled") == []
        assert not errors, errors
        browser.close()


@pytest.mark.parametrize("engine,width,language,theme", ENGINES)
def test_active_atlas_failure_and_unrelated_errors_stay_visible(site, engine, width, language, theme):
    from playwright.sync_api import expect, sync_playwright

    _, origin, info = site
    labels = LABELS[language]
    with sync_playwright() as playwright:
        browser, _, page, errors, _ = _open(
            playwright, engine, width, language, theme, origin, info["token"], fault=True)
        page.route(re.compile(r".*/api/atlas/worlds(\?.*)?$"), lambda route: route.fulfill(
            status=500, content_type="application/json", body="{}"))
        page.goto(origin + "/atlas")
        # The memo fault is handled, but the genuine active-page Atlas failure is still reported.
        alert = page.locator('#atlasRoot [role="alert"]')
        expect(alert).to_have_text(labels["atlas_failed"], timeout=15000)
        expect(_memo(page)[1]).to_have_text(labels["guest"], timeout=15000)
        assert page.evaluate("window.__fv03.jsonCalls") == 1
        assert not errors, errors

        # Intentional non-memo failures must not be swallowed by anything in this patch.
        page.evaluate("""([thrown, rejected]) => {
            setTimeout(() => { throw new Error(thrown); }, 0);
            Promise.reject(new Error(rejected));
        }""", [CONTROL_THROWN, CONTROL_REJECTED])
        controls = (CONTROL_THROWN, CONTROL_REJECTED)
        assert _wait_for(page, lambda: all(any(c in e["message"] for e in errors) for c in controls)), errors
        unhandled = page.evaluate("window.__fv03.unhandled")
        assert [entry["message"] for entry in unhandled] == [CONTROL_REJECTED], unhandled
        # Only the two named controls are expected; anything else (including the memo fault) fails.
        unexpected = [e for e in errors if not any(c in e["message"] for c in controls)]
        assert unexpected == [], unexpected
        assert not any(MEMO_FAULT in e["message"] for e in errors), errors
        browser.close()


class HoldNextMemoBody:
    """WSGI wrapper: the next armed memo response sends headers and whitespace, then waits.

    The real authorized JSON is produced by the application first; only its delivery is held,
    so the browser's fetch resolves while response.json is still pending (the FV03 Firefox
    streamed-body reproduction), rather than aborting or delaying the whole fetch.
    """

    def __init__(self, inner):
        self.inner = inner
        self.lock = threading.Lock()
        self.armed = False
        self.started = threading.Event()
        self.release = threading.Event()
        self.finished = threading.Event()

    def arm(self):
        with self.lock:
            self.armed = True

    def __call__(self, environ, start_response):
        with self.lock:
            hold = self.armed and environ.get("PATH_INFO") == MEMO_PATH
            if hold:
                self.armed = False
        if not hold:
            return self.inner(environ, start_response)
        captured = {}

        def capture(status, headers, exc_info=None):
            captured["status"], captured["headers"] = status, headers
            return lambda data: None

        iterable = self.inner(environ, capture)
        try:
            body = b"".join(iterable)
        finally:
            getattr(iterable, "close", lambda: None)()
        assert captured["status"].startswith("200"), captured["status"]
        start_response(captured["status"],
                       [(k, v) for k, v in captured["headers"] if k.lower() != "content-length"])
        return self._stream(body)

    def _stream(self, body):
        try:
            yield b" "  # headers plus leading JSON whitespace reach the browser
            self.started.set()
            self.release.wait(30)
            yield body
        finally:
            self.finished.set()


@pytest.mark.parametrize("engine,width,language,theme", ENGINES)
def test_leaving_pending_memo_body_and_back_forward_have_no_uncaught_rejection(
        site, engine, width, language, theme):
    """Firefox is the regression (before: buildAccount/scan AbortError); Chromium is the control."""
    from playwright.sync_api import expect, sync_playwright

    app, origin, info = site
    labels = LABELS[language]
    original_wsgi = app.wsgi_app
    hold = HoldNextMemoBody(original_wsgi)
    app.wsgi_app = hold
    stops = {
        "/atlas": (re.compile(r"/atlas$"), "#atlasRoot h1"),
        "/conversations": (re.compile(r"/conversations$"), "#privateConversations"),
        "/regelwerk/compendium": (re.compile(r"/regelwerk/compendium(\?.*)?$"), "#compendiumForm"),
    }

    def loaded(page, path):
        url, landmark = stops[path]
        expect(page).to_have_url(url, timeout=15000)
        expect(page.locator(landmark).first).to_be_attached(timeout=15000)
        expect(page.locator(".book-dashboard-ribbon:visible")).to_have_count(1)
        _expect_signed_in_memo(page, labels)

    try:
        with sync_playwright() as playwright:
            browser, context, page, errors, memo_statuses = _open(
                playwright, engine, width, language, theme, origin, info["token"])
            page.goto(origin + "/dashboard")
            expect(page.locator(".book-dashboard-ribbon:visible")).to_have_count(1)
            expect(page.locator(".vtt-account-name")).to_have_text(USERNAME, timeout=15000)

            hold.arm()
            page.locator('.book-dashboard-ribbon:visible a[href="/atlas"]').click()
            expect(page).to_have_url(stops["/atlas"][0], timeout=15000)
            assert hold.started.wait(15), "memo body was not held"
            assert _wait_for(page, lambda: 200 in memo_statuses[1:]), memo_statuses
            # The Atlas memo has headers but no body yet: still the provisional account text.
            expect(page.locator(".vtt-account-name")).to_have_text(labels["account"])
            expect(page.locator("#atlasRoot h1")).to_have_text("Atlas", timeout=15000)

            # Real pointer navigation away while that body is pending.
            page.locator('.book-dashboard-ribbon:visible a[href="/conversations"]').click()
            loaded(page, "/conversations")
            hold.release.set()
            assert hold.finished.wait(15), "held memo stream did not end"
            assert not errors, errors

            # Ordinary history through Atlas, compendium and the conversations control route,
            # each destination fully loaded before the next history step.
            page.locator('.book-dashboard-ribbon:visible a[href="/regelwerk/compendium"]').click()
            loaded(page, "/regelwerk/compendium")
            for step, path in [("back", "/conversations"), ("back", "/atlas"),
                               ("forward", "/conversations"), ("forward", "/regelwerk/compendium"),
                               ("back", "/conversations"), ("back", "/atlas")]:
                getattr(page, f"go_{step}")()
                loaded(page, path)
            assert "access_token_cookie" in {cookie["name"] for cookie in context.cookies(origin)}
            assert not errors, errors
            browser.close()
    finally:
        hold.release.set()
        app.wsgi_app = original_wsgi
