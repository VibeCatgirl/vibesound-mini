"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

DEFAULT_PORT = 8000
DEFAULT_PUBLIC_BASE_URL = "https://vibesound.duckdns.org/mini"


@dataclass(frozen=True)
class Settings:
    """Runtime settings for VibeSound Mini API."""

    port: int
    public_base_url: str
    cors_origins: list[str]


def load_settings() -> Settings:
    """Load settings from the current process environment."""
    raw_origins = os.environ.get("CORS_ORIGINS", "*")
    origins = [item.strip() for item in raw_origins.split(",") if item.strip()]
    return Settings(
        port=int(os.environ.get("PORT", DEFAULT_PORT)),
        public_base_url=os.environ.get(
            "PUBLIC_BASE_URL", DEFAULT_PUBLIC_BASE_URL
        ).rstrip("/"),
        cors_origins=origins or ["*"],
    )
