# VibeSound Mini API

- **Public API:** https://vibesound.duckdns.org/mini
- **Documentation site:** https://vibecatgirl.github.io/vibesound-mini/
- **Health check:** https://vibesound.duckdns.org/mini/health

Self-contained, free, ad-free FastAPI backend for multi-source music search, streaming, downloads, playlists, artists, and lyrics. No database, no ads, no payments.

YouTube / `ytmusicapi` are disabled. `yt-dlp` is used only for public SoundCloud tracks (non-DRM).

## Music Sources

- **JioSaavn** (search, playlists, artists, charts, 320 kbps DES URL decryption)
- **Audius** (search, playlists, artists, trending, direct stream URLs)
- **DriveMusic** (search, popular)
- **Hitmos** (search, popular)
- **Archive.org** (OSTs / visual novels / audio collections)
- **CCMixter** (Creative Commons tracks)
- **SoundCloud** (public non-DRM tracks via `yt-dlp`; returns `is_hls: true` for HLS playlists)
- **Muzofond** (search, popular — may return `403` from some datacenter IPs)
- **Lyrics**: LRCLIB with Lyrics.ovh fallback
- **Covers**: Deezer / iTunes enrichment with SVG fallback
- **Core features**: shared `httpx.AsyncClient` connection pool, per-provider circuit breaker, parallel search, relevance ranking, deduplication, LRU caching with TTL

## Project Structure

- `main.py` — server entry point
- `app.py` — FastAPI application, lifespan HTTP pool management, and HTTP routes
- `config.py` — environment configuration
- `providers/` — modular adapters package (`common.py`, `jiosaavn.py`, `audius.py`, `muzofond.py`, `drivemusic.py`, `hitmos.py`, `archive.py`, `ccmixter.py`, `soundcloud.py`)
- `music_service.py` — orchestration, circuit breaker, caching, and stream resolution (`is_hls`)
- `music_utils.py` — LRU cache, relevance ranking, deduplication, cover art enrichment
- `api_client.py` — synchronous `VibeSoundClient` wrapper used by the examples
- `tests/test_api.py` — automated test suite
- `examples/` — simple code examples for beginners
- `docs/` — comprehensive documentation

## 🎓 Примеры кода

Создайте файл `example.py`:

```python
import httpx

# Поиск музыки
url = "https://vibesound.duckdns.org/mini/api/search"
params = {"q": "queen", "limit": 5}

with httpx.Client() as client:
    response = client.get(url, params=params)
    response.raise_for_status()
    results = response.json()

print(f"Найдено треков: {results['count']}")
for track in results['results']:
    print(f"- {track['title']} — {track['artist']}")
```

Запустите: `python example.py`

Больше примеров в `examples/` directory!

## 📚 Документация для начинающих

- **[Руководство для начинающих](docs/BEGINNER_GUIDE.md)** — Шаг-by-step Python tutorial
- **[Примеры кода](examples/)** — 10+ простых примеров использования API
- **[Полное руководство](docs/STARTER_GUIDE.md)** — Подробная документация API
- **[Деплой на VPS](docs/DEPLOYMENT.md)** — Инструкция по развертыванию
- **[Скрипты деплоя](DEPLOYMENT_SCRIPTS.md)** — Автоматические скрипты для VPS
- **[AGENTS.md](AGENTS.md)** — Документация для будущих разработчиков

## 🎓 Начните с нуля

```bash
# Установка Python и библиотек
pip install httpx

# Запуск примера
python examples/simple_examples.py

# Запуск интерактивного плеера
python examples/player.py
```

## 📖 Дополнительные ресурсы

- **Сайт документации:** https://vibecatgirl.github.io/vibesound-mini/
- **API Health check:** https://vibesound.duckdns.org/mini/health
- **GitHub Pages:** https://vibecatgirl.github.io/vibesound-mini/

## Self-Hosting

### Локально

```bash
pip install -r requirements.txt
copy .env.example .env
python main.py
```

### На VPS (автоматизированно)

```bash
# 1. Создание пользователя
./setup_vps_user.sh vibesound@your-vps-ip

# 2. Деплой
./deploy_vps.sh vibesound@your-vps-ip

# 3. Мониторинг
./monitor_vps.sh vibesound@your-vps-ip
```

Смотрите [DEPLOYMENT_SCRIPTS.md](DEPLOYMENT_SCRIPTS.md) для подробных инструкций.

### На VPS (вручную)

Смотрите [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) для ручной установки.

### С Docker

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

MIT — Copyright (c) 2026 Эли Кэт (Eli Cat)

## Author

**Эли Кэт (Eli Cat)** — Разработчик и автор проекта VibeSound Mini

- GitHub: https://github.com/vibecatgirl
- Документация: https://vibecatgirl.github.io/vibesound-mini/
- API: https://vibesound.duckdns.org/mini

Спасибо за использование VibeSound Mini API! 🎵
