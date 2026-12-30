"""JioSaavn music provider."""

from __future__ import annotations

import base64
from typing import Any
from urllib.parse import quote

from Crypto.Cipher import DES
from Crypto.Util.Padding import unpad

from .common import _clean_text, _format_duration, get_http_client

JIOSAAVN_API_URL = "https://www.jiosaavn.com/api.php"
JIOSAAVN_DES_KEY = b"38346591"
JIOSAAVN_HEADERS = {"Referer": "https://www.jiosaavn.com/"}


def decrypt_jiosaavn_url(encrypted_url: str, bitrate: str = "320") -> str:
    """Decrypt JioSaavn DES-ECB encrypted_media_url into a direct audio URL."""
    if not encrypted_url:
        return ""
    cipher = DES.new(JIOSAAVN_DES_KEY, DES.MODE_ECB)
    raw = base64.b64decode(encrypted_url.strip())
    decrypted = unpad(cipher.decrypt(raw), DES.block_size).decode("utf-8")
    if bitrate == "320":
        return decrypted.replace("_96.mp4", "_320.mp4").replace("_96.m4a", "_320.mp4")
    return decrypted


def _extract_jiosaavn_artists(item: dict[str, Any]) -> str:
    more = item.get("more_info") or {}
    artist_map = more.get("artistMap") or {}
    primary = artist_map.get("primary_artists") or []
    names = [_clean_text(a.get("name")) for a in primary if isinstance(a, dict)]
    joined = ", ".join(n for n in names if n)
    if joined:
        return joined
    for field in ("primary_artists", "singers", "music"):
        val = _clean_text(item.get(field))
        if val:
            return val
    subtitle = _clean_text(item.get("subtitle"))
    if subtitle:
        return subtitle.split(" - ")[0].strip()
    return "Unknown Artist"


def _normalize_jiosaavn_track(item: dict[str, Any]) -> dict[str, Any]:
    more = item.get("more_info") or {}
    encrypted = str(more.get("encrypted_media_url") or item.get("encrypted_media_url") or "")
    stream_url = ""
    if encrypted:
        try:
            stream_url = decrypt_jiosaavn_url(encrypted)
        except ValueError:
            stream_url = ""
    if not stream_url:
        stream_url = str(
            more.get("media_preview_url") or item.get("media_preview_url") or ""
        )
    image = str(item.get("image") or "").replace("150x150", "500x500")
    perma_url = str(item.get("perma_url") or stream_url)
    return {
        "id": f"jiosaavn:{item.get('id', '')}",
        "title": _clean_text(item.get("song") or item.get("title") or "Unknown Title"),
        "artist": _extract_jiosaavn_artists(item),
        "album": _clean_text(more.get("album") or item.get("album") or ""),
        "duration": _format_duration(more.get("duration") or item.get("duration")),
        "cover_url": image,
        "url": perma_url,
        "stream_url": stream_url,
        "play_url": f"/api/stream?url={quote(stream_url, safe='')}" if stream_url else "",
        "type": "song",
        "source": "jiosaavn",
    }


async def search_jiosaavn(query: str, limit: int = 20, offset: int = 0) -> list[dict[str, Any]]:
    """Search songs on JioSaavn."""
    page = (offset // max(1, limit)) + 1
    params = {
        "__call": "search.getResults",
        "q": query,
        "p": str(page),
        "n": str(limit),
        "cc": "in",
        "_format": "json",
        "_marker": "0",
    }
    client = get_http_client()
    resp = await client.get(JIOSAAVN_API_URL, params=params, headers=JIOSAAVN_HEADERS)
    resp.raise_for_status()
    raw_items = (resp.json() or {}).get("results") or []
    return [
        _normalize_jiosaavn_track(item)
        for item in raw_items[:limit]
        if isinstance(item, dict) and item.get("id")
    ]


async def get_jiosaavn_playlist(playlist_id: str, limit: int = 100) -> dict[str, Any]:
    """Fetch a JioSaavn playlist by numeric ID."""
    clean_id = playlist_id.strip().rstrip("/").split("/")[-1]
    params = {
        "__call": "playlist.getDetails",
        "listid": clean_id,
        "_format": "json",
        "_marker": "0",
        "api_version": "4",
        "ctx": "web6dot0",
    }
    client = get_http_client()
    resp = await client.get(JIOSAAVN_API_URL, params=params, headers=JIOSAAVN_HEADERS)
    resp.raise_for_status()
    data = resp.json()
    tracks = [
        _normalize_jiosaavn_track(item)
        for item in (data.get("list") or [])[:limit]
        if isinstance(item, dict) and item.get("id")
    ]
    return {
        "id": clean_id,
        "title": _clean_text(data.get("title") or data.get("listname") or ""),
        "description": _clean_text(data.get("header_desc") or ""),
        "cover_url": str(data.get("image") or "").replace("150x150", "500x500"),
        "track_count": len(tracks),
        "tracks": tracks,
        "source": "jiosaavn",
    }


async def get_jiosaavn_artist(name: str) -> dict[str, Any]:
    """Search for an artist on JioSaavn and return top songs."""
    search_params = {
        "__call": "search.getArtistResults",
        "q": name,
        "n": "1",
        "_format": "json",
        "_marker": "0",
        "api_version": "4",
        "ctx": "web6dot0",
    }
    client = get_http_client()
    search_resp = await client.get(
        JIOSAAVN_API_URL, params=search_params, headers=JIOSAAVN_HEADERS
    )
    search_resp.raise_for_status()
    artists = (search_resp.json() or {}).get("results") or []
    if not artists:
        return {}
    artist_id = str(artists[0].get("id") or "")
    if not artist_id:
        return {}
    detail_resp = await client.get(
        JIOSAAVN_API_URL,
        params={
            "__call": "artist.getArtistPageDetails",
            "artistId": artist_id,
            "_format": "json",
            "_marker": "0",
            "api_version": "4",
            "ctx": "web6dot0",
        },
        headers=JIOSAAVN_HEADERS,
    )
    detail_resp.raise_for_status()
    data = detail_resp.json() or {}
    tracks = [
        _normalize_jiosaavn_track(item)
        for item in (data.get("topSongs") or [])
        if isinstance(item, dict) and item.get("id")
    ]
    return {
        "id": f"jiosaavn:{artist_id}",
        "name": _clean_text(data.get("name") or name),
        "description": "",
        "cover_url": str(data.get("image") or "").replace("150x150", "500x500"),
        "subscribers": data.get("follower_count"),
        "tracks": tracks,
        "source": "jiosaavn",
    }


async def get_jiosaavn_charts(limit: int = 20) -> list[dict[str, Any]]:
    """Fetch JioSaavn trending charts."""
    params = {
        "__call": "content.getCharts",
        "_format": "json",
        "_marker": "0",
        "api_version": "4",
        "ctx": "web6dot0",
    }
    client = get_http_client()
    resp = await client.get(JIOSAAVN_API_URL, params=params, headers=JIOSAAVN_HEADERS)
    resp.raise_for_status()
    data = resp.json()
    items = data if isinstance(data, list) else data.get("results") or []
    return [
        _normalize_jiosaavn_track(item)
        for item in items[:limit]
        if isinstance(item, dict) and item.get("id")
    ]
