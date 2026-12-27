#!/usr/bin/env python3
"""Production entry point for VibeSound Mini API."""

from __future__ import annotations

import sys

import uvicorn

from config import load_settings


def main() -> None:
    """Start uvicorn with environment-driven settings."""
    settings = load_settings()
    uvicorn.run("app:app", host="0.0.0.0", port=settings.port)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
