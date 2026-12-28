# VibeSound Mini API — Руководство для начинающих

## 🎵 Что такое VibeSound Mini?

VibeSound Mini — это бесплатный API для поиска и воспроизведения музыки. Он работает с множеством источников музыки и не требует регистрации или оплаты.

**Основные возможности:**
- 🔍 Поиск музыки по названию и артисту
- 🎧 Воспроизведение музыки
- 📥 Скачивание треков
- 📋 Получение плейлистов
- 🎤 Тексты песен
- 🎨 Обложки альбомов

## 🚀 Быстрый старт

### Шаг 1: Установка Python

Убедитесь, что у вас установлен Python 3.10 или выше:

```bash
python --version
```

### Шаг 2: Установка библиотеки

```bash
pip install httpx
```

### Шаг 3: Первый запрос

Создайте файл `example.py` и добавьте этот код:

```python
import httpx

# Поиск музыки
url = "https://vibesound.duckdns.org/mini/api/search"
params = {"q": "queen", "limit": 5}

with httpx.Client() as client:
    response = client.get(url, params=params)
    results = response.json()

print(f"Найдено треков: {results['count']}")
for track in results['results']:
    print(f"- {track['title']} — {track['artist']}")
```

Запустите:

```bash
python example.py
```

## 📚 Полное руководство

### 1. Поиск музыки

#### Базовый поиск

```python
import httpx

def search_music(query: str, limit: int = 10):
    """Поиск музыки по запросу"""
    url = "https://vibesound.duckdns.org/mini/api/search"
    params = {
        "q": query,
        "limit": limit
    }

    with httpx.Client() as client:
        response = client.get(url, params=params)
        return response.json()

# Использование
results = search_music("queen", limit=5)
```

#### Поиск с ограничением источника

```python
# Поиск только из JioSaavn
results = search_music("queen", limit=10, source="jiosaavn")

# Поиск только из Audius
results = search_music("queen", limit=10, source="audius")
```

**Доступные источники:**
- `jiosaavn` — JioSaavn (Индия)
- `muzofond` — Muzofond (Россия)
- `audius` — Audius (Глобальный)
- `drivemusic` — DriveMusic
- `hitmos` — Hitmos (Россия)
- `archive` — Archive.org (OST, саундтреки)
- `ccmixter` — CCMixter (Creative Commons)

### 2. Получение информации о треке

```python
import httpx

def get_track_info(url: str):
    """Получить информацию о треке"""
    api_url = "https://vibesound.duckdns.org/mini/api/stream"
    params = {"url": url}

    with httpx.Client() as client:
        response = client.get(api_url, params=params)
        return response.json()

# Использование
track_url = "https://example.com/song.mp3"
info = get_track_info(track_url)
print(f"Название: {info['title']}")
print(f"Артист: {info['artist']}")
print(f"URL: {info['audio_url']}")
```

### 3. Скачивание трека

```python
import httpx

def download_track(url: str, filename: str = None):
    """Скачать трек"""
    api_url = "https://vibesound.duckdns.org/mini/api/download"
    params = {"url": url}

    with httpx.Client() as client:
        response = client.get(api_url, params=params)
        data = response.json()

        if data['status'] == 'download_ready':
            audio_url = data['audio_url']
            with httpx.Client() as download_client:
                download_response = download_client.get(audio_url)
                if filename is None:
                    filename = "track.mp3"
                with open(filename, 'wb') as f:
                    f.write(download_response.content)
            print(f"✅ Файл сохранен: {filename}")
        else:
            print("❌ Ошибка при скачивании")

# Использование
download_track("https://example.com/song.mp3", "queen_bohemian_rhapsody.mp3")
```

### 4. Получение информации об артисте

```python
import httpx

def get_artist(name: str):
    """Получить информацию об артисте"""
    url = "https://vibesound.duckdns.org/mini/api/artist"
    params = {"name": name}

    with httpx.Client() as client:
        response = client.get(url, params=params)
        return response.json()

# Использование
artist = get_artist("Queen")
print(f"Артист: {artist.get('name', 'Unknown')}")
print("Треки:")
for track in artist.get('tracks', []):
    print(f"- {track['title']}")
```

