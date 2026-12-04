from datetime import datetime, timedelta
from flask import Blueprint, jsonify, request, current_app
from flask_login import login_required, current_user
from app.models import GameVote, Lobby, LobbyMember
from app.extensions import db

bp = Blueprint('voting', __name__)


def summarize_lobby_votes(votes, shared_games=None):
    """
    Aggregates lobby consensus votes:
    - Excludes games hit by a player's Hard Veto
    - Breaks ties using recent playtime (2-week) then total playtime
    """
    playtime_lookup = {
        g['game_appid']: (
            g.get('recent_playtime_minutes', 0),
            g.get('total_playtime_minutes', 0),
        )
        for g in (shared_games or [])
    }

    tally = {}
    for v in votes:
        entry = tally.setdefault(
            v.game_appid,
            {
                'game_appid': v.game_appid,
                'game_title': v.game_title,
                'upvotes': 0,
                'shortlisted': 0,
                'vetoed_by': [],
                'recent_playtime_minutes': playtime_lookup.get(v.game_appid, (0, 0))[0],
                'total_playtime_minutes': playtime_lookup.get(v.game_appid, (0, 0))[1],
            },
        )
        if v.vote_status == 'vetoed':
            entry['vetoed_by'].append(v.user_id)
        elif v.vote_status == 'upvoted':
            entry['upvotes'] += 1
        elif v.vote_status == 'shortlisted':
            entry['shortlisted'] += 1

    ranked = sorted(
        tally.values(),
        key=lambda item: (
            len(item['vetoed_by']) == 0,
            item['upvotes'],
            item['shortlisted'],
            item['recent_playtime_minutes'],
            item['total_playtime_minutes'],
        ),
        reverse=True,
    )
    return ranked


@bp.route('/vote', methods=['POST'])
@login_required
def cast_vote():
    """Casts an upvote, shortlist, or single Hard Veto per player."""
    data = request.get_json(silent=True) or {}
    lobby_id = data.get('lobby_id')
    game_appid = data.get('game_appid')
    game_title = data.get('game_title', f'App {game_appid}')
    status = data.get('status', 'upvoted')

    if status not in ('shortlisted', 'upvoted', 'vetoed', 'cleared'):
        return jsonify({'success': False, 'error': 'Invalid vote status'}), 400

    membership = LobbyMember.query.filter_by(
        user_id=current_user.id, lobby_id=lobby_id
    ).first()
    if not membership:
        return jsonify({'success': False, 'error': 'Not a member of this lobby'}), 403

    max_vetoes = current_app.config.get('MAX_VETOES_PER_PLAYER', 1)
    if status == 'vetoed':
        existing_vetoes = GameVote.query.filter(
            GameVote.user_id == current_user.id,
            GameVote.lobby_id == lobby_id,
            GameVote.vote_status == 'vetoed',
            GameVote.game_appid != game_appid,
        ).count()
        if existing_vetoes >= max_vetoes:
            return jsonify(
                {
                    'success': False,
                    'error': f'Hard Veto limit reached ({max_vetoes} veto per player).',
                }
            ), 409

    vote = GameVote.query.filter_by(
        user_id=current_user.id, lobby_id=lobby_id, game_appid=game_appid
    ).first()

    if status == 'cleared':
        if vote:
            db.session.delete(vote)
            db.session.commit()
        return jsonify({'success': True, 'status': 'cleared'})

    if vote:
        vote.vote_status = status
        vote.game_title = game_title
    else:
        vote = GameVote(
            user_id=current_user.id,
            lobby_id=lobby_id,
            game_appid=game_appid,
            game_title=game_title,
            vote_status=status,
        )
        db.session.add(vote)

    db.session.commit()
    return jsonify({'success': True, 'status': vote.vote_status})


@bp.route('/runoff/<int:lobby_id>', methods=['POST'])
@login_required
def start_runoff(lobby_id):
    """Starts a 30-second runoff consensus timer for a lobby."""
    lobby = Lobby.query.get_or_404(lobby_id)
    if lobby.host_id != current_user.id:
        return jsonify({'success': False, 'error': 'Only the host can start a runoff'}), 403

    duration = current_app.config.get('DEFAULT_RUNOFF_SECONDS', 30)
    lobby.runoff_ends_at = datetime.utcnow() + timedelta(seconds=duration)
    db.session.commit()
    return jsonify(
        {
            'success': True,
            'runoff_seconds': duration,
            'runoff_ends_at': lobby.runoff_ends_at.isoformat() + 'Z',
        }
    )
