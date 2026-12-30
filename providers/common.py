"""Shared HTTP client pool, constants, and URL/text helpers for music providers."""

from __future__ import annotations

import html
import re
from urllib.parse import urlparse

import httpx

HTTP_TIMEOUT_SECONDS = 12.0
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)
DEFAULT_HEADERS = {"User-Agent": USER_AGENT, "Accept-Language": "ru,en;q=0.9"}

SUPPORTED_SOURCES = (
    "jiosaavn",
    "muzofond",
    "audius",
    "drivemusic",
    "hitmos",
    "archive",
    "ccmixter",
    "soundcloud",
)

# Source aliases that must be rejected everywhere (YouTube is disabled).
# RU: Псевдонимы источника, которые всегда отклоняются (YouTube отключён).
YOUTUBE_SOURCE_ALIASES = frozenset({"youtube", "yt", "ytmusic", "youtube_music"})

_shared_client: httpx.AsyncClient | None = None


def get_http_client() -> httpx.AsyncClient:
    """Return a shared httpx.AsyncClient with connection pooling."""
    global _shared_client  # noqa: PLW0603
    if _shared_client is None or _shared_client.is_closed:
        limits = httpx.Limits(max_connections=40, max_keepalive_connections=20)
        _shared_client = httpx.AsyncClient(
            timeout=HTTP_TIMEOUT_SECONDS,
            headers=DEFAULT_HEADERS,
            follow_redirects=True,
            limits=limits,
        )
    return _shared_client


async def close_http_client() -> None:
    """Close the shared httpx.AsyncClient if open."""
    global _shared_client  # noqa: PLW0603
    if _shared_client is not None and not _shared_client.is_closed:
        await _shared_client.aclose()
    _shared_client = None


def _format_duration(seconds: int | float | str | None) -> str:
    """Convert seconds or raw duration string into MM:SS format."""
    if seconds is None or seconds == "":
        return ""
    if isinstance(seconds, str) and ":" in seconds:
        return seconds.strip()
    try:
        total = max(0, int(float(seconds)))
    except (TypeError, ValueError):
        return ""
    minutes, secs = divmod(total, 60)
    return f"{minutes}:{secs:02d}"


def _clean_text(value: object) -> str:
    """Unescape HTML entities and collapse whitespace."""
    if value is None:
        return ""
    return re.sub(r"\s+", " ", html.unescape(str(value))).strip()


def is_hls_url(url: str) -> bool:
    """Return True if the given URL points to an HLS (.m3u8) playlist."""
    raw = (url or "").strip().lower()
    if not raw:
        return False
    parsed_path = urlparse(raw).path
    return parsed_path.endswith(".m3u8") or ".m3u8?" in raw


def detect_source_from_url(url: str) -> str:
    """Identify which supported provider owns a given URL."""
    host = urlparse(url).netloc.lower()
    if "jiosaavn" in host or "saavncdn" in host:
        return "jiosaavn"
    if "audius" in host:
        return "audius"
    if "muzofond" in host:
        return "muzofond"
    if "drivemusic" in host:
        return "drivemusic"
    if "hitmotop" in host or "hitmos" in host:
        return "hitmos"
    if "archive.org" in host:
        return "archive"
    if "ccmixter" in host:
        return "ccmixter"
    if "soundcloud" in host or "sndcdn" in host:
        return "soundcloud"
    return "direct"


def is_youtube_url(url: str) -> bool:
    """Return True if URL points to YouTube or YouTube Music (explicitly disabled)."""
    host = urlparse(url).netloc.lower()
    return any(
        domain in host for domain in ("youtube.com", "youtu.be", "youtube-nocookie.com")
    )
