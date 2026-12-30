"""Caching, relevance ranking, deduplication, and cover art enrichment."""

from __future__ import annotations

import asyncio
import hashlib
import html
import re
import time
from collections import OrderedDict
from typing import Any
from urllib.parse import quote

import httpx

from providers.common import get_http_client

HTTP_TIMEOUT_SECONDS = 2.0
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
)
DEFAULT_HEADERS = {"User-Agent": USER_AGENT}


class BoundedCache:
    """Fixed-capacity LRU cache with optional TTL in seconds."""

    def __init__(self, maxsize: int = 250, ttl_seconds: float = 300.0) -> None:
        self._data: OrderedDict[str, tuple[float, Any]] = OrderedDict()
        self.maxsize = maxsize
        self.ttl_seconds = ttl_seconds

    def get(self, key: str) -> Any | None:
        """Return cached value if present and not expired, otherwise None."""
        entry = self._data.get(key)
        if entry is None:
            return None
        ts, value = entry
        if self.ttl_seconds > 0 and (time.monotonic() - ts) > self.ttl_seconds:
            self._data.pop(key, None)
            return None
        self._data.move_to_end(key)
        return value

    def set(self, key: str, value: Any) -> None:
        """Store a value, evicting the least recently used entry if full."""
        if key in self._data:
            self._data.move_to_end(key)
        self._data[key] = (time.monotonic(), value)
        while len(self._data) > self.maxsize:
            self._data.popitem(last=False)

    def clear(self) -> None:
        """Remove all cached entries."""
        self._data.clear()


COVER_CACHE = BoundedCache(maxsize=500, ttl_seconds=3600.0)
DURATION_CACHE = BoundedCache(maxsize=1000, ttl_seconds=3600.0)


def normalize_text(text: str) -> str:
    """Normalize text for fuzzy relevance matching and deduplication."""
    cleaned = text.lower().strip()
    cleaned = re.sub(r"[^\w\s]", " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def calculate_relevance(query: str, artist: str, title: str) -> float:
    """Score how well a track matches the search query."""
    q_norm = normalize_text(query)
    a_norm = normalize_text(artist)
    t_norm = normalize_text(title)
    q_words = [w for w in q_norm.split() if w]
    if not q_words:
        return 0.0

    score = 0.0
    if q_norm == a_norm:
        score += 200.0
    elif a_norm.startswith(q_norm):
        score += 140.0
    elif q_norm in a_norm:
        score += 90.0

    if q_norm == t_norm:
        score += 160.0
    elif t_norm.startswith(q_norm):
        score += 110.0
    elif q_norm in t_norm:
        score += 80.0

    combined = f"{a_norm} {t_norm}"
    if q_norm in combined:
        score += 70.0

    matched_words = 0
    for word in q_words:
        escaped = re.escape(word)
        if word in combined:
            matched_words += 1
        if re.search(rf"\b{escaped}\b", a_norm):
            score += 25.0
        if re.search(rf"\b{escaped}\b", t_norm):
            score += 20.0

    missing_words = len(q_words) - matched_words
    if missing_words:
        score -= missing_words * 60.0
    else:
        score += 50.0

    return score


def rank_and_deduplicate(
    query: str, tracks: list[dict[str, Any]], limit: int
) -> list[dict[str, Any]]:
    """Rank tracks by relevance and deduplicate by normalized artist + title."""
    scored: list[tuple[float, dict[str, Any]]] = []
    for track in tracks:
        artist = str(track.get("artist") or "")
        title = str(track.get("title") or "")
        score = calculate_relevance(query, artist, title)
        scored.append((score, track))

    scored.sort(key=lambda pair: pair[0], reverse=True)

    seen_keys: set[str] = set()
    unique: list[dict[str, Any]] = []
    for score, track in scored:
        a_key = normalize_text(str(track.get("artist") or ""))
        t_key = normalize_text(str(track.get("title") or ""))
        pair_key = f"{a_key}::{t_key}"
        if pair_key != "::" and pair_key in seen_keys:
            continue
        if pair_key != "::":
            seen_keys.add(pair_key)
        item = dict(track)
        item["relevance_score"] = round(score, 1)
        unique.append(item)
        if len(unique) >= limit:
            break
    return unique


def generate_fallback_cover(artist: str, title: str) -> str:
    """Generate a deterministic SVG cover art data URL.

    The hue is derived from a stable MD5 digest so the same track always gets
    the same artwork across processes (``hash()`` is randomized per process).

    RU: Детерминированная SVG-обложка; оттенок зависит от стабильного MD5.
    """
    digest = hashlib.md5(f"{artist} {title}".encode(), usedforsecurity=False)
    hue = int(digest.hexdigest()[:8], 16) % 360
    initials = html.escape((artist[:1] + title[:1]).upper() or "♫")
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="300" height="300" viewBox="0 0 300 300">'
        f'<defs><linearGradient id="grad" x1="0%" y1="0%" x2="100%" y2="100%">'
        f'<stop offset="0%" style="stop-color:hsl({hue},80%,25%);stop-opacity:1"/>'
        f'<stop offset="100%" style="stop-color:hsl({(hue + 60) % 360},90%,15%);stop-opacity:1"/>'
        f"</linearGradient></defs>"
        f'<rect width="300" height="300" fill="url(#grad)" rx="24"/>'
        '<circle cx="150" cy="150" r="70" fill="none" '
        'stroke="rgba(255,255,255,0.15)" stroke-width="4"/>'
        '<circle cx="150" cy="150" r="30" fill="none" '
        'stroke="rgba(255,255,255,0.25)" stroke-width="3"/>'
        f'<circle cx="150" cy="150" r="8" fill="rgba(255,255,255,0.7)"/>'
        f'<text x="150" y="270" font-family="system-ui,sans-serif" font-size="28" '
        f'font-weight="bold" fill="rgba(255,255,255,0.85)" text-anchor="middle">{initials}</text>'
        f"</svg>"
    )
    return f"data:image/svg+xml;utf8,{quote(svg)}"


