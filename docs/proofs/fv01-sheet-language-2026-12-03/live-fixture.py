"""Create/remove the two synthetic FV01 sheet-language QA accounts in production; credentials stay outside Git.

Run inside the app container: docker exec -i roll-drauf-vtt-app-1 python - create|cleanup < live-fixture.py
The cleanup removes rows only for the two manifest users, and refuses anything else.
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

PRIVATE = '/tmp/fv01-sheet-language-credentials.json'
PREFIX = 'qa_feedback_fv01_sheet_'
USER_COLUMNS = ['user_id', 'owner_id', 'owner_user_id', 'created_by', 'updated_by', 'author_user_id']
app = create_app('production')


def wizard_state(data, name="Mira Eulenfeder"):
    cantrips = [sid for sid in data["spellLists"]["wizard"] if data["spells"][sid]["level"] == 0][:4]
    book = [sid for sid in data["spellLists"]["wizard"] if 1 <= data["spells"][sid]["level"] <= 3][:14]
    return {
        "abilityMethod": "manual",
        "abilityBase": {"str": 8, "dex": 12, "con": 13, "int": 15, "wis": 14, "cha": 10},
        "levels": [{"classKey": "wizard"}] * 5,
        "background": {"id": "character-origins.backgrounds.sage", "abilityBonus": {"int": 2, "con": 1}},
        "species": {"id": "character-origins.species.halfling", "choices": {}},
        "subclasses": {"wizard": "classes.wizard.subclass-evoker"},
        "skills": {"class": ["heilkunde", "nachforschungen"], "expertise": ["arkane-kunde"]},
        "advancements": [{"classKey": "wizard", "classLevel": 4, "kind": "asi", "increases": {"int": 2}}],
        "spells": {"wizard": {"cantrips": cantrips, "spellbook": book, "prepared": book[:9]}},
        "identity": {"name": name, "alignment": "neutral-gut", "backstory": "Fand eine Eule."},
    }

def create():
    assert not os.path.exists(PRIVATE), 'Existing QA manifest must be cleaned up first'
    from vtt.rules_content.creator_rules import load_creator_data, evaluate
    from vtt.rules_content.creator_drafts import character_values
    from vtt.characters.srd_inventory import add_catalog_item
    data = load_creator_data()
    suffix = secrets.token_hex(5)
    result = {'users': {}}
    for kind, role_name in [('dm', 'DM'), ('player', 'Player')]:
        role = Role.query.filter_by(name=role_name).one()
        user = User(username=f'{PREFIX}{kind}_{suffix}', email=f'{PREFIX}{kind}_{suffix}@example.invalid',
                    role_id=role.id, is_active=True, email_verified=True, profile_tier=kind,
                    active_campaigns_quota=4, storage_quota_gb=1)
        user.set_password(secrets.token_urlsafe(32))
        db.session.add(user)
        db.session.flush()
        token = create_access_token(identity=str(user.id))
        db.session.add(Session(user_id=user.id, token_jti=decode_token(token)['jti'],
                               expires_at=utcnow() + timedelta(hours=1)))
        result['users'][kind] = {'id': user.id, 'username': user.username, 'token': token, 'csrf': get_csrf_token(token)}
        state = wizard_state(data, name=f'{PREFIX}{kind}_{suffix}')
        values = character_values(data, state, evaluate(data, state), draft_id=1, finalized_at=utcnow().isoformat()+'Z')
        character = Character(user_id=user.id, **values)
        db.session.add(character)
        db.session.flush()
        add_catalog_item(character, 'equipment.coins-and-weapons.weapons-simple-melee.dolch')
        leather = add_catalog_item(character, 'equipment.armor.armor-light.lederruestung')[0]
        leather.name = 'Omas Lederwams'
        leather.cost = '3 Hühner'
        result['users'][kind]['character_id'] = character.id
    db.session.commit()
    result['user_ids'] = [entry['id'] for entry in result['users'].values()]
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
    assert len(users) == 2 and all(user.username.startswith(PREFIX) for user in users)
    assert Campaign.query.filter(Campaign.owner_id.in_(uids)).count() == 0, 'The FV01 sheet-language journey creates no campaigns'
    characters = Character.query.filter(Character.user_id.in_(uids)).all()
    assert characters and all(char.name.startswith(PREFIX) for char in characters)
    cids = [char.id for char in characters]
    removed = {}
    for table in reversed(db.metadata.sorted_tables):
        clauses = [table.c.id.in_(uids)] if table.name == 'users' else []
        clauses += [table.c[column].in_(uids) for column in USER_COLUMNS if column in table.c]
        if 'character_id' in table.c:
            clauses.append(table.c.character_id.in_(cids))
        if clauses:
            count = db.session.execute(delete(table).where(or_(*clauses))).rowcount
            if count:
                removed[table.name] = count
    db.session.commit()
    db.session.expire_all()
    assert User.query.filter(User.id.in_(uids)).count() == 0
    os.unlink(PRIVATE)
    print(json.dumps({'status': 'pass', 'scope': f'only the two {PREFIX} users and rows they own',
                      'removed': removed, 'container_credentials_removed': True}))


with app.app_context():
    {'create': create, 'credentials': credentials, 'cleanup': cleanup}[sys.argv[1]]()
