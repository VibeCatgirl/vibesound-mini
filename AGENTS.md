# AGENTS.md

## Project Overview

**VibeSound Mini API** — Self-contained, free, ad-free FastAPI backend for multi-source music search, streaming, downloads, playlists, artists, and lyrics. No database, no ads, no payments.

**Public API:** https://vibesound.duckdns.org/mini
**Documentation site:** https://vibecatgirl.github.io/vibesound-mini/

## Essential Commands

### Development
```bash
# Install dependencies
pip install -r requirements.txt

# Run the server
python main.py

# Run with Docker
docker build -t vibesound-mini .
docker run -d --name vibesound-mini --restart unless-stopped -p 127.0.0.1:8010:8000 vibesound-mini
```

### Testing & Quality
```bash
# Run tests
pytest -v

# Lint with ruff
ruff check .
```

### Environment Setup
```bash
# Copy environment template
copy .env.example .env

# Edit .env with your settings
PORT=8000
PUBLIC_BASE_URL=https://vibesound.duckdns.org/mini
CORS_ORIGINS=*
```

## Project Structure

```
.
├── main.py              # Production entry point (uvicorn)
├── app.py               # FastAPI application and HTTP routes
├── config.py             # Environment configuration (Settings dataclass)
├── music_service.py    # Orchestration layer: search, playlists, artists, lyrics
├── music_utils.py        # Utilities: LRU cache, relevance ranking, deduplication, covers
├── providers.py         # HTTP/HTML adapters for music sources
├── api_client.py         # Synchronous VibeSoundClient wrapper for examples
├── tests/
│   └── test_api.py        # Automated test suite
├── docs/
│   ├── website/         # Документация сайта
│   │   ├── index.html          # Главная страница
│   │   ├── api.html            # Документация API
│   │   ├── quickstart.html      # Быстрый старт
│   │   ├── examples.html      # Примеры кода
│   │   ├── deployment.html    # Деплоймент
│   │   ├── faq.html            # FAQ
│   │   ├── 404.html            # Страница 404
│   │   ├── robots.txt          # Для SEO
│   │   ├── sitemap.xml         # Карта сайта
│   │   ├── .nojekyll           # Для GitHub Pages
│   │   ├── favicon.ico        # Иконка
│   │   └── styles.css          # Один простой CSS, без JavaScript
│   ├── index.html       # Документация (старая)
│   ├── BEGINNER_GUIDE.md  # Руководство для начинающих
│   ├── STARTER_GUIDE.md  # Полное руководство
│   ├── DEPLOYMENT.md     # Инструкция по деплою
│   └── WEBSITE_SETUP.md  # Настройка GitHub Pages
├── examples/
│   ├── simple_examples.py
│   ├── simple_api_client.py
│   ├── simple_httpx.py
│   ├── simple_requests.py
│   ├── download_track.py
│   ├── player.py
│   └── README.md
├── pyproject.toml      # Python project config (pytest, ruff)
├── requirements.txt      # Dependencies
├── Dockerfile          # Docker image
└── AGENTS.md            # Документация для разработчиков
```

## Architecture & Control Flow

### Layered Design
1. **API Layer** (`app.py`) — FastAPI routes, HTTP handling, error mapping
2. **Service Layer** (`music_service.py`) — Business logic, caching, provider coordination
3. **Provider Layer** (`providers.py`) — HTTP/HTML scraping for each music source
4. **Utility Layer** (`music_utils.py`) — Caching, ranking, deduplication, cover enrichment

### Request Flow
```
HTTP Request → FastAPI Route → MusicService Function → Provider Search
→ Cache Check → Parallel Provider Calls → Result Aggregation
→ Relevance Ranking → Deduplication → Cover Enrichment → Response
```

### Key Components

#### MusicService (`music_service.py`)
- **`search_music()`** — Parallel search across sources, LRU caching (5 min TTL), relevance ranking
- **`fetch_playlist()`** — Fetch playlists from Audius/JioSaavn with caching (10 min TTL)
- **`fetch_artist()`** — Artist details from JioSaavn/Audius
- **`fetch_lyrics()`** — LRCLIB API with Lyrics.ovh fallback
- **`fetch_home_feed()`** — Home page recommendations
- **`resolve_audio()`** — Stream/download URL resolution

#### Caching Strategy
- **SEARCH_CACHE** — 250 entries, 5 min TTL
- **PLAYLIST_CACHE** — 80 entries, 10 min TTL
- **LYRICS_CACHE** — 400 entries, 1 hour TTL
- **HOME_CACHE** — 10 entries, 5 min TTL
- **COVER_CACHE** — 500 entries, 1 hour TTL

#### Relevance Ranking
- Exact artist/title match: 200-160 points
- Artist/title prefix match: 140-110 points
- Artist/title contains match: 90-80 points
- Combined artist+title contains: 70 points
- Word-level matching: 25-20 points per word
- Deduplication by normalized `artist::title` key

## Code Patterns & Conventions

### Error Handling
- **`MusicServiceError`** — Raised when providers fail or disabled sources are requested
- HTTP status mapping in API routes:
  - 400: Disabled/unsupported source
  - 404: Artist not found
  - 502: Provider failure

### Provider Pattern
Each provider exports:
- `SUPPORTED_SOURCES` — Tuple of allowed source names
- `search_{source}()` — Async search function
- `get_{source}_artist()` / `get_{source}_playlist()` — Async fetch functions
- `detect_source_from_url()` — URL-based source detection

### HTTP Client Configuration
- **Timeouts:** 4s for search, 12s for providers
- **User-Agent:** Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/128.0.0.0
- **Default Headers:** User-Agent + Accept-Language

