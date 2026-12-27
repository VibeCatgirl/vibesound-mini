# VibeSound Mini API

- **Public API:** https://vibesound.duckdns.org/mini
- **Documentation site:** https://vibecatgirl.github.io/vibesound-mini/
- **Health check:** https://vibesound.duckdns.org/mini/health

Self-contained, free, ad-free FastAPI backend for multi-source music search, streaming, downloads, playlists, artists, and lyrics. No database, no ads, no payments.

YouTube / `yt-dlp` / `ytmusicapi` are disabled.

## Music Sources

- **JioSaavn** (search, playlists, artists, charts, 320 kbps DES URL decryption)
- **Audius** (search, playlists, artists, trending, direct stream URLs)
- **DriveMusic** (search, popular)
- **Hitmos** (search, popular)
- **Archive.org** (OSTs / visual novels / audio collections)
- **CCMixter** (Creative Commons tracks)
- **Muzofond** (search, popular — may return `403` from some datacenter IPs)
- **Lyrics**: LRCLIB with Lyrics.ovh fallback
- **Covers**: Deezer / iTunes enrichment with SVG fallback
- **Core features**: parallel search, relevance ranking, deduplication, LRU caching with TTL

## Project Structure

- `main.py` — server entry point
- `app.py` — FastAPI application and HTTP routes
- `config.py` — environment configuration
- `providers.py` — JioSaavn, Audius, Muzofond, DriveMusic, Hitmos, Archive.org, CCMixter adapters
- `music_service.py` — search/home/playlist/artist/lyrics orchestration and caching
- `music_utils.py` — LRU cache, relevance ranking, deduplication, cover art enrichment
- `tests/test_api.py` — automated test suite

## API Examples

```bash
curl "https://vibesound.duckdns.org/mini/health"
curl "https://vibesound.duckdns.org/mini/api/search?q=queen&limit=10"
curl "https://vibesound.duckdns.org/mini/api/lyrics?artist=Queen&title=Bohemian%20Rhapsody"
curl "https://vibesound.duckdns.org/mini/api/home"
curl "https://vibesound.duckdns.org/mini/api/stream?url=https://example.com/track.mp3"
curl "https://vibesound.duckdns.org/mini/api/download?url=https://example.com/track.mp3"
```

## Self-Hosting

```bash
pip install -r requirements.txt
copy .env.example .env
python main.py
```

Or with Docker:

```bash
docker build -t vibesound-mini .
docker run -d --name vibesound-mini --restart unless-stopped -p 127.0.0.1:8010:8000 vibesound-mini
```

## Testing & Linting

```bash
pytest -v
ruff check .
```

## License

MIT — Copyright (c) 2026 Эли Кэт
