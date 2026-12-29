# Created by: Эли Кэт (Eli Cat)
# Date: 2026-12-29

"""Simple examples using VibeSoundClient."""

import json

from api_client import (
    VibeSoundClient,
    get_artist,
    get_home,
    get_info,
    get_lyrics,
    health_check,
    search,
)


def example_basic_search():
    """Basic search example."""
    print("=== Basic Search ===")
    client = VibeSoundClient()

    # Search for "queen"
    results = client.search("queen", limit=5)

    print(f"Found {results['count']} tracks:")
    for track in results['results'][:5]:
        print(f"- {track['title']} — {track['artist']}")
        print(f"  URL: {track['url']}")

    client.close()


def example_search_with_source():
    """Search with source filter."""
    print("\n=== Search with Source Filter ===")
    client = VibeSoundClient()

    # Search only from JioSaavn
    results = client.search("queen", limit=5, source="jiosaavn")

    print(f"Found {results['count']} tracks from JioSaavn:")
    for track in results['results']:
        print(f"- {track['title']} — {track['artist']}")

    client.close()


def example_get_playlist():
    """Get playlist example."""
    print("\n=== Get Playlist ===")
    client = VibeSoundClient()

    # Get playlist by URL
    playlist = client.get_playlist("https://jiosaavn.com/playlist/123456", limit=10)

    print(f"Playlist: {playlist['title']}")
    print(f"Tracks: {playlist['track_count']}")
    print(f"Source: {playlist['source']}")

    print("\nFirst 5 tracks:")
    for track in playlist['tracks'][:5]:
        print(f"- {track['title']} — {track['artist']}")

    client.close()


def example_get_artist():
    """Get artist example."""
    print("\n=== Get Artist ===")
    client = VibeSoundClient()

    # Get artist information
    artist = client.get_artist("Queen")

    print(f"Artist: {artist['name']}")
    print(f"Subscribers: {artist.get('subscribers', 'N/A')}")
    print(f"Source: {artist['source']}")

    print("\nTop tracks:")
    for track in artist['tracks'][:5]:
        print(f"- {track['title']}")

    client.close()


def example_get_lyrics():
    """Get lyrics example."""
    print("\n=== Get Lyrics ===")
    client = VibeSoundClient()

    # Get lyrics
    lyrics = client.get_lyrics("Queen", "Bohemian Rhapsody")

    if lyrics['found']:
        print(f"Lyrics for: {lyrics['artist']} - {lyrics['title']}")
        print(f"Source: {lyrics['source']}")
        print("\nLyrics:")
        print(lyrics['plainLyrics'][:200] + "...")
    else:
        print("Lyrics not found")

    client.close()


def example_get_home():
    """Get home feed example."""
    print("\n=== Home Feed ===")
    client = VibeSoundClient()

    # Get home feed recommendations
    feed = client.get_home()

    print(f"Charts from {len(feed['sources'])} sources:")
    for track in feed['charts'][:5]:
        print(f"- {track['title']} — {track['artist']}")

    client.close()


def example_get_stream():
    """Get stream URL example."""
    print("\n=== Get Stream URL ===")
    client = VibeSoundClient()

    # Get stream URL
    stream = client.get_stream_url("https://example.com/audio.mp3")

    print(f"Source: {stream['source']}")
    print(f"Audio URL: {stream['audio_url']}")
    print(f"Extension: {stream['ext']}")

    client.close()


def example_get_download():
    """Get download URL example."""
    print("\n=== Get Download URL ===")
    client = VibeSoundClient()

    # Get download URL
    download = client.get_download_url("https://example.com/audio.mp3")

    print(f"Status: {download['status']}")
    print(f"Audio URL: {download['audio_url']}")

    client.close()


def example_health_check():
    """Health check example."""
    print("\n=== Health Check ===")
    client = VibeSoundClient()

    # Check health
    health = client.health_check()

    print(f"Status: {health['status']}")
    print(f"Public URL: {health['public_url']}")
    print(f"Music sources: {', '.join(health['music_sources'])}")

    client.close()


def example_get_info():
    """Get API info example."""
    print("\n=== API Info ===")
    client = VibeSoundClient()

    # Get API info
    info = client.get_info()

    print(f"Name: {info['name']}")
    print(f"Version: {info['version']}")
    print(f"Public URL: {info['public_url']}")
    print(f"Music sources: {', '.join(info['music_sources'])}")
    print(f"YouTube enabled: {info['youtube_enabled']}")

    client.close()


def example_convenience_functions():
    """Example using convenience functions."""
    print("\n=== Convenience Functions ===")

    # Search
    results = search("queen", limit=3)
    print(f"Search results: {results['count']} tracks")

    # Get home feed
    feed = get_home()
    print(f"Home feed: {len(feed['charts'])} tracks")

    # Get artist
    artist = get_artist("Queen")
    print(f"Artist: {artist['name']}")

    # Get lyrics
    lyrics = get_lyrics("Queen", "Bohemian Rhapsody")
    print(f"Lyrics found: {lyrics['found']}")

    # Health check
    health = health_check()
    print(f"Health: {health['status']}")

    # API info
    info = get_info()
    print(f"Version: {info['version']}")


def example_context_manager():
    """Example using context manager."""
    print("\n=== Context Manager ===")

    # Using with statement
    with VibeSoundClient() as client:
        results = client.search("queen", limit=3)
        print(f"Found {results['count']} tracks")

    # Session is automatically closed


def example_save_results_to_file():
    """Example saving results to JSON file."""
    print("\n=== Save Results to File ===")

    client = VibeSoundClient()

    # Search and save to file
    results = client.search("queen", limit=10)

    with open("search_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"Saved {results['count']} tracks to search_results.json")

    client.close()


def example_parse_and_display():
    """Example parsing and displaying results."""
    print("\n=== Parse and Display ===")

    client = VibeSoundClient()

    # Search
    results = client.search("queen", limit=5)

    # Display formatted output
    print(f"\n{'Title':<40} {'Artist':<20}")
    print("-" * 60)

    for track in results['results']:
        title = track['title'][:38] + "..." if len(track['title']) > 38 else track['title']
        artist = track['artist'][:18] + "..." if len(track['artist']) > 18 else track['artist']
        print(f"{title:<40} {artist:<20}")

    client.close()


if __name__ == "__main__":
    print("VibeSound Mini API - Simple Examples")
    print("=" * 50)

    example_basic_search()
    example_search_with_source()
    example_get_playlist()
    example_get_artist()
    example_get_lyrics()
    example_get_home()
    example_get_stream()
    example_get_download()
    example_health_check()
    example_get_info()
    example_convenience_functions()
    example_context_manager()
    example_save_results_to_file()
    example_parse_and_display()

    print("\n" + "=" * 50)
    print("All examples completed!")
