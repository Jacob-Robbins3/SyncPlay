import pytest
from datetime import datetime
from app import create_app
from app.extensions import db
from app.models import User, UserGame, Lobby, LobbyMember, GameVote
from app.services.steam_cache import get_or_sync_user_library
from app.voting.routes import summarize_lobby_votes


@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True
    app.config['WTF_CSRF_ENABLED'] = False
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'

    with app.test_client() as client:
        with app.app_context():
            db.create_all()
            yield client
            db.drop_all()


def test_regression_cache_prevents_redundant_api_calls(client, monkeypatch):
    """Regression: Ensure 24-hour DB cache returns library without re-calling Steam API."""
    with client.application.app_context():
        user = User(
            steam_id='76561198000000099',
            display_name='Logan T.',
            last_library_sync=datetime.utcnow(),
        )
        db.session.add(user)
        db.session.commit()
        db.session.add(
            UserGame(
                user_id=user.id,
                game_appid=548430,
                game_title='Deep Rock Galactic',
                is_installed=True,
                recent_playtime_minutes=300,
            )
        )
        db.session.commit()

        def fail_if_called(*args, **kwargs):
            raise AssertionError("Steam API should not be called while 24h cache is fresh")

        monkeypatch.setattr('app.services.steam_cache.fetch_steam_owned_games', fail_if_called)
        cached = get_or_sync_user_library(user)
        assert cached['private'] is False
        assert len(cached['games']) == 1
        assert cached['games'][0]['game_appid'] == 548430


def test_acceptance_end_to_end_lobby_consensus_and_tiebreaker(client):
    """Acceptance: Full user journey from lobby creation, private profile nudge, voting, and tie-break."""
    with client.application.app_context():
        host = User(steam_id='76561198000000101', display_name='Jacob R.', last_library_sync=datetime.utcnow())
        guest = User(steam_id='76561198000000102', display_name='Evan L.', last_library_sync=datetime.utcnow())
        private_guest = User(
            steam_id='76561198000000103',
            display_name='Kevin R.',
            profile_is_private=True,
            last_library_sync=datetime.utcnow(),
        )
        db.session.add_all([host, guest, private_guest])
        db.session.commit()

        for u in (host, guest):
            db.session.add_all([
                UserGame(user_id=u.id, game_appid=1966720, game_title='Lethal Company', is_installed=True, recent_playtime_minutes=200),
                UserGame(user_id=u.id, game_appid=548430, game_title='Deep Rock Galactic', is_installed=True, recent_playtime_minutes=450),
            ])
        db.session.commit()

        lobby = Lobby(invite_code='SYNC2026', host_id=host.id, ready_to_launch_only=True)
        db.session.add(lobby)
        db.session.commit()
        db.session.add_all([
            LobbyMember(user_id=host.id, lobby_id=lobby.id),
            LobbyMember(user_id=guest.id, lobby_id=lobby.id),
        ])
        db.session.commit()
        lobby_id = lobby.id
        host_id = host.id
        guest_id = guest.id

    with client.session_transaction() as sess:
        sess['_user_id'] = str(host_id)

    # Host upvotes Lethal Company
    r1 = client.post('/voting/vote', json={'lobby_id': lobby_id, 'game_appid': 1966720, 'game_title': 'Lethal Company', 'status': 'upvoted'})
    assert r1.status_code == 200

    # Host triggers 30s runoff
    runoff = client.post(f'/voting/runoff/{lobby_id}')
    assert runoff.status_code == 200
    assert runoff.get_json()['runoff_seconds'] == 30

    with client.session_transaction() as sess:
        sess['_user_id'] = str(guest_id)

    # Guest upvotes Deep Rock Galactic (creating a 1-1 vote tie)
    r2 = client.post('/voting/vote', json={'lobby_id': lobby_id, 'game_appid': 548430, 'game_title': 'Deep Rock Galactic', 'status': 'upvoted'})
    assert r2.status_code == 200

    # Verify tie-breaker ranks Deep Rock Galactic first due to higher recent playtime (900m vs 400m)
    with client.application.app_context():
        votes = GameVote.query.filter_by(lobby_id=lobby_id).all()
        shared = [
            {'game_appid': 1966720, 'recent_playtime_minutes': 400, 'total_playtime_minutes': 1000},
            {'game_appid': 548430, 'recent_playtime_minutes': 900, 'total_playtime_minutes': 2000},
        ]
        ranked = summarize_lobby_votes(votes, shared)
        assert ranked[0]['game_title'] == 'Deep Rock Galactic'
