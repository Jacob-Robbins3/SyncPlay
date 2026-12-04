from app.matchmaker.intersection import compute_multi_way_intersection, evaluate_lobby_catalog


def test_multi_way_intersection():
    user1_lib = {10, 20, 30, 40}
    user2_lib = {20, 30, 50}
    user3_lib = {20, 30, 60}

    result = compute_multi_way_intersection([user1_lib, user2_lib, user3_lib])
    assert result == {20, 30}


def test_empty_intersection():
    user1_lib = {10, 20}
    user2_lib = {30, 40}

    result = compute_multi_way_intersection([user1_lib, user2_lib])
    assert result == set()


def test_ready_to_launch_and_badges():
    libs = {
        1: [
            {'game_appid': 100, 'game_title': 'Lethal Company', 'is_installed': True, 'tags': 'co-op,horror', 'recent_playtime_minutes': 240},
            {'game_appid': 200, 'game_title': 'Deep Rock Galactic', 'is_installed': False, 'tags': 'co-op', 'recent_playtime_minutes': 60},
        ],
        2: [
            {'game_appid': 100, 'game_title': 'Lethal Company', 'is_installed': True, 'tags': 'co-op,horror', 'recent_playtime_minutes': 180},
            {'game_appid': 200, 'game_title': 'Deep Rock Galactic', 'is_installed': True, 'tags': 'co-op', 'recent_playtime_minutes': 120},
        ],
    }

    ready_only = evaluate_lobby_catalog(libs, ready_to_launch_only=True)
    assert [g['game_appid'] for g in ready_only] == [100]
    assert 'Ready to Launch' in ready_only[0]['badges']

    all_owned = evaluate_lobby_catalog(libs, ready_to_launch_only=False)
    assert [g['game_appid'] for g in all_owned] == [100, 200]
