"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

DEFAULT_DB_PATH = str(Path(__file__).parent / "vibesound.db")
DEFAULT_PORT = 8000


@dataclass(frozen=True)
class Settings:
    """Runtime settings for VibeSound Mini API."""

    port: int
    db_path: str
    admin_api_key: str
    public_base_url: str
    stripe_secret_key: str
    stripe_webhook_secret: str
    stripe_currency: str
    yookassa_shop_id: str
    yookassa_secret_key: str
    yookassa_currency: str
    cryptobot_api_token: str
    cryptobot_asset: str
    cryptobot_testnet: bool
    nowpayments_api_key: str
    nowpayments_ipn_secret: str
    nowpayments_currency: str
    pro_monthly_price_cents: int
    pro_monthly_days: int
    cors_origins: list[str]

    @property
    def is_stripe_configured(self) -> bool:
        """Return True when Stripe API credentials are present."""
        return bool(self.stripe_secret_key)

    @property
    def is_yookassa_configured(self) -> bool:
        """Return True when YooKassa API credentials are present."""
        return bool(self.yookassa_shop_id and self.yookassa_secret_key)

    @property
    def is_cryptobot_configured(self) -> bool:
        """Return True when Crypto Pay (@CryptoBot) API token is present."""
        return bool(self.cryptobot_api_token)

    @property
    def is_nowpayments_configured(self) -> bool:
        """Return True when NOWPayments API key is present."""
        return bool(self.nowpayments_api_key)


def load_settings() -> Settings:
    """Load settings from the current process environment."""
    raw_origins = os.environ.get("CORS_ORIGINS", "*")
    origins = [item.strip() for item in raw_origins.split(",") if item.strip()]
    return Settings(
        port=int(os.environ.get("PORT", DEFAULT_PORT)),
        db_path=os.environ.get("DATABASE_PATH", DEFAULT_DB_PATH),
        admin_api_key=os.environ.get("ADMIN_API_KEY", ""),
        public_base_url=os.environ.get(
            "PUBLIC_BASE_URL", f"http://localhost:{DEFAULT_PORT}"
        ).rstrip("/"),
        stripe_secret_key=os.environ.get("STRIPE_SECRET_KEY", ""),
        stripe_webhook_secret=os.environ.get("STRIPE_WEBHOOK_SECRET", ""),
        stripe_currency=os.environ.get("STRIPE_CURRENCY", "usd").lower(),
        yookassa_shop_id=os.environ.get("YOOKASSA_SHOP_ID", ""),
        yookassa_secret_key=os.environ.get("YOOKASSA_SECRET_KEY", ""),
        yookassa_currency=os.environ.get("YOOKASSA_CURRENCY", "RUB").upper(),
        cryptobot_api_token=os.environ.get("CRYPTOBOT_API_TOKEN", "").strip(),
        cryptobot_asset=os.environ.get("CRYPTOBOT_ASSET", "USDT").strip().upper(),
        cryptobot_testnet=os.environ.get("CRYPTOBOT_TESTNET", "").lower() in ("1", "true", "yes"),
        nowpayments_api_key=os.environ.get("NOWPAYMENTS_API_KEY", "").strip(),
        nowpayments_ipn_secret=os.environ.get("NOWPAYMENTS_IPN_SECRET", "").strip(),
        nowpayments_currency=os.environ.get("NOWPAYMENTS_CURRENCY", "usd").strip().lower(),
        pro_monthly_price_cents=int(os.environ.get("PRO_MONTHLY_PRICE_CENTS", "499")),
        pro_monthly_days=int(os.environ.get("PRO_MONTHLY_DAYS", "30")),
        cors_origins=origins or ["*"],
    )
