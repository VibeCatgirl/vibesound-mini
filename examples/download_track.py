# Created by: Эли Кэт (Eli Cat)
# Date: 2026-12-29

"""Простейший скрипт скачивания трека через VibeSound Mini API.
Simplest track download script for the VibeSound Mini API.

Шаги / Steps:
1. /api/search — найти трек (find a track)
2. /api/download — получить прямую ссылку (resolve direct audio URL)
3. Скачать аудио в папку downloads/ (save the audio file)

Запуск / Run: python examples/download_track.py
"""

from __future__ import annotations

from pathlib import Path

import httpx

BASE_URL = "https://vibesound.duckdns.org/mini"


def _safe_filename(artist: str, title: str, extension: str) -> str:
    """Build a filesystem-safe file name.

    RU: Формирует безопасное имя файла (Windows/macOS/Linux).
    """
    name = f"{artist} - {title}"
    cleaned = "".join(c for c in name if c not in '\\/:*?"<>|').strip(" .")
    return f"{cleaned or 'track'}.{extension}"


def main() -> None:
    """Find a track and download it to downloads/."""
    # 1. Поиск трека / Search for a track
    search = httpx.get(
        f"{BASE_URL}/api/search",
        params={"q": "queen", "source": "hitmos", "limit": 1},
        timeout=15,
    )
    search.raise_for_status()
    results = search.json().get("results") or []
    if not results:
        print("Nothing found — change the query in params.")
        return
    track = results[0]
    print(f"{track['artist']} — {track['title']}")

    # 2. Получаем прямую ссылку на аудио / Resolve the direct audio URL
    response = httpx.get(
        f"{BASE_URL}/api/download",
        params={"url": track["stream_url"]},
        timeout=15,
    )
    response.raise_for_status()
    info = response.json()
    audio_url = info.get("audio_url")
    if not audio_url:
        print("API did not return an audio_url.")
        return

    # 3. Скачиваем файл / Download the audio file
    audio = httpx.get(audio_url, timeout=60, follow_redirects=True)
    audio.raise_for_status()

    output_dir = Path(__file__).resolve().parent.parent / "downloads"
    output_dir.mkdir(exist_ok=True)
    filename = _safe_filename(
        str(track.get("artist") or "Unknown Artist"),
        str(track.get("title") or "Unknown Title"),
        str(info.get("ext") or "mp3"),
    )
    path = output_dir / filename
    path.write_bytes(audio.content)

    print(f"Saved: {path} ({len(audio.content) / 1024 / 1024:.2f} MB)")


if __name__ == "__main__":
    main()
