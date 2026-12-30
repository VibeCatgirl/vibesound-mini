"""Music providers package re-exporting all supported sources and helpers."""

from __future__ import annotations

from .archive import ARCHIVE_SEARCH_URL, search_archive
from .audius import (
    AUDIUS_APP_NAME,
    AUDIUS_DISCOVERY_URL,
    AUDIUS_FALLBACK_HOST,
    get_audius_artist,
    get_audius_playlist,
    get_audius_trending,
    search_audius,
)
from .ccmixter import CCMIXTER_API_URL, search_ccmixter
from .common import (
    DEFAULT_HEADERS,
    HTTP_TIMEOUT_SECONDS,
    SUPPORTED_SOURCES,
    USER_AGENT,
    YOUTUBE_SOURCE_ALIASES,
    close_http_client,
    detect_source_from_url,
    get_http_client,
    is_hls_url,
    is_youtube_url,
)
from .drivemusic import (
    DRIVEMUSIC_BASE_URL,
    get_drivemusic_home,
    parse_drivemusic_html,
    search_drivemusic,
)
from .hitmos import HITMOS_BASE_URL, get_hitmos_home, parse_hitmos_html, search_hitmos
from .jiosaavn import (
    JIOSAAVN_API_URL,
    JIOSAAVN_DES_KEY,
    decrypt_jiosaavn_url,
    get_jiosaavn_artist,
    get_jiosaavn_charts,
    get_jiosaavn_playlist,
    search_jiosaavn,
)
from .muzofond import (
    MUZOFOND_BASE_URL,
    get_muzofond_home,
    parse_muzofond_html,
    search_muzofond,
)
from .soundcloud import resolve_soundcloud_stream, search_soundcloud

__all__ = [
    "ARCHIVE_SEARCH_URL",
    "AUDIUS_APP_NAME",
    "AUDIUS_DISCOVERY_URL",
    "AUDIUS_FALLBACK_HOST",
    "CCMIXTER_API_URL",
    "DEFAULT_HEADERS",
    "DRIVEMUSIC_BASE_URL",
    "HITMOS_BASE_URL",
    "HTTP_TIMEOUT_SECONDS",
    "JIOSAAVN_API_URL",
    "JIOSAAVN_DES_KEY",
    "MUZOFOND_BASE_URL",
    "SUPPORTED_SOURCES",
    "USER_AGENT",
    "YOUTUBE_SOURCE_ALIASES",
    "close_http_client",
    "decrypt_jiosaavn_url",
    "detect_source_from_url",
    "get_audius_artist",
    "get_audius_playlist",
    "get_audius_trending",
    "get_drivemusic_home",
    "get_hitmos_home",
    "get_http_client",
    "get_jiosaavn_artist",
    "get_jiosaavn_charts",
    "get_jiosaavn_playlist",
    "get_muzofond_home",
    "is_hls_url",
    "is_youtube_url",
    "parse_drivemusic_html",
    "parse_hitmos_html",
    "parse_muzofond_html",
    "resolve_soundcloud_stream",
    "search_archive",
    "search_audius",
    "search_ccmixter",
    "search_drivemusic",
    "search_hitmos",
    "search_jiosaavn",
    "search_muzofond",
    "search_soundcloud",
]
