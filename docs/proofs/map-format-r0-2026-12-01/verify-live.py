"""Read-only full running/public source, service identity and rollback evidence."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import urllib.request

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('r0_prepare', ROOT / 'prepare.py')
prepare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)
overlay = prepare.overlay
release_path = Path(os.environ['R0_RELEASE_DIRECTORY']) / 'release.json'
release = json.loads(release_path.read_text())
app = overlay.inspect('roll-drauf-vtt-app-1')
assert app['Image'] == release['image_id']
assert app['Config']['Labels']['org.opencontainers.image.revision'] == release['commit']
assert release['schema_migration']['status'] == 'pass' and release['schema_migration']['tables'] == []
assert release['database_backup']['archive_readable'] and not release['database_backup']['restore_exercised']
assert release['qa_cleanup']['post_cleanup_health']['status'] == 'ok'
assert json.loads((ROOT / 'live.json').read_text())['status'] == 'pass'
display_path = 'vtt/rules_content/srd-5.2.1-en/generated/creator-display.json'
pins = json.loads((prepare.REPO / display_path).read_text())['sourceHashes']
extra = sorted({*prepare.APP_FILES, display_path, *pins})
actual = overlay.source_hashes(extra)
expected = {path: hashlib.sha256((prepare.REPO / path).read_bytes()).hexdigest() for path in actual}
wrong = [path for path in actual if actual[path] != expected[path]]
assert not wrong
assert all(actual.get(path) == digest for path, digest in pins.items())
assert app['Config']['Labels']['com.docker.compose.project.config_files'].split(',') == release['compose_files']
assert prepare.other_services() == release['other_services_before']
public = {}
for path in prepare.APP_FILES:
    if not path.startswith('vtt/static/'):
        continue
    url = 'https://vtt.roll-drauf.de/' + path.removeprefix('vtt/')
    with urllib.request.urlopen(url, timeout=30) as response:
        digest = hashlib.sha256(response.read()).hexdigest()
        assert response.status == 200 and digest == expected[path], path
        public[path] = {'status': response.status, 'sha256': digest,
                        'cache_control': response.headers.get('Cache-Control'), 'etag': response.headers.get('ETag')}
assert len(public) == 9
subprocess.run(['bash', '-n', release['rollback']], check=True)
record = {'status': 'pass', 'source_commit': release['commit'], 'image_id': release['image_id'],
          'deployed_at': release['deployed_at'], 'checked_running_files': len(actual), 'mismatches': wrong,
          'source_hashes': actual, 'rules_pins_checked': len(pins), 'public_assets': public,
          'other_services_unchanged': True, 'compose_files': release['compose_files'],
          'rollback_syntax_checked': True, 'rollback_executed': release['rollback_executed']}
(ROOT / 'running-source.json').write_text(json.dumps(record, indent=2) + '\n')
release['running_source_verification'] = {'checked': len(actual), 'mismatches': []}
release['public_source_verification'] = {'checked': len(public), 'mismatches': []}
release_path.write_text(json.dumps(release, indent=2) + '\n')
(ROOT / 'live-release.json').write_text(json.dumps(release, indent=2) + '\n')
print(json.dumps({key: record[key] for key in ['status', 'source_commit', 'image_id', 'checked_running_files',
                                              'rules_pins_checked', 'other_services_unchanged']}))
