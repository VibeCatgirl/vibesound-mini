"""Subscription and payment processing: Stripe, YooKassa, CryptoBot, and NOWPayments."""

from __future__ import annotations

import hashlib
import hmac
import json
import time
import uuid
from typing import Any

import httpx

from config import Settings
from database import get_connection

STRIPE_API_BASE = "https://api.stripe.com/v1"
YOOKASSA_API_BASE = "https://api.yookassa.ru/v3"
CRYPTOBOT_MAINNET_BASE = "https://pay.crypt.bot/api"
CRYPTOBOT_TESTNET_BASE = "https://testnet-pay.crypt.bot/api"
NOWPAYMENTS_API_BASE = "https://api.nowpayments.io/v1"
WEBHOOK_TOLERANCE_SECONDS = 300
HTTP_TIMEOUT_SECONDS = 15.0
SECONDS_PER_DAY = 86400


class PaymentError(Exception):
    """Base exception for payment and subscription operations."""


class ProviderNotConfiguredError(PaymentError):
    """Raised when a payment provider is called without required credentials."""


class WebhookSignatureError(PaymentError):
    """Raised when an incoming webhook signature fails verification."""


class PaymentProviderError(PaymentError):
    """Raised when an external payment provider returns an error."""


def get_subscription_status(db_path: str, user_id: str) -> dict[str, Any]:
    """Return current subscription entitlement for a user."""
    now = time.time()
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM subscriptions WHERE user_id = ?", (user_id,)
        ).fetchone()
    if row is None:
        return {
            "user_id": user_id,
            "plan": "free",
            "is_active": False,
            "expires_at": None,
            "provider": None,
        }
    is_active = bool(row["is_active"]) and float(row["expires_at"]) > now
    return {
        "user_id": user_id,
        "plan": row["plan"] if is_active else "free",
        "is_active": is_active,
        "expires_at": float(row["expires_at"]) if is_active else None,
        "provider": row["provider"] or None,
    }


def _activate_subscription_tx(
    conn: Any, user_id: str, provider: str, days: int, now: float
) -> None:
    """Extend or create an active Pro subscription inside a DB transaction."""
    row = conn.execute(
        "SELECT expires_at FROM subscriptions WHERE user_id = ?", (user_id,)
    ).fetchone()
    base_ts = float(row["expires_at"]) if row and float(row["expires_at"]) > now else now
    new_expires = base_ts + days * SECONDS_PER_DAY
    conn.execute(
        """
        INSERT INTO subscriptions (user_id, plan, is_active, expires_at, provider, updated_at)
        VALUES (?, 'pro', 1, ?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET
            plan = 'pro',
            is_active = 1,
            expires_at = excluded.expires_at,
            provider = excluded.provider,
            updated_at = excluded.updated_at
        """,
        (user_id, new_expires, provider, now),
    )


def _mark_payment_paid_and_fulfill(
    conn: Any,
    payment_row: Any,
    pro_monthly_days: int,
    now: float,
) -> None:
    """Transition a pending payment to paid and activate Pro subscription once."""
    if payment_row["status"] == "paid":
        return
    conn.execute(
        "UPDATE payments SET status = 'paid', updated_at = ? WHERE id = ?",
        (now, payment_row["id"]),
    )
    _activate_subscription_tx(
        conn,
        user_id=payment_row["user_id"],
        provider=payment_row["provider"],
        days=pro_monthly_days,
        now=now,
    )


def get_revenue_report(db_path: str) -> dict[str, Any]:
    """Aggregate confirmed payment revenue and active subscribers."""
    now = time.time()
    with get_connection(db_path) as conn:
        paid_row = conn.execute(
            """
            SELECT COALESCE(SUM(amount_cents), 0) AS total_cents, COUNT(*) AS count
            FROM payments
            WHERE status = 'paid'
            """
        ).fetchone()
        subs_row = conn.execute(
            """
            SELECT COUNT(*) AS count FROM subscriptions
            WHERE is_active = 1 AND expires_at > ?
            """,
            (now,),
        ).fetchone()
        by_provider = conn.execute(
            """
            SELECT provider, COALESCE(SUM(amount_cents), 0) AS total_cents, COUNT(*) AS count
            FROM payments
            WHERE status = 'paid'
            GROUP BY provider
            """
        ).fetchall()

    return {
        "confirmed_payment_revenue": round(float(paid_row["total_cents"]) / 100.0, 2),
        "confirmed_payments_count": int(paid_row["count"]),
        "active_subscribers": int(subs_row["count"]),
        "by_provider": {
            row["provider"]: {
                "revenue": round(float(row["total_cents"]) / 100.0, 2),
                "count": int(row["count"]),
            }
            for row in by_provider
        },
    }


