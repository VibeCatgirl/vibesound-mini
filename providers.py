"""HTTP/HTML music providers: JioSaavn, Muzofond, Audius, DriveMusic, Hitmos,
Archive.org, and CCMixter."""

from __future__ import annotations

import base64
import hashlib
import html
import json
import re
from typing import Any
from urllib.parse import quote, urljoin, urlparse

import httpx
from bs4 import BeautifulSoup
from Crypto.Cipher import DES
from Crypto.Util.Padding import unpad

HTTP_TIMEOUT_SECONDS = 12.0
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)
DEFAULT_HEADERS = {"User-Agent": USER_AGENT, "Accept-Language": "ru,en;q=0.9"}

JIOSAAVN_API_URL = "https://www.jiosaavn.com/api.php"
JIOSAAVN_DES_KEY = b"38346591"

AUDIUS_DISCOVERY_URL = "https://api.audius.co"
AUDIUS_FALLBACK_HOST = "https://discoveryprovider.audius.co"
AUDIUS_APP_NAME = "vibesound_mini"

MUZOFOND_BASE_URL = "https://muzofond.fm"
DRIVEMUSIC_BASE_URL = "https://drivemusic.club"
HITMOS_BASE_URL = "https://rus.hitmotop.com"
ARCHIVE_SEARCH_URL = "https://archive.org/advancedsearch.php"
CCMIXTER_API_URL = "https://ccmixter.org/api/query"

SUPPORTED_SOURCES = (
    "jiosaavn",
    "muzofond",
    "audius",
    "drivemusic",
    "hitmos",
    "archive",
    "ccmixter",
)

# Source aliases that must be rejected everywhere (YouTube is disabled).
# RU: Псевдонимы источника, которые всегда отклоняются (YouTube отключён).
YOUTUBE_SOURCE_ALIASES = frozenset({"youtube", "yt", "ytmusic", "youtube_music"})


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


def _clean_text(value: Any) -> str:
    """Unescape HTML entities and collapse whitespace."""
    if value is None:
        return ""
    return re.sub(r"\s+", " ", html.unescape(str(value))).strip()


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
            # Invalid base64 or padding: fall back to the preview URL.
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
    headers = {**DEFAULT_HEADERS, "Referer": "https://www.jiosaavn.com/"}
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS, headers=headers) as client:
        resp = await client.get(JIOSAAVN_API_URL, params=params)
    resp.raise_for_status()
    data = resp.json()
    raw_items = data.get("results") or []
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
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS, headers=DEFAULT_HEADERS) as client:
        resp = await client.get(JIOSAAVN_API_URL, params=params)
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
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS, headers=DEFAULT_HEADERS) as client:
        search_resp = await client.get(JIOSAAVN_API_URL, params=search_params)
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
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS, headers=DEFAULT_HEADERS) as client:
        resp = await client.get(JIOSAAVN_API_URL, params=params)
    resp.raise_for_status()
    data = resp.json()
    items = data if isinstance(data, list) else data.get("results") or []
    return [
        _normalize_jiosaavn_track(item)
        for item in items[:limit]
        if isinstance(item, dict) and item.get("id")
    ]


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
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS, headers=DEFAULT_HEADERS) as client:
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
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS, headers=DEFAULT_HEADERS) as client:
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
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS, headers=DEFAULT_HEADERS) as client:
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
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS, headers=DEFAULT_HEADERS) as client:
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


def parse_muzofond_html(html_text: str, limit: int = 20) -> list[dict[str, Any]]:
    """Parse track entries from a Muzofond search or home HTML page."""
    soup = BeautifulSoup(html_text, "html.parser")
    results: list[dict[str, Any]] = []
    for item in soup.select("li.item"):
        play_btn = item.select_one("li.play[data-url], [data-url]")
        raw_url = str(play_btn.get("data-url") or "").strip() if play_btn else ""
        if not raw_url:
            continue
        stream_url = urljoin(MUZOFOND_BASE_URL, raw_url)
        artist_el = item.select_one("span.artist")
        title_el = item.select_one("span.track")
        duration_el = item.select_one(".duration")
        raw_dur = item.get("data-duration") or (duration_el.get_text() if duration_el else "")
        track_id = str(item.get("data-id") or len(results) + 1)
        results.append(
            {
                "id": f"muzofond:{track_id}",
                "title": _clean_text(title_el.get_text() if title_el else "Unknown Title"),
                "artist": _clean_text(artist_el.get_text() if artist_el else "Unknown Artist"),
                "album": "",
                "duration": _format_duration(str(raw_dur)),
                "cover_url": "",
                "url": stream_url,
                "stream_url": stream_url,
                "play_url": f"/api/stream?url={quote(stream_url, safe='')}",
                "type": "song",
                "source": "muzofond",
            }
        )
        if len(results) >= limit:
            break
    return results


