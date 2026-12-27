"""Automated tests for VibeSound Mini API."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

from Crypto.Cipher import DES
from Crypto.Util.Padding import pad
from fastapi.testclient import TestClient

from app import create_app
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


def _make_settings(tmp_path: Path, **overrides: Any) -> Settings:
    defaults: dict[str, Any] = {
        "port": 8000,
        "db_path": str(tmp_path / "test.db"),
        "admin_api_key": "test-admin-secret",
        "public_base_url": "https://example.com",
        "stripe_secret_key": "",
        "stripe_webhook_secret": "",
        "stripe_currency": "usd",
        "yookassa_shop_id": "",
        "yookassa_secret_key": "",
        "yookassa_currency": "RUB",
        "cryptobot_api_token": "",
        "cryptobot_asset": "USDT",
        "cryptobot_testnet": False,
        "nowpayments_api_key": "",
        "nowpayments_ipn_secret": "",
        "nowpayments_currency": "usd",
        "pro_monthly_price_cents": 499,
        "pro_monthly_days": 30,
        "cors_origins": ["*"],
    }
    defaults.update(overrides)
    return Settings(**defaults)


def _make_mock_response(status_code: int, payload: dict[str, Any]) -> MagicMock:
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = payload
    resp.text = json.dumps(payload)
    return resp


def _sign_stripe_payload(payload: bytes, secret: str, timestamp: int | None = None) -> str:
    ts = int(time.time()) if timestamp is None else timestamp
    signed = f"{ts}.".encode() + payload
    sig = hmac.new(secret.encode("utf-8"), signed, hashlib.sha256).hexdigest()
    return f"t={ts},v1={sig}"


def test_health_root_and_no_ads(tmp_path: Path) -> None:
    app = create_app(_make_settings(tmp_path))
    with TestClient(app) as client:
        assert client.get("/").status_code == 200
        health = client.get("/health")
        assert health.status_code == 200
        body = health.json()
        assert body["status"] == "ok"
        assert body["database"] == "ok"
        assert body["youtube_enabled"] is False
        assert body["music_sources"] == [
            "jiosaavn",
            "muzofond",
            "audius",
            "drivemusic",
            "hitmos",
            "archive",
            "ccmixter",
        ]
        # Verify ad routes are completely removed
        assert client.get("/api/ads").status_code == 404
        assert client.get("/api/ads/networks").status_code == 404
        assert client.post("/api/ads/order").status_code == 404


def test_admin_auth_enforcement(tmp_path: Path) -> None:
    disabled_app = create_app(_make_settings(tmp_path, admin_api_key=""))
    with TestClient(disabled_app) as client:
        assert client.get("/api/revenue").status_code == 503
        assert client.get("/api/payments").status_code == 503

    app = create_app(_make_settings(tmp_path))
    with TestClient(app) as client:
        assert client.get("/api/revenue").status_code == 401
        assert (
            client.get("/api/revenue", headers={"X-Admin-Key": "wrong"}).status_code == 401
        )
        headers = {"X-Admin-Key": "test-admin-secret"}
        assert client.get("/api/revenue", headers=headers).status_code == 200
        assert client.get("/api/payments", headers=headers).status_code == 200


def test_unconfigured_providers_return_503(tmp_path: Path) -> None:
    app = create_app(_make_settings(tmp_path))
    with TestClient(app) as client:
        for path in (
            "/api/payments/stripe/checkout",
            "/api/payments/yookassa/create",
            "/api/payments/cryptobot/create",
            "/api/payments/nowpayments/create",
        ):
            assert client.post(path, json={"user_id": "u1"}).status_code == 503


def test_stripe_subscription_webhook_and_idempotency(tmp_path: Path) -> None:
    secret = "whsec_test_123"
    app = create_app(
        _make_settings(
            tmp_path,
            stripe_secret_key="sk_test_123",
            stripe_webhook_secret=secret,
        )
    )
    headers = {"X-Admin-Key": "test-admin-secret"}
    mock_client = AsyncMock()
    mock_client.post.return_value = _make_mock_response(
        200, {"id": "cs_test_1", "url": "https://checkout.stripe.com/pay/cs_test_1"}
    )
    mock_cm = AsyncMock()
    mock_cm.__aenter__.return_value = mock_client
    mock_cm.__aexit__.return_value = False

    with TestClient(app) as client:
        dl = client.get("/api/download?url=https://muzofond.fm/a.mp3&user_id=pro_user")
        assert dl.status_code == 402

        with patch("payments.httpx.AsyncClient", return_value=mock_cm):
            checkout = client.post(
                "/api/payments/stripe/checkout", json={"user_id": "pro_user"}
            )
        assert checkout.status_code == 200
        payment_id = checkout.json()["payment_id"]

        event_body = json.dumps(
            {
                "id": "evt_1",
                "type": "checkout.session.completed",
                "data": {
                    "object": {
                        "id": "cs_test_1",
                        "payment_status": "paid",
                        "metadata": {"payment_id": payment_id},
                    }
                },
            }
        ).encode("utf-8")

        bad = client.post(
            "/api/payments/stripe/webhook",
            content=event_body,
            headers={"Stripe-Signature": "t=1,v1=deadbeef"},
        )
        assert bad.status_code == 400

        sig = _sign_stripe_payload(event_body, secret)
        ok = client.post(
            "/api/payments/stripe/webhook",
            content=event_body,
            headers={"Stripe-Signature": sig},
        )
        assert ok.status_code == 200
        assert ok.json()["status"] == "processed"

        dup = client.post(
            "/api/payments/stripe/webhook",
            content=event_body,
            headers={"Stripe-Signature": sig},
        )
        assert dup.json()["status"] == "duplicate"

        sub = client.get("/api/subscription/status?user_id=pro_user").json()
        assert sub["is_active"] is True
        assert sub["provider"] == "stripe"

        dl_ok = client.get("/api/download?url=https://muzofond.fm/a.mp3&user_id=pro_user")
        assert dl_ok.status_code == 200

        rev = client.get("/api/revenue", headers=headers).json()
        assert rev["confirmed_payment_revenue"] == 4.99
        assert rev["confirmed_payments_count"] == 1
        assert rev["active_subscribers"] == 1


def test_yookassa_subscription_flow(tmp_path: Path) -> None:
    app = create_app(
        _make_settings(
            tmp_path,
            yookassa_shop_id="123456",
            yookassa_secret_key="test_secret",
        )
    )
    mock_client = AsyncMock()
    mock_client.post.return_value = _make_mock_response(
        200,
        {
            "id": "yk_pay_1",
            "confirmation": {"confirmation_url": "https://yookassa.ru/checkout/yk_pay_1"},
        },
    )
    mock_cm = AsyncMock()
    mock_cm.__aenter__.return_value = mock_client
    mock_cm.__aexit__.return_value = False

    with TestClient(app) as client:
        with patch("payments.httpx.AsyncClient", return_value=mock_cm):
            created = client.post(
                "/api/payments/yookassa/create", json={"user_id": "yk_user"}
            )
        assert created.status_code == 200
        payment_id = created.json()["payment_id"]

        mock_client.get.return_value = _make_mock_response(
            200,
            {
                "id": "yk_pay_1",
                "status": "succeeded",
                "paid": True,
                "metadata": {"payment_id": payment_id},
            },
        )
        with patch("payments.httpx.AsyncClient", return_value=mock_cm):
            hook = client.post(
                "/api/payments/yookassa/webhook",
                json={"event": "payment.succeeded", "object": {"id": "yk_pay_1"}},
            )
        assert hook.status_code == 200
        assert hook.json()["status"] == "processed"
        assert client.get("/api/subscription/status?user_id=yk_user").json()["is_active"] is True


def test_cryptobot_subscription_and_signature(tmp_path: Path) -> None:
    token = "12345:AA_TEST_CRYPTOBOT_TOKEN"
    app = create_app(_make_settings(tmp_path, cryptobot_api_token=token))
    mock_client = AsyncMock()
    mock_client.post.return_value = _make_mock_response(
        200,
        {
            "ok": True,
            "result": {
                "invoice_id": 999111,
                "pay_url": "https://t.me/CryptoBot?start=IVtest",
            },
        },
    )
    mock_cm = AsyncMock()
    mock_cm.__aenter__.return_value = mock_client
    mock_cm.__aexit__.return_value = False

    with TestClient(app) as client:
        with patch("payments.httpx.AsyncClient", return_value=mock_cm):
            created = client.post(
                "/api/payments/cryptobot/create", json={"user_id": "cb_user"}
            )
        assert created.status_code == 200
        payment_id = created.json()["payment_id"]

        event_body = json.dumps(
            {
                "update_id": 4242,
                "update_type": "invoice_paid",
                "payload": {
                    "invoice_id": 999111,
                    "payload": json.dumps({"payment_id": payment_id}),
                },
            }
        ).encode("utf-8")

        bad = client.post(
            "/api/payments/cryptobot/webhook",
            content=event_body,
            headers={"crypto-pay-api-signature": "bad"},
        )
        assert bad.status_code == 400

        secret = hashlib.sha256(token.encode("utf-8")).digest()
        sig = hmac.new(secret, event_body, hashlib.sha256).hexdigest()
        ok = client.post(
            "/api/payments/cryptobot/webhook",
            content=event_body,
            headers={"crypto-pay-api-signature": sig},
        )
        assert ok.status_code == 200
        assert ok.json()["status"] == "processed"

        dup = client.post(
            "/api/payments/cryptobot/webhook",
            content=event_body,
            headers={"crypto-pay-api-signature": sig},
        )
        assert dup.json()["status"] == "duplicate"
        assert client.get("/api/subscription/status?user_id=cb_user").json()["is_active"] is True


def test_nowpayments_subscription_and_ipn_signature(tmp_path: Path) -> None:
    ipn_secret = "np_ipn_secret_xyz"
    app = create_app(
        _make_settings(
            tmp_path,
            nowpayments_api_key="np_api_key",
            nowpayments_ipn_secret=ipn_secret,
        )
    )
    mock_client = AsyncMock()
    mock_client.post.return_value = _make_mock_response(
        200,
        {
            "id": "np_inv_55",
            "invoice_url": "https://nowpayments.io/payment/?iid=np_inv_55",
        },
    )
    mock_cm = AsyncMock()
    mock_cm.__aenter__.return_value = mock_client
    mock_cm.__aexit__.return_value = False

    with TestClient(app) as client:
        with patch("payments.httpx.AsyncClient", return_value=mock_cm):
            created = client.post(
                "/api/payments/nowpayments/create", json={"user_id": "np_user"}
            )
        assert created.status_code == 200
        payment_id = created.json()["payment_id"]

        event = {
            "payment_id": "np_pay_77",
            "order_id": payment_id,
            "payment_status": "finished",
        }
        canonical = json.dumps(event, separators=(",", ":"), sort_keys=True)
        sig = hmac.new(
            ipn_secret.encode("utf-8"), canonical.encode("utf-8"), hashlib.sha512
        ).hexdigest()

        bad = client.post(
            "/api/payments/nowpayments/webhook",
            json=event,
            headers={"x-nowpayments-sig": "invalid"},
        )
        assert bad.status_code == 400

        ok = client.post(
            "/api/payments/nowpayments/webhook",
            json=event,
            headers={"x-nowpayments-sig": sig},
        )
        assert ok.status_code == 200
        assert ok.json()["status"] == "processed"
        sub = client.get("/api/subscription/status?user_id=np_user").json()
        assert sub["is_active"] is True
        assert sub["provider"] == "nowpayments"


def test_youtube_is_disabled(tmp_path: Path) -> None:
    app = create_app(_make_settings(tmp_path))
    with TestClient(app) as client:
        assert client.get("/api/search?q=queen&source=youtube").status_code == 400
        assert client.get("/api/search?q=queen&source=ytmusic").status_code == 400
        assert (
            client.get("/api/stream?url=https://music.youtube.com/watch?v=abc").status_code
            == 400
        )
        assert (
            client.get("/api/playlist?url=https://www.youtube.com/playlist?list=PL123").status_code
            == 400
        )
        assert client.get("/api/artist?name=queen&source=youtube").status_code == 400


def test_music_error_returns_502(tmp_path: Path) -> None:
    app = create_app(_make_settings(tmp_path))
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


def test_search_aggregates_and_caches(tmp_path: Path) -> None:
    SEARCH_CACHE.clear()
    app = create_app(_make_settings(tmp_path))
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


def test_lyrics_falls_back_to_lyrics_ovh(tmp_path: Path) -> None:
    LYRICS_CACHE.clear()
    app = create_app(_make_settings(tmp_path))
    mock_client = AsyncMock()
    mock_client.get.side_effect = [
        _make_mock_response(404, {}),
        _make_mock_response(200, {"lyrics": "We will rock you"}),
    ]
    mock_cm = AsyncMock()
    mock_cm.__aenter__.return_value = mock_client
    mock_cm.__aexit__.return_value = False

    with TestClient(app) as client:
        with patch("music_service.httpx.AsyncClient", return_value=mock_cm):
            resp = client.get("/api/lyrics?artist=Queen&title=WeWillRockYou")
    assert resp.status_code == 200
    body = resp.json()
    assert body["found"] is True
    assert body["source"] == "lyrics.ovh"
