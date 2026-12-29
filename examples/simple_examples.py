"""Runnable beginner examples for VibeSound Mini API.

Запускаемые примеры для начинающих: поиск, стрим, артист, текст, плейлист, лента.
"""

from __future__ import annotations

import asyncio
from typing import Any

import httpx

BASE_URL = "https://vibesound.duckdns.org/mini"
TIMEOUT_SECONDS = 15.0


def search_music(query: str, limit: int = 5, source: str | None = None) -> dict[str, Any]:
    """Search tracks across supported providers."""
    params: dict[str, str | int] = {"q": query, "limit": limit}
    if source:
        params["source"] = source
    with httpx.Client(timeout=TIMEOUT_SECONDS) as client:
        response = client.get(f"{BASE_URL}/api/search", params=params)
        response.raise_for_status()
        return response.json()


def get_stream_info(track_url: str) -> dict[str, Any]:
    """Resolve a direct stream URL."""
    with httpx.Client(timeout=TIMEOUT_SECONDS) as client:
        response = client.get(f"{BASE_URL}/api/stream", params={"url": track_url})
        response.raise_for_status()
        return response.json()


def get_download_info(track_url: str) -> dict[str, Any]:
    """Resolve a direct download URL."""
    with httpx.Client(timeout=TIMEOUT_SECONDS) as client:
        response = client.get(f"{BASE_URL}/api/download", params={"url": track_url})
        response.raise_for_status()
        return response.json()


def get_artist_info(name: str, source: str | None = None) -> dict[str, Any]:
    """Fetch artist details from JioSaavn or Audius."""
    params: dict[str, str] = {"name": name}
    if source:
        params["source"] = source
    with httpx.Client(timeout=TIMEOUT_SECONDS) as client:
        response = client.get(f"{BASE_URL}/api/artist", params=params)
        response.raise_for_status()
        return response.json()


def get_lyrics(artist: str, title: str) -> dict[str, Any]:
    """Fetch track lyrics (LRCLIB with Lyrics.ovh fallback)."""
    with httpx.Client(timeout=TIMEOUT_SECONDS) as client:
        response = client.get(
            f"{BASE_URL}/api/lyrics",
            params={"artist": artist, "title": title},
        )
        response.raise_for_status()
        return response.json()


def get_playlist(playlist_url: str, limit: int = 20) -> dict[str, Any]:
    """Fetch playlist details from Audius or JioSaavn."""
    with httpx.Client(timeout=TIMEOUT_SECONDS) as client:
        response = client.get(
            f"{BASE_URL}/api/playlist",
            params={"url": playlist_url, "limit": limit},
        )
        response.raise_for_status()
        return response.json()


def get_home_feed() -> dict[str, Any]:
    """Fetch trending/popular tracks across primary providers."""
    with httpx.Client(timeout=TIMEOUT_SECONDS) as client:
        response = client.get(f"{BASE_URL}/api/home")
        response.raise_for_status()
        return response.json()


async def async_search_many(queries: list[str], limit: int = 3) -> list[dict[str, Any]]:
    """Run multiple searches concurrently using httpx.AsyncClient."""
    async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
        tasks = [
            client.get(f"{BASE_URL}/api/search", params={"q": query, "limit": limit})
            for query in queries
        ]
        responses = await asyncio.gather(*tasks)
        for response in responses:
            response.raise_for_status()
        return [response.json() for response in responses]


def main() -> None:
    """Run a quick smoke demo against the public VibeSound Mini API."""
    try:
        health = httpx.get(f"{BASE_URL}/health", timeout=TIMEOUT_SECONDS)
        health.raise_for_status()
        print("API status:", health.json().get("status"))

        data = search_music("queen", limit=3)
        print(f"Found {data.get('count', 0)} tracks:")
        for track in data.get("results", []):
            print(f"  - {track.get('title')} — {track.get('artist')} ({track.get('source')})")

        batch = asyncio.run(async_search_many(["pink floyd", "kino"], limit=2))
        for item in batch:
            print(f"Async '{item.get('query')}': {item.get('count', 0)} tracks")
    except httpx.HTTPError as exc:
        print(f"HTTP error: {exc}")


if __name__ == "__main__":
    main()
