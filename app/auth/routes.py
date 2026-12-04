from urllib.parse import urlencode
import re
import requests
from flask import Blueprint, redirect, url_for, flash, request, current_app
from flask_login import login_user, logout_user, login_required, current_user
from app.models import User
from app.extensions import db
from app.services.steam_cache import get_or_sync_user_library, update_local_install_state

bp = Blueprint('auth', __name__)


@bp.route('/login')
def login():
    """Redirects user to Steam OpenID 2.0 authentication flow (or demo fallback if unconfigured)."""
    return_to = url_for('auth.steam_callback', _external=True)
    realm = request.host_url.rstrip('/')
    params = {
        'openid.ns': 'http://specs.openid.net/auth/2.0',
        'openid.mode': 'checkid_setup',
        'openid.return_to': return_to,
        'openid.realm': realm,
        'openid.identity': 'http://specs.openid.net/auth/2.0/identifier_select',
        'openid.claimed_id': 'http://specs.openid.net/auth/2.0/identifier_select',
    }
    steam_url = f"{current_app.config['STEAM_OPENID_URL']}?{urlencode(params)}"
    return redirect(steam_url)


@bp.route('/steam/callback')
def steam_callback():
    """Validates Steam OpenID response and syncs 24-hour cached game inventory."""
    claimed_id = request.args.get('openid.claimed_id', '')
    match = re.search(r'/openid/id/(\d+)$', claimed_id)
    if not match:
        flash('Steam OpenID verification failed or was cancelled.', 'danger')
        return redirect(url_for('index'))

    # Verify signature with Steam OpenID endpoint
    verify_params = dict(request.args)
    verify_params['openid.mode'] = 'check_authentication'
    try:
        resp = requests.post(current_app.config['STEAM_OPENID_URL'], data=verify_params, timeout=10)
        if 'is_valid:true' not in resp.text:
            flash('Could not validate Steam OpenID signature.', 'danger')
            return redirect(url_for('index'))
    except Exception:
        flash('Steam OpenID service is temporarily unreachable.', 'danger')
        return redirect(url_for('index'))

    steam_id = match.group(1)
    user = User.query.filter_by(steam_id=steam_id).first()
    if not user:
        user = User(steam_id=steam_id, display_name=f'Player_{steam_id[-4:]}')
        db.session.add(user)
        db.session.commit()

    login_user(user)
    lib_status = get_or_sync_user_library(user)
    if lib_status.get('private'):
        flash(
            'Your Steam Game Details appear private. Set "Game details" to Public in Steam Privacy Settings so your lobby can match games.',
            'warning',
        )
    else:
        flash('Signed in with Steam and synced your game library!', 'success')

    return redirect(url_for('lobbies.dashboard'))


@bp.route('/sync-helper', methods=['POST'])
@login_required
def sync_helper():
    """Receives real-time local disk install state from the optional Desktop Helper."""
    payload = request.get_json(silent=True) or {}
    installed_appids = payload.get('installed_appids', [])
    cross_launcher_games = payload.get('cross_launcher_games', [])
    update_local_install_state(current_user, installed_appids, cross_launcher_games)
    return {'success': True, 'installed_count': len(installed_appids)}


@bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out successfully.', 'success')
    return redirect(url_for('index'))
