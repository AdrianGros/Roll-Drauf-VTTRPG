"""Check the delivered source/static assets and existing release backup/rollback records."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import urllib.request

REPO = Path(__file__).resolve().parents[3]
DIRECTORY = Path(sys.argv[1])
record = json.loads((DIRECTORY / 'release.json').read_text())
spec = importlib.util.spec_from_file_location('release_overlay', Path(__file__).with_name('prepare.py'))
prepare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)
overlay = prepare.overlay
display_path = 'vtt/rules_content/srd-5.2.1-en/generated/creator-display.json'
display = json.loads((REPO / display_path).read_text())
extra = sorted({*prepare.APP_FILES, display_path, *display['sourceHashes'], 'vtt/static/i18n/ui.de.json', 'vtt/static/i18n/ui.en.json'})
actual = overlay.source_hashes(extra)
mismatches = [path for path, digest in actual.items() if hashlib.sha256((REPO / path).read_bytes()).hexdigest() != digest]
assert not mismatches
assert all(actual.get(path) == digest for path, digest in display['sourceHashes'].items())
app = overlay.inspect('roll-drauf-vtt-app-1')
assert app['Image'] == record['image_id']
assert app['Config']['Labels']['org.opencontainers.image.revision'] == record['commit']
static = sorted({path for path in prepare.APP_FILES if path.startswith('vtt/static/')} | {
    'vtt/static/js/book-scene.js', 'vtt/static/js/display-preferences.js', 'vtt/static/js/vtt-main-nav.js', 'vtt/static/js/auth.js',
})
public = {}
for path in static:
    with urllib.request.urlopen('https://vtt.roll-drauf.de/' + path.removeprefix('vtt/'), timeout=20) as response:
        digest = hashlib.sha256(response.read()).hexdigest()
    assert digest == hashlib.sha256((REPO / path).read_bytes()).hexdigest(), path
    public[path] = digest
assert record['health']['status'] == 'ok' and record['other_services_unchanged']
assert record['database_backup']['archive_readable'] and not record['schema_migration']['tables']
result = {'status': 'pass', 'source': record['commit'], 'image_id': app['Image'],
          'running_source_files_checked': len(actual), 'source_mismatches': mismatches,
          'public_assets_checked': len(public), 'public_asset_hashes': public,
          'rules_source_pins_preserved': len(display['sourceHashes']), 'pinned_overlay_names': len(display['names']),
          'pinned_overlay_terms': len(display['terms']), 'pinned_species_descriptions': len(display['speciesOptionDescriptions']),
          'database_backup_bytes': record['database_backup']['bytes'], 'database_backup_readable': True,
          'restore_exercised': False, 'schema_tables_added': [], 'other_services_unchanged': True,
          'rollback': record['rollback'], 'rollback_executed': False}
(DIRECTORY / 'live-source.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({key: value for key, value in result.items() if key != 'public_asset_hashes'}))
