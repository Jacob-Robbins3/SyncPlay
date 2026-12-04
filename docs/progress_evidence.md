# SyncPlay — Progress Evidence & Testing Summary

**Name:** Jacob Robbins (`robbinsj7@nku.edu`)  
**Course:** ASE 420 — Individual Project  
**GitHub Repo:** [https://github.com/Jacob-Robbins3/SyncPlay](https://github.com/Jacob-Robbins3/SyncPlay)  
**Website:** [https://jacob-robbins3.github.io/SyncPlay/](https://jacob-robbins3.github.io/SyncPlay/)

---

## What I Tested & Built

### Sprint 1 (Prototypes & User Feedback)
- Tested early wireframes and click-through screens with 5 friends/coworkers first, then 6 more users in Prototype II.
- Found that groups spent way too long arguing over games that half the lobby didn't even have downloaded.
- Added a default **Ready to Launch** toggle, a **1-veto-per-player** rule, and clearer warnings when someone's Steam profile was set to private. That cut average decision time in testing from ~4m 50s down to ~2m 15s.

### Sprint 2 (MVP Code & Improvements)
- **24-Hour Library Cache (`app/services/steam_cache.py`):** Saves Steam game lists in Redis/SQLite for 24 hours so big lobbies don't get rate-limited by Steam.
- **Intersection & Badges (`app/matchmaker/intersection.py`):** Finds games everyone owns and marks whether they are *Ready to Launch*, *Download Required*, or *Crossplay Capable*.
- **Voting & Tie-Breakers (`app/voting/routes.py`):** Lets players upvote or use their 1 Hard Veto, supports a 30-second host runoff timer, and breaks ties using recent playtime.
- **Discord & Local Install Helper (`app/discord/routes.py`, `desktop_helper/sync_agent.py`):** Adds a `/syncplay` webhook endpoint and an optional local script that checks Steam `.acf` files to see what's installed.

## Running the Tests (`tests/`)
Run everything with:
```bash
pytest -v
```
- **Unit tests (`tests/test_intersection.py`):** Tests set intersection math and filter badges.
- **Integration tests (`tests/test_auth.py`, `tests/test_lobbies.py`):** Tests routes, database models, Discord slash command payloads, and veto limits.
- **Regression & Acceptance tests (`tests/test_regression_acceptance.py`):** Verifies 24-hour cache hits and a full end-to-end lobby voting session.
