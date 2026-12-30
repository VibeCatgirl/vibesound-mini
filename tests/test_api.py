"""Automated tests for VibeSound Mini API."""

from __future__ import annotations

import base64
import json
from unittest.mock import AsyncMock, MagicMock, patch

from Crypto.Cipher import DES
from Crypto.Util.Padding import pad
from fastapi.testclient import TestClient

from app import _http_error, create_app
from config import Settings
from music_service import LYRICS_CACHE, SEARCH_CACHE, MusicServiceError
from music_utils import BoundedCache, generate_fallback_cover, rank_and_deduplicate
from providers import (
    JIOSAAVN_DES_KEY,
    decrypt_jiosaavn_url,
    parse_drivemusic_html,
    parse_hitmos_html,
    parse_muzofond_html,
)


def _make_settings() -> Settings:
    return Settings(
        port=8000,
        public_base_url="https://vibesound.duckdns.org/mini",
        cors_origins=["*"],
    )


def _make_mock_response(status_code: int, payload: dict) -> MagicMock:
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = payload
    resp.text = json.dumps(payload)
    return resp


def test_health_root_and_removed_monetization() -> None:
    app = create_app(_make_settings())
    with TestClient(app) as client:
        root = client.get("/")
        assert root.status_code == 200
        assert root.json()["public_url"] == "https://vibesound.duckdns.org/mini"
        assert root.json()["version"] == "4.1.0"

        health = client.get("/health")
        assert health.status_code == 200
        body = health.json()
        assert body["status"] == "ok"
        assert body["public_url"] == "https://vibesound.duckdns.org/mini"
        assert body["youtube_enabled"] is False
        assert body["music_sources"] == [
            "jiosaavn",
            "muzofond",
            "audius",
            "drivemusic",
            "hitmos",
            "archive",
            "ccmixter",
            "soundcloud",
        ]

        # Ads and payments must be gone
        assert client.get("/api/ads").status_code == 404
        assert client.get("/api/revenue").status_code == 404
        assert client.get("/api/payments").status_code == 404
        assert client.get("/api/subscription/status").status_code == 404
        assert client.post("/api/payments/cryptobot/create").status_code == 404
        assert client.post("/api/payments/nowpayments/create").status_code == 404
        assert client.post("/api/payments/stripe/checkout").status_code == 404
        assert client.post("/api/payments/yookassa/create").status_code == 404


def test_download_is_open_without_payment() -> None:
    app = create_app(_make_settings())
    with TestClient(app) as client:
        resp = client.get("/api/download?url=https://drivemusic.club/song.mp3")
        assert resp.status_code == 200
        assert resp.json()["status"] == "download_ready"
        assert resp.json()["source"] == "drivemusic"


def test_youtube_is_disabled() -> None:
    app = create_app(_make_settings())
    with TestClient(app) as client:
        assert client.get("/api/search?q=queen&source=youtube").status_code == 400
        assert client.get("/api/search?q=queen&source=ytmusic").status_code == 400
        assert (
            client.get("/api/stream?url=https://music.youtube.com/watch?v=abc").status_code
            == 400
        )
        assert (
            client.get("/api/download?url=https://music.youtube.com/watch?v=abc").status_code
            == 400
        )
        assert (
            client.get("/api/playlist?url=https://www.youtube.com/playlist?list=PL123").status_code
            == 400
        )
        assert client.get("/api/artist?name=queen&source=youtube").status_code == 400


def test_music_error_returns_502() -> None:
    app = create_app(_make_settings())
    with TestClient(app) as client:
        with patch(
            "app.search_music",
            side_effect=MusicServiceError("upstream unreachable"),
        ):
            resp = client.get("/api/search?q=queen")
        assert resp.status_code == 502


def test_jiosaavn_url_decryption() -> None:
    original = "https://aac.saavncdn.com/123/track_96.mp4"
    cipher = DES.new(JIOSAAVN_DES_KEY, DES.MODE_ECB)
    encrypted = base64.b64encode(
        cipher.encrypt(pad(original.encode("utf-8"), DES.block_size))
    ).decode("ascii")
    assert decrypt_jiosaavn_url(encrypted) == "https://aac.saavncdn.com/123/track_320.mp4"


def test_parsers_ranking_cache_and_svg_cover() -> None:
    muzo_html = """
    <ul>
      <li class="item" data-id="77" data-duration="285">
        <li class="play" data-url="/dl/track77.mp3"></li>
        <span class="artist">Kino</span>
        <span class="track">Gruppa Krovi</span>
      </li>
    </ul>
    """
    muzo = parse_muzofond_html(muzo_html)
    assert len(muzo) == 1
    assert muzo[0]["duration"] == "4:45"

    drive_html = """
    <div class="music-popular__item">
      <button data-url="/dl/song1.mp3"></button>
      <div class="popular-play-name"><a>Krylja</a><a>Nautilus</a></div>
      <span class="popular-play-time">3:40</span>
    </div>
    """
    drive = parse_drivemusic_html(drive_html)
    assert len(drive) == 1
    assert drive[0]["title"] == "Krylja"
    assert drive[0]["artist"] == "Nautilus"

    meta_json = json.dumps(
        {
            "id": "track-id-42",
            "title": "Blood Type",
            "artist": "Kino",
            "url": "/get/42.mp3",
            "img": "/img/42.jpg",
            "duration": 280,
        }
    )
    hitmos = parse_hitmos_html(f"<div data-musmeta='{meta_json}'></div>")
    assert len(hitmos) == 1
    assert hitmos[0]["id"] == "hitmos:42"

    ranked = rank_and_deduplicate(
        "Queen",
        [
            {"artist": "Random", "title": "Song"},
            {"artist": "Queen", "title": "Bohemian Rhapsody"},
            {"artist": "Queen", "title": "Bohemian Rhapsody"},
        ],
        limit=10,
    )
    assert len(ranked) == 2
    assert ranked[0]["artist"] == "Queen"

    cache = BoundedCache(maxsize=2, ttl_seconds=60.0)
    cache.set("a", 1)
    cache.set("b", 2)
    assert cache.get("a") == 1
    cache.set("c", 3)
    assert cache.get("b") is None

    assert generate_fallback_cover("Queen", "Killer").startswith("data:image/svg+xml;utf8,")


