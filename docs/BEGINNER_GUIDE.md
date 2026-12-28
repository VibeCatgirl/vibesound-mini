# VibeSound Mini API — Начинающий разработчик

## 🎓 Добро пожаловать!

Это руководство поможет вам начать использовать VibeSound Mini API с нуля.

## 📚 Что вы узнаете

- Как установить Python
- Как установить библиотеки
- Как сделать первый запрос
- Как искать музыку
- Как скачать трек
- Как создать свой музыкальный плеер

## 🚀 Шаг 1: Установка Python

### Windows

1. Скачайте Python с официального сайта: https://www.python.org/downloads/
2. Запустите установщик
3. **Важно:** Поставьте галочку "Add Python to PATH"
4. Нажмите "Install Now"

Проверьте установку:
```bash
python --version
```

### Linux / macOS

```bash
# macOS (через Homebrew)
brew install python3

# Linux (Ubuntu/Debian)
sudo apt update
sudo apt install python3 python3-pip

# Linux (Fedora)
sudo dnf install python3 python3-pip
```

Проверьте установку:
```bash
python3 --version
```

## 📦 Шаг 2: Установка библиотек

### Установка httpx

```bash
pip install httpx
```

### Проверка установки

```bash
python -c "import httpx; print('✅ httpx установлен')"
```

## 🎵 Шаг 3: Первый запрос

Создайте файл `hello.py`:

```python
import httpx

# Делаем запрос к API
url = "https://vibesound.duckdns.org/mini/api/search"
params = {"q": "queen", "limit": 1}

response = httpx.get(url, params=params)
data = response.json()

print(f"✅ Найдено треков: {data['count']}")
print(f"🎵 Название: {data['results'][0]['title']}")
print(f"🎤 Артист: {data['results'][0]['artist']}")
```

Запустите:
```bash
python hello.py
```

## 🔍 Шаг 4: Поиск музыки

### Простой поиск

```python
import httpx

def search_music(query: str, limit: int = 10):
    """Поиск музыки"""
    url = "https://vibesound.duckdns.org/mini/api/search"
    params = {"q": query, "limit": limit}

    with httpx.Client() as client:
        response = client.get(url, params=params)
        return response.json()

# Использование
results = search_music("queen", limit=5)
print(f"Найдено: {results['count']} треков")
```

### Поиск с ограничением источника

```python
# Только JioSaavn
results = search_music("queen", limit=10, source="jiosaavn")

# Только Audius
results = search_music("queen", limit=10, source="audius")
```

## 📥 Шаг 5: Скачивание трека

```python
import httpx

def download_track(url: str, filename: str = "track.mp3"):
    """Скачать трек"""
    api_url = "https://vibesound.duckdns.org/mini/api/download"
    params = {"url": url}

    with httpx.Client() as client:
        response = client.get(api_url, params=params)
        data = response.json()

        if data['status'] == 'download_ready':
            audio_url = data['audio_url']

            # Скачиваем файл
            with httpx.Client() as download_client:
                download_response = download_client.get(audio_url)
                with open(filename, 'wb') as f:
                    f.write(download_response.content)

            print(f"✅ Файл сохранен: {filename}")
        else:
            print("❌ Ошибка при скачивании")

# Использование
download_track("https://example.com/song.mp3", "queen.mp3")
```

## 🎤 Шаг 6: Получение информации об артисте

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

## 📝 Шаг 7: Получение текста песни

```python
import httpx

def get_lyrics(artist: str, title: str):
    """Получить текст песни"""
    url = "https://vibesound.duckdns.org/mini/api/lyrics"
    params = {"artist": artist, "title": title}

    with httpx.Client() as client:
        response = client.get(url, params=params)
        return response.json()

# Использование
lyrics = get_lyrics("Queen", "Bohemian Rhapsody")
if lyrics.get('lyrics'):
    print("Текст песни:")
    print(lyrics['lyrics'])
```

