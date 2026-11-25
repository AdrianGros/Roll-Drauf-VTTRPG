"""M17.2 tests: shared Book shell UX stabilization."""

from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
BOOK_SCENE_CSS = REPO_ROOT / "vtt" / "static" / "css" / "book-scene.css"
BOOK_SCENE_JS = REPO_ROOT / "vtt" / "static" / "js" / "book-scene.js"
DASHBOARD_TEMPLATE = REPO_ROOT / "vtt" / "templates" / "dashboard.html"
CAMPAIGNS_TEMPLATE = REPO_ROOT / "vtt" / "templates" / "campaigns.html"
CHARACTERS_TEMPLATE = REPO_ROOT / "vtt" / "templates" / "characters.html"
CHARACTER_SHEET_TEMPLATE = REPO_ROOT / "vtt" / "templates" / "character-sheet.html"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_dashboard_recent_item_actions_are_real_routes_not_fake_live_alerts():
    content = _read(DASHBOARD_TEMPLATE)

    assert "alert('Campaign '" not in content
    assert "alert('Character '" not in content
    runtime = _read(BOOK_SCENE_JS)
    assert 'data-dashboard-detail' in runtime
    assert "Hub öffnen" in runtime
    assert "Bogen öffnen" in runtime
    assert "buildIntentHref('/campaigns', { campaign_id: campaign.id })" in runtime
    assert "buildIntentHref('/character-sheet', { id: character.id })" in runtime
    assert 'function loadCampaignsGrid' not in content
    assert 'function loadCharactersGrid' not in content


def test_shared_placeholder_styles_exist_in_book_scene_css():
    content = _read(BOOK_SCENE_CSS)

    assert ".book-shell-placeholder {" in content
    assert ".book-shell-placeholder-title {" in content
    assert ".book-shell-placeholder-copy {" in content
    assert ".book-shell-placeholder-actions {" in content
    assert ".book-shell-placeholder-actions .btn[disabled]" in content
    assert ".book-scene-action-row {" in content
    assert ".book-scene-action-btn {" in content


def test_book_scene_routes_use_production_copy_and_real_feature_entry_points():
    content = _read(BOOK_SCENE_JS)

    assert "How The Chapter Feels" not in content
    assert "What Comes Next" not in content
    assert "same enchanted object" not in content
    assert "Neue Kampagne anlegen" in content
    assert "Held anlegen" in content
    assert "Hub und Vorbereitung" in content
    assert "data-dashboard-href" in content
    assert "buildIntentHref('/campaigns', { intent: 'create' })" in content
    assert "{ label: globalThis.VTTUi(\"Held anlegen\"), href: '/srd-creator', primary: true }" in content


def test_campaigns_template_exposes_only_ready_creation_and_map_surfaces():
    content = _read(CAMPAIGNS_TEMPLATE)

    assert "+ Kampagne anlegen" in content
    assert "Neue Kampagne im Buch anlegen" in content
    assert 'id="campaignCreateForm"' in content
    assert "Kampagnen-Hub öffnen" in content
    # Map upload is a real, working feature. Unbuilt import/export and
    # disabled "coming soon" controls must not be presented to users.
    assert "Karte hochladen" in content
    assert "uploadStandaloneMap(" in content
    assert "Import / Export folgt hier" not in content
    assert "Map Import folgt" not in content
    assert "Paket Export folgt" not in content
    assert "Session folgt" not in content


def test_character_surfaces_expose_identity_surfaces_consistently():
    characters = _read(CHARACTERS_TEMPLATE)
    sheet = _read(CHARACTER_SHEET_TEMPLATE)

    assert 'id="identityFilePicker"' in characters
    assert "openCharacterIdentityPicker" in characters
    runtime = _read(BOOK_SCENE_JS)
    assert "buildIntentHref('/character-sheet', { id: character.id })" in runtime
    assert 'function renderCharacters(' not in characters

    assert "Identität" in sheet
    assert 'id="sheetIdentityFilePicker"' in sheet
    assert "function openIdentityPicker(identityKind)" in sheet
    assert "function removeIdentity(identityKind)" in sheet