def test_http_error_mapping_is_consistent() -> None:
    assert _http_error(MusicServiceError("YouTube source is disabled")).status_code == 400
    assert _http_error(MusicServiceError("Unsupported source 'x'")).status_code == 400
    supported = MusicServiceError("Artist lookup is supported for jiosaavn/audius")
    assert _http_error(supported).status_code == 400
    assert _http_error(MusicServiceError("Artist 'nobody' not found")).status_code == 404
    assert _http_error(MusicServiceError("upstream unreachable")).status_code == 502


def test_fallback_cover_is_deterministic() -> None:
    first = generate_fallback_cover("Queen", "Killer")
    assert first == generate_fallback_cover("Queen", "Killer")
    assert first.startswith("data:image/svg+xml;utf8,")
    assert first != generate_fallback_cover("Queen", "Killer Queen")


def test_search_aggregates_and_caches() -> None:
    SEARCH_CACHE.clear()
    app = create_app(_make_settings())
    with TestClient(app) as client:
        with (
            patch(
                "music_service.search_jiosaavn",
                new=AsyncMock(
                    return_value=[
                        {
                            "id": "jiosaavn:1",
                            "artist": "Queen",
                            "title": "Rock You",
                            "cover_url": "https://example.com/1.jpg",
                            "source": "jiosaavn",
                        }
                    ]
                ),
            ),
            patch(
                "music_service.search_audius",
                new=AsyncMock(
                    return_value=[
                        {
                            "id": "audius:2",
                            "artist": "Queen",
                            "title": "Rock You",
                            "cover_url": "https://example.com/2.jpg",
                            "source": "audius",
                        }
                    ]
                ),
            ),
            patch(
                "music_service.search_muzofond",
                new=AsyncMock(side_effect=RuntimeError("timeout")),
            ),
            patch(
                "music_service.search_drivemusic",
                new=AsyncMock(
                    return_value=[
                        {
                            "id": "drivemusic:3",
                            "artist": "ACDC",
                            "title": "Rock Train",
                            "cover_url": "https://example.com/3.jpg",
                            "source": "drivemusic",
                        }
                    ]
                ),
            ),
            patch("music_service.search_hitmos", new=AsyncMock(return_value=[])),
        ):
            resp = client.get("/api/search?q=rock&limit=10")
            cached_resp = client.get("/api/search?q=rock&limit=10")
    assert resp.status_code == 200
    body = resp.json()
    assert body["count"] == 2
    assert body["total_raw"] == 3
    assert "muzofond" in body["errors"]
    assert cached_resp.json()["cached"] is True


def test_lyrics_falls_back_to_lyrics_ovh() -> None:
    LYRICS_CACHE.clear()
    app = create_app(_make_settings())
    mock_client = AsyncMock()
    mock_client.get.side_effect = [
        _make_mock_response(404, {}),
        _make_mock_response(404, {}),
        _make_mock_response(200, {"lyrics": "We will rock you"}),
    ]
    mock_cm = AsyncMock()
    mock_cm.__aenter__.return_value = mock_client
    mock_cm.__aexit__.return_value = False

    with TestClient(app) as client:
        with patch("music_service.get_http_client", return_value=mock_client):
            resp = client.get("/api/lyrics?artist=Queen&title=WeWillRockYou")
    assert resp.status_code == 200
    body = resp.json()
    assert body["found"] is True
    assert body["source"] == "lyrics.ovh"


def test_circuit_breaker_and_is_hls_flag() -> None:
    from music_service import ProviderCircuitBreaker

    breaker = ProviderCircuitBreaker(failure_threshold=2, cooldown_seconds=60.0)
    assert not breaker.is_open("hitmos")
    breaker.record_failure("hitmos")
    assert not breaker.is_open("hitmos")
    breaker.record_failure("hitmos")
    assert breaker.is_open("hitmos")
    assert breaker.open_providers() == ["hitmos"]
    breaker.record_success("hitmos")
    assert not breaker.is_open("hitmos")

    app = create_app(_make_settings())
    with TestClient(app) as client:
        hls = client.get(
            "/api/stream",
            params={"url": "https://playback.media-streaming.soundcloud.cloud/x/playlist.m3u8?a=1"},
        )
        assert hls.status_code == 200
        assert hls.json()["is_hls"] is True
        mp3 = client.get(
            "/api/stream",
            params={"url": "https://cdn.example.com/track.mp3"},
        )
        assert mp3.status_code == 200
        assert mp3.json()["is_hls"] is False