## 🎨 Шаг 8: Создание музыкального плеера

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
        """Воспроизведение трека"""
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
                    filename = "track.mp3"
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

## 🎮 Шаг 9: Интерактивный режим

Создайте файл `interactive.py`:

```python
import httpx

def main():
    """Интерактивный режим"""
    print("🎵 VibeSound Mini Player")
    print("=" * 50)

    player = httpx.Client()

    while True:
        print("\nВыберите действие:")
        print("1. 🔍 Поиск")
        print("2. 🎵 Воспроизвести")
        print("3. 📥 Скачать")
        print("0. 🚪 Выход")

        choice = input("\nВаш выбор (0-3): ")

        if choice == "0":
            break
        elif choice == "1":
            query = input("Поиск: ")
            results = player.get(
                "https://vibesound.duckdns.org/mini/api/search",
                params={"q": query, "limit": 5}
            )
            print(f"Найдено: {results['count']}")
            for i, track in enumerate(results['results'][:5], 1):
                print(f"{i}. {track['title']} — {track['artist']}")

        elif choice == "2":
            query = input("Поиск: ")
            results = player.get(
                "https://vibesound.duckdns.org/mini/api/search",
                params={"q": query, "limit": 1}
            )
            if results['results']:
                track = results['results'][0]
                print(f"Воспроизведение: {track['title']}")
                print(f"URL: {track['audio_url']}")

        elif choice == "3":
            query = input("Поиск: ")
            results = player.get(
                "https://vibesound.duckdns.org/mini/api/search",
                params={"q": query, "limit": 1}
            )
            if results['results']:
                track = results['results'][0]
                filename = input("Имя файла (Enter для автоматического): ")
                player.get(
                    "https://vibesound.duckdns.org/mini/api/download",
                    params={"url": track['audio_url']}
                )
                print("Скачивание...")

    player.close()

if __name__ == "__main__":
    main()
```

## 📊 Шаг 10: Асинхронные запросы

```python
import httpx
import asyncio

async def async_search(query: str):
    """Асинхронный поиск"""
    url = "https://vibesound.duckdns.org/mini/api/search"
    params = {"q": query}

    async with httpx.AsyncClient() as client:
        response = await client.get(url, params=params)
        return response.json()

async def main():
    results = await async_search("queen")
    print(f"Найдено: {results['count']}")

asyncio.run(main())
```

## 🎯 Полезные советы

1. **Используйте `with` блок** — автоматически закрывает соединение
2. **Установите таймаут** — для надежности (рекомендуется 10-30 секунд)
3. **Обрабатывайте ошибки** — проверяйте `status_code`
4. **Используйте параметр `limit`** — ограничьте количество результатов
5. **Проверяйте `status`** — в ответах на скачивание

## 📖 Дополнительные ресурсы

- **Примеры кода:** `examples/simple_examples.py`
- **Музыкальный плеер:** `examples/player.py`
- **Полная документация:** `docs/STARTER_GUIDE.md`
- **Официальный сайт:** https://vibecatgirl.github.io/vibesound-mini/

## ❓ Частые вопросы

**Q: Как установить Python?**
A: Скачайте с https://www.python.org/downloads/ и поставьте галочку "Add Python to PATH"

**Q: Как установить библиотеки?**
A: Используйте `pip install httpx`

**Q: Как запустить пример?**
A: `python examples/player.py`

**Q: Что такое httpx?**
A: Библиотека для HTTP запросов в Python

**Q: Нужно ли регистрироваться?**
A: Нет, API полностью бесплатный

## 🎉 Поздравляю!

Вы только что создали свой первый музыкальный плеер на Python!

Теперь вы можете:
- ✅ Искать музыку
- ✅ Скачивать треки
- ✅ Получать информацию об артисте
- ✅ Получать тексты песен
- ✅ Создавать свои приложения

Продолжайте изучать и экспериментировать! 🚀