def _format_secs(seconds: int | float | None) -> str:
    try:
        total = int(round(float(seconds or 0)))
    except (TypeError, ValueError):
        return ""
    if total <= 0:
        return ""
    mins, secs = divmod(total, 60)
    return f"{mins}:{secs:02d}"


async def fetch_itunes_meta(client: httpx.AsyncClient, term: str) -> tuple[str, int]:
    """Query Apple iTunes Search API for artwork URL and track duration in seconds."""
    if not term:
        return "", 0
    try:
        resp = await client.get(
            "https://itunes.apple.com/search",
            params={"term": term, "media": "music", "limit": "1"},
            timeout=HTTP_TIMEOUT_SECONDS,
        )
        if resp.status_code != 200:
            return "", 0
        results = resp.json().get("results") or []
        if results:
            item = results[0]
            art = (
                str(item["artworkUrl100"]).replace("100x100bb", "600x600bb")
                if item.get("artworkUrl100")
                else ""
            )
            dur_ms = item.get("trackTimeMillis")
            dur = int(round(float(dur_ms) / 1000.0)) if dur_ms else 0
            return art, max(0, dur)
    except (httpx.HTTPError, ValueError, TypeError, AttributeError, KeyError):
        return "", 0
    return "", 0


async def fetch_itunes_cover(client: httpx.AsyncClient, term: str) -> str:
    """Query Apple iTunes Search API for 600x600 artwork."""
    art, _dur = await fetch_itunes_meta(client, term)
    return art


async def fetch_deezer_meta(client: httpx.AsyncClient, term: str) -> tuple[str, int]:
    """Query Deezer Search API for album artwork URL and track duration in seconds."""
    if not term:
        return "", 0
    try:
        resp = await client.get(
            "https://api.deezer.com/search",
            params={"q": term, "limit": "1"},
            timeout=HTTP_TIMEOUT_SECONDS,
        )
        if resp.status_code != 200:
            return "", 0
        items = resp.json().get("data") or []
        if items:
            item = items[0]
            album = item.get("album") or {}
            art = (
                album.get("cover_xl")
                or album.get("cover_big")
                or album.get("cover_medium")
                or ""
            )
            raw_dur = item.get("duration")
            dur = int(round(float(raw_dur))) if raw_dur else 0
            return str(art), max(0, dur)
    except (httpx.HTTPError, ValueError, TypeError, AttributeError, KeyError):
        return "", 0
    return "", 0


async def fetch_deezer_cover(client: httpx.AsyncClient, term: str) -> str:
    """Query Deezer Search API for high-res album artwork."""
    art, _dur = await fetch_deezer_meta(client, term)
    return art


async def fetch_theaudiodb_meta(
    client: httpx.AsyncClient, artist: str, title: str
) -> tuple[str, int]:
    """Query TheAudioDB free API for track/album artwork and duration."""
    if not artist or not title:
        return "", 0
    try:
        resp = await client.get(
            "https://www.theaudiodb.com/api/v1/json/2/searchtrack.php",
            params={"s": artist, "t": title},
            timeout=HTTP_TIMEOUT_SECONDS,
        )
        if resp.status_code != 200:
            return "", 0
        tracks = (resp.json() or {}).get("track") or []
        if tracks:
            item = tracks[0]
            art = str(item.get("strTrackThumb") or item.get("strTrack3DCase") or "")
            raw_dur = item.get("intDuration")
            dur = int(round(float(raw_dur) / 1000.0)) if raw_dur else 0
            return art, max(0, dur)
    except (httpx.HTTPError, ValueError, TypeError, AttributeError, KeyError):
        return "", 0
    return "", 0


