import json
from datetime import datetime, timedelta
import requests
from flask import current_app
from app.extensions import db
from app.models import User, UserGame

try:
    import redis
except ImportError:
    redis = None


def _get_redis_client():
    redis_url = current_app.config.get('REDIS_URL')
    if not redis_url or redis is None:
        return None
    try:
        client = redis.from_url(redis_url, decode_responses=True)
        client.ping()
        return client
    except Exception:
        return None


def fetch_steam_owned_games(steam_id, api_key=None):
    """Fetch owned games from Steam Web API; detects private profiles when empty."""
    api_key = api_key or current_app.config.get('STEAM_API_KEY')
    if not api_key:
        return None

    url = 'https://api.steampowered.com/IPlayerService/GetOwnedGames/v0001/'
    params = {
        'key': api_key,
        'steamid': steam_id,
        'include_appinfo': 1,
        'include_played_free_games': 1,
        'format': 'json',
    }
    resp = requests.get(url, params=params, timeout=10)
    resp.raise_for_status()
    response_body = resp.json().get('response', {})
    games = response_body.get('games', [])

    if not games:
        return {'private': True, 'games': []}

    normalized = [
        {
            'game_appid': g['appid'],
            'game_title': g.get('name', f"App {g['appid']}"),
            'launcher': 'steam',
            'is_installed': False,
            'is_crossplay': False,
            'playtime_minutes': g.get('playtime_forever', 0),
            'recent_playtime_minutes': g.get('playtime_2weeks', 0),
            'tags': 'co-op,multiplayer',
            'max_players': 4,
        }
        for g in games
    ]
    return {'private': False, 'games': normalized}


def get_or_sync_user_library(user, force_refresh=False):
    """
    24-hour cached library loader (Redis -> SQLite DB -> Steam API).
    Prevents Steam API rate-limit throttling across 10+ player lobbies.
    """
    ttl = current_app.config.get('LIBRARY_CACHE_TTL_SECONDS', 86400)
    cache_key = f"syncplay:library:{user.steam_id}"
    r_client = _get_redis_client()

    if not force_refresh and r_client:
        cached_raw = r_client.get(cache_key)
        if cached_raw:
            payload = json.loads(cached_raw)
            user.profile_is_private = payload.get('private', False)
            return payload

    if not force_refresh and user.last_library_sync:
        if datetime.utcnow() - user.last_library_sync < timedelta(seconds=ttl):
            existing = UserGame.query.filter_by(user_id=user.id).all()
            if existing or user.profile_is_private:
                games_data = [
                    {
                        'game_appid': g.game_appid,
                        'game_title': g.game_title,
                        'launcher': g.launcher,
                        'is_installed': g.is_installed,
                        'is_crossplay': g.is_crossplay,
                        'playtime_minutes': g.playtime_minutes,
                        'recent_playtime_minutes': g.recent_playtime_minutes,
                        'tags': g.tags,
                        'max_players': g.max_players,
                    }
                    for g in existing
                ]
                payload = {'private': user.profile_is_private, 'games': games_data}
                if r_client:
                    r_client.setex(cache_key, ttl, json.dumps(payload))
                return payload

    api_result = fetch_steam_owned_games(user.steam_id)
    if api_result is None:
        existing = UserGame.query.filter_by(user_id=user.id).all()
        return {
            'private': user.profile_is_private,
            'games': [
                {
                    'game_appid': g.game_appid,
                    'game_title': g.game_title,
                    'launcher': g.launcher,
                    'is_installed': g.is_installed,
                    'is_crossplay': g.is_crossplay,
                    'playtime_minutes': g.playtime_minutes,
                    'recent_playtime_minutes': g.recent_playtime_minutes,
                    'tags': g.tags,
                    'max_players': g.max_players,
                }
                for g in existing
            ],
        }

    user.profile_is_private = api_result['private']
    user.last_library_sync = datetime.utcnow()

    if not api_result['private']:
        existing_map = {
            (g.game_appid, g.launcher): g
            for g in UserGame.query.filter_by(user_id=user.id).all()
        }
        for item in api_result['games']:
            key = (item['game_appid'], item['launcher'])
            if key in existing_map:
                record = existing_map[key]
                record.game_title = item['game_title']
                record.playtime_minutes = item['playtime_minutes']
                record.recent_playtime_minutes = item['recent_playtime_minutes']
                record.cached_at = datetime.utcnow()
                item['is_installed'] = record.is_installed
                item['is_crossplay'] = record.is_crossplay
            else:
                db.session.add(UserGame(user_id=user.id, **item))

    db.session.commit()

    if r_client:
        r_client.setex(cache_key, ttl, json.dumps(api_result))

    return api_result


def update_local_install_state(user, installed_appids, cross_launcher_games=None):
    """
    Endpoint helper for the optional Desktop Helper Agent to sync local disk
    install state and Game Pass / Epic titles without manual entry.
    """
    installed_set = {int(aid) for aid in installed_appids}
    user_games = UserGame.query.filter_by(user_id=user.id).all()
    for game in user_games:
        if game.launcher == 'steam':
            game.is_installed = game.game_appid in installed_set

    for extra in (cross_launcher_games or []):
        appid = int(extra['game_appid'])
        launcher = extra.get('launcher', 'epic')
        existing = UserGame.query.filter_by(
            user_id=user.id, game_appid=appid, launcher=launcher
        ).first()
        if existing:
            existing.is_installed = bool(extra.get('is_installed', True))
            existing.is_crossplay = bool(extra.get('is_crossplay', True))
        else:
            db.session.add(
                UserGame(
                    user_id=user.id,
                    game_appid=appid,
                    game_title=extra['game_title'],
                    launcher=launcher,
                    is_installed=bool(extra.get('is_installed', True)),
                    is_crossplay=bool(extra.get('is_crossplay', True)),
                    tags=extra.get('tags', 'co-op,crossplay'),
                    max_players=int(extra.get('max_players', 4)),
                )
            )

    user.helper_connected = True
    db.session.commit()

    r_client = _get_redis_client()
    if r_client:
        r_client.delete(f"syncplay:library:{user.steam_id}")
