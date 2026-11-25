"""M4 Tests: Campaign endpoints."""

from datetime import datetime, timedelta

import pytest

from vtt import create_app
from vtt.extensions import db
from vtt.models import Campaign, CampaignMember, GameSession, InviteToken, Role, User
from tests.play_shared import enter_table


def _login(client, username, password="Password123!"):
    response = client.post(
        "/api/auth/login",
        json={"username": username, "password": password},
    )
    assert response.status_code == 200
    return response


def _create_campaign(owner_user, name="Test Campaign", is_discoverable=False, max_players=6):
    campaign = Campaign(
        name=name,
        description="A test campaign",
        owner_id=owner_user.id,
        status="active",
        max_players=max_players,
        is_discoverable=is_discoverable,
    )
    db.session.add(campaign)
    db.session.flush()

    owner_member = CampaignMember(
        campaign_id=campaign.id,
        user_id=owner_user.id,
        campaign_role="DM",
        status="active",
        joined_at=datetime.utcnow(),
        invited_at=datetime.utcnow(),
        accepted_at=datetime.utcnow(),
        invited_by=owner_user.id,
    )
    db.session.add(owner_member)
    db.session.commit()
    return campaign


@pytest.fixture
def app():
    app = create_app(config_name="testing")
    with app.app_context():
        db.create_all()
        for role_name in ["Player", "DM", "Admin"]:
            db.session.add(Role(name=role_name))
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def dm_user(app):
    user = User(username="dm_test", email="dm@test.com", role_id=2)
    user.set_password("Password123!")
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture
def player_user(app):
    user = User(username="player_test", email="player@test.com", role_id=1)
    user.set_password("Password123!")
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture
def other_user(app):
    user = User(username="other_test", email="other@test.com", role_id=1)
    user.set_password("Password123!")
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture
def dm_client(app, dm_user):
    client = app.test_client()
    _login(client, "dm_test")
    return client


@pytest.fixture
def player_client(app, player_user):
    client = app.test_client()
    _login(client, "player_test")
    return client


@pytest.fixture
def other_client(app, other_user):
    client = app.test_client()
    _login(client, "other_test")
    return client