async def fetch_musicbrainz_meta(
    client: httpx.AsyncClient, artist: str, title: str
) -> tuple[str, int]:
    """Query MusicBrainz + Cover Art Archive for release cover and duration."""
    if not artist or not title:
        return "", 0
    try:
        query = f'recording:"{title}" AND artist:"{artist}"'
        resp = await client.get(
            "https://musicbrainz.org/ws/2/recording/",
            params={"query": query, "fmt": "json", "limit": "1"},
            headers={"User-Agent": "VibeSoundMini/4.1 (https://vibesound.duckdns.org)"},
            timeout=HTTP_TIMEOUT_SECONDS,
        )
        if resp.status_code != 200:
            return "", 0
        recs = (resp.json() or {}).get("recordings") or []
        if not recs:
            return "", 0
        rec = recs[0]
        raw_len = rec.get("length")
        dur = int(round(float(raw_len) / 1000.0)) if raw_len else 0
        releases = rec.get("releases") or []
        rel_id = str(releases[0].get("id") or "") if releases else ""
        art = f"https://coverartarchive.org/release/{rel_id}/front-500" if rel_id else ""
        return art, max(0, dur)
    except (httpx.HTTPError, ValueError, TypeError, AttributeError, KeyError):
        return "", 0


async def fetch_track_meta(artist: str, title: str) -> tuple[str, int]:
    """Resolve artwork URL and duration (seconds) from Deezer, iTunes, TheAudioDB, MusicBrainz."""
    key = f"{artist.lower().strip()}::{title.lower().strip()}"
    cached_cover = COVER_CACHE.get(key)
    cached_dur = DURATION_CACHE.get(key)
    if cached_cover and cached_dur is not None:
        return str(cached_cover), int(cached_dur)

    clean_artist = re.sub(r"\s*\(.*?\)", "", artist).strip()
    clean_title = re.sub(r"\s*\(.*?\)", "", title).strip()
    term = f"{clean_artist} {clean_title}".strip() or clean_artist

    art_url = str(cached_cover) if cached_cover else ""
    dur_sec = int(cached_dur) if cached_dur is not None else 0
    if term:
        client = get_http_client()
        primary = await asyncio.gather(
            fetch_deezer_meta(client, term),
            fetch_itunes_meta(client, term),
            return_exceptions=True,
        )
        for res in primary:
            if isinstance(res, tuple):
                c_url, c_dur = res
                if not art_url and isinstance(c_url, str) and c_url.startswith("http"):
                    art_url = c_url
                if dur_sec <= 0 and isinstance(c_dur, int) and c_dur > 0:
                    dur_sec = c_dur

        if (not art_url or dur_sec <= 0) and clean_artist and clean_title:
            secondary = await asyncio.gather(
                fetch_theaudiodb_meta(client, clean_artist, clean_title),
                fetch_musicbrainz_meta(client, clean_artist, clean_title),
                return_exceptions=True,
            )
            for res in secondary:
                if isinstance(res, tuple):
                    c_url, c_dur = res
                    if not art_url and isinstance(c_url, str) and c_url.startswith("http"):
                        art_url = c_url
                    if dur_sec <= 0 and isinstance(c_dur, int) and c_dur > 0:
                        dur_sec = c_dur

    if not art_url:
        art_url = generate_fallback_cover(artist, title)
    COVER_CACHE.set(key, art_url)
    if dur_sec > 0:
        DURATION_CACHE.set(key, dur_sec)
    return art_url, dur_sec


async def fetch_cover_art(artist: str, title: str) -> str:
    """Resolve artwork from cache, Deezer/iTunes in parallel, or SVG fallback."""
    art_url, _dur = await fetch_track_meta(artist, title)
    return art_url


def _is_missing_duration(track: dict[str, Any]) -> bool:
    dur = str(track.get("duration") or "").strip()
    return not dur or dur == "0:00"


async def enrich_missing_covers(tracks: list[dict[str, Any]], max_items: int = 15) -> None:
    """Populate missing cover_url and duration values in parallel."""
    missing = [
        t for t in tracks[:max_items] if not t.get("cover_url") or _is_missing_duration(t)
    ]
    if missing:
        metas = await asyncio.gather(
            *[
                fetch_track_meta(str(t.get("artist") or ""), str(t.get("title") or ""))
                for t in missing
            ],
            return_exceptions=True,
        )
        for track, meta in zip(missing, metas, strict=True):
            if isinstance(meta, tuple):
                cover, dur_sec = meta
                if not track.get("cover_url") and isinstance(cover, str) and cover:
                    track["cover_url"] = cover
                if _is_missing_duration(track) and dur_sec > 0:
                    track["duration"] = _format_secs(dur_sec)
            elif not track.get("cover_url"):
                track["cover_url"] = generate_fallback_cover(
                    str(track.get("artist") or ""), str(track.get("title") or "")
                )

    for track in tracks:
        if not track.get("cover_url"):
            track["cover_url"] = generate_fallback_cover(
                str(track.get("artist") or ""), str(track.get("title") or "")
            )
