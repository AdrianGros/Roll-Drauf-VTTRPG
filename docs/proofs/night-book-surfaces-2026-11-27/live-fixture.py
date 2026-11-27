"""Create/remove the synthetic night-palette QA user (one long-named character) in production; credentials stay outside Git.

Run inside the app container: docker exec -i roll-drauf-vtt-app-1 python - create|credentials|cleanup < live-fixture.py
The cleanup removes rows only for the manifest user, and refuses anything else.
"""
import json
import os
import secrets
import sys
import warnings
from datetime import timedelta

warnings.filterwarnings('ignore')
from flask_jwt_extended import create_access_token, decode_token, get_csrf_token
from sqlalchemy import delete, or_

from vtt import create_app
from vtt.extensions import db
from vtt.models import Campaign, Character, Role, Session, User
from vtt.utils.time import utcnow

PRIVATE = '/tmp/night-book-surfaces-credentials.json'
PREFIX = 'qa_feedback_night_'
USER_COLUMNS = ['user_id', 'owner_id', 'owner_user_id', 'created_by', 'updated_by', 'author_user_id']
app = create_app('production')


def create():
    assert not os.path.exists(PRIVATE), 'Existing QA manifest must be cleaned up first'
    suffix = secrets.token_hex(5)
    role = Role.query.filter_by(name='Player').one()
    user = User(username=f'{PREFIX}player_{suffix}', email=f'{PREFIX}player_{suffix}@example.invalid',
                role_id=role.id, is_active=True, email_verified=True, profile_tier='player',
                active_campaigns_quota=4, storage_quota_gb=1)
    user.set_password(secrets.token_urlsafe(32))
    db.session.add(user)
    db.session.flush()
    db.session.add(Character(user_id=user.id, name='Borin Steinfaust mit einem sehr langen Beinamen aus dem Norden',
                             race='Zwerg', class_name='Kämpfer', level=5))
    token = create_access_token(identity=str(user.id))
    db.session.add(Session(user_id=user.id, token_jti=decode_token(token)['jti'], expires_at=utcnow() + timedelta(hours=1)))
    db.session.commit()
    result = {'user_ids': [user.id], 'users': {'player': {'id': user.id, 'username': user.username, 'token': token,
                                                          'csrf': get_csrf_token(token)}}}
    descriptor = os.open(PRIVATE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, 'w') as stream:
        json.dump(result, stream)
    print(json.dumps({'status': 'created', 'user_ids': result['user_ids'],
                      'credentials': 'protected manifest only; no tokens in output'}))


def credentials():
    with open(PRIVATE) as stream:
        sys.stdout.write(stream.read())


def cleanup():
    with open(PRIVATE) as stream:
        uids = json.load(stream)['user_ids']
    users = User.query.filter(User.id.in_(uids)).all()
    assert len(users) == 1 and users[0].username.startswith(PREFIX)
    assert Campaign.query.filter(Campaign.owner_id.in_(uids)).count() == 0, 'The night journey creates no campaigns'
    removed = {}
    for table in reversed(db.metadata.sorted_tables):
        clauses = [table.c.id.in_(uids)] if table.name == 'users' else []
        clauses += [table.c[column].in_(uids) for column in USER_COLUMNS if column in table.c]
        if clauses:
            count = db.session.execute(delete(table).where(or_(*clauses))).rowcount
            if count:
                removed[table.name] = count
    db.session.commit()
    db.session.expire_all()
    assert User.query.filter(User.id.in_(uids)).count() == 0
    os.unlink(PRIVATE)
    print(json.dumps({'status': 'pass', 'scope': f'only the {PREFIX} user and rows it owns',
                      'removed': removed, 'container_credentials_removed': True}))


with app.app_context():
    {'create': create, 'credentials': credentials, 'cleanup': cleanup}[sys.argv[1]]()