async def search_muzofond(query: str, limit: int = 20) -> list[dict[str, Any]]:
    """Search tracks on Muzofond."""
    url = f"{MUZOFOND_BASE_URL}/search/{quote(query.strip(), safe='')}"
    async with httpx.AsyncClient(
        timeout=HTTP_TIMEOUT_SECONDS, headers=DEFAULT_HEADERS, follow_redirects=True
    ) as client:
        resp = await client.get(url)
    resp.raise_for_status()
    return parse_muzofond_html(resp.text, limit=limit)


async def get_muzofond_home(limit: int = 20) -> list[dict[str, Any]]:
    """Fetch popular tracks from Muzofond home page."""
    async with httpx.AsyncClient(
        timeout=HTTP_TIMEOUT_SECONDS, headers=DEFAULT_HEADERS, follow_redirects=True
    ) as client:
        resp = await client.get(MUZOFOND_BASE_URL)
    resp.raise_for_status()
    return parse_muzofond_html(resp.text, limit=limit)


def parse_drivemusic_html(html_text: str, limit: int = 20) -> list[dict[str, Any]]:
    """Parse track entries from a DriveMusic search or home HTML page."""
    soup = BeautifulSoup(html_text, "html.parser")
    results: list[dict[str, Any]] = []
    for item in soup.select(".music-popular__item, .popular-play"):
        play_el = item.select_one("[data-url]") or (item if item.has_attr("data-url") else None)
        raw_url = str(play_el.get("data-url") or "").strip() if play_el else ""
        if not raw_url:
            continue
        stream_url = urljoin(DRIVEMUSIC_BASE_URL, raw_url)
        name_links = item.select(".popular-play-name a")
        if name_links:
            title = _clean_text(name_links[0].get_text())
            artist = (
                " & ".join(_clean_text(link.get_text()) for link in name_links[1:])
                if len(name_links) > 1
                else "Unknown Artist"
            )
        else:
            artist_el = item.select_one(".popular-play-author, .popular-play-composition a")
            title_el = item.select_one(".popular-play-name, .popular-play-composition span")
            title = _clean_text(title_el.get_text() if title_el else "Unknown Title")
            artist = _clean_text(artist_el.get_text() if artist_el else "Unknown Artist")
        duration_el = item.select_one(".popular-play-time")
        img_el = item.select_one("img")
        cover_url = urljoin(DRIVEMUSIC_BASE_URL, str(img_el.get("src") or "")) if img_el else ""
        results.append(
            {
                "id": f"drivemusic:{len(results) + 1}",
                "title": title,
                "artist": artist,
                "album": "",
                "duration": _format_duration(duration_el.get_text() if duration_el else ""),
                "cover_url": cover_url,
                "url": stream_url,
                "stream_url": stream_url,
                "play_url": f"/api/stream?url={quote(stream_url, safe='')}",
                "type": "song",
                "source": "drivemusic",
            }
        )
        if len(results) >= limit:
            break
    return results


async def search_drivemusic(query: str, limit: int = 20) -> list[dict[str, Any]]:
    """Search tracks on DriveMusic."""
    params = {"do": "search", "subaction": "search", "story": query.strip()}
    async with httpx.AsyncClient(
        timeout=HTTP_TIMEOUT_SECONDS, headers=DEFAULT_HEADERS, follow_redirects=True
    ) as client:
        resp = await client.get(f"{DRIVEMUSIC_BASE_URL}/", params=params)
    resp.raise_for_status()
    return parse_drivemusic_html(resp.text, limit=limit)


async def get_drivemusic_home(limit: int = 20) -> list[dict[str, Any]]:
    """Fetch popular tracks from DriveMusic home page."""
    async with httpx.AsyncClient(
        timeout=HTTP_TIMEOUT_SECONDS, headers=DEFAULT_HEADERS, follow_redirects=True
    ) as client:
        resp = await client.get(f"{DRIVEMUSIC_BASE_URL}/")
    resp.raise_for_status()
    return parse_drivemusic_html(resp.text, limit=limit)


def parse_hitmos_html(html_text: str, limit: int = 20) -> list[dict[str, Any]]:
    """Parse track entries from Hitmos (data-musmeta JSON attributes)."""
    results: list[dict[str, Any]] = []
    metas = re.findall(r"data-musmeta='([^']+)'", html_text)
    if not metas:
        metas = re.findall(r'data-musmeta="([^"]+)"', html_text)

    for raw_meta in metas:
        try:
            meta = json.loads(html.unescape(raw_meta))
        except Exception:
            continue
        raw_url = str(meta.get("url") or "").strip()
        title = _clean_text(meta.get("title") or "")
        if not raw_url or not title:
            continue
        stream_url = urljoin(HITMOS_BASE_URL, raw_url)
        raw_img = str(meta.get("img") or "").strip()
        cover_url = urljoin(HITMOS_BASE_URL, raw_img) if raw_img else ""
        raw_id = str(meta.get("id") or "").replace("track-id-", "").strip()
        track_id = re.sub(r"[^a-zA-Z0-9_-]", "", raw_id) or hashlib.md5(
            stream_url.encode("utf-8"), usedforsecurity=False
        ).hexdigest()[:12]
        results.append(
            {
                "id": f"hitmos:{track_id}",
                "title": title,
                "artist": _clean_text(meta.get("artist") or "Unknown Artist"),
                "album": "",
                "duration": _format_duration(meta.get("duration") or ""),
                "cover_url": cover_url,
                "url": stream_url,
                "stream_url": stream_url,
                "play_url": f"/api/stream?url={quote(stream_url, safe='')}",
                "type": "song",
                "source": "hitmos",
            }
        )
        if len(results) >= limit:
            break
    return results


