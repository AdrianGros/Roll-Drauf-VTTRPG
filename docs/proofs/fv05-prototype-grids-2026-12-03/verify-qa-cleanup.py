"""Read-only, scoped provider/DB check before removing the protected QA manifest."""
import json
from pathlib import Path
import warnings

warnings.filterwarnings('ignore')
from vtt import create_app
from vtt.models import User
from vtt.models.mapmaker_project import MapmakerProject
from vtt.storage import get_storage_adapter

fixture = json.loads(Path('/tmp/fv01-sheet-language-credentials.json').read_text())
uids = fixture['user_ids']
assert len(uids) == 2
app = create_app('production')
with app.app_context():
    users = User.query.filter(User.id.in_(uids)).all()
    assert len(users) == 2 and all(user.username.startswith('qa_feedback_fv01_sheet_') for user in users)
    assert MapmakerProject.query.filter(MapmakerProject.owner_id.in_(uids)).count() == 0
    assert all((user.storage_used_gb or 0) == 0 for user in users)
    storage = get_storage_adapter()
    counts = []
    for uid in uids:
        prefix = f'users/{uid}/mapmaker/'
        if hasattr(storage, 'base_path'):
            folder = Path(storage.base_path) / prefix
            count = sum(path.is_file() for path in folder.rglob('*')) if folder.exists() else 0
        else:
            count = 0
            pages = storage.s3_client.get_paginator('list_objects_v2').paginate(Bucket=storage.bucket_name, Prefix=prefix)
            for page in pages:
                count += len(page.get('Contents', []))
        counts.append(count)
    assert counts == [0, 0], counts
    print(json.dumps({'status': 'pass', 'scope': 'only the two protected QA users', 'project_rows_remaining': 0,
                      'provider_objects_remaining': counts, 'storage_used_gb': [0,0]}))
