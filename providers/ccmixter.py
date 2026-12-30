"""CCMixter Creative Commons audio provider."""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

from .common import _clean_text, get_http_client

CCMIXTER_API_URL = "https://ccmixter.org/api/query"


async def search_ccmixter(query: str, limit: int = 10) -> list[dict[str, Any]]:
    """Search CCMixter public Creative Commons JSON API."""
    params: dict[str, Any] = {"f": "json", "limit": str(limit)}
    if query.strip():
        params["searchp"] = query.strip()
    resp = await get_http_client().get(CCMIXTER_API_URL, params=params)
    resp.raise_for_status()
    items = resp.json()
    if not isinstance(items, list):
        return []
    results: list[dict[str, Any]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        mp3_url = ""
        for file_info in item.get("files") or []:
            dl_url = str(file_info.get("download_url") or "")
            if dl_url.lower().endswith(".mp3"):
                mp3_url = dl_url
                break
        if not mp3_url:
            continue
        title = _clean_text(item.get("upload_name") or "")
        if not title:
            continue
        artist = _clean_text(
            item.get("user_real_name") or item.get("user_name") or "CCMixter"
        )
        results.append(
            {
                "id": f"ccmixter:{item.get('upload_id') or len(results) + 1}",
                "title": title,
                "artist": artist,
                "album": "",
                "duration": "",
                "cover_url": "",
                "url": mp3_url,
                "stream_url": mp3_url,
                "play_url": f"/api/stream?url={quote(mp3_url, safe='')}",
                "type": "song",
                "source": "ccmixter",
            }
        )
        if len(results) >= limit:
            break
    return results
