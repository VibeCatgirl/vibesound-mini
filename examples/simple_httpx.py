# Created by: Эли Кэт (Eli Cat)
# Date: 2026-12-29

"""Minimal VibeSound Mini API integration using httpx (sync and async)."""

from __future__ import annotations

import asyncio

import httpx

BASE_URL = "https://vibesound.duckdns.org/mini"


def search_sync(query: str, limit: int = 5) -> None:
    """Search tracks synchronously with httpx."""
    with httpx.Client(base_url=BASE_URL, timeout=15.0) as client:
        response = client.get("/api/search", params={"q": query, "limit": limit})
        response.raise_for_status()
        data = response.json()

    print(f"[sync] Found {data['count']} tracks for '{query}':")
    for track in data["results"]:
        print(f"  - {track['artist']} — {track['title']} ({track['source']})")


async def search_async(query: str, limit: int = 5) -> None:
    """Search tracks asynchronously with httpx."""
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=15.0) as client:
        response = await client.get("/api/search", params={"q": query, "limit": limit})
        response.raise_for_status()
        data = response.json()

    print(f"[async] Found {data['count']} tracks for '{query}':")
    for track in data["results"]:
        print(f"  - {track['artist']} — {track['title']} ({track['source']})")


if __name__ == "__main__":
    search_sync("queen", limit=5)
    asyncio.run(search_async("queen", limit=5))
