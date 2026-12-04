"""
Optional SyncPlay Desktop Helper Agent (Prototype III Roadmap)
Scans local Steam libraryfolders.vdf / appmanifest_*.acf files on disk so SyncPlay
knows which owned titles are Ready to Launch without manual entry.
"""
import os
import re
import glob
import argparse
import requests


def scan_steam_installed_appids(steam_root=None):
    """Parses local Steam appmanifest_*.acf files and returns installed AppIDs."""
    candidates = [
        steam_root,
        os.path.expandvars(r"%ProgramFiles(x86)%\Steam"),
        os.path.expandvars(r"%ProgramFiles%\Steam"),
        os.path.expanduser("~/.local/share/Steam"),
        os.path.expanduser("~/Library/Application Support/Steam"),
    ]
    installed = set()
    for root in filter(None, candidates):
        steamapps = os.path.join(root, "steamapps")
        if not os.path.isdir(steamapps):
            continue
        for manifest in glob.glob(os.path.join(steamapps, "appmanifest_*.acf")):
            match = re.search(r"appmanifest_(\d+)\.acf$", manifest)
            if match:
                installed.add(int(match.group(1)))
    return sorted(installed)


def push_install_state(server_url, session_cookie, steam_root=None):
    appids = scan_steam_installed_appids(steam_root)
    resp = requests.post(
        f"{server_url.rstrip('/')}/auth/sync-helper",
        json={"installed_appids": appids},
        cookies={"session": session_cookie},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SyncPlay Local Install Sync Helper")
    parser.add_argument("--server", default="http://127.0.0.1:5000", help="SyncPlay server URL")
    parser.add_argument("--steam-dir", default=None, help="Custom Steam installation path")
    parser.add_argument("--session", default="", help="Authenticated Flask session cookie")
    args = parser.parse_args()

    found = scan_steam_installed_appids(args.steam_dir)
    print(f"Detected {len(found)} installed Steam titles locally: {found[:10]}")
    if args.session:
        result = push_install_state(args.server, args.session, args.steam_dir)
        print("Synced with SyncPlay:", result)
