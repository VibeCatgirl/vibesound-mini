# Created by: Эли Кэт (Eli Cat)
# Date: 2026-12-29

"""Minimal VibeSound Mini API integration using requests."""

from __future__ import annotations

import requests

BASE_URL = "https://vibesound.duckdns.org/mini"


def main() -> None:
    """Run basic health check, search, and lyrics requests."""
    with requests.Session() as session:
        health = session.get(f"{BASE_URL}/health", timeout=10)
        health.raise_for_status()
        print("Health:", health.json()["status"])

        search = session.get(
            f"{BASE_URL}/api/search",
            params={"q": "queen", "limit": 5},
            timeout=15,
        )
        search.raise_for_status()
        data = search.json()
        print(f"Found {data['count']} tracks:")
        for track in data["results"]:
            print(f"  - {track['artist']} — {track['title']} ({track['source']})")

        lyrics = session.get(
            f"{BASE_URL}/api/lyrics",
            params={"artist": "Queen", "title": "Bohemian Rhapsody"},
            timeout=15,
        )
        lyrics.raise_for_status()
        lyrics_data = lyrics.json()
        if lyrics_data.get("found"):
            preview = lyrics_data["plainLyrics"][:120].replace("\n", " ")
            print(f"Lyrics preview: {preview}...")


if __name__ == "__main__":
    main()