### Source-Specific Gotchas
- **JioSaavn:** DES-ECB encrypted media URLs, 320 kbps bitrate
- **Audius:** Discovery API, fallback to `discoveryprovider.audius.co`
- **Muzofond:** May return 403 from some datacenter IPs
- **YouTube:** Explicitly disabled (raises `MusicServiceError`)

### Search Behavior
- **Primary sources:** jiosaavn, muzofond, audius, drivemusic, hitmos
- **Archive.org:** Auto-added when query contains OST keywords (ost, soundtrack, саундтрек, novel, новелл, visual novel, anime)
- **Source filtering:** Pass `source` query param to restrict search
- **YouTube filtering:** Any `youtube`, `yt`, `ytmusic`, `youtube_music` in source raises error

## Testing Approach

### Test Structure
- Uses `fastapi.testclient.TestClient` for HTTP testing
- Mocks for external API calls (httpx.AsyncClient)
- Tests verify:
  - API endpoints return correct responses
  - Disabled sources raise appropriate errors
  - Ads/payments endpoints return 404
  - Download is open (no payment required)

### Test Commands
```bash
pytest -v
```

### Test Coverage
- `/health` and `/` endpoints
- Search with/without source filtering
- YouTube disabled behavior
- Download endpoint
- Lyrics endpoint
- Playlist endpoint
- Artist endpoint

## Important Gotchas

### YouTube is Disabled
- All YouTube-related endpoints reject requests
- `source=youtube`, `source=ytmusic`, YouTube URLs in `/api/stream`, `/api/download`, `/api/playlist` all return 400
- Test verifies ads/payments endpoints return 404

### CORS Configuration
- Default: `CORS_ORIGINS=*`
- Set `CORS_ORIGINS` in `.env` to restrict origins
- Format: comma-separated list (e.g., `https://example.com,https://app.example.com`)

### Environment Variables
- `.env` file must exist in project root
- `PORT` defaults to 8000
- `PUBLIC_BASE_URL` defaults to `https://vibesound.duckdns.org/mini`
- `CORS_ORIGINS` defaults to `*`

### Code Style
- **Ruff config:** Line length 100, target Python 3.10
- **Lint rules:** E (errors), F (pyflakes), I (isort), UP (pyupgrade), B (flake8-bugbear)
- **Type hints:** Required for all functions and variables
- **Async/await:** All HTTP operations use async functions

### Deduplication
- Tracks deduplicated by normalized `artist::title` key
- Normalization: lowercase, strip, remove punctuation, collapse whitespace
- Relevance score included in response for debugging

### Cover Art Enrichment
- Fallback: Deterministic SVG with artist/title initials
- Primary: iTunes Search API (600x600)
- Secondary: Deezer API (XL/Big/Medium sizes)
- Cache: 1 hour TTL, 500 entries

## Dependencies

### Core
- `fastapi>=0.95.0` — Web framework
- `uvicorn>=0.21.0` — ASGI server
- `httpx>=0.24.0` — Async HTTP client
- `python-dotenv>=1.0.0` — Environment loading

### Parsing & Encryption
- `beautifulsoup4>=4.12.0` — HTML parsing
- `pycryptodome>=3.19.0` — DES encryption (JioSaavn)

### Testing
- `pytest` — Test framework
- `fastapi.testclient` — HTTP testing

### Linting
- `ruff` — Linting and formatting

## Deployment

### Docker
- Base image: `python:3.12-slim`
- Exposes port 8000
- Entry point: `python main.py`

### GitHub Pages
- Static site lives in `docs/website/` (plain HTML + one CSS file, no JavaScript)
- Triggered on push to `main` when `docs/website/**` or `.github/workflows/pages.yml` changes
- Workflow: `pages.yml`

## API Endpoints

| Method | Path | Description |
|---------|------|-------------|
| GET | `/` | Root info (version, sources, youtube_enabled) |
| GET | `/health` | Health check |
| GET | `/api/search` | Search music (q, limit, offset, source) |
| GET | `/api/playlist` | Fetch playlist (url, limit) |
| GET | `/api/artist` | Artist details (name, source) |
| GET | `/api/lyrics` | Lyrics (artist, title) |
| GET | `/api/stream` | Stream URL (url, redirect) |
| GET | `/api/download` | Download URL (url) |
| GET | `/api/home` | Home feed recommendations |

## Non-Obvious Patterns

### Cache Key Format
- Search: `{query.lower()}::{','.join(targets)}::{offset}::{limit}`
- Playlist: `{url_or_id}::{limit}`
- Lyrics: `{artist}::{title}`
- Home: No cache key (no caching)

### Source Detection
- `detect_source_from_url()` checks URL patterns for audius, jiosaavn, archive, ccmixter
- Returns `None` if URL doesn't match any known source

### Error Message Mapping
- "disabled" → 400 status
- "not found" → 404 status
- "unsupported" → 400 status
- Other errors → 502 status

### Parallel Search
- When source is specified: single source search
- When source is not specified: parallel search across PRIMARY_SEARCH_SOURCES
- Each source gets `max(8, limit // 2)` results (min 8)
- Combined results ranked and deduplicated

### OST Detection
- Keywords: `ost`, `soundtrack`, `саундтрек`, `novel`, `новелл`, `visual novel`, `anime`
- If detected, adds `archive` to search targets

## Testing Notes

### Mocking External APIs
- Use `AsyncMock` and `patch` for httpx calls
- Mock responses with `MagicMock` (status_code, json, text)
- Test both success and error cases

### Test Settings
- `_make_settings()` helper creates test Settings instance
- Test client uses in-memory settings (no env vars needed)

## Documentation

- **Public docs:** https://vibecatgirl.github.io/vibesound-mini/
- **API examples:** See README.md
- **Health check:** https://vibesound.duckdns.org/mini/health
