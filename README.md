# VibeSound Mini API

**Documentation site:** https://vibecatgirl.github.io/vibesound-mini/

Self-contained, ad-free FastAPI backend for multi-source music search, streaming, lyrics, and Pro subscriptions (crypto & fiat).

YouTube / `yt-dlp` / `ytmusicapi` are disabled.

## Music Sources

- **JioSaavn** (search, playlists, artists, charts, 320 kbps DES URL decryption)
- **Audius** (search, playlists, artists, trending, direct stream URLs)
- **Muzofond** (search, popular)
- **DriveMusic** (search, popular)
- **Hitmos** (search, popular)
- **Archive.org** (OSTs / visual novels / audio collections)
- **CCMixter** (Creative Commons tracks)
- **Lyrics**: LRCLIB with Lyrics.ovh fallback
- **Covers**: Deezer / iTunes enrichment with SVG fallback
- **Core features**: parallel search, relevance ranking, deduplication, LRU caching with TTL

## Project Structure

- `main.py` — server entry point
- `app.py` — FastAPI application and HTTP routes
- `config.py` — environment configuration
- `database.py` — SQLite persistence (WAL mode)
- `providers.py` — JioSaavn, Audius, Muzofond, DriveMusic, Hitmos, Archive.org, CCMixter adapters
- `music_service.py` — search/home/playlist/artist/lyrics orchestration and caching
- `music_utils.py` — LRU cache, relevance ranking, deduplication, cover art enrichment
- `payments.py` — Pro subscriptions and verified webhooks (CryptoBot, NOWPayments, Stripe, YooKassa)
- `tests/test_api.py` — automated test suite

## Quick Start

```bash
pip install -r requirements.txt
copy .env.example .env
python main.py
```

Or with Docker:

```bash
docker build -t vibesound-mini .
docker run -p 8000:8000 --env-file .env vibesound-mini
```

## API Endpoints

### System
- `GET /` — service info and configured integrations
- `GET /health` — health and database check

### Music
- `GET /api/search?q=QUERY&limit=20&offset=0&source=OPTIONAL`
- `GET /api/playlist?url=URL_OR_ID&limit=100`
- `GET /api/artist?name=NAME&source=OPTIONAL`
- `GET /api/lyrics?artist=ARTIST&title=TITLE`
- `GET /api/stream?url=URL&redirect=false`
- `GET /api/download?url=URL&user_id=USER_ID` *(requires active Pro subscription, otherwise `402`)*
- `GET /api/home`

### Subscriptions & Payments
- `GET /api/subscription/status?user_id=USER_ID`
- `POST /api/payments/cryptobot/create` & `/webhook` *(HMAC-SHA256 verified)*
- `POST /api/payments/nowpayments/create` & `/webhook` *(HMAC-SHA512 verified)*
- `POST /api/payments/stripe/checkout` & `/webhook` *(HMAC-SHA256 verified)*
- `POST /api/payments/yookassa/create` & `/webhook` *(API status re-verification)*
- `GET /api/revenue` *(Admin: `X-Admin-Key`)*
- `GET /api/payments` *(Admin: `X-Admin-Key`)*

When payment provider credentials are not configured in `.env`, payment endpoints return `503 Service Unavailable`.

## Testing & Linting

```bash
pytest -v
ruff check .
```

## License

MIT — Copyright (c) 2026 Эли Кэт
