"""Music service orchestrator with caching, ranking, deduplication, and cover enrichment.

Supports JioSaavn, Muzofond, Audius, DriveMusic, Hitmos, Archive.org, and CCMixter.
Lyrics use LRCLIB with Lyrics.ovh fallback.
YouTube / YouTube Music / yt-dlp are explicitly disabled.
"""

from __future__ import annotations

import asyncio
import time
from typing import Any

import httpx

from music_utils import BoundedCache, enrich_missing_covers, rank_and_deduplicate
from providers import (
    HTTP_TIMEOUT_SECONDS,
    SUPPORTED_SOURCES,
    YOUTUBE_SOURCE_ALIASES,
    detect_source_from_url,
    get_audius_artist,
    get_audius_playlist,
    get_audius_trending,
    get_drivemusic_home,
    get_hitmos_home,
    get_http_client,
    get_jiosaavn_artist,
    get_jiosaavn_charts,
    get_jiosaavn_playlist,
    get_muzofond_home,
    is_hls_url,
    is_youtube_url,
    resolve_soundcloud_stream,
    search_archive,
    search_audius,
    search_ccmixter,
    search_drivemusic,
    search_hitmos,
    search_jiosaavn,
    search_muzofond,
    search_soundcloud,
)

LRCLIB_API_URL = "https://lrclib.net/api/get"
LYRICS_OVH_URL = "https://api.lyrics.ovh/v1"

SEARCH_CACHE = BoundedCache(maxsize=250, ttl_seconds=300.0)
PLAYLIST_CACHE = BoundedCache(maxsize=80, ttl_seconds=600.0)
LYRICS_CACHE = BoundedCache(maxsize=400, ttl_seconds=3600.0)
HOME_CACHE = BoundedCache(maxsize=10, ttl_seconds=300.0)

PRIMARY_SEARCH_SOURCES = ("jiosaavn", "muzofond", "audius", "drivemusic", "hitmos")
OST_KEYWORDS = ("ost", "soundtrack", "саундтрек", "novel", "новелл", "visual novel", "anime")
SEARCH_PROVIDER_TIMEOUT = 3.5
SOUNDCLOUD_FALLBACK_THRESHOLD = 5
COVER_ENRICH_TIMEOUT = 1.5


class ProviderCircuitBreaker:
    """Lightweight per-provider circuit breaker to skip repeatedly failing sources."""

    def __init__(self, failure_threshold: int = 3, cooldown_seconds: float = 60.0) -> None:
        self._failure_threshold = failure_threshold
        self._cooldown_seconds = cooldown_seconds
        self._failures: dict[str, int] = {}
        self._open_until: dict[str, float] = {}

    def is_open(self, provider: str) -> bool:
        """Return True while the provider is temporarily skipped."""
        until = self._open_until.get(provider)
        if until is None:
            return False
        if time.monotonic() >= until:
            self._open_until.pop(provider, None)
            self._failures.pop(provider, None)
            return False
        return True

    def record_success(self, provider: str) -> None:
        """Reset failure counters after a successful call."""
        self._failures.pop(provider, None)
        self._open_until.pop(provider, None)

    def record_failure(self, provider: str) -> None:
        """Increment failure count and open circuit once threshold is reached."""
        count = self._failures.get(provider, 0) + 1
        self._failures[provider] = count
        if count >= self._failure_threshold:
            self._open_until[provider] = time.monotonic() + self._cooldown_seconds

    def open_providers(self) -> list[str]:
        """Return providers whose circuit is currently open."""
        return [name for name in list(self._open_until) if self.is_open(name)]

    def reset(self) -> None:
        """Clear all breaker state."""
        self._failures.clear()
        self._open_until.clear()


PROVIDER_BREAKER = ProviderCircuitBreaker(failure_threshold=3, cooldown_seconds=60.0)


class MusicServiceError(Exception):
    """Raised when music providers fail or a disabled source is requested."""


async def _run_provider_search(
    source: str, query: str, limit: int, offset: int
) -> list[dict[str, Any]]:
    if source == "jiosaavn":
        return await search_jiosaavn(query, limit=limit, offset=offset)
    if source == "audius":
        return await search_audius(query, limit=limit, offset=offset)
    if source == "muzofond":
        return await search_muzofond(query, limit=limit)
    if source == "drivemusic":
        return await search_drivemusic(query, limit=limit)
    if source == "hitmos":
        return await search_hitmos(query, limit=limit)
    if source == "archive":
        return await search_archive(query, limit=limit)
    if source == "ccmixter":
        return await search_ccmixter(query, limit=limit)
    if source == "soundcloud":
        return await search_soundcloud(query, limit=limit, offset=offset)
    raise MusicServiceError(
        f"Unsupported source '{source}'. Allowed: {', '.join(SUPPORTED_SOURCES)}"
    )


