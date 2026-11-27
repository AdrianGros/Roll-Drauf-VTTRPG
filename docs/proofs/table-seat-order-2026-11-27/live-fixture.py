"""Create/verify/remove the synthetic table-seat QA data in production; credentials stay outside Git.

Run inside the app container: docker exec -i roll-drauf-vtt-app-1 python - create|verify|cleanup < live-fixture.py
Two QA users and one QA campaign they own (map, an in-progress session with one monster token for
combat, a paused session, one character).
The cleanup removes only rows of these manifest users and this campaign, and refuses anything else.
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
from vtt.models import (Campaign, CampaignMap, CampaignMember, Character, CombatEncounter, GameSession,
                        Role, SceneStack, Session, SessionState, TableContext, TokenState, User)
from vtt.play.service import ensure_session_state
from vtt.utils.time import utcnow

PRIVATE = '/tmp/table-seat-order-credentials.json'
PREFIX = 'qa_feedback_seat_'
CAMPAIGN = 'QA Feedback seat order '
USER_COLUMNS = ['user_id', 'owner_id', 'owner_user_id', 'created_by', 'updated_by', 'author_user_id',
                'assigned_by_user_id', 'started_by', 'ended_by']
app = create_app('production')


def member(campaign, user, role):
    db.session.add(CampaignMember(campaign_id=campaign.id, user_id=user.id, campaign_role=role, status='active',
                                  invited_by=campaign.owner_id, invited_at=utcnow(), accepted_at=utcnow(),
                                  joined_at=utcnow()))


def create():
    assert not os.path.exists(PRIVATE), 'Existing QA manifest must be cleaned up first'
    suffix = secrets.token_hex(5)
    users = {}
    for kind, role_name in [('dm', 'DM'), ('player', 'Player')]:
        role = Role.query.filter_by(name=role_name).one()
        user = User(username=f'{PREFIX}{kind}_{suffix}', email=f'{PREFIX}{kind}_{suffix}@example.invalid',
                    role_id=role.id, is_active=True, email_verified=True, profile_tier=kind,
                    active_campaigns_quota=4, storage_quota_gb=1)
        user.set_password(secrets.token_urlsafe(32))
        db.session.add(user)
        db.session.flush()
        users[kind] = user
    dm, player = users['dm'], users['player']
    campaign = Campaign(name=f'{CAMPAIGN}{suffix}', owner_id=dm.id, status='active', max_players=6,
                        description='Temporary isolated technical acceptance')
    db.session.add(campaign)
    db.session.flush()
    member(campaign, dm, 'DM')
    member(campaign, player, 'Player')
    map_ = CampaignMap(campaign_id=campaign.id, name='QA seat map', width=30, height=20, created_by=dm.id)
    db.session.add(map_)
    db.session.flush()
    table = GameSession(campaign_id=campaign.id, name='QA seat table', status='in_progress', map_id=map_.id)
    prep = GameSession(campaign_id=campaign.id, name='QA seat prep', status='paused')
    character = Character(user_id=player.id, campaign_id=campaign.id, name='QA seat character')
    db.session.add_all([table, prep, character])
    db.session.flush()
    state = ensure_session_state(campaign, table)
    db.session.add(TokenState(session_state_id=state.id, campaign_id=campaign.id, game_session_id=table.id,
                              map_id=map_.id, owner_user_id=dm.id, name='QA seat monster', token_type='monster',
                              x=140, y=140, size=1, metadata_json={'position_mode': 'pixel'}, updated_by=dm.id,
                              version=1))
    result = {'user_ids': [dm.id, player.id], 'campaign_id': campaign.id, 'table_session_id': table.id,
              'prep_session_id': prep.id, 'character_id': character.id, 'users': {}}
    for kind, user in users.items():
        token = create_access_token(identity=str(user.id))
        db.session.add(Session(user_id=user.id, token_jti=decode_token(token)['jti'],
                               expires_at=utcnow() + timedelta(hours=1)))
        result['users'][kind] = {'id': user.id, 'username': user.username, 'token': token, 'csrf': get_csrf_token(token)}
    db.session.commit()
    descriptor = os.open(PRIVATE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, 'w') as stream:
        json.dump(result, stream)
    print(json.dumps({'status': 'created', 'user_ids': result['user_ids'], 'campaign_id': campaign.id,
                      'credentials': 'protected manifest only; no tokens in output'}))


def credentials():
    with open(PRIVATE) as stream:
        sys.stdout.write(stream.read())


def verify():
    with open(PRIVATE) as stream:
        fixture = json.load(stream)
    modes = {}
    for kind, entry in fixture['users'].items():
        rows = TableContext.query.filter_by(user_id=entry['id']).order_by(TableContext.id).all()
        modes[kind] = [[row.game_session_id, row.mode] for row in rows]
    table, prep = fixture['table_session_id'], fixture['prep_session_id']
    # The DM read first (Player seat), then wrote (DM seat); the Player was refused the DM seat
    # once, which creates no context, and wrote as Player.
    assert [mode for sid, mode in modes['dm'] if sid == table] == ['player', 'dm'], modes
    assert [mode for sid, mode in modes['player'] if sid == prep] == ['player'], modes
    assert all(mode == 'player' for _, mode in modes['player']), modes
    print(json.dumps({'status': 'pass', 'context_modes': modes}))


def cleanup():
    with open(PRIVATE) as stream:
        fixture = json.load(stream)
    uids, cid = fixture['user_ids'], fixture['campaign_id']
    users = User.query.filter(User.id.in_(uids)).all()
    assert len(users) == 2 and all(user.username.startswith(PREFIX) for user in users)
    campaign = db.session.get(Campaign, cid)
    assert campaign and campaign.name.startswith(CAMPAIGN) and campaign.owner_id in uids
    assert {m.user_id for m in CampaignMember.query.filter_by(campaign_id=cid)} <= set(uids), 'A real user joined'
    assert Campaign.query.filter(Campaign.owner_id.in_(uids)).count() == 1
    sids = [row.id for row in GameSession.query.filter_by(campaign_id=cid)]
    mids = [row.id for row in CampaignMap.query.filter_by(campaign_id=cid)]
    stacks = [row.id for row in SceneStack.query.filter_by(campaign_id=cid)]
    states = [row.id for row in SessionState.query.filter_by(campaign_id=cid)]
    SceneStack.query.filter_by(campaign_id=cid).update({'active_layer_id': None}, synchronize_session=False)
    CombatEncounter.query.filter_by(campaign_id=cid).update({'active_token_id': None}, synchronize_session=False)
    db.session.flush()
    removed = {}
    for table in reversed(db.metadata.sorted_tables):
        clauses = []
        if table.name == 'users':
            clauses.append(table.c.id.in_(uids))
        if table.name == 'campaigns':
            clauses.append(table.c.id == cid)
        if table.name == 'game_sessions':
            clauses.append(table.c.id.in_(sids))
        if table.name == 'initiative_rounds' and sids:
            clauses.append(table.c.session_id.in_(sids))
        for column, values in [('campaign_id', [cid]), ('map_id', mids), ('game_session_id', sids),
                               ('scene_stack_id', stacks), ('session_state_id', states)]:
            if column in table.c and values:
                clauses.append(table.c[column].in_(values))
        clauses += [table.c[column].in_(uids) for column in USER_COLUMNS if column in table.c]
        if clauses:
            count = db.session.execute(delete(table).where(or_(*clauses))).rowcount
            if count:
                removed[table.name] = count
    db.session.commit()
    db.session.expire_all()
    assert User.query.filter(User.id.in_(uids)).count() == 0
    assert db.session.get(Campaign, cid) is None
    os.unlink(PRIVATE)
    print(json.dumps({'status': 'pass', 'scope': f'only the two {PREFIX} users, their QA campaign and rows they own',
                      'removed': removed, 'container_credentials_removed': True}))


with app.app_context():
    {'create': create, 'credentials': credentials, 'verify': verify, 'cleanup': cleanup}[sys.argv[1]]()
