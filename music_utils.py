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


async def fetch_itunes_cover(client: httpx.AsyncClient, term: str) -> str:
    """Query Apple iTunes Search API for 600x600 artwork."""
    if not term:
        return ""
    try:
        resp = await client.get(
            "https://itunes.apple.com/search",
            params={"term": term, "media": "music", "limit": "1"},
            timeout=HTTP_TIMEOUT_SECONDS,
        )
        if resp.status_code != 200:
            return ""
        results = resp.json().get("results") or []
        if results and results[0].get("artworkUrl100"):
            return str(results[0]["artworkUrl100"]).replace("100x100bb", "600x600bb")
    except (httpx.HTTPError, ValueError, TypeError, AttributeError, KeyError):
        return ""
    return ""


async def fetch_deezer_cover(client: httpx.AsyncClient, term: str) -> str:
    """Query Deezer Search API for high-res album artwork."""
    if not term:
        return ""
    try:
        resp = await client.get(
            "https://api.deezer.com/search",
            params={"q": term, "limit": "1"},
            timeout=HTTP_TIMEOUT_SECONDS,
        )
        if resp.status_code != 200:
            return ""
        items = resp.json().get("data") or []
        if items:
            album = items[0].get("album") or {}
            art = (
                album.get("cover_xl")
                or album.get("cover_big")
                or album.get("cover_medium")
                or ""
            )
            return str(art)
    except (httpx.HTTPError, ValueError, TypeError, AttributeError, KeyError):
        return ""
    return ""


async def fetch_cover_art(artist: str, title: str) -> str:
    """Resolve artwork from cache, Deezer/iTunes in parallel, or SVG fallback."""
    key = f"{artist.lower().strip()}::{title.lower().strip()}"
    cached = COVER_CACHE.get(key)
    if cached:
        return str(cached)

    clean_artist = re.sub(r"\s*\(.*?\)", "", artist).strip()
    clean_title = re.sub(r"\s*\(.*?\)", "", title).strip()
    term = f"{clean_artist} {clean_title}".strip() or clean_artist

    art_url = ""
    if term:
        client = get_http_client()
        deezer_art, itunes_art = await asyncio.gather(
            fetch_deezer_cover(client, term),
            fetch_itunes_cover(client, term),
            return_exceptions=True,
        )
        for candidate in (deezer_art, itunes_art):
            if isinstance(candidate, str) and candidate.startswith("http"):
                art_url = candidate
                break

    if not art_url:
        art_url = generate_fallback_cover(artist, title)
    COVER_CACHE.set(key, art_url)
    return art_url


async def enrich_missing_covers(tracks: list[dict[str, Any]], max_items: int = 12) -> None:
    """Populate missing cover_url values in parallel."""
    missing = [t for t in tracks[:max_items] if not t.get("cover_url")]
    if missing:
        covers = await asyncio.gather(
            *[
                fetch_cover_art(str(t.get("artist") or ""), str(t.get("title") or ""))
                for t in missing
            ],
            return_exceptions=True,
        )
        for track, cover in zip(missing, covers, strict=True):
            if isinstance(cover, str) and cover:
                track["cover_url"] = cover
            else:
                track["cover_url"] = generate_fallback_cover(
                    str(track.get("artist") or ""), str(track.get("title") or "")
                )

    for track in tracks:
        if not track.get("cover_url"):
            track["cover_url"] = generate_fallback_cover(
                str(track.get("artist") or ""), str(track.get("title") or "")
            )
