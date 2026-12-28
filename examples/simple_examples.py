# VibeSound Mini API — Простой пример для начинающих

Это простые примеры кода для вызова API VibeSound Mini. Подходят для новичков в Python.

## Установка

```bash
pip install httpx python-dotenv
```

## Пример 1: Поиск музыки

```python
import httpx

# Базовый поиск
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

# Пример использования
if __name__ == "__main__":
    results = search_music("queen", limit=5)
    print(f"Найдено треков: {results['count']}")
    for track in results['results']:
        print(f"- {track['title']} — {track['artist']}")
```

## Пример 2: Получить трек

```python
import httpx

def get_track_info(url: str):
    """Получить информацию о треке"""
    api_url = "https://vibesound.duckdns.org/mini/api/stream"
    params = {"url": url}

    with httpx.Client() as client:
        response = client.get(api_url, params=params)
        return response.json()

# Пример использования
if __name__ == "__main__":
    track_url = "https://example.com/song.mp3"
    info = get_track_info(track_url)
    print(f"Статус: {info['status']}")
    print(f"URL: {info['audio_url']}")
    print(f"Источник: {info['source']}")
```

## Пример 3: Скачать трек

```python
import httpx

def download_track(url: str, output_file: str = "track.mp3"):
    """Скачать трек"""
    api_url = "https://vibesound.duckdns.org/mini/api/download"
    params = {"url": url}

    with httpx.Client() as client:
        response = client.get(api_url, params=params)
        data = response.json()

        if data['status'] == 'download_ready':
            # Скачиваем файл
            audio_url = data['audio_url']
            with httpx.Client() as download_client:
                download_response = download_client.get(audio_url)
                with open(output_file, 'wb') as f:
                    f.write(download_response.content)
            print(f"Файл сохранен: {output_file}")
        else:
            print("Ошибка при скачивании")

# Пример использования
if __name__ == "__main__":
    track_url = "https://example.com/song.mp3"
    download_track(track_url, "queen_bohemian_rhapsody.mp3")
```

## Пример 4: Получить артиста

```python
import httpx

def get_artist(name: str):
    """Получить информацию об артисте"""
    url = "https://vibesound.duckdns.org/mini/api/artist"
    params = {"name": name}

    with httpx.Client() as client:
        response = client.get(url, params=params)
        return response.json()

# Пример использования
if __name__ == "__main__":
    artist = get_artist("Queen")
    print(f"Артист: {artist.get('name', 'Unknown')}")
    print("Треки:")
    for track in artist.get('tracks', []):
        print(f"- {track['title']}")
```

## Пример 5: Получить текст песни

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

# Пример использования
if __name__ == "__main__":
    lyrics = get_lyrics("Queen", "Bohemian Rhapsody")
    if lyrics.get('lyrics'):
        print("Текст песни:")
        print(lyrics['lyrics'])
    else:
        print("Текст не найден")
```

## Пример 6: Получить плейлист

```python
import httpx

def get_playlist(url: str):
    """Получить плейлист"""
    api_url = "https://vibesound.duckdns.org/mini/api/playlist"
    params = {"url": url}

    with httpx.Client() as client:
        response = client.get(api_url, params=params)
        return response.json()

# Пример использования
if __name__ == "__main__":
    playlist_url = "https://example.com/playlist"
    playlist = get_playlist(playlist_url)
    print(f"Название: {playlist.get('name', 'Unknown')}")
    print(f"Треков: {len(playlist.get('tracks', []))}")
    for track in playlist.get('tracks', []):
        print(f"- {track['title']} — {track['artist']}")
```

## Пример 7: Получить домашнюю ленту

```python
import httpx

def get_home_feed():
    """Получить рекомендации"""
    url = "https://vibesound.duckdns.org/mini/api/home"

    with httpx.Client() as client:
        response = client.get(url)
        return response.json()

# Пример использования
if __name__ == "__main__":
    feed = get_home_feed()
    print(f"Рекомендаций: {feed['count']}")
    for track in feed['results']:
        print(f"- {track['title']} — {track['artist']}")