def _create_pending_payment(
    db_path: str,
    provider: str,
    user_id: str,
    amount_cents: int,
    currency: str,
) -> str:
    """Insert a pending payment row and return its internal payment ID."""
    payment_id = f"pay_{uuid.uuid4().hex[:16]}"
    now = time.time()
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO payments (
                id, provider, external_id, user_id, amount_cents, currency,
                status, checkout_url, created_at, updated_at
            ) VALUES (?, ?, '', ?, ?, ?, 'pending', '', ?, ?)
            """,
            (payment_id, provider, user_id, amount_cents, currency, now, now),
        )
    return payment_id


def _update_payment_checkout(
    db_path: str, payment_id: str, external_id: str, checkout_url: str
) -> None:
    """Store provider session ID and checkout URL on a pending payment."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            UPDATE payments
            SET external_id = ?, checkout_url = ?, updated_at = ?
            WHERE id = ?
            """,
            (external_id, checkout_url, time.time(), payment_id),
        )


async def create_stripe_checkout(
    settings: Settings,
    user_id: str,
    amount_cents: int,
    description: str,
) -> dict[str, Any]:
    """Create a Stripe Checkout session via Stripe's REST API."""
    if not settings.is_stripe_configured:
        raise ProviderNotConfiguredError(
            "Stripe is not configured. Set STRIPE_SECRET_KEY and STRIPE_WEBHOOK_SECRET."
        )

    payment_id = _create_pending_payment(
        settings.db_path, "stripe", user_id, amount_cents, settings.stripe_currency
    )
    form_data = {
        "mode": "payment",
        "success_url": f"{settings.public_base_url}/payments/success?payment_id={payment_id}",
        "cancel_url": f"{settings.public_base_url}/payments/cancel?payment_id={payment_id}",
        "client_reference_id": user_id,
        "line_items[0][price_data][currency]": settings.stripe_currency,
        "line_items[0][price_data][unit_amount]": str(amount_cents),
        "line_items[0][price_data][product_data][name]": description,
        "line_items[0][quantity]": "1",
        "metadata[payment_id]": payment_id,
        "metadata[user_id]": user_id,
    }

    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS) as client:
        response = await client.post(
            f"{STRIPE_API_BASE}/checkout/sessions",
            data=form_data,
            headers={"Authorization": f"Bearer {settings.stripe_secret_key}"},
        )

    if response.status_code >= 400:
        raise PaymentProviderError(
            f"Stripe returned HTTP {response.status_code}: {response.text[:300]}"
        )

    session = response.json()
    session_id = str(session.get("id", ""))
    checkout_url = str(session.get("url", ""))
    _update_payment_checkout(settings.db_path, payment_id, session_id, checkout_url)

    return {
        "payment_id": payment_id,
        "provider": "stripe",
        "external_id": session_id,
        "checkout_url": checkout_url,
        "amount_cents": amount_cents,
        "currency": settings.stripe_currency,
        "status": "pending",
    }


