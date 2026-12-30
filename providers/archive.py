"""Archive.org audio provider (OSTs, visual novels, classical)."""

from __future__ import annotations

import hashlib
import re
from typing import Any
from urllib.parse import quote

from .common import _clean_text, _format_duration, get_http_client

ARCHIVE_SEARCH_URL = "https://archive.org/advancedsearch.php"


async def search_archive(query: str, limit: int = 10) -> list[dict[str, Any]]:
    """Search Archive.org audio items."""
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
    client = get_http_client()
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
