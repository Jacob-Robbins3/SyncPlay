import pytest
from app import create_app
from app.extensions import db
from app.models import User, Lobby, LobbyMember, UserGame


@pytest.fixture
def app_ctx():
    app = create_app()
    app.config['TESTING'] = True
    app.config['WTF_CSRF_ENABLED'] = False
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'

    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()


def test_discord_slash_trigger_and_hard_veto(app_ctx):
    client = app_ctx.test_client()

    # 1. Trigger /syncplay from Discord
    res = client.post(
        '/discord/interactions',
        json={
            'type': 2,
            'channel_id': 'vc-101',
            'guild_id': 'guild-1',
            'steam_id': '76561198000000010',
            'member': {'user': {'id': 'u1', 'username': 'Kaitlin T.'}},
            'data': {'name': 'syncplay'},
        },
    )
    assert res.status_code == 200
    body = res.get_json()
    lobby_id = body['data']['lobby_id']

    # 2. Authenticate user and test Hard Veto 1-per-player cap
    user = User.query.filter_by(steam_id='76561198000000010').first()
    with client.session_transaction() as sess:
        sess['_user_id'] = str(user.id)

    v1 = client.post('/voting/vote', json={'lobby_id': lobby_id, 'game_appid': 100, 'game_title': 'Game A', 'status': 'vetoed'})
    assert v1.status_code == 200

    v2 = client.post('/voting/vote', json={'lobby_id': lobby_id, 'game_appid': 200, 'game_title': 'Game B', 'status': 'vetoed'})
    assert v2.status_code == 409
