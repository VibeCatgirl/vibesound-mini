"""Hitmos HTML music provider."""

from __future__ import annotations

import hashlib
import html
import json
import re
from typing import Any
from urllib.parse import quote, urljoin

from .common import _clean_text, _format_duration, get_http_client

HITMOS_BASE_URL = "https://rus.hitmotop.com"
HITMOS_HEADERS = {"Referer": f"{HITMOS_BASE_URL}/"}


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
    resp = await get_http_client().get(
        f"{HITMOS_BASE_URL}/search",
        params={"q": query.strip()},
        headers=HITMOS_HEADERS,
    )
    resp.raise_for_status()
    return parse_hitmos_html(resp.text, limit=limit)


async def get_hitmos_home(limit: int = 20) -> list[dict[str, Any]]:
    """Fetch popular tracks from Hitmos home page."""
    resp = await get_http_client().get(f"{HITMOS_BASE_URL}/", headers=HITMOS_HEADERS)
    resp.raise_for_status()
    return parse_hitmos_html(resp.text, limit=limit)
