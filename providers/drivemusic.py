"""DriveMusic HTML music provider."""

from __future__ import annotations

from typing import Any
from urllib.parse import quote, urljoin

from bs4 import BeautifulSoup

from .common import _clean_text, _format_duration, get_http_client

DRIVEMUSIC_BASE_URL = "https://drivemusic.club"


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
    resp = await get_http_client().get(f"{DRIVEMUSIC_BASE_URL}/", params=params)
    resp.raise_for_status()
    return parse_drivemusic_html(resp.text, limit=limit)


async def get_drivemusic_home(limit: int = 20) -> list[dict[str, Any]]:
    """Fetch popular tracks from DriveMusic home page."""
    resp = await get_http_client().get(f"{DRIVEMUSIC_BASE_URL}/")
    resp.raise_for_status()
    return parse_drivemusic_html(resp.text, limit=limit)
