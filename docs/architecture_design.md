---
marp: true
size: 4:3
paginate: true
---

# SyncPlay Architecture & Design

How the app is put together, how data is stored, and how matching works.

By Jacob Robbins (`robbinsj7@nku.edu`)  
ASE 420 Individual Project

---

## 1. Tech Stack & Folder Layout

SyncPlay is built with Python and Flask so the backend stays simple and easy to run locally or deploy:

- `app/auth/` — Handles Steam OpenID login/logout and receiving local install updates.
- `app/lobbies/` — Creates lobbies, checks invite codes, and loads the shared game list.
- `app/matchmaker/` — Finds the overlap across everyone's Steam libraries and adds status badges.
- `app/voting/` — Handles upvotes, the 1-veto-per-player rule, 30-second runoffs, and tie-breakers.
- `app/services/` — Caches Steam API results for 24 hours so we don't get rate-limited.
- `app/discord/` — Webhook endpoint for the `/syncplay` Discord slash command.
- `desktop_helper/` — Small local Python script that checks `appmanifest_*.acf` files for installed games.

---

## 2. Database Tables (`app/models.py`)

I used Flask-SQLAlchemy with SQLite for local dev (and PostgreSQL support via `DATABASE_URL`):

- **User:** Saves `steam_id`, `display_name`, whether their profile is private, and when their library last synced.
- **UserGame:** Stores each player's games (`game_appid`, `game_title`, `is_installed`, `recent_playtime_minutes`, `tags`).
- **Lobby:** Stores the 8-character `invite_code`, `host_id`, `ready_to_launch_only` toggle, and runoff timer.
- **LobbyMember:** Joins users to the lobbies they are in.
- **GameVote:** Stores each player's vote (`upvoted`, `shortlisted`, or `vetoed`) for a game in a lobby.

---

## 3. Caching Steam API Calls

- Steam's `GetOwnedGames` endpoint can throttle requests if a 10-person lobby refreshes at the same time.
- Whenever a user logs in, SyncPlay checks Redis first (if configured) and falls back to the SQLite `UserGame` table.
- If the cached data is less than 24 hours old, we reuse it instead of calling Steam again.
- If Steam returns an empty list, we flag the user as `profile_is_private` and show a reminder on the lobby page.

---

## 4. Matching & Voting Logic

- **Library Intersection:** Each player's owned AppIDs are converted into Python `set` objects and intersected together (`O(N * M)`), which keeps matching fast even for huge libraries.
- **Ready to Launch Default:** From user testing, players preferred hiding uninstalled games by default, so `ready_to_launch_only` starts `True`.
- **Voting & Tie-Breakers:** Any game with a Hard Veto is filtered out of the winners. Remaining games are sorted by upvote count first, then by the group's recent 2-week playtime.

---

## 5. Design Choices

- **Blueprints:** Splitting auth, lobbies, voting, and Discord into separate Flask blueprints kept the routes clean and made testing much easier.
- **Keep It Practical:** Instead of over-engineering a heavy microservice setup, a single Flask app + SQLite/Redis cache handles everything a small-to-medium gaming group needs.
- **Security:** Uses Flask-WTF CSRF tokens on forms and AJAX requests, plus login checks so non-members can't view or vote in private lobbies.

---

## 6. Testing (`tests/`)

I wrote automated tests with `pytest` covering four main areas:

- **Unit tests (`test_intersection.py`):** Checks multi-player game overlaps, empty matches, and Ready-to-Launch badges.
- **Integration tests (`test_auth.py`, `test_lobbies.py`):** Tests Flask routes, database saves, helper syncs, and Discord `/syncplay` requests.
- **Regression tests (`test_regression_acceptance.py`):** Makes sure the 24-hour cache actually stops duplicate Steam API calls.
- **Acceptance tests (`test_regression_acceptance.py`):** Walks through a full lobby flow from creating a lobby to breaking a vote tie with playtime.