async def search_music(
    query: str,
    limit: int = 20,
    offset: int = 0,
    source: str | None = None,
    enrich_covers: bool = True,
) -> dict[str, Any]:
    """Search providers in parallel with LRU caching, relevance ranking, and deduplication."""
    clean_query = query.strip()
    if source:
        normalized = source.strip().lower()
        if normalized in YOUTUBE_SOURCE_ALIASES:
            raise MusicServiceError("YouTube source is disabled in this project.")
        if normalized not in SUPPORTED_SOURCES:
            raise MusicServiceError(
                f"Unsupported source '{source}'. Allowed: {', '.join(SUPPORTED_SOURCES)}"
            )
        targets = [normalized]
    else:
        targets = list(PRIMARY_SEARCH_SOURCES)
        if any(kw in clean_query.lower() for kw in OST_KEYWORDS):
            targets.append("archive")

    cache_key = f"{clean_query.lower()}::{','.join(targets)}::{offset}::{limit}"
    cached = SEARCH_CACHE.get(cache_key)
    if cached is not None:
        return {**cached, "cached": True}

    per_source_limit = limit if len(targets) == 1 else max(8, limit // 2)
    errors: dict[str, str] = {}
    active_targets: list[str] = []
    for src in targets:
        if len(targets) > 1 and PROVIDER_BREAKER.is_open(src):
            errors[src] = "circuit open (temporarily skipped)"
            continue
        active_targets.append(src)
    if not active_targets:
        active_targets = list(targets)

    raw_outcomes = await asyncio.gather(
        *[
            asyncio.wait_for(
                _run_provider_search(src, clean_query, per_source_limit, offset),
                timeout=SEARCH_PROVIDER_TIMEOUT if len(targets) > 1 else HTTP_TIMEOUT_SECONDS,
            )
            for src in active_targets
        ],
        return_exceptions=True,
    )

    combined: list[dict[str, Any]] = []
    used_sources: list[str] = []

    for src, outcome in zip(active_targets, raw_outcomes, strict=True):
        if isinstance(outcome, Exception):
            PROVIDER_BREAKER.record_failure(src)
            errors[src] = str(outcome) or type(outcome).__name__
        else:
            PROVIDER_BREAKER.record_success(src)
            used_sources.append(src)
            combined.extend(outcome)

    # Reserve fallback: call SoundCloud (yt-dlp) only when primary HTTP sources
    # return too few results, so normal searches stay fast.
    if (
        not source
        and len(combined) < SOUNDCLOUD_FALLBACK_THRESHOLD
        and not PROVIDER_BREAKER.is_open("soundcloud")
    ):
        try:
            sc_items = await asyncio.wait_for(
                _run_provider_search("soundcloud", clean_query, per_source_limit, offset),
                timeout=6.0,
            )
            PROVIDER_BREAKER.record_success("soundcloud")
            used_sources.append("soundcloud")
            combined.extend(sc_items)
        except Exception as exc:
            PROVIDER_BREAKER.record_failure("soundcloud")
            errors["soundcloud"] = str(exc) or type(exc).__name__

    if not combined and errors and len(errors) >= len(active_targets):
        detail = "; ".join(f"{src}: {msg}" for src, msg in errors.items())
        raise MusicServiceError(f"All music providers failed ({detail})")

    ranked = rank_and_deduplicate(clean_query, combined, limit=limit)
    if enrich_covers and ranked:
        try:
            await asyncio.wait_for(enrich_missing_covers(ranked), timeout=COVER_ENRICH_TIMEOUT)
        except TimeoutError:
            pass

    payload = {
        "query": clean_query,
        "count": len(ranked),
        "total_raw": len(combined),
        "offset": offset,
        "results": ranked,
        "sources": used_sources,
        "errors": errors,
        "cached": False,
    }
    if ranked:
        SEARCH_CACHE.set(cache_key, payload)
    return payload


async def fetch_playlist(url_or_id: str, limit: int = 100) -> dict[str, Any]:
    """Fetch playlist details from Audius or JioSaavn with caching."""
    if is_youtube_url(url_or_id):
        raise MusicServiceError("YouTube playlists are disabled in this project.")

    cache_key = f"{url_or_id}::{limit}"
    cached = PLAYLIST_CACHE.get(cache_key)
    if cached is not None:
        return cached

    detected = detect_source_from_url(url_or_id)
    try:
        if detected == "audius":
            data = await get_audius_playlist(url_or_id, limit=limit)
            PLAYLIST_CACHE.set(cache_key, data)
            return data
        if detected == "jiosaavn":
            data = await get_jiosaavn_playlist(url_or_id, limit=limit)
            PLAYLIST_CACHE.set(cache_key, data)
            return data
    except Exception as exc:
        raise MusicServiceError(f"Playlist fetch failed ({detected}): {exc}") from exc

    errors: list[str] = []
    for name, fn in (
        ("jiosaavn", lambda: get_jiosaavn_playlist(url_or_id, limit=limit)),
        ("audius", lambda: get_audius_playlist(url_or_id, limit=limit)),
    ):
        try:
            data = await fn()
            if data.get("tracks"):
                PLAYLIST_CACHE.set(cache_key, data)
                return data
        except Exception as exc:
            errors.append(f"{name}: {exc}")
    raise MusicServiceError(
        "Playlist fetch failed" + (f" ({'; '.join(errors)})" if errors else "")
    )


async def fetch_artist(name: str, source: str | None = None) -> dict[str, Any]:
    """Fetch artist details and tracks from JioSaavn or Audius."""
    if source and source.strip().lower() in YOUTUBE_SOURCE_ALIASES:
        raise MusicServiceError("YouTube source is disabled in this project.")

    targets = [source.strip().lower()] if source else ["jiosaavn", "audius"]
    errors: list[str] = []
    for src in targets:
        try:
            if src == "jiosaavn":
                data = await get_jiosaavn_artist(name)
            elif src == "audius":
                data = await get_audius_artist(name)
            else:
                raise MusicServiceError(
                    f"Artist lookup is supported for jiosaavn/audius, got '{src}'"
                )
            if data:
                return data
        except MusicServiceError:
            raise
        except Exception as exc:
            errors.append(f"{src}: {exc}")

    if errors:
        raise MusicServiceError(f"Artist fetch failed ({'; '.join(errors)})")
    raise MusicServiceError(f"Artist '{name}' not found")


async def _fetch_lrclib_search(
    client: httpx.AsyncClient, artist: str, title: str
) -> dict[str, Any] | None:
    resp = await client.get(
        "https://lrclib.net/api/search",
        params={"q": f"{artist} {title}".strip()},
        timeout=HTTP_TIMEOUT_SECONDS,
    )
    if resp.status_code != 200:
        return None
    items = resp.json()
    if not isinstance(items, list):
        return None
    for item in items:
        if not isinstance(item, dict):
            continue
        plain = str(item.get("plainLyrics") or "")
        synced = str(item.get("syncedLyrics") or "")
        if plain or synced:
            return {
                "artist": str(item.get("artistName", artist)),
                "title": str(item.get("trackName", title)),
                "plainLyrics": plain,
                "syncedLyrics": synced,
                "source": "lrclib",
                "found": True,
            }
    return None


async def _fetch_netease_lyrics(
    client: httpx.AsyncClient, artist: str, title: str
) -> dict[str, Any] | None:
    """Fetch synced/plain lyrics via NetEase Cloud Music public API."""
    search_resp = await client.get(
        "https://music.163.com/api/search/get/web",
        params={"s": f"{artist} {title}".strip(), "type": "1", "limit": "1"},
        headers={"Referer": "https://music.163.com/"},
        timeout=HTTP_TIMEOUT_SECONDS,
    )
    if search_resp.status_code != 200:
        return None
    songs = ((search_resp.json() or {}).get("result") or {}).get("songs") or []
    if not songs or not songs[0].get("id"):
        return None
    song_id = songs[0]["id"]
    lyric_resp = await client.get(
        "https://music.163.com/api/song/lyric",
        params={"os": "pc", "id": str(song_id), "lv": "-1"},
        headers={"Referer": "https://music.163.com/"},
        timeout=HTTP_TIMEOUT_SECONDS,
    )
    if lyric_resp.status_code != 200:
        return None
    raw_lrc = str(((lyric_resp.json() or {}).get("lrc") or {}).get("lyric") or "").strip()
    if not raw_lrc:
        return None
    import re as _re

    plain_lines = [_re.sub(r"\[[^\]]*\]", "", line).strip() for line in raw_lrc.splitlines()]
    plain = "\n".join(line for line in plain_lines if line)
    if not plain:
        return None
    return {
        "artist": artist,
        "title": title,
        "plainLyrics": plain,
        "syncedLyrics": raw_lrc,
        "source": "netease",
        "found": True,
    }


async def _fetch_lyrics_ovh(
    client: httpx.AsyncClient, artist: str, title: str
) -> dict[str, Any] | None:
    response = await client.get(f"{LYRICS_OVH_URL}/{artist}/{title}")
    if response.status_code != 200:
        return None
    lyrics_text = str((response.json() or {}).get("lyrics") or "").strip()
    if not lyrics_text:
        return None
    return {
        "artist": artist,
        "title": title,
        "plainLyrics": lyrics_text,
        "syncedLyrics": "",
        "source": "lyrics.ovh",
        "found": True,
    }


async def fetch_lyrics(artist: str, title: str) -> dict[str, Any]:
    """Fetch lyrics from LRCLIB (get/search), Lyrics.ovh, and NetEase with caching."""
    cache_key = f"{artist.lower().strip()}::{title.lower().strip()}"
    cached = LYRICS_CACHE.get(cache_key)
    if cached is not None:
        return cached

    lrclib_error: str | None = None
    client = get_http_client()
    try:
        response = await client.get(
            LRCLIB_API_URL,
            params={"artist_name": artist, "track_name": title},
            timeout=HTTP_TIMEOUT_SECONDS,
        )
        if response.status_code == 200:
            data = response.json()
            result = {
                "artist": str(data.get("artistName", artist)),
                "title": str(data.get("trackName", title)),
                "plainLyrics": str(data.get("plainLyrics") or ""),
                "syncedLyrics": str(data.get("syncedLyrics") or ""),
                "source": "lrclib",
                "found": bool(data.get("plainLyrics") or data.get("syncedLyrics")),
            }
            if result["found"]:
                LYRICS_CACHE.set(cache_key, result)
                return result
    except httpx.HTTPError as exc:
        lrclib_error = str(exc)

    for fallback_fn in (_fetch_lrclib_search, _fetch_lyrics_ovh, _fetch_netease_lyrics):
        try:
            fb_res = await fallback_fn(client, artist, title)
            if fb_res is not None:
                LYRICS_CACHE.set(cache_key, fb_res)
                return fb_res
        except (httpx.HTTPError, ValueError, TypeError, KeyError):
            continue

    if lrclib_error:
        raise MusicServiceError(f"Lyrics request failed: {lrclib_error}")

    return {
        "artist": artist,
        "title": title,
        "plainLyrics": "",
        "syncedLyrics": "",
        "source": "lrclib",
        "found": False,
    }


async def resolve_audio(url: str) -> dict[str, Any]:
    """Validate and return a direct audio stream URL from supported providers."""
    raw = url.strip()
    if raw.startswith("sc:"):
        try:
            return await resolve_soundcloud_stream(raw)
        except Exception as exc:
            raise MusicServiceError(f"SoundCloud resolution failed: {exc}") from exc
    if not raw.startswith(("https://", "http://")):
        raise MusicServiceError("Stream URL must start with http:// or https://")
    if is_youtube_url(raw):
        raise MusicServiceError("YouTube streaming is disabled in this project.")

    source = detect_source_from_url(raw)
    if (
        source == "soundcloud"
        and "sndcdn.com" not in raw.lower()
        and not is_hls_url(raw)
        and "media-streaming.soundcloud.cloud" not in raw.lower()
    ):
        try:
            return await resolve_soundcloud_stream(raw)
        except Exception as exc:
            raise MusicServiceError(f"SoundCloud resolution failed: {exc}") from exc
    hls = is_hls_url(raw)
    ext = "m3u8" if hls else ("mp4" if source == "jiosaavn" else "mp3")
    mime_type = "application/vnd.apple.mpegurl" if hls else f"audio/{ext}"
    return {
        "audio_url": raw,
        "source_url": raw,
        "source": source,
        "ext": ext,
        "mime_type": mime_type,
        "is_hls": hls,
    }


async def fetch_home_feed(limit: int = 20) -> dict[str, Any]:
    """Fetch popular/trending tracks across primary providers with caching."""
    cache_key = f"home::{limit}"
    cached = HOME_CACHE.get(cache_key)
    if cached is not None:
        return cached

    feed_sources = ("jiosaavn", "muzofond", "audius", "drivemusic", "hitmos")
    per_source = max(5, limit // len(feed_sources) + 1)
    outcomes = await asyncio.gather(
        get_jiosaavn_charts(limit=per_source),
        get_muzofond_home(limit=per_source),
        get_audius_trending(limit=per_source),
        get_drivemusic_home(limit=per_source),
        get_hitmos_home(limit=per_source),
        return_exceptions=True,
    )
    charts: list[dict[str, Any]] = []
    sources: list[str] = []
    errors: dict[str, str] = {}
    for src, outcome in zip(feed_sources, outcomes, strict=True):
        if isinstance(outcome, Exception):
            errors[src] = str(outcome)
        else:
            sources.append(src)
            charts.extend(outcome)

    if not charts and errors:
        detail = "; ".join(f"{src}: {msg}" for src, msg in errors.items())
        raise MusicServiceError(f"All home feed providers failed ({detail})")

    sliced = charts[:limit]
    payload = {
        "charts": sliced,
        "sources": sources,
        "errors": errors,
    }
    HOME_CACHE.set(cache_key, payload)
    return payload
