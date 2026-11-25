"""Regression contracts for the visible login form states."""

import re
import hashlib
from pathlib import Path


LOGIN_TEMPLATE = Path(__file__).parents[1] / "vtt/templates/login.html"
PROFILE_BUNNY_ASSET = Path(__file__).parents[1] / "vtt/static/assets/sternenstaub/illustrations/profile-bunny.png"


def test_empty_password_error_surface_is_not_rendered_as_a_bar():
    html = LOGIN_TEMPLATE.read_text(encoding="utf-8")

    assert ".book-auth-error:empty" in html
    assert ".book-auth-error:empty {\n            display: none;\n        }" in html


def test_login_actions_are_compact_buttons_without_redundant_prompt():
    html = LOGIN_TEMPLATE.read_text(encoding="utf-8")
    action_block = html.split('<div class="book-auth-actions">', 1)[1].split('</div>', 1)[0]

    assert 'id="passwordLoginSubmitBtn"' in action_block
    # Labels are wrapped in a translation span since the DE/EN catalogue (2026-11-11).
    label = r'(?:<span data-ui-key="u_[0-9a-f]+">)?{}(?:</span>)?</a>'
    assert re.search(r'class="btn btn-primary book-auth-action" href="/signup.html">' + label.format("Registrieren"), action_block)
    assert re.search(r'class="btn btn-primary book-auth-action" href="/forgot-password.html">' + label.format("Passwort vergessen"), action_block)
    assert action_block.count('class="btn') == 3
    assert "Noch kein Konto?" not in action_block
    assert "Jetzt registrieren" not in action_block
    assert "grid-template-columns: repeat(3, minmax(0, 1fr));" in html


def test_discord_login_button_keeps_blue_theme_after_shared_button_css():
    html = LOGIN_TEMPLATE.read_text(encoding="utf-8")

    assert "#login-content .book-login-btn" in html
    assert "background: #5865f2;" in html
    assert "margin: 24px 0 12px;" in html


def test_login_profile_art_uses_the_exact_discord_attachment():
    """The page SERVES a delivery derivative (2026-08-25: 236KB PNG ->
    41KB WebP of the same artwork, prerender/pageweight pass), while the
    exact original attachment stays in the repo, byte-pinned below."""
    html = LOGIN_TEMPLATE.read_text(encoding="utf-8")

    assert PROFILE_BUNNY_ASSET.is_file()
    assert hashlib.sha256(PROFILE_BUNNY_ASSET.read_bytes()).hexdigest() == (
        "bb07de4949c0d05c39cafcd87988fa5784c35dbfe78fa874ebf9bda3062e9697"
    )
    derivative = PROFILE_BUNNY_ASSET.with_name("profile-bunny-800.webp")
    assert derivative.is_file()
    assert '<div class="login-profile-art" aria-hidden="true">' in html
    assert 'src="/static/assets/sternenstaub/illustrations/profile-bunny-800.webp"' in html
    assert "object-fit: contain;" in html