### 5. Получение текста песни

```python
import httpx

def get_lyrics(artist: str, title: str):
    """Получить текст песни"""
    url = "https://vibesound.duckdns.org/mini/api/lyrics"
    params = {
        "artist": artist,
        "title": title
    }

    with httpx.Client() as client:
        response = client.get(url, params=params)
        return response.json()

# Использование
lyrics = get_lyrics("Queen", "Bohemian Rhapsody")
if lyrics.get('lyrics'):
    print("📝 Текст песни:")
    print(lyrics['lyrics'])
else:
    print("❌ Текст не найден")
```

### 6. Получение плейлиста

```python
import httpx

def get_playlist(url: str):
    """Получить плейлист"""
    api_url = "https://vibesound.duckdns.org/mini/api/playlist"
    params = {"url": url}

    with httpx.Client() as client:
        response = client.get(api_url, params=params)
        return response.json()

# Использование
playlist_url = "https://example.com/playlist"
playlist = get_playlist(playlist_url)
print(f"Название: {playlist.get('name', 'Unknown')}")
print(f"Треков: {len(playlist.get('tracks', []))}")
for track in playlist.get('tracks', []):
    print(f"- {track['title']} — {track['artist']}")
```

### 7. Получение домашней ленты

```python
import httpx

def get_home_feed():
    """Получить рекомендации"""
    url = "https://vibesound.duckdns.org/mini/api/home"

    with httpx.Client() as client:
        response = client.get(url)
        return response.json()

# Использование
feed = get_home_feed()
print(f"Рекомендаций: {feed['count']}")
for track in feed['results']:
    print(f"- {track['title']} — {track['artist']}")
```

## 🎨 Полный пример: Музыкальный плеер

Создайте файл `player.py`:

```python
import httpx

class SimpleMusicPlayer:
    """Простой музыкальный плеер"""

    def __init__(self):
        self.client = httpx.Client()

    def search(self, query: str, limit: int = 10):
        """Поиск музыки"""
        url = "https://vibesound.duckdns.org/mini/api/search"
        params = {"q": query, "limit": limit}

        response = self.client.get(url, params=params)
        return response.json()

    def play(self, track_url: str):
        """Воспроизвести трек"""
        api_url = "https://vibesound.duckdns.org/mini/api/stream"
        params = {"url": track_url}

        response = self.client.get(api_url, params=params)
        data = response.json()

        if data['status'] == 'ready':
            print(f"🎵 Воспроизведение: {data['title']}")
            print(f"URL: {data['audio_url']}")
            return data['audio_url']
        else:
            print("❌ Ошибка при получении трека")
            return None

    def download(self, track_url: str, filename: str = None):
        """Скачать трек"""
        api_url = "https://vibesound.duckdns.org/mini/api/download"
        params = {"url": track_url}

        response = self.client.get(api_url, params=params)
        data = response.json()

        if data['status'] == 'download_ready':
            audio_url = data['audio_url']
            with httpx.Client() as download_client:
                download_response = download_client.get(audio_url)
                if filename is None:
                    filename = f"track_{data['source']}.mp3"
                with open(filename, 'wb') as f:
                    f.write(download_response.content)
            print(f"✅ Скачано: {filename}")
            return filename
        else:
            print("❌ Ошибка при скачивании")
            return None

    def close(self):
        """Закрыть клиент"""
        self.client.close()

# Использование
if __name__ == "__main__":
    player = SimpleMusicPlayer()

    # Поиск
    results = player.search("queen", limit=5)
    print(f"Найдено треков: {results['count']}")

    # Воспроизведение
    if results['results']:
        first_track = results['results'][0]
        player.play(first_track['audio_url'])

    # Скачивание
    player.download(first_track['audio_url'], "queen.mp3")

    player.close()
```