async def search_hitmos(query: str, limit: int = 20) -> list[dict[str, Any]]:
    """Search tracks on Hitmos (rus.hitmotop.com)."""
    headers = {**DEFAULT_HEADERS, "Referer": f"{HITMOS_BASE_URL}/"}
    async with httpx.AsyncClient(
        timeout=HTTP_TIMEOUT_SECONDS, headers=headers, follow_redirects=True
    ) as client:
        resp = await client.get(f"{HITMOS_BASE_URL}/search", params={"q": query.strip()})
    resp.raise_for_status()
    return parse_hitmos_html(resp.text, limit=limit)


async def get_hitmos_home(limit: int = 20) -> list[dict[str, Any]]:
    """Fetch popular tracks from Hitmos home page."""
    headers = {**DEFAULT_HEADERS, "Referer": f"{HITMOS_BASE_URL}/"}
    async with httpx.AsyncClient(
        timeout=HTTP_TIMEOUT_SECONDS, headers=headers, follow_redirects=True
    ) as client:
        resp = await client.get(f"{HITMOS_BASE_URL}/")
    resp.raise_for_status()
    return parse_hitmos_html(resp.text, limit=limit)


async def search_archive(query: str, limit: int = 10) -> list[dict[str, Any]]:
    """Search Archive.org audio items (great for OSTs, visual novels, classical)."""
    clean_q = re.sub(r"[^a-zA-Z0-9\s-]", " ", query).strip()
    if not clean_q:
        return []
    solr_q = f'("{clean_q}" OR "{clean_q} OST") AND mediatype:(audio)'
    params = {
        "q": solr_q,
        "fl[]": ["identifier", "title", "creator"],
        "rows": "3",
        "output": "json",
    }
    results: list[dict[str, Any]] = []
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS, headers=DEFAULT_HEADERS) as client:
        resp = await client.get(ARCHIVE_SEARCH_URL, params=params)
        resp.raise_for_status()
        docs = (resp.json() or {}).get("response", {}).get("docs") or []
        for doc in docs:
            ident = str(doc.get("identifier") or "").strip()
            if not ident:
                continue
            creator = _clean_text(doc.get("creator") or "Archive.org")
            doc_title = _clean_text(doc.get("title") or "OST")
            meta_resp = await client.get(f"https://archive.org/metadata/{ident}/files")
            if meta_resp.status_code != 200:
                continue
            files = (meta_resp.json() or {}).get("result") or []
            mp3s = [f for f in files if str(f.get("name") or "").lower().endswith(".mp3")]
            for file_info in mp3s[:4]:
                name = str(file_info.get("name") or "")
                stream_url = f"https://archive.org/download/{ident}/{quote(name)}"
                title = _clean_text(
                    file_info.get("title") or re.sub(r"^\d+[\s.-]+|\.mp3$", "", name)
                )
                track_id = hashlib.md5(
                    stream_url.encode("utf-8"), usedforsecurity=False
                ).hexdigest()[:12]
                results.append(
                    {
                        "id": f"archive:{track_id}",
                        "title": title or doc_title,
                        "artist": f"{creator} ({doc_title})",
                        "album": doc_title,
                        "duration": _format_duration(file_info.get("length")),
                        "cover_url": f"https://archive.org/services/img/{ident}",
                        "url": stream_url,
                        "stream_url": stream_url,
                        "play_url": f"/api/stream?url={quote(stream_url, safe='')}",
                        "type": "song",
                        "source": "archive",
                    }
                )
                if len(results) >= limit:
                    return results
    return results


async def search_ccmixter(query: str, limit: int = 10) -> list[dict[str, Any]]:
    """Search CCMixter public Creative Commons JSON API."""
    params: dict[str, Any] = {"f": "json", "limit": str(limit)}
    if query.strip():
        params["searchp"] = query.strip()
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS, headers=DEFAULT_HEADERS) as client:
        resp = await client.get(CCMIXTER_API_URL, params=params)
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
    return "direct"


def is_youtube_url(url: str) -> bool:
    """Return True if URL points to YouTube or YouTube Music (explicitly disabled)."""
    host = urlparse(url).netloc.lower()
    return any(
        domain in host for domain in ("youtube.com", "youtu.be", "youtube-nocookie.com")
    )