def verify_stripe_signature(payload: bytes, sig_header: str, webhook_secret: str) -> None:
    """Verify Stripe-Signature HMAC-SHA256 header and timestamp freshness."""
    if not webhook_secret:
        raise ProviderNotConfiguredError(
            "Stripe webhook secret is not configured. Set STRIPE_WEBHOOK_SECRET."
        )
    if not sig_header:
        raise WebhookSignatureError("Missing Stripe-Signature header")

    parts: dict[str, list[str]] = {}
    for item in sig_header.split(","):
        if "=" in item:
            key, value = item.split("=", 1)
            parts.setdefault(key.strip(), []).append(value.strip())

    timestamps = parts.get("t", [])
    signatures = parts.get("v1", [])
    if not timestamps or not signatures:
        raise WebhookSignatureError("Malformed Stripe-Signature header")

    timestamp = timestamps[0]
    try:
        ts_int = int(timestamp)
    except ValueError as exc:
        raise WebhookSignatureError("Invalid Stripe signature timestamp") from exc

    if abs(time.time() - ts_int) > WEBHOOK_TOLERANCE_SECONDS:
        raise WebhookSignatureError("Stripe webhook timestamp outside tolerance")

    signed_payload = f"{timestamp}.".encode() + payload
    expected = hmac.new(
        webhook_secret.encode("utf-8"), signed_payload, hashlib.sha256
    ).hexdigest()
    if not any(hmac.compare_digest(expected, sig) for sig in signatures):
        raise WebhookSignatureError("Invalid Stripe webhook signature")


def process_stripe_webhook_event(settings: Settings, event: dict[str, Any]) -> dict[str, Any]:
    """Process a verified Stripe webhook event idempotently."""
    event_id = str(event.get("id", ""))
    event_type = str(event.get("type", ""))
    if not event_id:
        raise PaymentError("Stripe event is missing 'id'")

    now = time.time()
    with get_connection(settings.db_path) as conn:
        seen = conn.execute(
            "SELECT event_id FROM webhook_events WHERE event_id = ?", (event_id,)
        ).fetchone()
        if seen is not None:
            return {"status": "duplicate", "event_id": event_id}

        conn.execute(
            """
            INSERT INTO webhook_events (event_id, provider, event_type, received_at)
            VALUES (?, 'stripe', ?, ?)
            """,
            (event_id, event_type, now),
        )

        if event_type == "checkout.session.completed":
            obj = event.get("data", {}).get("object", {})
            if str(obj.get("payment_status", "")) == "paid":
                payment_id = str(obj.get("metadata", {}).get("payment_id", ""))
                session_id = str(obj.get("id", ""))
                row = None
                if payment_id:
                    row = conn.execute(
                        "SELECT * FROM payments WHERE id = ?", (payment_id,)
                    ).fetchone()
                if row is None and session_id:
                    row = conn.execute(
                        "SELECT * FROM payments WHERE provider = 'stripe' AND external_id = ?",
                        (session_id,),
                    ).fetchone()
                if row is not None:
                    _mark_payment_paid_and_fulfill(conn, row, settings.pro_monthly_days, now)
                    return {
                        "status": "processed",
                        "event_id": event_id,
                        "payment_id": row["id"],
                        "fulfilled": True,
                    }

    return {"status": "ignored", "event_id": event_id, "event_type": event_type}


async def create_yookassa_payment(
    settings: Settings,
    user_id: str,
    amount_cents: int,
    description: str,
) -> dict[str, Any]:
    """Create a YooKassa v3 payment."""
    if not settings.is_yookassa_configured:
        raise ProviderNotConfiguredError(
            "YooKassa is not configured. Set YOOKASSA_SHOP_ID and YOOKASSA_SECRET_KEY."
        )

    payment_id = _create_pending_payment(
        settings.db_path, "yookassa", user_id, amount_cents, settings.yookassa_currency
    )
    body = {
        "amount": {
            "value": f"{amount_cents / 100:.2f}",
            "currency": settings.yookassa_currency,
        },
        "capture": True,
        "confirmation": {
            "type": "redirect",
            "return_url": f"{settings.public_base_url}/payments/success?payment_id={payment_id}",
        },
        "description": description[:128],
        "metadata": {"payment_id": payment_id, "user_id": user_id},
    }

    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS) as client:
        response = await client.post(
            f"{YOOKASSA_API_BASE}/payments",
            json=body,
            auth=(settings.yookassa_shop_id, settings.yookassa_secret_key),
            headers={"Idempotence-Key": payment_id},
        )

    if response.status_code >= 400:
        raise PaymentProviderError(
            f"YooKassa returned HTTP {response.status_code}: {response.text[:300]}"
        )

    data = response.json()
    external_id = str(data.get("id", ""))
    checkout_url = str(data.get("confirmation", {}).get("confirmation_url", ""))
    _update_payment_checkout(settings.db_path, payment_id, external_id, checkout_url)

    return {
        "payment_id": payment_id,
        "provider": "yookassa",
        "external_id": external_id,
        "checkout_url": checkout_url,
        "amount_cents": amount_cents,
        "currency": settings.yookassa_currency,
        "status": "pending",
    }


