"""Muzofond HTML music provider."""

from __future__ import annotations

from typing import Any
from urllib.parse import quote, urljoin

from bs4 import BeautifulSoup

from .common import _clean_text, _format_duration, get_http_client

MUZOFOND_BASE_URL = "https://muzofond.fm"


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
    resp = await get_http_client().get(url)
    resp.raise_for_status()
    return parse_muzofond_html(resp.text, limit=limit)


async def get_muzofond_home(limit: int = 20) -> list[dict[str, Any]]:
    """Fetch popular tracks from Muzofond home page."""
    resp = await get_http_client().get(MUZOFOND_BASE_URL)
    resp.raise_for_status()
    return parse_muzofond_html(resp.text, limit=limit)