```

## Пример 8: Поиск с ограничением источника

```python
import httpx

def search_from_source(query: str, source: str):
    """Поиск только с определенного источника"""
    url = "https://vibesound.duckdns.org/mini/api/search"
    params = {
        "q": query,
        "source": source
    }

    with httpx.Client() as client:
        response = client.get(url, params=params)
        return response.json()

# Пример использования
if __name__ == "__main__":
    # Доступные источники: jiosaavn, muzofond, audius, drivemusic, hitmos, archive, ccmixter
    results = search_from_source("queen", "jiosaavn")
    print(f"Найдено: {results['count']}")
    for track in results['results']:
        print(f"- {track['title']}")
```

## Пример 9: Асинхронный поиск

```python
import httpx

async def async_search_music(query: str):
    """Асинхронный поиск"""
    url = "https://vibesound.duckdns.org/mini/api/search"
    params = {"q": query}

    async with httpx.AsyncClient() as client:
        response = await client.get(url, params=params)
        return response.json()

# Пример использования
import asyncio

async def main():
    results = await async_search_music("queen")
    print(f"Найдено: {results['count']}")

asyncio.run(main())
```

## Пример 10: Обработка ошибок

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
        print(f"Ошибка HTTP: {e.response.status_code}")
        return None
    except httpx.RequestError as e:
        print(f"Ошибка запроса: {e}")
        return None
    except Exception as e:
        print(f"Неизвестная ошибка: {e}")
        return None

# Пример использования
if __name__ == "__main__":
    results = search_music_safe("queen")
    if results:
        print(f"Успешно! Найдено: {results['count']}")
```

## Полный пример: Музыкальный плеер

```python
import httpx
import os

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
            print(f"Воспроизведение: {data['title']}")
            print(f"URL: {data['audio_url']}")
            # Здесь можно добавить логику для воспроизведения
            return data['audio_url']
        else:
            print("Ошибка при получении трека")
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
            print(f"Скачано: {filename}")
            return filename
        else:
            print("Ошибка при скачивании")
            return None

    def close(self):
        """Закрыть клиент"""
        self.client.close()

# Пример использования
if __name__ == "__main__":
    player = SimpleMusicPlayer()

    # Поиск
    results = player.search("queen", limit=5)
    print(f"Найдено треков: {results['count']}")

    # Воспроизведение первого трека
    if results['results']:
        first_track = results['results'][0]
        print(f"\nВоспроизводим: {first_track['title']} — {first_track['artist']}")
        player.play(first_track['audio_url'])

        # Скачивание
        player.download(first_track['audio_url'], "queen.mp3")

    player.close()
```

## Доступные источники

- `jiosaavn` — JioSaavn (Индия)
- `muzofond` — Muzofond (Россия)
- `audius` — Audius (Глобальный)
- `drivemusic` — DriveMusic
- `hitmos` — Hitmos (Россия)
- `archive` — Archive.org (OST, саундтреки)
- `ccmixter` — CCMixter (Creative Commons)

## Ограничения

- YouTube и YouTube Music отключены
- Максимальный лимит поиска: 50 треков
- Максимальный лимит плейлиста: 200 треков
- Все запросы асинхронные (можно использовать `httpx.AsyncClient`)

## Полезные советы

1. **Используйте `httpx.Client()` для синхронных запросов**
2. **Используйте `httpx.AsyncClient()` для асинхронных запросов**
3. **Установите таймаут** (рекомендуется 10-30 секунд)
4. **Обрабатывайте ошибки** с помощью `try-except`
5. **Используйте параметр `limit`** для ограничения количества результатов
6. **Проверяйте `status_code`** в ответе

## Документация API

Более подробная документация доступна на:
- **Сайт:** https://vibecatgirl.github.io/vibesound-mini/
- **API:** https://vibesound.duckdns.org/mini/
- **Health check:** https://vibesound.duckdns.org/mini/health
