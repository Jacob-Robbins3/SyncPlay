# SyncPlay

**By Jacob Robbins (`robbinsj7@nku.edu`)**  
ASE 420 Individual Project — Northern Kentucky University

## Project Links
- **Public GitHub repository:** https://github.com/Jacob-Robbins3/SyncPlay-main
- **README and setup instructions:** https://github.com/Jacob-Robbins3/SyncPlay-main/blob/main/README.md
- **Code:** https://github.com/Jacob-Robbins3/SyncPlay-main/tree/main/app
- **Tests:** https://github.com/Jacob-Robbins3/SyncPlay-main/tree/main/tests
- **Documents:** https://github.com/Jacob-Robbins3/SyncPlay-main/tree/main/docs
- **Progress evidence:** https://github.com/Jacob-Robbins3/SyncPlay-main/blob/main/docs/progress_evidence.md
- **Individual Project Progress page:** Individual Project Progress Page of Jacob Robbins in ASE420
- **User Manual:** https://github.com/Jacob-Robbins3/SyncPlay/blob/main/docs/user_manual.pdf ([Markdown](https://github.com/Jacob-Robbins3/SyncPlay/blob/main/docs/user_manual.md))
- **Architecture & Design Doc:** https://github.com/Jacob-Robbins3/SyncPlay/blob/main/docs/architecture_design.pdf ([Markdown](https://github.com/Jacob-Robbins3/SyncPlay/blob/main/docs/architecture_design.md))
- **Project website:** https://jacob-robbins3.github.io/SyncPlay-main/

## Why I Built This
Whenever my friends and I hop on Discord to play something, we end up wasting 30 minutes asking who owns what, who actually has it installed, and what everyone feels like playing. SyncPlay automates that whole process so we can pick a game and start playing right away.

## Main Features
- **Steam OpenID Login:** Sign in through Steam without typing in game lists manually, plus a warning banner if your Steam Game details are set to private.
- **24-Hour Library Cache:** Stores fetched Steam libraries in Redis/SQLite for 24 hours so large lobbies don't run into Steam API rate limits.
- **Shared Game Intersection & "Ready to Launch" Filter:** Finds games everyone in the lobby owns and hides uninstalled games by default so nobody has to wait on a 50 GB download.
- **Lobby Voting & Hard Vetoes:** Players can upvote games or use **1 Hard Veto** per lobby. Includes a 30-second host runoff timer and breaks ties using recent 2-week playtime.
- **Discord & Local Install Helper:** Supports a `/syncplay` Discord webhook trigger and includes a small `desktop_helper/sync_agent.py` script to check local Steam manifest files.

## Folder Structure
```text
SyncPlay-main/
├── app/
│   ├── auth/            # Steam login/callback & local helper sync route
│   ├── discord/         # Discord /syncplay slash command webhook
│   ├── lobbies/         # Lobby creation, invite codes, and shared library view
│   ├── matchmaker/      # Multi-way set intersection & status badges
│   ├── services/        # 24-hour Redis/SQLite Steam API cache
│   ├── voting/          # Upvotes, Hard Veto cap, 30s runoff, and tie-breakers
│   ├── static/css/      # Basic dark-theme styling
│   ├── templates/       # Jinja2 HTML pages (base, index, dashboard, lobby)
│   ├── models.py        # SQLAlchemy database tables
│   └── __init__.py      # Flask app setup
├── desktop_helper/
│   └── sync_agent.py    # Optional script to detect locally installed Steam games
├── docs/
│   ├── index.md                 # GitHub Pages website home page
│   ├── user_manual.md           # User Manual (Marp Markdown)
│   ├── user_manual.pdf          # User Manual (PDF)
│   ├── architecture_design.md   # Architecture & Design Doc (Marp Markdown)
│   ├── architecture_design.pdf  # Architecture & Design Doc (PDF)
│   └── progress_evidence.md     # Sprint 1 & 2 progress and test notes
├── tests/               # Pytest unit, integration, regression, and acceptance tests
├── config.py            # App & API environment settings
├── requirements.txt     # Python packages
└── run.py               # Entry point to start Flask
```

## How to Run Locally
1. Clone the repo and create a virtual environment:
   ```bash
   git clone https://github.com/Jacob-Robbins3/SyncPlay.git
   cd SyncPlay
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scriptsctivate
   ```
2. Install requirements:
   ```bash
   pip install -r requirements.txt
   ```
3. Add a `.env` file in the project root:
   ```env
   SECRET_KEY=change-this-secret-key
   DATABASE_URL=sqlite:///instance/syncplay.db
   STEAM_API_KEY=your-steam-web-api-key
   ```
4. Start the app or run tests:
   ```bash
   flask --app run.py run --debug
   pytest
   ```
