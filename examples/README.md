# Примеры использования VibeSound Mini API

Этот каталог содержит простые примеры кода для начинающих разработчиков.

## 📁 Файлы

- `simple_examples.py` — простые примеры использования API (поиск, стрим, артист, текст, плейлист, лента)
- `simple_api_client.py` — примеры через клиент `VibeSoundClient` (корневой `api_client.py`)
- `download_track.py` — поиск и скачивание трека через API (httpx)
- `simple_httpx.py` — минимальный пример на httpx (sync и async)
- `simple_requests.py` — минимальный пример на requests
- `player.py` — интерактивный плеер в терминале
- `requirements.txt` — зависимости для примеров

## 🚀 Быстрый старт

### 1. Установка

```bash
cd examples
pip install -r requirements.txt
```

### 2. Запуск примеров

```bash
python simple_examples.py
```

`simple_api_client.py` можно запускать как из корня проекта, так и из папки `examples/` — скрипт сам добавляет корень в `sys.path`.
You can run `simple_api_client.py` from the project root or from `examples/` — it bootstraps `sys.path` itself.

## 🎵 Скачивание трека

### Track download script / Скрипт загрузки трека

`download_track.py` — простейший пример по документации: ищет трек через `/api/search`, получает прямую ссылку через `/api/download` и сохраняет аудио в `downloads/`.

The simplest example from the docs: searches via `/api/search`, resolves a direct URL via `/api/download`, and saves the audio to `downloads/`.

```bash
python examples/download_track.py
```

В скрипте заданы запрос `"queen"` и источник `hitmos` — измените их в `params`, чтобы скачать другой трек. Файл сохраняется как `downloads/<Артист> - <Название>.<ext>`.

The script uses query `"queen"` and source `hitmos`; change them in `params` to download another track. The file is saved as `downloads/<Artist> - <Title>.<ext>`.

## 📚 Что внутри

- **`simple_examples.py`** — функции для всех основных эндпоинтов и асинхронный поиск.
- **`simple_api_client.py`** — объектный клиент `VibeSoundClient` и convenience-функции.
- **`simple_httpx.py`** / **`simple_requests.py`** — минимальные интеграции на разных HTTP-библиотеках.
- **`download_track.py`** — полный цикл «поиск → прямая ссылка → файл».
- **`player.py`** — интерактивное меню с поиском, стримом, скачиванием, артистами, текстами и плейлистами.

## 📖 Дополнительная документация

- [Руководство для начинающих](../docs/STARTER_GUIDE.md)
- [Официальная документация](https://vibecatgirl.github.io/vibesound-mini/)
- [API Health check](https://vibesound.duckdns.org/mini/health)