async def process_yookassa_webhook_event(
    settings: Settings, event: dict[str, Any]
) -> dict[str, Any]:
    """Verify payment status against YooKassa API and fulfill idempotently."""
    if not settings.is_yookassa_configured:
        raise ProviderNotConfiguredError(
            "YooKassa is not configured. Set YOOKASSA_SHOP_ID and YOOKASSA_SECRET_KEY."
        )

    event_type = str(event.get("event", ""))
    external_id = str((event.get("object") or {}).get("id", ""))
    if not external_id:
        raise PaymentError("YooKassa webhook object is missing 'id'")

    event_id = f"yk_{event_type}_{external_id}"
    now = time.time()

    with get_connection(settings.db_path) as conn:
        seen = conn.execute(
            "SELECT event_id FROM webhook_events WHERE event_id = ?", (event_id,)
        ).fetchone()
        if seen is not None:
            return {"status": "duplicate", "event_id": event_id}

    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS) as client:
        verify_resp = await client.get(
            f"{YOOKASSA_API_BASE}/payments/{external_id}",
            auth=(settings.yookassa_shop_id, settings.yookassa_secret_key),
        )
    if verify_resp.status_code >= 400:
        raise PaymentProviderError(
            f"YooKassa verification failed: HTTP {verify_resp.status_code}"
        )
    verified = verify_resp.json()
    is_paid = verified.get("status") == "succeeded" and bool(verified.get("paid"))

    with get_connection(settings.db_path) as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO webhook_events (event_id, provider, event_type, received_at)
            VALUES (?, 'yookassa', ?, ?)
            """,
            (event_id, event_type, now),
        )
        if is_paid:
            payment_id = str(verified.get("metadata", {}).get("payment_id", ""))
            row = None
            if payment_id:
                row = conn.execute(
                    "SELECT * FROM payments WHERE id = ?", (payment_id,)
                ).fetchone()
            if row is None:
                row = conn.execute(
                    "SELECT * FROM payments WHERE provider = 'yookassa' AND external_id = ?",
                    (external_id,),
                ).fetchone()
            if row is not None:
                _mark_payment_paid_and_fulfill(conn, row, settings.pro_monthly_days, now)
                return {
                    "status": "processed",
                    "event_id": event_id,
                    "payment_id": row["id"],
                    "fulfilled": True,
                }

    return {"status": "ignored", "event_id": event_id, "event_type": event_type}


def _cryptobot_api_base(settings: Settings) -> str:
    return CRYPTOBOT_TESTNET_BASE if settings.cryptobot_testnet else CRYPTOBOT_MAINNET_BASE


async def create_cryptobot_invoice(
    settings: Settings,
    user_id: str,
    amount_cents: int,
    description: str,
) -> dict[str, Any]:
    """Create a Crypto Pay (@CryptoBot) invoice for USDT/TON/BTC/ETH."""
    if not settings.is_cryptobot_configured:
        raise ProviderNotConfiguredError(
            "CryptoBot is not configured. Set CRYPTOBOT_API_TOKEN."
        )

    payment_id = _create_pending_payment(
        settings.db_path, "cryptobot", user_id, amount_cents, settings.cryptobot_asset
    )
    body = {
        "asset": settings.cryptobot_asset,
        "amount": f"{amount_cents / 100:.2f}",
        "description": description[:1024],
        "payload": json.dumps({"payment_id": payment_id, "user_id": user_id}),
        "paid_btn_name": "openBot",
        "paid_btn_url": f"{settings.public_base_url}/payments/success?payment_id={payment_id}",
    }

    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS) as client:
        response = await client.post(
            f"{_cryptobot_api_base(settings)}/createInvoice",
            json=body,
            headers={"Crypto-Pay-API-Token": settings.cryptobot_api_token},
        )

    if response.status_code >= 400:
        raise PaymentProviderError(
            f"CryptoBot returned HTTP {response.status_code}: {response.text[:300]}"
        )

    data = response.json()
    if not data.get("ok"):
        raise PaymentProviderError(f"CryptoBot API error: {data}")

    result = data.get("result") or {}
    external_id = str(result.get("invoice_id", ""))
    checkout_url = str(result.get("pay_url") or result.get("bot_invoice_url") or "")
    _update_payment_checkout(settings.db_path, payment_id, external_id, checkout_url)

    return {
        "payment_id": payment_id,
        "provider": "cryptobot",
        "external_id": external_id,
        "checkout_url": checkout_url,
        "amount_cents": amount_cents,
        "currency": settings.cryptobot_asset,
        "status": "pending",
    }


def verify_cryptobot_signature(raw_body: bytes, sig_header: str, api_token: str) -> None:
    """Verify Crypto-Pay-API-Signature (HMAC-SHA256 with SHA256(token) key)."""
    if not api_token:
        raise ProviderNotConfiguredError(
            "CryptoBot is not configured. Set CRYPTOBOT_API_TOKEN."
        )
    if not sig_header:
        raise WebhookSignatureError("Missing crypto-pay-api-signature header")
    secret = hashlib.sha256(api_token.encode("utf-8")).digest()
    expected = hmac.new(secret, raw_body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, sig_header.strip()):
        raise WebhookSignatureError("Invalid CryptoBot webhook signature")


def process_cryptobot_webhook_event(settings: Settings, event: dict[str, Any]) -> dict[str, Any]:
    """Process a verified CryptoBot webhook event idempotently."""
    update_id = str(event.get("update_id", ""))
    update_type = str(event.get("update_type", ""))
    if not update_id:
        raise PaymentError("CryptoBot event is missing 'update_id'")

    event_id = f"cb_{update_id}"
    now = time.time()
    with get_connection(settings.db_path) as conn:
        seen = conn.execute(
            "SELECT event_id FROM webhook_events WHERE event_id = ?", (event_id,)
        ).fetchone()
        if seen is not None:
            return {"status": "duplicate", "event_id": event_id}

        conn.execute(
            """
            INSERT INTO webhook_events (event_id, provider, event_type, received_at)
            VALUES (?, 'cryptobot', ?, ?)
            """,
            (event_id, update_type, now),
        )

        if update_type == "invoice_paid":
            invoice = event.get("payload") or {}
            external_id = str(invoice.get("invoice_id", ""))
            payment_id = ""
            raw_meta = invoice.get("payload")
            if isinstance(raw_meta, str) and raw_meta:
                try:
                    payment_id = str(json.loads(raw_meta).get("payment_id", ""))
                except json.JSONDecodeError:
                    payment_id = ""

            row = None
            if payment_id:
                row = conn.execute(
                    "SELECT * FROM payments WHERE id = ?", (payment_id,)
                ).fetchone()
            if row is None and external_id:
                row = conn.execute(
                    "SELECT * FROM payments WHERE provider = 'cryptobot' AND external_id = ?",
                    (external_id,),
                ).fetchone()
            if row is not None:
                _mark_payment_paid_and_fulfill(conn, row, settings.pro_monthly_days, now)
                return {
                    "status": "processed",
                    "event_id": event_id,
                    "payment_id": row["id"],
                    "fulfilled": True,
                }

    return {"status": "ignored", "event_id": event_id, "event_type": update_type}


async def create_nowpayments_invoice(
    settings: Settings,
    user_id: str,
    amount_cents: int,
    description: str,
) -> dict[str, Any]:
    """Create a NOWPayments crypto invoice."""
    if not settings.is_nowpayments_configured:
        raise ProviderNotConfiguredError(
            "NOWPayments is not configured. Set NOWPAYMENTS_API_KEY and NOWPAYMENTS_IPN_SECRET."
        )

    payment_id = _create_pending_payment(
        settings.db_path,
        "nowpayments",
        user_id,
        amount_cents,
        settings.nowpayments_currency.upper(),
    )
    body = {
        "price_amount": round(amount_cents / 100.0, 2),
        "price_currency": settings.nowpayments_currency,
        "order_id": payment_id,
        "order_description": description[:200],
        "ipn_callback_url": f"{settings.public_base_url}/api/payments/nowpayments/webhook",
        "success_url": f"{settings.public_base_url}/payments/success?payment_id={payment_id}",
        "cancel_url": f"{settings.public_base_url}/payments/cancel?payment_id={payment_id}",
    }

    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS) as client:
        response = await client.post(
            f"{NOWPAYMENTS_API_BASE}/invoice",
            json=body,
            headers={"x-api-key": settings.nowpayments_api_key},
        )

    if response.status_code >= 400:
        raise PaymentProviderError(
            f"NOWPayments returned HTTP {response.status_code}: {response.text[:300]}"
        )

    data = response.json()
    external_id = str(data.get("id", ""))
    checkout_url = str(data.get("invoice_url", ""))
    _update_payment_checkout(settings.db_path, payment_id, external_id, checkout_url)

    return {
        "payment_id": payment_id,
        "provider": "nowpayments",
        "external_id": external_id,
        "checkout_url": checkout_url,
        "amount_cents": amount_cents,
        "currency": settings.nowpayments_currency.upper(),
        "status": "pending",
    }


def verify_nowpayments_signature(
    payload: dict[str, Any], sig_header: str, ipn_secret: str
) -> None:
    """Verify NOWPayments IPN x-nowpayments-sig (HMAC-SHA512 over sorted JSON)."""
    if not ipn_secret:
        raise ProviderNotConfiguredError(
            "NOWPayments IPN secret is not configured. Set NOWPAYMENTS_IPN_SECRET."
        )
    if not sig_header:
        raise WebhookSignatureError("Missing x-nowpayments-sig header")
    canonical = json.dumps(payload, separators=(",", ":"), sort_keys=True)
    expected = hmac.new(
        ipn_secret.encode("utf-8"), canonical.encode("utf-8"), hashlib.sha512
    ).hexdigest()
    if not hmac.compare_digest(expected, sig_header.strip()):
        raise WebhookSignatureError("Invalid NOWPayments IPN signature")


def process_nowpayments_webhook_event(
    settings: Settings, event: dict[str, Any]
) -> dict[str, Any]:
    """Process a verified NOWPayments IPN event idempotently."""
    payment_status = str(event.get("payment_status", "")).lower()
    order_id = str(event.get("order_id", ""))
    external_id = str(event.get("payment_id") or event.get("invoice_id") or "")
    if not order_id and not external_id:
        raise PaymentError("NOWPayments IPN is missing 'order_id' and 'payment_id'")

    event_id = f"np_{external_id or order_id}_{payment_status}"
    now = time.time()
    with get_connection(settings.db_path) as conn:
        seen = conn.execute(
            "SELECT event_id FROM webhook_events WHERE event_id = ?", (event_id,)
        ).fetchone()
        if seen is not None:
            return {"status": "duplicate", "event_id": event_id}

        conn.execute(
            """
            INSERT INTO webhook_events (event_id, provider, event_type, received_at)
            VALUES (?, 'nowpayments', ?, ?)
            """,
            (event_id, payment_status, now),
        )

        if payment_status in ("finished", "confirmed"):
            row = None
            if order_id:
                row = conn.execute(
                    "SELECT * FROM payments WHERE id = ?", (order_id,)
                ).fetchone()
            if row is None and external_id:
                row = conn.execute(
                    "SELECT * FROM payments WHERE provider = 'nowpayments' AND external_id = ?",
                    (external_id,),
                ).fetchone()
            if row is not None:
                _mark_payment_paid_and_fulfill(conn, row, settings.pro_monthly_days, now)
                return {
                    "status": "processed",
                    "event_id": event_id,
                    "payment_id": row["id"],
                    "fulfilled": True,
                }

    return {"status": "ignored", "event_id": event_id, "payment_status": payment_status}


def list_payments(db_path: str, user_id: str | None = None) -> list[dict[str, Any]]:
    """Return payment records, optionally filtered by user_id."""
    if user_id:
        query = "SELECT * FROM payments WHERE user_id = ? ORDER BY created_at DESC"
        params: tuple[Any, ...] = (user_id,)
    else:
        query = "SELECT * FROM payments ORDER BY created_at DESC LIMIT 200"
        params = ()
    with get_connection(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]
