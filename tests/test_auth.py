import pytest
from app import create_app
from app.extensions import db
from app.models import User, UserGame
from app.services.steam_cache import update_local_install_state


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


def test_index_route(client):
    response = client.get('/')
    assert response.status_code == 200


def test_desktop_helper_install_sync(client):
    with client.application.app_context():
        user = User(steam_id='76561198000000001', display_name='Evan L.')
        db.session.add(user)
        db.session.commit()
        db.session.add(UserGame(user_id=user.id, game_appid=1966720, game_title='Lethal Company', is_installed=False))
        db.session.commit()

        update_local_install_state(
            user,
            installed_appids=[1966720],
            cross_launcher_games=[
                {'game_appid': 999001, 'game_title': 'Rocket League', 'launcher': 'epic', 'is_installed': True}
            ],
        )
        games = UserGame.query.filter_by(user_id=user.id).all()
        assert len(games) == 2
        assert all(g.is_installed for g in games)
