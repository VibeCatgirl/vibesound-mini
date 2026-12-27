"""VibeSound Mini API — ad-free music search/streaming with Pro subscriptions."""

from __future__ import annotations

import hmac
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from config import Settings, load_settings
from database import get_connection, init_db
from music_service import (
    MusicServiceError,
    fetch_artist,
    fetch_home_feed,
    fetch_lyrics,
    fetch_playlist,
    resolve_audio,
    search_music,
)
from payments import (
    PaymentError,
    PaymentProviderError,
    ProviderNotConfiguredError,
    WebhookSignatureError,
    create_cryptobot_invoice,
    create_nowpayments_invoice,
    create_stripe_checkout,
    create_yookassa_payment,
    get_revenue_report,
    get_subscription_status,
    list_payments,
    process_cryptobot_webhook_event,
    process_nowpayments_webhook_event,
    process_stripe_webhook_event,
    process_yookassa_webhook_event,
    verify_cryptobot_signature,
    verify_nowpayments_signature,
    verify_stripe_signature,
)
from providers import SUPPORTED_SOURCES


class CheckoutRequest(BaseModel):
    """Payload to initiate a Pro subscription payment."""

    user_id: str = Field(..., min_length=1, max_length=128)
    description: str = Field(default="", max_length=128)


def _get_user_id(request: Request, explicit_user_id: str | None = None) -> str:
    """Resolve user ID from query param or X-User-Id header."""
    header_uid = request.headers.get("X-User-Id", "").strip()
    candidate = (explicit_user_id or header_uid or "anonymous").strip()
    return candidate[:128] or "anonymous"


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build and configure the FastAPI application."""
    cfg = settings or load_settings()

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        init_db(cfg.db_path)
        yield

    application = FastAPI(
        title="VibeSound Mini API",
        description=(
            "Self-contained ad-free music search and streaming API "
            "(JioSaavn, Muzofond, Audius, DriveMusic, Hitmos, Archive.org, CCMixter) "
            "with Pro subscriptions via CryptoBot, NOWPayments, Stripe, and YooKassa."
        ),
        version="3.0.0",
        lifespan=lifespan,
    )
    application.state.settings = cfg

    application.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_credentials="*" not in cfg.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    def require_admin(x_admin_key: str = Header(default="")) -> None:
        if not cfg.admin_api_key:
            raise HTTPException(
                status_code=503,
                detail="Admin API is disabled. Set ADMIN_API_KEY in environment.",
            )
        if not hmac.compare_digest(x_admin_key, cfg.admin_api_key):
            raise HTTPException(status_code=401, detail="Invalid or missing X-Admin-Key")

    def subscription_terms(description: str) -> tuple[int, str]:
        return (
            cfg.pro_monthly_price_cents,
            description or f"VibeSound Pro ({cfg.pro_monthly_days} days)",
        )

    @application.get("/")
    async def root() -> dict[str, Any]:
        return {
            "name": "VibeSound Mini API",
            "version": "3.0.0",
            "music_sources": list(SUPPORTED_SOURCES),
            "youtube_enabled": False,
            "payments": {
                "cryptobot_configured": cfg.is_cryptobot_configured,
                "nowpayments_configured": cfg.is_nowpayments_configured,
                "stripe_configured": cfg.is_stripe_configured,
                "yookassa_configured": cfg.is_yookassa_configured,
            },
        }

    @application.get("/health")
    async def health() -> dict[str, Any]:
        db_ok = False
        try:
            with get_connection(cfg.db_path) as conn:
                conn.execute("SELECT 1").fetchone()
            db_ok = True
        except Exception:
            db_ok = False
        return {
            "status": "ok" if db_ok else "degraded",
            "database": "ok" if db_ok else "error",
            "admin_configured": bool(cfg.admin_api_key),
            "music_sources": list(SUPPORTED_SOURCES),
            "youtube_enabled": False,
            "cryptobot_configured": cfg.is_cryptobot_configured,
            "nowpayments_configured": cfg.is_nowpayments_configured,
            "stripe_configured": cfg.is_stripe_configured,
            "yookassa_configured": cfg.is_yookassa_configured,
        }

    @application.get("/api/search")
    async def api_search(
        q: str = Query(..., min_length=1, max_length=100),
        limit: int = Query(20, ge=1, le=50),
        offset: int = Query(0, ge=0),
        source: str | None = Query(
            default=None,
            description=(
                "Optional filter: jiosaavn, muzofond, audius, drivemusic, "
                "hitmos, archive, ccmixter"
            ),
        ),
    ) -> dict[str, Any]:
        try:
            return await search_music(q, limit=limit, offset=offset, source=source)
        except MusicServiceError as exc:
            msg = str(exc).lower()
            status = 400 if ("disabled" in msg or "unsupported" in msg) else 502
            raise HTTPException(status_code=status, detail=str(exc)) from exc

    @application.get("/api/playlist")
    async def api_playlist(
        url: str = Query(..., min_length=1, max_length=2000),
        limit: int = Query(100, ge=1, le=200),
    ) -> dict[str, Any]:
        try:
            return await fetch_playlist(url, limit=limit)
        except MusicServiceError as exc:
            status = 400 if "disabled" in str(exc).lower() else 502
            raise HTTPException(status_code=status, detail=str(exc)) from exc

    @application.get("/api/artist")
    async def api_artist(
        name: str = Query(..., min_length=1, max_length=120),
        source: str | None = Query(default=None),
    ) -> dict[str, Any]:
        try:
            return await fetch_artist(name, source=source)
        except MusicServiceError as exc:
            msg = str(exc).lower()
            if "not found" in msg:
                status = 404
            elif "disabled" in msg or "supported for" in msg:
                status = 400
            else:
                status = 502
            raise HTTPException(status_code=status, detail=str(exc)) from exc

    @application.get("/api/lyrics")
    async def api_lyrics(
        artist: str = Query(..., min_length=1, max_length=300),
        title: str = Query(..., min_length=1, max_length=300),
    ) -> dict[str, Any]:
        try:
            return await fetch_lyrics(artist, title)
        except MusicServiceError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    @application.get("/api/stream")
    async def api_stream(
        url: str = Query(..., min_length=1, max_length=2000),
        redirect: bool = Query(False),
    ) -> Any:
        try:
            info = await resolve_audio(url)
        except MusicServiceError as exc:
            status = 400 if "disabled" in str(exc).lower() else 502
            raise HTTPException(status_code=status, detail=str(exc)) from exc
        if redirect:
            return RedirectResponse(url=info["audio_url"], status_code=302)
        return {"status": "ready", **info}

    @application.get("/api/download")
    async def api_download(
        request: Request,
        url: str = Query(..., min_length=1, max_length=2000),
        user_id: str | None = Query(default=None),
    ) -> dict[str, Any]:
        sub = get_subscription_status(cfg.db_path, _get_user_id(request, user_id))
        if not sub["is_active"]:
            raise HTTPException(
                status_code=402,
                detail="Active Pro subscription required for downloads.",
            )
        try:
            info = await resolve_audio(url)
        except MusicServiceError as exc:
            status = 400 if "disabled" in str(exc).lower() else 502
            raise HTTPException(status_code=status, detail=str(exc)) from exc
        return {"status": "download_ready", **info}

    @application.get("/api/home")
    async def api_home() -> dict[str, Any]:
        try:
            return await fetch_home_feed()
        except MusicServiceError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    @application.get("/api/subscription/status")
    async def api_subscription_status(
        request: Request,
        user_id: str | None = Query(default=None),
    ) -> dict[str, Any]:
        return get_subscription_status(cfg.db_path, _get_user_id(request, user_id))

    @application.get("/api/revenue", dependencies=[Depends(require_admin)])
    async def api_revenue() -> dict[str, Any]:
        return get_revenue_report(cfg.db_path)

    @application.get("/api/payments", dependencies=[Depends(require_admin)])
    async def api_payments(user_id: str | None = Query(default=None)) -> dict[str, Any]:
        payments = list_payments(cfg.db_path, user_id=user_id)
        return {"payments": payments, "count": len(payments)}

    @application.post("/api/payments/stripe/checkout")
    async def api_stripe_checkout(payload: CheckoutRequest) -> dict[str, Any]:
        amount_cents, description = subscription_terms(payload.description)
        try:
            return await create_stripe_checkout(cfg, payload.user_id, amount_cents, description)
        except ProviderNotConfiguredError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except PaymentProviderError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    @application.post("/api/payments/stripe/webhook")
    async def api_stripe_webhook(
        request: Request,
        stripe_signature: str = Header(default="", alias="Stripe-Signature"),
    ) -> dict[str, Any]:
        raw_body = await request.body()
        try:
            verify_stripe_signature(raw_body, stripe_signature, cfg.stripe_webhook_secret)
            event = await request.json()
            return process_stripe_webhook_event(cfg, event)
        except ProviderNotConfiguredError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except (WebhookSignatureError, PaymentError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @application.post("/api/payments/yookassa/create")
    async def api_yookassa_create(payload: CheckoutRequest) -> dict[str, Any]:
        amount_cents, description = subscription_terms(payload.description)
        try:
            return await create_yookassa_payment(cfg, payload.user_id, amount_cents, description)
        except ProviderNotConfiguredError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except PaymentProviderError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    @application.post("/api/payments/yookassa/webhook")
    async def api_yookassa_webhook(request: Request) -> dict[str, Any]:
        try:
            event = await request.json()
            return await process_yookassa_webhook_event(cfg, event)
        except ProviderNotConfiguredError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except PaymentProviderError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        except PaymentError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @application.post("/api/payments/cryptobot/create")
    async def api_cryptobot_create(payload: CheckoutRequest) -> dict[str, Any]:
        amount_cents, description = subscription_terms(payload.description)
        try:
            return await create_cryptobot_invoice(cfg, payload.user_id, amount_cents, description)
        except ProviderNotConfiguredError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except PaymentProviderError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    @application.post("/api/payments/cryptobot/webhook")
    async def api_cryptobot_webhook(
        request: Request,
        signature: str = Header(default="", alias="crypto-pay-api-signature"),
    ) -> dict[str, Any]:
        raw_body = await request.body()
        try:
            verify_cryptobot_signature(raw_body, signature, cfg.cryptobot_api_token)
            event = await request.json()
            return process_cryptobot_webhook_event(cfg, event)
        except ProviderNotConfiguredError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except (WebhookSignatureError, PaymentError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @application.post("/api/payments/nowpayments/create")
    async def api_nowpayments_create(payload: CheckoutRequest) -> dict[str, Any]:
        amount_cents, description = subscription_terms(payload.description)
        try:
            return await create_nowpayments_invoice(
                cfg, payload.user_id, amount_cents, description
            )
        except ProviderNotConfiguredError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except PaymentProviderError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    @application.post("/api/payments/nowpayments/webhook")
    async def api_nowpayments_webhook(
        request: Request,
        signature: str = Header(default="", alias="x-nowpayments-sig"),
    ) -> dict[str, Any]:
        try:
            event = await request.json()
            verify_nowpayments_signature(event, signature, cfg.nowpayments_ipn_secret)
            return process_nowpayments_webhook_event(cfg, event)
        except ProviderNotConfiguredError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except (WebhookSignatureError, PaymentError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @application.get("/payments/success")
    async def payment_success(payment_id: str = Query(default="")) -> dict[str, str]:
        return {
            "status": "pending_confirmation",
            "payment_id": payment_id,
            "message": (
                "Payment submitted. Subscription activates after provider webhook verification."
            ),
        }

    @application.get("/payments/cancel")
    async def payment_cancel(payment_id: str = Query(default="")) -> dict[str, str]:
        return {
            "status": "canceled",
            "payment_id": payment_id,
            "message": "Payment was canceled.",
        }

    return application


app = create_app()
