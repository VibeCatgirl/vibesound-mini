"""Simple examples using :class:`VibeSoundClient`.

Простые примеры использования ``VibeSoundClient``.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from pathlib import Path

# Allow running this file directly: `python examples/simple_api_client.py`.
# RU: Добавляем корень проекта в sys.path, чтобы импорт ``api_client`` работал.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from api_client import (  # noqa: E402
    VibeSoundClient,
    get_artist,
    get_home,
    get_info,
    get_lyrics,
    health_check,
    search,
)


def example_basic_search() -> None:
    """Basic search example / Базовый поиск."""
    print("=== Basic Search ===")
    with VibeSoundClient() as client:
        results = client.search("queen", limit=5)

        print(f"Found {results['count']} tracks:")
        for track in results["results"][:5]:
            print(f"- {track['title']} — {track['artist']}")
            print(f"  URL: {track['url']}")


def example_search_with_source() -> None:
    """Search with a source filter / Поиск с фильтром источника."""
    print("\n=== Search with Source Filter ===")
    with VibeSoundClient() as client:
        results = client.search("queen", limit=5, source="jiosaavn")

        print(f"Found {results['count']} tracks from JioSaavn:")
        for track in results["results"]:
            print(f"- {track['title']} — {track['artist']}")


def example_get_playlist() -> None:
    """Get playlist example / Получение плейлиста."""
    print("\n=== Get Playlist ===")
    with VibeSoundClient() as client:
        playlist = client.get_playlist("https://jiosaavn.com/playlist/123456", limit=10)

        print(f"Playlist: {playlist['title']}")
        print(f"Tracks: {playlist['track_count']}")
        print(f"Source: {playlist['source']}")

        print("\nFirst 5 tracks:")
        for track in playlist["tracks"][:5]:
            print(f"- {track['title']} — {track['artist']}")


def example_get_artist() -> None:
    """Get artist example / Получение артиста."""
    print("\n=== Get Artist ===")
    with VibeSoundClient() as client:
        artist = client.get_artist("Queen")

        print(f"Artist: {artist['name']}")
        print(f"Subscribers: {artist.get('subscribers', 'N/A')}")
        print(f"Source: {artist['source']}")

        print("\nTop tracks:")
        for track in artist["tracks"][:5]:
            print(f"- {track['title']}")


def example_get_lyrics() -> None:
    """Get lyrics example / Получение текста песни."""
    print("\n=== Get Lyrics ===")
    with VibeSoundClient() as client:
        lyrics = client.get_lyrics("Queen", "Bohemian Rhapsody")

        if lyrics["found"]:
            print(f"Lyrics for: {lyrics['artist']} - {lyrics['title']}")
            print(f"Source: {lyrics['source']}")
            print("\nLyrics:")
            print(lyrics["plainLyrics"][:200] + "...")
        else:
            print("Lyrics not found")


def example_get_home() -> None:
    """Get the home feed / Домашняя лента."""
    print("\n=== Home Feed ===")
    with VibeSoundClient() as client:
        feed = client.get_home()

        print(f"Charts from {len(feed['sources'])} sources:")
        for track in feed["charts"][:5]:
            print(f"- {track['title']} — {track['artist']}")


def example_get_stream() -> None:
    """Resolve a stream URL / Получение ссылки на поток."""
    print("\n=== Get Stream URL ===")
    with VibeSoundClient() as client:
        stream = client.get_stream_url("https://example.com/audio.mp3")

        print(f"Source: {stream['source']}")
        print(f"Audio URL: {stream['audio_url']}")
        print(f"Extension: {stream['ext']}")


def example_get_download() -> None:
    """Resolve a download URL / Получение ссылки на скачивание."""
    print("\n=== Get Download URL ===")
    with VibeSoundClient() as client:
        download = client.get_download_url("https://example.com/audio.mp3")

        print(f"Status: {download['status']}")
        print(f"Audio URL: {download['audio_url']}")


def example_health_check() -> None:
    """Health check example / Проверка здоровья API."""
    print("\n=== Health Check ===")
    with VibeSoundClient() as client:
        health = client.health_check()

        print(f"Status: {health['status']}")
        print(f"Public URL: {health['public_url']}")
        print(f"Music sources: {', '.join(health['music_sources'])}")


def example_get_info() -> None:
    """Get API info / Информация об API."""
    print("\n=== API Info ===")
    with VibeSoundClient() as client:
        info = client.get_info()

        print(f"Name: {info['name']}")
        print(f"Version: {info['version']}")
        print(f"Public URL: {info['public_url']}")
        print(f"Music sources: {', '.join(info['music_sources'])}")
        print(f"YouTube enabled: {info['youtube_enabled']}")


def example_convenience_functions() -> None:
    """Use module-level convenience functions / Удобные функции модуля."""
    print("\n=== Convenience Functions ===")

    results = search("queen", limit=3)
    print(f"Search results: {results['count']} tracks")

    feed = get_home()
    print(f"Home feed: {len(feed['charts'])} tracks")

    artist = get_artist("Queen")
    print(f"Artist: {artist['name']}")

    lyrics = get_lyrics("Queen", "Bohemian Rhapsody")
    print(f"Lyrics found: {lyrics['found']}")

    health = health_check()
    print(f"Health: {health['status']}")

    info = get_info()
    print(f"Version: {info['version']}")


def example_context_manager() -> None:
    """Use the client as a context manager / Клиент как контекстный менеджер."""
    print("\n=== Context Manager ===")

    with VibeSoundClient() as client:
        results = client.search("queen", limit=3)
        print(f"Found {results['count']} tracks")

    # The session is closed automatically on exit.
    # RU: Сессия закрывается автоматически при выходе.


def example_save_results_to_file() -> None:
    """Save search results to JSON / Сохранение результатов в JSON."""
    print("\n=== Save Results to File ===")

    with VibeSoundClient() as client:
        results = client.search("queen", limit=10)

    with open("search_results.json", "w", encoding="utf-8") as file:
        json.dump(results, file, ensure_ascii=False, indent=2)

    print(f"Saved {results['count']} tracks to search_results.json")


def _truncate(text: str, width: int) -> str:
    """Shorten ``text`` to ``width`` characters with an ellipsis.

    RU: Обрезает строку до ``width`` символов, добавляя многоточие.
    """
    return text if len(text) <= width else f"{text[: width - 3]}..."


def example_parse_and_display() -> None:
    """Render results as a table / Вывод результатов таблицей."""
    print("\n=== Parse and Display ===")

    with VibeSoundClient() as client:
        results = client.search("queen", limit=5)

    print(f"\n{'Title':<40} {'Artist':<20}")
    print("-" * 60)

    for track in results["results"]:
        title = _truncate(str(track["title"]), 40)
        artist = _truncate(str(track["artist"]), 20)
        print(f"{title:<40} {artist:<20}")


def main() -> None:
    """Run every example sequentially.

    Note: this performs real network requests against the public API.
    RU: Запускает все примеры по очереди (реальные запросы к публичному API).
    """
    print("VibeSound Mini API - Simple Examples")
    print("=" * 50)

    examples: tuple[Callable[[], None], ...] = (
        example_basic_search,
        example_search_with_source,
        example_get_playlist,
        example_get_artist,
        example_get_lyrics,
        example_get_home,
        example_get_stream,
        example_get_download,
        example_health_check,
        example_get_info,
        example_convenience_functions,
        example_context_manager,
        example_save_results_to_file,
        example_parse_and_display,
    )
    for example in examples:
        example()

    print("\n" + "=" * 50)
    print("All examples completed!")


if __name__ == "__main__":
    main()