## 🔧 Асинхронные запросы

Для более сложных приложений используйте асинхронные запросы:

```python
import httpx
import asyncio

async def async_search_music(query: str):
    """Асинхронный поиск"""
    url = "https://vibesound.duckdns.org/mini/api/search"
    params = {"q": query}

    async with httpx.AsyncClient() as client:
        response = await client.get(url, params=params)
        return response.json()

async def main():
    results = await async_search_music("queen")
    print(f"Найдено: {results['count']}")

asyncio.run(main())
```

## ⚠️ Обработка ошибок

Всегда обрабатывайте возможные ошибки:

```python
import httpx

def search_music_safe(query: str):
    """Поиск с обработкой ошибок"""
    url = "https://vibesound.duckdns.org/mini/api/search"
    params = {"q": query}

    try:
        with httpx.Client(timeout=10.0) as client:
            response = client.get(url, params=params)
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as e:
        print(f"❌ Ошибка HTTP: {e.response.status_code}")
        return None
    except httpx.RequestError as e:
        print(f"❌ Ошибка запроса: {e}")
        return None
    except Exception as e:
        print(f"❌ Неизвестная ошибка: {e}")
        return None

# Использование
results = search_music_safe("queen")
if results:
    print(f"✅ Успешно! Найдено: {results['count']}")
```

## 📊 Ответы API

### Ответ поиска

```json
{
  "query": "queen",
  "count": 10,
  "total_raw": 15,
  "offset": 0,
  "results": [
    {
      "title": "Bohemian Rhapsody",
      "artist": "Queen",
      "album": "A Night at the Opera",
      "duration": "5:55",
      "audio_url": "https://...",
      "source": "jiosaavn",
      "cover": "https://...",
      "relevance_score": 200.0
    }
  ],
  "sources": ["jiosaavn", "muzofond"],
  "errors": {},
  "cached": false
}
```

### Ответ трека

```json
{
  "status": "ready",
  "title": "Bohemian Rhapsody",
  "artist": "Queen",
  "album": "A Night at the Opera",
  "duration": "5:55",
  "audio_url": "https://...",
  "source": "jiosaavn",
  "cover": "https://..."
}
```

### Ответ плейлиста

```json
{
  "name": "My Playlist",
  "tracks": [
    {
      "title": "Song 1",
      "artist": "Artist 1",
      "audio_url": "https://...",
      "source": "audius"
    }
  ]
}
```

## 🎯 Полезные советы

1. **Используйте параметр `limit`** — ограничьте количество результатов (максимум 50)
2. **Установите таймаут** — для надежности (рекомендуется 10-30 секунд)
3. **Обрабатывайте ошибки** — проверяйте `status_code` и `response.json()`
4. **Используйте `source`** — для поиска только с определенного источника
5. **Проверяйте `status`** — в ответах на скачивание и воспроизведение
6. **Закрывайте клиент** — для синхронных запросов используйте `with` блок

## 📖 Дополнительные ресурсы

- **Сайт документации:** https://vibecatgirl.github.io/vibesound-mini/
- **API Health check:** https://vibesound.duckdns.org/mini/health
- **Примеры кода:** См. файл `examples/simple_examples.py`

## ❓ Частые вопросы

**Q: YouTube и YouTube Music работают?**
A: Нет, они отключены в этом API.

**Q: Можно ли использовать API бесплатно?**
A: Да, API полностью бесплатный и без рекламы.

**Q: Какой максимальный лимит поиска?**
A: Максимум 50 треков за один запрос.

**Q: Нужно ли регистрироваться?**
A: Нет, API не требует регистрации.

**Q: Какие источники поддерживаются?**
A: JioSaavn, Muzofond, Audius, DriveMusic, Hitmos, Archive.org, CCMixter.

## 📝 Лицензия

MIT License — свободное использование для любых целей.

---

**Создано для начинающих разработчиков! 🚀**
