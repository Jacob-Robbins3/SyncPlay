import uuid
from flask import Blueprint, jsonify, request
from app.models import User, Lobby, LobbyMember
from app.extensions import db, csrf

bp = Blueprint('discord', __name__)


@bp.route('/interactions', methods=['POST'])
@csrf.exempt
def discord_interactions():
    """
    Handles Discord /syncplay slash command triggers and Embedded Activity launches.
    Creates or fetches a voice-channel-linked lobby so players can jump straight in.
    """
    payload = request.get_json(silent=True) or {}
    interaction_type = payload.get('type')

    # Discord PING verification
    if interaction_type == 1:
        return jsonify({'type': 1})

    data = payload.get('data', {})
    command_name = data.get('name', 'syncplay')
    channel_id = payload.get('channel_id', 'voice-general')
    guild_id = payload.get('guild_id', 'guild-default')
    member_info = payload.get('member', {}).get('user', {}) or payload.get('user', {})
    discord_username = member_info.get('username', 'DiscordPlayer')
    steam_id = payload.get('steam_id') or f"discord_{member_info.get('id', uuid.uuid4().hex[:8])}"

    if command_name == 'syncplay':
        user = User.query.filter_by(steam_id=steam_id).first()
        if not user:
            user = User(steam_id=steam_id, display_name=discord_username)
            db.session.add(user)
            db.session.commit()

        lobby = Lobby.query.filter_by(discord_channel_id=channel_id).first()
        if not lobby:
            code = uuid.uuid4().hex[:8].upper()
            lobby = Lobby(
                invite_code=code,
                host_id=user.id,
                discord_channel_id=channel_id,
                discord_guild_id=guild_id,
                ready_to_launch_only=True,
            )
            db.session.add(lobby)
            db.session.commit()

        if not LobbyMember.query.filter_by(user_id=user.id, lobby_id=lobby.id).first():
            db.session.add(LobbyMember(user_id=user.id, lobby_id=lobby.id))
            db.session.commit()

        return jsonify(
            {
                'type': 4,
                'data': {
                    'content': (
                        f"SyncPlay Lobby **#{lobby.invite_code}** is live for this voice channel! "
                        f"Ready-to-Launch filter is ON by default."
                    ),
                    'lobby_id': lobby.id,
                    'invite_code': lobby.invite_code,
                },
            }
        )

    return jsonify({'type': 4, 'data': {'content': 'Unknown SyncPlay command.'}})
