"""Audius public discovery API provider."""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

import httpx

from .common import _clean_text, _format_duration, get_http_client

AUDIUS_DISCOVERY_URL = "https://api.audius.co"
AUDIUS_FALLBACK_HOST = "https://discoveryprovider.audius.co"
AUDIUS_APP_NAME = "vibesound_mini"


async def _get_audius_host(client: httpx.AsyncClient) -> str:
    """Resolve an active Audius discovery node."""
    try:
        resp = await client.get(AUDIUS_DISCOVERY_URL)
        resp.raise_for_status()
        hosts = resp.json().get("data") or []
        if hosts and isinstance(hosts[0], str) and hosts[0].startswith("http"):
            return hosts[0].rstrip("/")
    except (httpx.HTTPError, ValueError, TypeError, KeyError):
        pass
    return AUDIUS_FALLBACK_HOST


def _normalize_audius_track(item: dict[str, Any], host: str) -> dict[str, Any]:
    track_id = str(item.get("id") or "")
    stream_url = (
        f"{host}/v1/tracks/{track_id}/stream?app_name={AUDIUS_APP_NAME}"
        if track_id
        else ""
    )
    artwork = item.get("artwork") or {}
    cover_url = str(
        artwork.get("480x480") or artwork.get("1000x1000") or artwork.get("150x150") or ""
    )
    user = item.get("user") or {}
    permalink = str(item.get("permalink") or "")
    page_url = f"https://audius.co{permalink}" if permalink else stream_url
    return {
        "id": f"audius:{track_id}",
        "title": _clean_text(item.get("title") or "Unknown Title"),
        "artist": _clean_text(user.get("name") or user.get("handle") or "Unknown Artist"),
        "album": "",
        "duration": _format_duration(item.get("duration")),
        "cover_url": cover_url,
        "url": page_url,
        "stream_url": stream_url,
        "play_url": f"/api/stream?url={quote(stream_url, safe='')}" if stream_url else "",
        "type": "song",
        "source": "audius",
    }


async def search_audius(query: str, limit: int = 20, offset: int = 0) -> list[dict[str, Any]]:
    """Search tracks via Audius public discovery API."""
    client = get_http_client()
    host = await _get_audius_host(client)
    resp = await client.get(
        f"{host}/v1/tracks/search",
        params={
            "query": query,
            "app_name": AUDIUS_APP_NAME,
            "limit": str(limit),
            "offset": str(offset),
        },
    )
    resp.raise_for_status()
    items = (resp.json() or {}).get("data") or []
    return [
        _normalize_audius_track(item, host)
        for item in items[:limit]
        if isinstance(item, dict) and item.get("id")
    ]


async def get_audius_playlist(playlist_id: str, limit: int = 100) -> dict[str, Any]:
    """Fetch an Audius playlist's tracks by ID."""
    clean_id = playlist_id.strip().rstrip("/").split("/")[-1]
    client = get_http_client()
    host = await _get_audius_host(client)
    meta_resp = await client.get(
        f"{host}/v1/playlists/{clean_id}",
        params={"app_name": AUDIUS_APP_NAME},
    )
    tracks_resp = await client.get(
        f"{host}/v1/playlists/{clean_id}/tracks",
        params={"app_name": AUDIUS_APP_NAME},
    )
    tracks_resp.raise_for_status()
    meta_list = (meta_resp.json() or {}).get("data") or [] if meta_resp.status_code == 200 else []
    meta = meta_list[0] if meta_list else {}
    artwork = meta.get("artwork") or {}
    raw_tracks = (tracks_resp.json() or {}).get("data") or []
    tracks = [
        _normalize_audius_track(item, host)
        for item in raw_tracks[:limit]
        if isinstance(item, dict) and item.get("id")
    ]
    return {
        "id": clean_id,
        "title": _clean_text(meta.get("playlist_name") or ""),
        "description": _clean_text(meta.get("description") or ""),
        "cover_url": str(artwork.get("480x480") or artwork.get("150x150") or ""),
        "track_count": len(tracks),
        "tracks": tracks,
        "source": "audius",
    }


async def get_audius_artist(name: str) -> dict[str, Any]:
    """Search for an artist on Audius and return their tracks."""
    client = get_http_client()
    host = await _get_audius_host(client)
    search_resp = await client.get(
        f"{host}/v1/users/search",
        params={"query": name, "app_name": AUDIUS_APP_NAME, "limit": "1"},
    )
    search_resp.raise_for_status()
    users = (search_resp.json() or {}).get("data") or []
    if not users:
        return {}
    user = users[0]
    user_id = str(user.get("id") or "")
    if not user_id:
        return {}
    tracks_resp = await client.get(
        f"{host}/v1/users/{user_id}/tracks",
        params={"app_name": AUDIUS_APP_NAME, "limit": "25"},
    )
    tracks_resp.raise_for_status()
    pic = user.get("profile_picture") or {}
    raw_tracks = (tracks_resp.json() or {}).get("data") or []
    tracks = [
        _normalize_audius_track(item, host)
        for item in raw_tracks
        if isinstance(item, dict) and item.get("id")
    ]
    return {
        "id": f"audius:{user_id}",
        "name": _clean_text(user.get("name") or name),
        "description": _clean_text(user.get("bio") or ""),
        "cover_url": str(pic.get("480x480") or pic.get("150x150") or ""),
        "subscribers": user.get("follower_count"),
        "tracks": tracks,
        "source": "audius",
    }


async def get_audius_trending(limit: int = 20) -> list[dict[str, Any]]:
    """Fetch trending tracks from Audius."""
    client = get_http_client()
    host = await _get_audius_host(client)
    resp = await client.get(
        f"{host}/v1/tracks/trending",
        params={"app_name": AUDIUS_APP_NAME, "limit": str(limit)},
    )
    resp.raise_for_status()
    items = (resp.json() or {}).get("data") or []
    return [
        _normalize_audius_track(item, host)
        for item in items[:limit]
        if isinstance(item, dict) and item.get("id")
    ]
