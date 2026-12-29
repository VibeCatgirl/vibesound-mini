"""Terminal music player built on the VibeSound Mini API.

Простой интерактивный музыкальный плеер в терминале.
Terminal player / RU + EN comments and docstrings.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import httpx

BASE_URL = "https://vibesound.duckdns.org/mini"
TIMEOUT_SECONDS = 15.0
DOWNLOAD_TIMEOUT_SECONDS = 60.0


class SimpleMusicPlayer:
    """Minimal terminal player backed by the public VibeSound Mini API.

    RU: Минимальный терминальный плеер поверх публичного API.
    """

    def __init__(self, base_url: str = BASE_URL) -> None:
        """Create an HTTP client for the API.

        RU: Создаёт HTTP-клиент для API.
        """
        self.base_url = base_url.rstrip("/")
        self.client = httpx.Client(timeout=TIMEOUT_SECONDS)
        print("🎵 Музыкальный плеер инициализирован")

    def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        """GET a JSON endpoint and raise on HTTP errors.

        RU: Выполняет GET-запрос и возвращает JSON, поднимая ошибку при сбое.
        """
        response = self.client.get(f"{self.base_url}{path}", params=params)
        response.raise_for_status()
        return response.json()

    def search(self, query: str, limit: int = 10) -> dict[str, Any]:
        """Search tracks by query.

        RU: Ищет треки по запросу.
        """
        print(f"\n🔍 Поиск: '{query}'")
        return self._get("/api/search", {"q": query, "limit": limit})

    def play(self, track: dict[str, Any]) -> str | None:
        """Resolve and print a direct audio URL for a search result.

        RU: Получает прямую ссылку на аудио для результата поиска.
        """
        track_url = track.get("stream_url") or track.get("url")
        if not track_url:
            print("❌ У трека нет ссылки для воспроизведения")
            return None

        print(f"\n▶️ Воспроизведение: {track.get('title', 'Unknown')} — "
              f"{track.get('artist', 'Unknown')}")
        try:
            data = self._get("/api/stream", {"url": track_url})
        except httpx.HTTPError as exc:
            print(f"❌ Ошибка при получении трека: {exc}")
            return None

        audio_url = str(data.get("audio_url") or "")
        if not audio_url:
            print("❌ API не вернул audio_url")
            return None

        print(f"✅ Источник: {data.get('source', 'unknown')}")
        print(f"✅ Формат: {data.get('ext', 'unknown')}")
        print(f"✅ URL: {audio_url}")
        return audio_url

    def download(self, track: dict[str, Any], filename: str | None = None) -> str | None:
        """Download a track to the current directory.

        RU: Скачивает трек в текущую директорию.
        """
        track_url = track.get("stream_url") or track.get("url")
        if not track_url:
            print("❌ У трека нет ссылки для скачивания")
            return None

        print(f"\n📥 Скачивание: {track.get('title', 'Unknown')} — "
              f"{track.get('artist', 'Unknown')}")
        try:
            info = self._get("/api/download", {"url": track_url})
            audio_url = str(info.get("audio_url") or "")
            if not audio_url:
                print("❌ API не вернул audio_url")
                return None

            target = Path(filename) if filename else self._default_filename(track, info)
            with httpx.Client(timeout=DOWNLOAD_TIMEOUT_SECONDS, follow_redirects=True) as client:
                audio = client.get(audio_url)
                audio.raise_for_status()
            target.write_bytes(audio.content)
        except (httpx.HTTPError, OSError) as exc:
            print(f"❌ Ошибка при скачивании: {exc}")
            return None

        size_mb = len(audio.content) / 1024 / 1024
        print(f"✅ Файл сохранён: {target} ({size_mb:.2f} MB)")
        return str(target)

    @staticmethod
    def _default_filename(track: dict[str, Any], info: dict[str, Any]) -> Path:
        """Build a filesystem-safe ``Artist - Title.ext`` file name.

        RU: Формирует безопасное имя файла ``Артист - Название.ext``.
        """
        artist = str(track.get("artist") or "Unknown Artist")
        title = str(track.get("title") or "Unknown Title")
        ext = str(info.get("ext") or "mp3")
        safe = "".join(c for c in f"{artist} - {title}" if c not in '\\/:*?"<>|').strip()
        return Path(f"{safe or 'track'}.{ext}")

    def get_artist(self, name: str) -> dict[str, Any]:
        """Fetch artist details.

        RU: Получает информацию об артисте.
        """
        print(f"\n🎤 Информация об артисте: {name}")
        return self._get("/api/artist", {"name": name})

    def get_lyrics(self, artist: str, title: str) -> str:
        """Fetch lyrics as plain text (empty string when missing).

        RU: Получает текст песни (пустая строка, если не найдено).
        """
        print(f"\n📝 Текст песни: {title} — {artist}")
        try:
            data = self._get("/api/lyrics", {"artist": artist, "title": title})
        except httpx.HTTPError as exc:
            print(f"❌ Ошибка при получении текста: {exc}")
            return ""

        lyrics = str(data.get("plainLyrics") or data.get("syncedLyrics") or "")
        if not data.get("found") or not lyrics:
            print("❌ Текст не найден")
            return ""

        print("✅ Текст найден:")
        print(lyrics)
        return lyrics

    def get_playlist(self, url: str) -> dict[str, Any]:
        """Fetch a playlist by URL or ID.

        RU: Получает плейлист по URL или ID.
        """
        print("\n📋 Получение плейлиста")
        return self._get("/api/playlist", {"url": url})

    def get_home_feed(self) -> dict[str, Any]:
        """Fetch the home recommendation feed.

        RU: Получает домашнюю ленту рекомендаций.
        """
        print("\n🏠 Получение рекомендаций")
        return self._get("/api/home")

    def close(self) -> None:
        """Close the underlying HTTP client.

        RU: Закрывает HTTP-клиент.
        """
        self.client.close()
        print("\n👋 Плеер закрыт")

    def __enter__(self) -> SimpleMusicPlayer:
        """Enter the context manager.

        RU: Вход в контекстный менеджер.
        """
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        """Close the client on context exit.

        RU: Закрывает клиент при выходе из контекста.
        """
        self.close()

    def _show_results(self, results: dict[str, Any], limit: int = 5) -> None:
        """Print the first ``limit`` tracks of a search response.

        RU: Печатает первые ``limit`` треков из ответа поиска.
        """
        tracks = results.get("results") or []
        print(f"\n✅ Найдено треков: {results.get('count', len(tracks))}")
        for index, track in enumerate(tracks[:limit], 1):
            print(f"{index}. {track.get('title', 'Unknown')} — {track.get('artist', 'Unknown')}")

    def interactive_mode(self) -> None:
        """Run the interactive menu loop.

        RU: Запускает интерактивное меню.
        """
        print("\n" + "=" * 50)
        print("🎵 VibeSound Mini Player — Интерактивный режим")
        print("=" * 50)

        results: dict[str, Any] | None = None
        while True:
            print("\nВыберите действие:")
            print("1. 🔍 Поиск музыки")
            print("2. 🎵 Воспроизвести первый результат")
            print("3. 📥 Скачать первый результат")
            print("4. 🎤 Информация об артисте")
            print("5. 📝 Текст песни")
            print("6. 📋 Получить плейлист")
            print("7. 🏠 Рекомендации")
            print("8. 🚀 Быстрый поиск и воспроизведение")
            print("0. 🚪 Выход")

            choice = input("\nВаш выбор (0-8): ").strip()

            if choice == "0":
                self.close()
                break
            if choice == "1":
                query = input("Введите поисковый запрос: ").strip()
                results = self.search(query, limit=5)
                self._show_results(results)
            elif choice in {"2", "3"}:
                tracks = (results or {}).get("results") or []
                if not tracks:
                    print("❌ Сначала выполните поиск")
                    continue
                if choice == "2":
                    self.play(tracks[0])
                else:
                    filename = input("Имя файла (Enter для автоматического): ").strip()
                    self.download(tracks[0], filename or None)
            elif choice == "4":
                name = input("Введите имя артиста: ").strip()
                try:
                    artist = self.get_artist(name)
                except httpx.HTTPError as exc:
                    print(f"❌ Ошибка: {exc}")
                    continue
                print(f"\n✅ Артист: {artist.get('name', 'Unknown')}")
                print(f"✅ Треков: {len(artist.get('tracks') or [])}")
                for index, track in enumerate((artist.get("tracks") or [])[:5], 1):
                    print(f"{index}. {track.get('title', 'Unknown')}")
            elif choice == "5":
                artist = input("Артист: ").strip()
                title = input("Название: ").strip()
                self.get_lyrics(artist, title)
            elif choice == "6":
                url = input("URL плейлиста: ").strip()
                try:
                    playlist = self.get_playlist(url)
                except httpx.HTTPError as exc:
                    print(f"❌ Ошибка: {exc}")
                    continue
                print(f"\n✅ Название: {playlist.get('title', 'Unknown')}")
                print(f"✅ Треков: {len(playlist.get('tracks') or [])}")
            elif choice == "7":
                try:
                    feed = self.get_home_feed()
                except httpx.HTTPError as exc:
                    print(f"❌ Ошибка: {exc}")
                    continue
                charts = feed.get("charts") or []
                print(f"\n✅ Рекомендаций: {len(charts)}")
                for index, track in enumerate(charts[:5], 1):
                    print(f"{index}. {track.get('title', 'Unknown')} — "
                          f"{track.get('artist', 'Unknown')}")
            elif choice == "8":
                query = input("Поиск: ").strip()
                try:
                    results = self.search(query, limit=3)
                except httpx.HTTPError as exc:
                    print(f"❌ Ошибка: {exc}")
                    continue
                tracks = results.get("results") or []
                if tracks:
                    self._show_results(results, limit=1)
                    self.play(tracks[0])
                else:
                    print("❌ Ничего не найдено")
            else:
                print("❌ Неверный выбор")


if __name__ == "__main__":
    with SimpleMusicPlayer() as player:
        player.interactive_mode()
