# Created by: Эли Кэт (Eli Cat)
# Date: 2026-12-29

"""Simple synchronous API client for VibeSound Mini API."""

from __future__ import annotations

from typing import Any

from requests import Session

BASE_URL = "https://vibesound.duckdns.org/mini"


class VibeSoundClient:
    """Simple client for VibeSound Mini API."""

    def __init__(self, base_url: str = BASE_URL) -> None:
        """Initialize the client.

        Args:
            base_url: Base URL of the API (default: https://vibesound.duckdns.org/mini)
        """
        self.base_url = base_url.rstrip("/")
        self.session = Session()

    def search(
        self,
        query: str,
        limit: int = 20,
        offset: int = 0,
        source: str | None = None,
    ) -> dict[str, Any]:
        """Search for music.

        Args:
            query: Search query (artist or song name)
            limit: Maximum number of results (1-50, default: 20)
            offset: Offset for pagination (default: 0)
            source: Optional filter by source (jiosaavn, muzofond, audius, etc.)

        Returns:
            Dictionary with search results

        Example:
            >>> client = VibeSoundClient()
            >>> results = client.search("queen", limit=5)
            >>> print(f"Found {results['count']} tracks")
        """
        params = {"q": query, "limit": limit, "offset": offset}
        if source:
            params["source"] = source

        response = self.session.get(f"{self.base_url}/api/search", params=params)
        response.raise_for_status()
        return response.json()

    def get_playlist(self, url: str, limit: int = 100) -> dict[str, Any]:
        """Get playlist by URL.

        Args:
            url: Playlist URL or ID
            limit: Maximum number of tracks (default: 100)

        Returns:
            Dictionary with playlist details

        Example:
            >>> client = VibeSoundClient()
            >>> playlist = client.get_playlist("https://jiosaavn.com/playlist/123")
            >>> print(f"Playlist: {playlist['title']}")
        """
        params = {"url": url, "limit": limit}
        response = self.session.get(f"{self.base_url}/api/playlist", params=params)
        response.raise_for_status()
        return response.json()

    def get_artist(self, name: str, source: str | None = None) -> dict[str, Any]:
        """Get artist information.

        Args:
            name: Artist name
            source: Optional source filter (jiosaavn or audius)

        Returns:
            Dictionary with artist details

        Example:
            >>> client = VibeSoundClient()
            >>> artist = client.get_artist("Queen")
            >>> print(f"Artist: {artist['name']}")
        """
        params = {"name": name}
        if source:
            params["source"] = source

        response = self.session.get(f"{self.base_url}/api/artist", params=params)
        response.raise_for_status()
        return response.json()

    def get_lyrics(self, artist: str, title: str) -> dict[str, Any]:
        """Get lyrics for a song.

        Args:
            artist: Artist name
            title: Song title

        Returns:
            Dictionary with lyrics

        Example:
            >>> client = VibeSoundClient()
            >>> lyrics = client.get_lyrics("Queen", "Bohemian Rhapsody")
            >>> if lyrics["found"]:
            ...     print(lyrics["plainLyrics"])
        """
        params = {"artist": artist, "title": title}
        response = self.session.get(f"{self.base_url}/api/lyrics", params=params)
        response.raise_for_status()
        return response.json()

    def get_home(self) -> dict[str, Any]:
        """Get home feed recommendations.

        Returns:
            Dictionary with recommended tracks

        Example:
            >>> client = VibeSoundClient()
            >>> feed = client.get_home()
            >>> for track in feed["charts"][:5]:
            ...     print(f"- {track['title']} by {track['artist']}")
        """
        response = self.session.get(f"{self.base_url}/api/home")
        response.raise_for_status()
        return response.json()

    def get_stream_url(self, url: str, redirect: bool = False) -> dict[str, Any]:
        """Get stream URL for audio.

        Args:
            url: Audio URL
            redirect: If True, ask the API for a 302 and return its target
                without downloading the audio (default: False)

        Returns:
            Dictionary with stream information

        Example:
            >>> client = VibeSoundClient()
            >>> stream = client.get_stream_url("https://example.com/audio.mp3")
            >>> print(stream["audio_url"])
        """
        params = {"url": url, "redirect": redirect}
        response = self.session.get(
            f"{self.base_url}/api/stream",
            params=params,
            allow_redirects=not redirect,
        )
        response.raise_for_status()
        if redirect:
            return {
                "status": "redirect",
                "audio_url": response.headers.get("Location", ""),
            }
        return response.json()

    def get_download_url(self, url: str) -> dict[str, Any]:
        """Get download URL for audio.

        Args:
            url: Audio URL

        Returns:
            Dictionary with download information

        Example:
            >>> client = VibeSoundClient()
            >>> download = client.get_download_url("https://example.com/audio.mp3")
            >>> print(download["audio_url"])
        """
        params = {"url": url}
        response = self.session.get(f"{self.base_url}/api/download", params=params)
        response.raise_for_status()
        return response.json()

    def health_check(self) -> dict[str, Any]:
        """Check API health.

        Returns:
            Dictionary with health status

        Example:
            >>> client = VibeSoundClient()
            >>> status = client.health_check()
            >>> print(f"Status: {status['status']}")
        """
        response = self.session.get(f"{self.base_url}/health")
        response.raise_for_status()
        return response.json()

    def get_info(self) -> dict[str, Any]:
        """Get API information.

        Returns:
            Dictionary with API details

        Example:
            >>> client = VibeSoundClient()
            >>> info = client.get_info()
            >>> print(f"Version: {info['version']}")
        """
        response = self.session.get(f"{self.base_url}/")
        response.raise_for_status()
        return response.json()

    def close(self) -> None:
        """Close the session."""
        self.session.close()

    def __enter__(self) -> VibeSoundClient:
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Context manager exit."""
        self.close()


def search(query: str, limit: int = 20, **kwargs: Any) -> dict[str, Any]:
    """Convenience function to search music.

    Args:
        query: Search query
        limit: Maximum number of results
        **kwargs: Additional parameters (source, offset)

    Returns:
        Search results
    """
    with VibeSoundClient() as client:
        return client.search(query, limit=limit, **kwargs)


def get_playlist(url: str, limit: int = 100) -> dict[str, Any]:
    """Convenience function to get playlist.

    Args:
        url: Playlist URL
        limit: Maximum number of tracks

    Returns:
        Playlist details
    """
    with VibeSoundClient() as client:
        return client.get_playlist(url, limit=limit)


def get_artist(name: str, source: str | None = None) -> dict[str, Any]:
    """Convenience function to get artist.

    Args:
        name: Artist name
        source: Optional source filter

    Returns:
        Artist details
    """
    with VibeSoundClient() as client:
        return client.get_artist(name, source=source)


def get_lyrics(artist: str, title: str) -> dict[str, Any]:
    """Convenience function to get lyrics.

    Args:
        artist: Artist name
        title: Song title

    Returns:
        Lyrics
    """
    with VibeSoundClient() as client:
        return client.get_lyrics(artist, title)


def get_home() -> dict[str, Any]:
    """Convenience function to get home feed.

    Returns:
        Home feed recommendations
    """
    with VibeSoundClient() as client:
        return client.get_home()


def get_stream_url(url: str, redirect: bool = False) -> dict[str, Any]:
    """Convenience function to get stream URL.

    Args:
        url: Audio URL
        redirect: If True, ask the API for a 302 and return its target

    Returns:
        Stream information
    """
    with VibeSoundClient() as client:
        return client.get_stream_url(url, redirect=redirect)


def get_download_url(url: str) -> dict[str, Any]:
    """Convenience function to get download URL.

    Args:
        url: Audio URL

    Returns:
        Download information
    """
    with VibeSoundClient() as client:
        return client.get_download_url(url)


def health_check() -> dict[str, Any]:
    """Convenience function to check health.

    Returns:
        Health status
    """
    with VibeSoundClient() as client:
        return client.health_check()


def get_info() -> dict[str, Any]:
    """Convenience function to get API info.

    Returns:
        API information
    """
    with VibeSoundClient() as client:
        return client.get_info()
