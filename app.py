"""VibeSound Mini API — free, ad-free multi-source music search and streaming API."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from config import Settings, load_settings
from music_service import (
    MusicServiceError,
    fetch_artist,
    fetch_home_feed,
    fetch_lyrics,
    fetch_playlist,
    resolve_audio,
    search_music,
)
from providers import SUPPORTED_SOURCES


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build and configure the FastAPI application."""
    cfg = settings or load_settings()

    application = FastAPI(
        title="VibeSound Mini API",
        description=(
            "Self-contained free, ad-free music search and streaming API "
            "(JioSaavn, Muzofond, Audius, DriveMusic, Hitmos, Archive.org, CCMixter)."
        ),
        version="4.0.0",
    )
    application.state.settings = cfg

    application.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_credentials="*" not in cfg.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.get("/")
    async def root() -> dict[str, Any]:
        return {
            "name": "VibeSound Mini API",
            "version": "4.0.0",
            "public_url": cfg.public_base_url,
            "docs_url": "https://vibecatgirl.github.io/vibesound-mini/",
            "music_sources": list(SUPPORTED_SOURCES),
            "youtube_enabled": False,
        }

    @application.get("/health")
    async def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "public_url": cfg.public_base_url,
            "music_sources": list(SUPPORTED_SOURCES),
            "youtube_enabled": False,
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
        url: str = Query(..., min_length=1, max_length=2000),
    ) -> dict[str, Any]:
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

    return application


app = create_app()