class TestCampaignCRUD:
    def test_create_campaign(self, dm_client):
        response = dm_client.post(
            "/api/campaigns",
            json={"name": "Dragon Quest", "description": "Slay dragons", "max_players": 6},
        )
        assert response.status_code == 201
        data = response.get_json()
        assert data["name"] == "Dragon Quest"
        assert data["status"] == "active"
        assert data["is_owner"] is True

    def test_create_campaign_requires_name(self, dm_client):
        response = dm_client.post(
            "/api/campaigns",
            json={"name": "   ", "description": "No title", "max_players": 6},
        )

        assert response.status_code == 400
        assert response.get_json()["error"] == "campaign name required"

    def test_create_campaign_rejects_out_of_range_max_players(self, dm_client):
        response = dm_client.post(
            "/api/campaigns",
            json={"name": "Too Big", "description": "Overflow", "max_players": 21},
        )

        assert response.status_code == 400
        assert response.get_json()["error"] == "max_players must be between 2 and 20"

    def test_create_campaign_defaults_to_not_discoverable(self, dm_client):
        """F2: campaigns are private (not discoverable) by default when the field is omitted."""
        response = dm_client.post(
            "/api/campaigns",
            json={"name": "Secret Dungeon", "description": "Shh", "max_players": 6},
        )
        assert response.status_code == 201
        data = response.get_json()
        assert data["is_discoverable"] is False

    def test_create_campaign_can_opt_into_discoverable(self, dm_client):
        """F2: is_discoverable=True in the create payload is honored and stored."""
        response = dm_client.post(
            "/api/campaigns",
            json={"name": "Open Table", "max_players": 6, "is_discoverable": True},
        )
        assert response.status_code == 201
        data = response.get_json()
        assert data["is_discoverable"] is True

    def test_get_campaign_details_success(self, dm_client, dm_user):
        campaign = _create_campaign(dm_user)
        response = dm_client.get(f"/api/campaigns/{campaign.id}")
        assert response.status_code == 200
        data = response.get_json()
        assert data["campaign"]["id"] == campaign.id
        assert "members" in data
        assert "sessions" in data

    def test_get_campaign_details_forbidden_for_non_member(self, player_client, dm_user):
        campaign = _create_campaign(dm_user)
        response = player_client.get(f"/api/campaigns/{campaign.id}")
        assert response.status_code == 403

    def test_list_my_campaigns(self, dm_client, dm_user):
        _create_campaign(dm_user, name="Mine")
        response = dm_client.get("/api/campaigns/mine")
        assert response.status_code == 200
        data = response.get_json()
        assert len(data["campaigns"]) == 1
        assert data["campaigns"][0]["name"] == "Mine"

    def test_update_campaign(self, dm_client, dm_user):
        campaign = _create_campaign(dm_user)
        response = dm_client.put(
            f"/api/campaigns/{campaign.id}",
            json={"name": "Updated Campaign", "status": "paused", "max_players": 8},
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["name"] == "Updated Campaign"
        assert data["status"] == "paused"
        assert data["max_players"] == 8

    def test_update_campaign_forbidden_for_player(self, player_client, dm_user, player_user):
        campaign = _create_campaign(dm_user)
        db.session.add(
            CampaignMember(
                campaign_id=campaign.id,
                user_id=player_user.id,
                campaign_role="Player",
                status="active",
                joined_at=datetime.utcnow(),
            )
        )
        db.session.commit()

        response = player_client.put(
            f"/api/campaigns/{campaign.id}",
            json={"name": "Not Allowed"},
        )
        assert response.status_code == 403

    def test_delete_campaign_soft_delete(self, dm_client, dm_user):
        campaign = _create_campaign(dm_user)
        response = dm_client.delete(f"/api/campaigns/{campaign.id}")
        assert response.status_code == 200

        deleted = Campaign.query.get(campaign.id)
        assert deleted is not None
        assert deleted.deleted_at is not None

    def test_delete_campaign_forbidden_for_non_owner(self, player_client, dm_user, player_user):
        campaign = _create_campaign(dm_user)
        db.session.add(
            CampaignMember(
                campaign_id=campaign.id,
                user_id=player_user.id,
                campaign_role="Player",
                status="active",
                joined_at=datetime.utcnow(),
            )
        )
        db.session.commit()

        response = player_client.delete(f"/api/campaigns/{campaign.id}")
        assert response.status_code == 403


class TestCampaignListVisibility:
    """F2: GET /api/campaigns (the 'Alle' browse tab) must not leak private campaigns."""

    def test_private_campaign_from_another_user_is_hidden_from_non_member(
        self, dm_client, dm_user, other_user
    ):
        _create_campaign(other_user, name="Other's Private Game", is_discoverable=False)

        response = dm_client.get("/api/campaigns")
        assert response.status_code == 200
        names = [c["name"] for c in response.get_json()]
        assert "Other's Private Game" not in names

    def test_discoverable_campaign_from_another_user_is_visible(
        self, dm_client, dm_user, other_user
    ):
        _create_campaign(other_user, name="Other's Open Table", is_discoverable=True)

        response = dm_client.get("/api/campaigns")
        assert response.status_code == 200
        names = [c["name"] for c in response.get_json()]
        assert "Other's Open Table" in names

    def test_own_private_campaign_is_always_visible_to_owner(self, dm_client, dm_user):
        _create_campaign(dm_user, name="My Private Game", is_discoverable=False)

        response = dm_client.get("/api/campaigns")
        assert response.status_code == 200
        names = [c["name"] for c in response.get_json()]
        assert "My Private Game" in names

    def test_joined_private_campaign_is_visible_to_member(
        self, dm_client, dm_user, player_client, player_user
    ):
        campaign = _create_campaign(dm_user, name="Joined Private Game", is_discoverable=False)
        db.session.add(
            CampaignMember(
                campaign_id=campaign.id,
                user_id=player_user.id,
                campaign_role="Player",
                status="active",
                joined_at=datetime.utcnow(),
            )
        )
        db.session.commit()

        response = player_client.get("/api/campaigns")
        assert response.status_code == 200
        names = [c["name"] for c in response.get_json()]
        assert "Joined Private Game" in names

    def test_invited_but_not_yet_accepted_member_does_not_see_private_campaign(
        self, dm_client, dm_user, player_client, player_user
    ):
        campaign = _create_campaign(dm_user, name="Pending Invite Game", is_discoverable=False)
        db.session.add(
            CampaignMember(
                campaign_id=campaign.id,
                user_id=player_user.id,
                campaign_role="Player",
                status="invited",
            )
        )
        db.session.commit()

        response = player_client.get("/api/campaigns")
        assert response.status_code == 200
        names = [c["name"] for c in response.get_json()]
        assert "Pending Invite Game" not in names


class TestCampaignInvites:
    def test_get_invite_link_no_username_required(self, dm_client, dm_user):
        campaign = _create_campaign(dm_user)

        response = dm_client.post(f"/api/campaigns/{campaign.id}/invite", json={})
        assert response.status_code == 201
        data = response.get_json()
        assert "invite_token" in data
        assert data["use_count"] == 0
        assert data["max_uses"] == 5

    def test_get_invite_link_reuses_existing_link(self, dm_client, dm_user):
        campaign = _create_campaign(dm_user)

        first = dm_client.post(f"/api/campaigns/{campaign.id}/invite", json={})
        second = dm_client.post(f"/api/campaigns/{campaign.id}/invite", json={})

        assert first.status_code == 201
        assert second.status_code == 201
        assert first.get_json()["invite_token"] == second.get_json()["invite_token"]

    def test_get_invite_link_forbidden_for_non_dm(self, player_client, dm_user):
        campaign = _create_campaign(dm_user)
        response = player_client.post(f"/api/campaigns/{campaign.id}/invite", json={})
        assert response.status_code == 403

    def test_accept_invite_files_pending_request(self, dm_client, player_client, dm_user, player_user):
        campaign = _create_campaign(dm_user)
        invite_response = dm_client.post(f"/api/campaigns/{campaign.id}/invite", json={})
        token = invite_response.get_json()["invite_token"]

        response = player_client.post(
            f"/api/campaigns/{campaign.id}/accept-invite",
            json={"token": token},
        )
        assert response.status_code == 202
        assert response.get_json()["status"] == "pending"

        member = CampaignMember.query.filter_by(campaign_id=campaign.id, user_id=player_user.id).first()
        assert member is not None
        assert member.status == "pending"
        assert member.accepted_at is None

        invite = InviteToken.query.filter_by(campaign_id=campaign.id, token=token).first()
        assert invite.use_count == 1
        assert invite.used_at is None  # still 4 uses left

    def test_accept_invite_twice_conflicts(self, dm_client, player_client, dm_user, player_user):
        campaign = _create_campaign(dm_user)
        token = dm_client.post(f"/api/campaigns/{campaign.id}/invite", json={}).get_json()["invite_token"]

        player_client.post(f"/api/campaigns/{campaign.id}/accept-invite", json={"token": token})
        second = player_client.post(f"/api/campaigns/{campaign.id}/accept-invite", json={"token": token})

        assert second.status_code == 409

    def test_accept_invite_invalid_token(self, player_client, dm_user):
        campaign = _create_campaign(dm_user)
        response = player_client.post(
            f"/api/campaigns/{campaign.id}/accept-invite",
            json={"token": "invalid-token"},
        )
        assert response.status_code == 400

    def test_link_expires_after_max_uses(self, dm_client, player_client, dm_user, player_user):
        campaign = _create_campaign(dm_user)
        token_value = dm_client.post(f"/api/campaigns/{campaign.id}/invite", json={}).get_json()["invite_token"]
        token = InviteToken.query.filter_by(campaign_id=campaign.id, token=token_value).first()
        token.max_uses = 1
        db.session.commit()

        first = player_client.post(f"/api/campaigns/{campaign.id}/accept-invite", json={"token": token_value})
        assert first.status_code == 202

        db.session.refresh(token)
        assert token.use_count == 1
        assert token.is_valid() is False

        response = dm_client.get(f"/api/campaigns/{campaign.id}/invites")
        assert response.get_json()["invite_link"] is None

    def test_list_invites_reflects_use_count(self, dm_client, player_client, dm_user):
        campaign = _create_campaign(dm_user)
        token = dm_client.post(f"/api/campaigns/{campaign.id}/invite", json={}).get_json()["invite_token"]
        player_client.post(f"/api/campaigns/{campaign.id}/accept-invite", json={"token": token})

        response = dm_client.get(f"/api/campaigns/{campaign.id}/invites")
        assert response.status_code == 200
        invite_link = response.get_json()["invite_link"]
        assert invite_link["invite_token"] == token
        assert invite_link["use_count"] == 1

    def test_list_invites_forbidden_for_non_dm(self, dm_client, player_client, dm_user, player_user):
        campaign = _create_campaign(dm_user)
        response = player_client.get(f"/api/campaigns/{campaign.id}/invites")
        assert response.status_code == 403

    def test_approve_join_request(self, dm_client, player_client, dm_user, player_user):
        campaign = _create_campaign(dm_user)
        token = dm_client.post(f"/api/campaigns/{campaign.id}/invite", json={}).get_json()["invite_token"]
        player_client.post(f"/api/campaigns/{campaign.id}/accept-invite", json={"token": token})

        response = dm_client.post(f"/api/campaigns/{campaign.id}/join-requests/{player_user.id}/approve")
        assert response.status_code == 200

        member = CampaignMember.query.filter_by(campaign_id=campaign.id, user_id=player_user.id).first()
        assert member.status == "active"
        assert member.joined_at is not None

    def test_approve_join_request_no_pending_request(self, dm_client, dm_user, player_user):
        campaign = _create_campaign(dm_user)
        response = dm_client.post(f"/api/campaigns/{campaign.id}/join-requests/{player_user.id}/approve")
        assert response.status_code == 404

    def test_approve_join_request_campaign_full(self, dm_client, player_client, dm_user, player_user):
        campaign = _create_campaign(dm_user, max_players=1)  # DM alone already fills it
        token = dm_client.post(f"/api/campaigns/{campaign.id}/invite", json={}).get_json()["invite_token"]
        player_client.post(f"/api/campaigns/{campaign.id}/accept-invite", json={"token": token})

        response = dm_client.post(f"/api/campaigns/{campaign.id}/join-requests/{player_user.id}/approve")
        assert response.status_code == 409

    def test_deny_join_request_removes_it(self, dm_client, player_client, dm_user, player_user):
        campaign = _create_campaign(dm_user)
        token = dm_client.post(f"/api/campaigns/{campaign.id}/invite", json={}).get_json()["invite_token"]
        player_client.post(f"/api/campaigns/{campaign.id}/accept-invite", json={"token": token})

        response = dm_client.post(f"/api/campaigns/{campaign.id}/join-requests/{player_user.id}/deny")
        assert response.status_code == 200

        member = CampaignMember.query.filter_by(campaign_id=campaign.id, user_id=player_user.id).first()
        assert member is None

    def test_join_requests_forbidden_for_non_dm(self, dm_client, player_client, other_client, dm_user, player_user, other_user):
        campaign = _create_campaign(dm_user)
        token = dm_client.post(f"/api/campaigns/{campaign.id}/invite", json={}).get_json()["invite_token"]
        player_client.post(f"/api/campaigns/{campaign.id}/accept-invite", json={"token": token})

        response = other_client.post(f"/api/campaigns/{campaign.id}/join-requests/{player_user.id}/approve")
        assert response.status_code == 403

    def test_pending_member_has_no_campaign_access(self, dm_client, player_client, dm_user, player_user):
        """A pending join request must not grant any access before the DM
        approves it - _is_active_member (and everything gated on it) only
        ever recognizes status="active"."""
        campaign = _create_campaign(dm_user)
        token = dm_client.post(f"/api/campaigns/{campaign.id}/invite", json={}).get_json()["invite_token"]
        player_client.post(f"/api/campaigns/{campaign.id}/accept-invite", json={"token": token})

        response = player_client.get(f"/api/campaigns/{campaign.id}")
        assert response.status_code == 403

    def test_members_endpoint(self, dm_client, dm_user, player_user):
        campaign = _create_campaign(dm_user)
        db.session.add(
            CampaignMember(
                campaign_id=campaign.id,
                user_id=player_user.id,
                campaign_role="Player",
                status="active",
                joined_at=datetime.utcnow(),
            )
        )
        db.session.commit()

        response = dm_client.get(f"/api/campaigns/{campaign.id}/members")
        assert response.status_code == 200
        data = response.get_json()
        assert "members" in data
        assert len(data["members"]) >= 2

    def test_members_endpoint_forbidden(self, other_client, dm_user):
        campaign = _create_campaign(dm_user)
        response = other_client.get(f"/api/campaigns/{campaign.id}/members")
        assert response.status_code == 403


class TestGameSessions:
    def test_create_session(self, dm_client, dm_user):
        campaign = _create_campaign(dm_user)
        scheduled = (datetime.utcnow() + timedelta(days=1)).isoformat()
        response = dm_client.post(
            f"/api/campaigns/{campaign.id}/sessions",
            json={"name": "Session 1", "scheduled_at": scheduled, "duration_minutes": 180},
        )
        assert response.status_code == 201
        data = response.get_json()
        assert data["name"] == "Session 1"
        assert data["status"] == "scheduled"

    def test_list_sessions(self, dm_client, dm_user):
        campaign = _create_campaign(dm_user)
        session = GameSession(campaign_id=campaign.id, name="Session Alpha", status="scheduled")
        db.session.add(session)
        db.session.commit()

        response = dm_client.get(f"/api/campaigns/{campaign.id}/sessions")
        assert response.status_code == 200
        data = response.get_json()
        assert len(data["sessions"]) == 1
        assert data["sessions"][0]["name"] == "Session Alpha"

    def test_start_session(self, dm_client, dm_user):
        campaign = _create_campaign(dm_user)
        session = GameSession(campaign_id=campaign.id, name="Session Start", status="scheduled")
        db.session.add(session)
        db.session.commit()
        enter_table(dm_client, campaign, session, "dm")

        response = dm_client.post(f"/api/campaigns/{campaign.id}/sessions/{session.id}/start")
        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "in_progress"
        assert data["started_at"] is not None

    def test_end_session(self, dm_client, dm_user):
        campaign = _create_campaign(dm_user)
        session = GameSession(
            campaign_id=campaign.id,
            name="Session End",
            status="in_progress",
            started_at=datetime.utcnow(),
        )
        db.session.add(session)
        db.session.commit()
        enter_table(dm_client, campaign, session, "dm")

        response = dm_client.post(f"/api/campaigns/{campaign.id}/sessions/{session.id}/end")
        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "completed"

    def test_start_session_conflict_when_other_active_exists(self, dm_client, dm_user):
        campaign = _create_campaign(dm_user)
        session_one = GameSession(campaign_id=campaign.id, name="Session 1", status="scheduled")
        session_two = GameSession(campaign_id=campaign.id, name="Session 2", status="scheduled")
        db.session.add_all([session_one, session_two])
        db.session.commit()

        enter_table(dm_client, campaign, session_one, "dm")
        first_start = dm_client.post(f"/api/campaigns/{campaign.id}/sessions/{session_one.id}/start")
        enter_table(dm_client, campaign, session_two, "dm")
        second_start = dm_client.post(f"/api/campaigns/{campaign.id}/sessions/{session_two.id}/start")

        assert first_start.status_code == 200
        assert second_start.status_code == 409

    def test_end_session_conflict_wrong_state(self, dm_client, dm_user):
        campaign = _create_campaign(dm_user)
        session = GameSession(campaign_id=campaign.id, name="Session Pending", status="scheduled")
        db.session.add(session)
        db.session.commit()
        enter_table(dm_client, campaign, session, "dm")

        response = dm_client.post(f"/api/campaigns/{campaign.id}/sessions/{session.id}/end")
        assert response.status_code == 409
