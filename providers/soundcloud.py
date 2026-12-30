"""SoundCloud public track provider (non-DRM streams via yt-dlp)."""

from __future__ import annotations

import asyncio
import hashlib
from typing import Any
from urllib.parse import quote

from .common import HTTP_TIMEOUT_SECONDS, _clean_text, _format_duration, is_hls_url


def _search_soundcloud_sync(query: str, limit: int = 20, offset: int = 0) -> list[dict[str, Any]]:
    """Search public SoundCloud tracks via yt-dlp (non-DRM streams only)."""
    try:
        import yt_dlp  # type: ignore
    except ImportError as exc:
        raise RuntimeError("yt-dlp is required for SoundCloud support") from exc

    clean_q = query.strip()
    if not clean_q:
        return []
    fetch_count = max(1, min(limit + max(0, offset), 50))
    ydl_opts = {
        "quiet": True,
        "skip_download": True,
        "noplaylist": True,
        "extract_flat": True,
        "socket_timeout": int(HTTP_TIMEOUT_SECONDS),
    }
    results: list[dict[str, Any]] = []
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(f"scsearch{fetch_count}:{clean_q}", download=False)
    entries = (info or {}).get("entries") or []
    for entry in entries[offset : offset + limit]:
        if not isinstance(entry, dict):
            continue
        sid = str(entry.get("id") or "").strip()
        title = _clean_text(entry.get("title") or "")
        artist = _clean_text(entry.get("uploader") or entry.get("artist") or "SoundCloud")
        raw_dur = entry.get("duration") or 0
        try:
            dur_val = int(round(float(raw_dur)))
        except (TypeError, ValueError):
            dur_val = 0
        page_url = str(entry.get("webpage_url") or entry.get("url") or "").strip()
        if not title or not (page_url or sid):
            continue
        if 0 < dur_val <= 35:
            # Skip 30-second previews / Go+ snippets.
            continue
        if not page_url:
            page_url = f"https://soundcloud.com/tracks/{sid}"
        fallback_id = hashlib.md5(page_url.encode("utf-8"), usedforsecurity=False).hexdigest()[:12]
        results.append(
            {
                "id": f"soundcloud:{sid or fallback_id}",
                "title": title,
                "artist": artist,
                "album": "",
                "duration": _format_duration(dur_val) if dur_val > 0 else "",
                "cover_url": str(entry.get("thumbnail") or ""),
                "url": page_url,
                "stream_url": page_url,
                "play_url": f"/api/stream?url={quote(page_url, safe='')}",
                "type": "song",
                "source": "soundcloud",
            }
        )
    return results


async def search_soundcloud(
    query: str, limit: int = 20, offset: int = 0
) -> list[dict[str, Any]]:
    """Async wrapper for public SoundCloud search."""
    return await asyncio.to_thread(_search_soundcloud_sync, query, limit, offset)


def _resolve_soundcloud_sync(url: str) -> dict[str, Any]:
    """Resolve a public SoundCloud track page into a direct stream URL via yt-dlp."""
    try:
        import yt_dlp  # type: ignore
    except ImportError as exc:
        raise RuntimeError("yt-dlp is required for SoundCloud support") from exc

    target = url.split(":", 1)[1].strip() if url.startswith("sc:") else url.strip()
    ydl_opts = {
        "quiet": True,
        "skip_download": True,
        "noplaylist": True,
        "format": "bestaudio[protocol^=http]/bestaudio/best",
        "socket_timeout": int(HTTP_TIMEOUT_SECONDS),
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(target, download=False)
    if not isinstance(info, dict):
        raise RuntimeError("SoundCloud track could not be resolved")
    if info.get("drm"):
        raise RuntimeError("SoundCloud track is DRM-protected and cannot be streamed")
    stream_url = str(info.get("url") or "").strip()
    if not stream_url:
        raise RuntimeError("No playable public stream found for SoundCloud track")
    hls = is_hls_url(stream_url)
    ext = str(info.get("ext") or ("m3u8" if hls else "mp3")).lower().lstrip(".")
    if hls:
        mime = "application/vnd.apple.mpegurl"
    else:
        if ext not in ("mp3", "m4a", "mp4", "ogg", "opus", "webm", "wav"):
            ext = "mp3"
        mime = "audio/mp4" if ext in ("m4a", "mp4") else f"audio/{ext}"
    return {
        "audio_url": stream_url,
        "source_url": str(info.get("webpage_url") or target),
        "source": "soundcloud",
        "ext": ext,
        "mime_type": mime,
        "is_hls": hls,
        "duration": int(round(float(info["duration"]))) if info.get("duration") else 0,
    }


async def resolve_soundcloud_stream(url: str) -> dict[str, Any]:
    """Async wrapper for resolving public SoundCloud tracks."""
    return await asyncio.to_thread(_resolve_soundcloud_sync, url)
