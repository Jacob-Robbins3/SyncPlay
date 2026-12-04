---
marp: true
size: 4:3
paginate: true
---

# SyncPlay User Manual

Find a game everyone owns, vote on it, and lock a time to play.

By Jacob Robbins (`robbinsj7@nku.edu`)  
GitHub: https://github.com/Jacob-Robbins3/SyncPlay  
Website: https://jacob-robbins3.github.io/SyncPlay/

---

## 1. Signing In

- Click **Login with Steam** on the home page to sign in through Steam.
- SyncPlay never sees your Steam password—it just uses Steam's login to grab your Steam ID.
- Make sure your **Game details** are set to **Public** in your Steam privacy settings so the app can read your library.

---

## 2. Creating or Joining a Lobby

- **Create a lobby:** Click **Create New Lobby** on your dashboard. You will get an 8-character invite code to send to friends.
- **Join a lobby:** Paste the invite code into the **Join Lobby** box and click **Join Lobby**.
- Lobbies support up to 15 players.

---

## 3. Syncing Libraries

- Your games sync automatically when you sign in and are saved for 24 hours so we don't hit Steam's API rate limits.
- Click **Sync libraries** if someone just bought a game or changed their privacy settings.
- If someone sees a *private library* warning, their games won't show up until they set their Steam Game details to Public.

---

## 4. Finding Shared Games

- The lobby page lists games that everyone in the group owns.
- Use the **Ready to launch** toggle to hide games that aren't installed on everyone's PC yet.
- You can also filter by tags (like `co-op` or `crossplay`) or sort by recent playtime.

---

## 5. Marking Installed Games

- Steam's web API doesn't tell websites what is currently installed on your hard drive.
- Click **Mark installed** on games you already have downloaded (or run the optional `desktop_helper/sync_agent.py` script locally).
- Once everyone marks their installs, **Ready to launch** shows games you can boot up right away.

---

## 6. Voting & Vetoes

1. Click **Upvote** on the games you want to play tonight.
2. Each player gets **one Hard Veto** per lobby to block a game they really don't want to play.
3. The host can start a **30-second runoff** timer to wrap up voting fast.
4. Most upvotes with zero vetoes wins. If there's a tie, whichever game has more recent playtime wins.

---

## 7. Locking a Time & Discord

- **Session lock:** The host can set a target start time so everyone knows when voting closes.
- **Discord `/syncplay`:** You can trigger lobby creation straight from a Discord voice channel using `/syncplay` or share your invite code in chat.
