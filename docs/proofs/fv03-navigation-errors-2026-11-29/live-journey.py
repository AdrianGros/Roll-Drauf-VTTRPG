"""Normal signed-in navigation/profile acceptance; no production response fault injection.

Read synthetic credentials from a protected external directory. Only read-only pages/profile
and auth-check requests are used. The separate local regressions cover the rejected body.
"""
import json
import os
from pathlib import Path
import re

from playwright.sync_api import expect, sync_playwright


ROOT = Path(os.environ["PROOF_ROOT"])
PRIVATE = Path(os.environ["FV03_PRIVATE_CREDENTIALS"])
ORIGIN = "https://vtt.roll-drauf.de"
PAGES = {"/atlas": "#atlasRoot h1", "/conversations": "#privateConversations",
         "/regelwerk/compendium": "#compendiumForm"}
COMBOS = [("chromium", 390, "de", "night", "player"),
          ("firefox", 1440, "en", "paper", "dm"),
          ("firefox", 390, "en", "night", "player"),
          ("chromium", 1440, "de", "paper", "dm")]


def settled(page, path, username):
    expect(page).to_have_url(re.compile(re.escape(path) + r"(?:\?.*)?$"), timeout=30000)
    expect(page.locator(".book-dashboard-ribbon:visible")).to_have_count(1)
    expect(page.locator(".vtt-account-name")).to_have_text(username, timeout=30000)
    expect(page.locator(".vtt-account-count")).to_be_visible()
    expect(page.locator(".vtt-account-profile")).to_be_visible()
    expect(page.locator(".vtt-account-action")).not_to_have_attribute("data-signed-out", "true")
    if path in PAGES:
        expect(page.locator(PAGES[path]).first).to_be_attached(timeout=30000)


def profile(page, username, label):
    page.locator(".vtt-account-profile").click()
    dialog = page.locator("#reviewOwnProfile")
    expect(dialog).to_be_visible()
    expect(dialog.locator("#reviewOwnProfileTitle")).to_have_text(username, timeout=30000)
    expect(dialog.locator("dl.review-profile-stats dd")).to_have_text(["0", "0", "0"])
    page.screenshot(path=str(ROOT / f"profile-{label}.png"), full_page=True)
    dialog.get_by_role("button", name=re.compile(r"^(Schließen|Close)$")).click()
    expect(dialog).to_have_count(0)


def navigation(page, username, label):
    visited = []
    for path in PAGES:
        page.locator(f'.book-dashboard-ribbon:visible a[href="{path}"]').click()
        settled(page, path, username)
        visited.append({"kind": "pointer", "path": path})
        if path == "/atlas":
            page.screenshot(path=str(ROOT / f"atlas-{label}.png"), full_page=True)
    for step, path in [("back", "/conversations"), ("back", "/atlas"),
                       ("forward", "/conversations"), ("forward", "/regelwerk/compendium")]:
        getattr(page, f"go_{step}")()
        settled(page, path, username)
        visited.append({"kind": step, "path": path})
    page.reload()
    settled(page, "/regelwerk/compendium", username)
    visited.append({"kind": "reload", "path": "/regelwerk/compendium"})
    page.goto(ORIGIN + "/atlas")
    settled(page, "/atlas", username)
    visited.append({"kind": "direct", "path": "/atlas"})
    return visited


def run_combo(playwright, fixture, combo):
    engine, width, language, theme, role = combo
    auth = fixture["users"][role]
    label = f"{role}-{engine}-{width}-{language}-{theme}"
    browser = getattr(playwright, engine).launch(
        headless=True, **({"args": ["--no-sandbox"]} if engine == "chromium" else {}))
    context = browser.new_context(viewport={"width": width, "height": 1000}, reduced_motion="reduce")
    context.add_cookies([
        {"name": "access_token_cookie", "value": auth["token"], "url": ORIGIN, "httpOnly": True, "secure": True},
        {"name": "csrf_access_token", "value": auth["csrf"], "url": ORIGIN, "secure": True}])
    prefs = {"schema": 1, "theme": theme, "language": language, "accent": "default"}
    context.add_init_script(f"localStorage.setItem('vtt.display.v1', {json.dumps(json.dumps(prefs))});")
    page = context.new_page()
    page.set_default_timeout(30000)
    errors = []
    page.on("pageerror", lambda error: errors.append({"message": str(error),
                                                     "stack": str(getattr(error, "stack", "")), "url": page.url}))
    try:
        page.goto(ORIGIN + "/dashboard")
        settled(page, "/dashboard", auth["username"])
        profile(page, auth["username"], label)
        visits = navigation(page, auth["username"], label)
        status = page.evaluate("fetch('/api/auth/check', {credentials:'include'}).then(r => r.status)")
        assert status == 200
        assert "access_token_cookie" in {cookie["name"] for cookie in context.cookies(ORIGIN)}
        assert not errors, errors
        return {"engine": engine, "width": width, "language": language, "theme": theme,
                "accent": "default", "role": role, "status": "pass", "visits": visits,
                "profile": "own synthetic account; zero counts", "auth_status": status, "browser_errors": errors}
    finally:
        browser.close()


def main():
    fixture = json.loads(PRIVATE.read_text())
    proof = {"origin": ORIGIN, "status": "running", "combos": [], "response_mutation": False}
    with sync_playwright() as playwright:
        for combo in COMBOS:
            proof["combos"].append(run_combo(playwright, fixture, combo))
            (ROOT / "live.json").write_text(json.dumps(proof, indent=2) + "\n")
    proof["status"] = "pass"
    (ROOT / "live.json").write_text(json.dumps(proof, indent=2) + "\n")
    print(json.dumps({"status": proof["status"], "combos": len(proof["combos"]), "response_mutation": False}))


if __name__ == "__main__":
    main()
