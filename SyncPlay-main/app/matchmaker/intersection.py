def compute_multi_way_intersection(user_libraries):
    """
    Computes exact multi-way intersection across N player libraries in O(N*M).
    Accepts either a list of appid sets or a list of game dict lists.
    """
    if not user_libraries:
        return set()

    normalized_sets = []
    for lib in user_libraries:
        if isinstance(lib, set):
            normalized_sets.append(lib)
        else:
            normalized_sets.append({
                item['game_appid'] if isinstance(item, dict) else item
                for item in lib
            })

    intersection_set = set(normalized_sets[0])
    for lib_set in normalized_sets[1:]:
        intersection_set.intersection_update(lib_set)

    return intersection_set


def evaluate_lobby_catalog(
    member_libraries,
    ready_to_launch_only=True,
    tag_filter=None,
    min_players=None,
):
    """
    Evaluates shared games across a lobby with UX filters from Prototypes I & II:
    - Default 'Ready to Launch' (Zero-Download) filter hiding uninstalled titles
    - Ownership & install badges: 'Installed by All', 'Owned by All', 'Crossplay Capable'
    - Multi-tag co-op genre and max-player filtering
    - Combined recent & total playtime metrics for tie-breaking
    """
    if not member_libraries:
        return []

    total_players = len(member_libraries)
    catalog = {}

    for member_id, games in member_libraries.items():
        for g in games:
            appid = g['game_appid']
            entry = catalog.setdefault(
                appid,
                {
                    'game_appid': appid,
                    'game_title': g.get('game_title', f'App {appid}'),
                    'owners': set(),
                    'installers': set(),
                    'launchers': set(),
                    'is_crossplay': bool(g.get('is_crossplay', False)),
                    'tags': set(
                        t.strip().lower()
                        for t in (g.get('tags') or '').split(',')
                        if t.strip()
                    ),
                    'max_players': g.get('max_players', 4),
                    'total_playtime_minutes': 0,
                    'recent_playtime_minutes': 0,
                },
            )
            entry['owners'].add(member_id)
            if g.get('is_installed'):
                entry['installers'].add(member_id)
            entry['launchers'].add(g.get('launcher', 'steam'))
            entry['is_crossplay'] = entry['is_crossplay'] or bool(g.get('is_crossplay'))
            entry['total_playtime_minutes'] += int(g.get('playtime_minutes', 0))
            entry['recent_playtime_minutes'] += int(g.get('recent_playtime_minutes', 0))

    results = []
    normalized_tag = tag_filter.strip().lower() if tag_filter else None

    for entry in catalog.values():
        owned_count = len(entry['owners'])
        installed_count = len(entry['installers'])

        # Require full-lobby ownership for core consensus pool
        if owned_count < total_players:
            continue

        # Zero-Download / Ready to Launch toggle
        if ready_to_launch_only and installed_count < total_players:
            continue

        if normalized_tag and normalized_tag not in entry['tags']:
            continue

        if min_players and entry['max_players'] < min_players:
            continue

        badges = ['Owned by All']
        if installed_count == total_players:
            badges.append('Ready to Launch')
        elif installed_count > 0:
            badges.append(f'Installed ({installed_count}/{total_players})')
        else:
            badges.append('Download Required')

        if entry['is_crossplay'] or len(entry['launchers']) > 1:
            badges.append('Crossplay Capable')

        results.append(
            {
                'game_appid': entry['game_appid'],
                'game_title': entry['game_title'],
                'owned_count': owned_count,
                'installed_count': installed_count,
                'total_players': total_players,
                'badges': badges,
                'tags': sorted(entry['tags']),
                'max_players': entry['max_players'],
                'total_playtime_minutes': entry['total_playtime_minutes'],
                'recent_playtime_minutes': entry['recent_playtime_minutes'],
            }
        )

    results.sort(
        key=lambda x: (
            x['installed_count'],
            x['recent_playtime_minutes'],
            x['total_playtime_minutes'],
            x['game_title'].lower(),
        ),
        reverse=True,
    )
    return results
