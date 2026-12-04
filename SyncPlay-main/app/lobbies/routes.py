import uuid
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.models import Lobby, LobbyMember, GameVote
from app.forms import CreateLobbyForm, JoinLobbyForm
from app.extensions import db
from app.services.steam_cache import get_or_sync_user_library
from app.matchmaker.intersection import evaluate_lobby_catalog
from app.voting.routes import summarize_lobby_votes

bp = Blueprint('lobbies', __name__)


@bp.route('/dashboard', methods=['GET', 'POST'])
@login_required
def dashboard():
    create_form = CreateLobbyForm()
    join_form = JoinLobbyForm()

    if join_form.validate_on_submit():
        code = join_form.invite_code.data.strip().upper()
        lobby = Lobby.query.filter_by(invite_code=code).first()
        if not lobby:
            flash(f'No active lobby found with invite code "{code}".', 'danger')
        else:
            existing = LobbyMember.query.filter_by(
                user_id=current_user.id, lobby_id=lobby.id
            ).first()
            if not existing:
                db.session.add(LobbyMember(user_id=current_user.id, lobby_id=lobby.id))
                db.session.commit()
            flash(f'Joined lobby #{lobby.invite_code}!', 'success')
            return redirect(url_for('lobbies.view_lobby', lobby_id=lobby.id))

    user_lobbies = LobbyMember.query.filter_by(user_id=current_user.id).all()
    return render_template(
        'dashboard.html',
        create_form=create_form,
        join_form=join_form,
        user_lobbies=user_lobbies,
    )


@bp.route('/create', methods=['POST'])
@login_required
def create():
    form = CreateLobbyForm()
    if form.validate_on_submit():
        code = uuid.uuid4().hex[:8].upper()
        lobby = Lobby(invite_code=code, host_id=current_user.id, ready_to_launch_only=True)
        db.session.add(lobby)
        db.session.commit()

        member = LobbyMember(user_id=current_user.id, lobby_id=lobby.id)
        db.session.add(member)
        db.session.commit()

        flash(f'Lobby created successfully with code: {code}', 'success')
        return redirect(url_for('lobbies.view_lobby', lobby_id=lobby.id))
    return redirect(url_for('lobbies.dashboard'))


@bp.route('/lobby/<int:lobby_id>')
@login_required
def view_lobby(lobby_id):
    lobby = Lobby.query.get_or_404(lobby_id)
    is_member = LobbyMember.query.filter_by(
        user_id=current_user.id, lobby_id=lobby.id
    ).first()
    if not is_member:
        flash('Access denied to this lobby.', 'danger')
        return redirect(url_for('lobbies.dashboard'))

    # Allow query overrides while defaulting to Ready-to-Launch ON per Prototype II UX
    ready_param = request.args.get('ready_only')
    if ready_param is not None:
        ready_only = ready_param.lower() in ('1', 'true', 'yes', 'on')
    else:
        ready_only = lobby.ready_to_launch_only

    tag_filter = request.args.get('tag', '').strip() or None

    member_libraries = {}
    private_members = []
    for member in lobby.members:
        lib_payload = get_or_sync_user_library(member.user)
        if lib_payload.get('private') or member.user.profile_is_private:
            private_members.append(member.user)
        member_libraries[member.user_id] = lib_payload.get('games', [])

    shared_games = evaluate_lobby_catalog(
        member_libraries,
        ready_to_launch_only=ready_only,
        tag_filter=tag_filter,
        min_players=len(lobby.members),
    )

    votes = GameVote.query.filter_by(lobby_id=lobby.id).all()
    vote_summary = summarize_lobby_votes(votes, shared_games)

    return render_template(
        'lobby.html',
        lobby=lobby,
        shared_games=shared_games,
        private_members=private_members,
        ready_only=ready_only,
        tag_filter=tag_filter or '',
        vote_summary=vote_summary,
    )


@bp.route('/lobby/<int:lobby_id>/toggle-ready', methods=['POST'])
@login_required
def toggle_ready_filter(lobby_id):
    lobby = Lobby.query.get_or_404(lobby_id)
    if lobby.host_id != current_user.id:
        flash('Only the lobby host can change default filter settings.', 'danger')
        return redirect(url_for('lobbies.view_lobby', lobby_id=lobby.id))

    lobby.ready_to_launch_only = not lobby.ready_to_launch_only
    db.session.commit()
    return redirect(url_for('lobbies.view_lobby', lobby_id=lobby.id))
