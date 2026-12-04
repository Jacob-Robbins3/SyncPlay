# SyncPlay

**By Jacob Robbins (`robbinsj7@nku.edu`)**  
ASE 420 Individual Project — Northern Kentucky University

## What is SyncPlay?
SyncPlay is a web app that helps Steam friend groups figure out what to play in under two minutes instead of arguing for half an hour. Sign in with Steam, join a lobby with an invite code, filter by games everyone already has installed, and vote.

## Project Links
- **GitHub Repository:** [https://github.com/Jacob-Robbins3/SyncPlay](https://github.com/Jacob-Robbins3/SyncPlay)
- **README & Setup Guide:** [README.md](https://github.com/Jacob-Robbins3/SyncPlay/blob/main/README.md)
- **App Source Code:** [app/](https://github.com/Jacob-Robbins3/SyncPlay/tree/main/app)
- **Pytest Suite:** [tests/](https://github.com/Jacob-Robbins3/SyncPlay/tree/main/tests)
- **User Manual:** [Markdown](user_manual.md) | [PDF](user_manual.pdf)
- **Architecture & Design Doc:** [Markdown](architecture_design.md) | [PDF](architecture_design.pdf)
- **Progress Evidence:** [progress_evidence.md](progress_evidence.md)

## Quick Setup
```bash
git clone https://github.com/Jacob-Robbins3/SyncPlay.git
cd SyncPlay
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
flask --app run.py run --debug
pytest
```
