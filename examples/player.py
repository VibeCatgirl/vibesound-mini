"""
Музыкальный плеер на основе VibeSound Mini API
Простой пример для начинающих разработчиков
"""

from __future__ import annotations

import httpx


class SimpleMusicPlayer:
    """Простой музыкальный плеер"""

    def __init__(self):
        """Инициализация плеера"""
        self.client = httpx.Client()
        print("🎵 Музыкальный плеер инициализирован")

    def search(self, query: str, limit: int = 10) -> dict:
        """
        Поиск музыки по запросу

        Args:
            query: Поисковый запрос
            limit: Количество результатов (1-50)

        Returns:
            Словарь с результатами поиска
        """
        url = "https://vibesound.duckdns.org/mini/api/search"
        params = {"q": query, "limit": limit}

        print(f"\n🔍 Поиск: '{query}'")
        response = self.client.get(url, params=params)
        return response.json()

    def play(self, track_url: str) -> str | None:
        """
        Воспроизведение трека

        Args:
            track_url: URL трека

        Returns:
            URL аудио или None при ошибке
        """
        api_url = "https://vibesound.duckdns.org/mini/api/stream"
        params = {"url": track_url}

        print("\n▶️ Воспроизведение трека")
        response = self.client.get(api_url, params=params)
        data = response.json()

        if data['status'] == 'ready':
            print(f"✅ Название: {data.get('title', 'Unknown')}")
            print(f"✅ Артист: {data.get('artist', 'Unknown')}")
            print(f"✅ URL: {data['audio_url']}")
            return data['audio_url']
        else:
            print(f"❌ Ошибка при получении трека: {data.get('status')}")
            return None

    def download(self, track_url: str, filename: str | None = None) -> str | None:
        """
        Скачать трек

        Args:
            track_url: URL трека
            filename: Имя файла (опционально)

        Returns:
            Путь к скачанному файлу или None при ошибке
        """
        api_url = "https://vibesound.duckdns.org/mini/api/download"
        params = {"url": track_url}

        print("\n📥 Скачивание трека")
        response = self.client.get(api_url, params=params)
        data = response.json()

        if data['status'] == 'download_ready':
            audio_url = data['audio_url']
            source = data.get('source', 'unknown')

            if filename is None:
                filename = f"track_{source}.mp3"

            print(f"⬇️ Скачивание с {source}...")
            with httpx.Client() as download_client:
                download_response = download_client.get(audio_url)
                with open(filename, 'wb') as f:
                    f.write(download_response.content)

            file_size = len(download_response.content) / 1024 / 1024
            print(f"✅ Файл сохранен: {filename} ({file_size:.2f} MB)")
            return filename
        else:
            print(f"❌ Ошибка при скачивании: {data.get('status')}")
            return None

    def get_artist(self, name: str) -> dict:
        """
        Получить информацию об артисте

        Args:
            name: Имя артиста

        Returns:
            Словарь с информацией об артисте
        """
        url = "https://vibesound.duckdns.org/mini/api/artist"
        params = {"name": name}

        print(f"\n🎤 Информация об артисте: {name}")
        response = self.client.get(url, params=params)
        return response.json()

    def get_lyrics(self, artist: str, title: str) -> str:
        """
        Получить текст песни

        Args:
            artist: Имя артиста
            title: Название песни

        Returns:
            Текст песни или сообщение об ошибке
        """
        url = "https://vibesound.duckdns.org/mini/api/lyrics"
        params = {"artist": artist, "title": title}

        print(f"\n📝 Текст песни: {title} — {artist}")
        response = self.client.get(url, params=params)
        data = response.json()

        if data.get('lyrics'):
            print("✅ Текст найден:")
            print(data['lyrics'])
            return data['lyrics']
        else:
            print("❌ Текст не найден")
            return ""

    def get_playlist(self, url: str) -> dict:
        """
        Получить плейлист

        Args:
            url: URL плейлиста

        Returns:
            Словарь с информацией о плейлисте
        """
        api_url = "https://vibesound.duckdns.org/mini/api/playlist"
        params = {"url": url}

        print("\n📋 Получение плейлиста")
        response = self.client.get(api_url, params=params)
        return response.json()

    def get_home_feed(self) -> dict:
        """
        Получить домашнюю ленту с рекомендациями

        Returns:
            Словарь с рекомендациями
        """
        url = "https://vibesound.duckdns.org/mini/api/home"

        print("\n🏠 Получение рекомендаций")
        response = self.client.get(url)
        return response.json()

    def close(self):
        """Закрыть клиент"""
        self.client.close()
        print("\n👋 Плеер закрыт")

    def interactive_mode(self):
        """Интерактивный режим"""
        print("\n" + "="*50)
        print("🎵 VibeSound Mini Player — Интерактивный режим")
        print("="*50)

        results: dict | None = None
        while True:
            print("\nВыберите действие:")
            print("1. 🔍 Поиск музыки")
            print("2. 🎵 Воспроизвести трек")
            print("3. 📥 Скачать трек")
            print("4. 🎤 Информация об артисте")
            print("5. 📝 Текст песни")
            print("6. 📋 Получить плейлист")
            print("7. 🏠 Рекомендации")
            print("8. 🚀 Быстрый поиск")
            print("0. 🚪 Выход")

            choice = input("\nВаш выбор (0-8): ")

            if choice == "0":
                self.close()
                break
            elif choice == "1":
                query = input("Введите поисковый запрос: ")
                results = self.search(query, limit=5)
                print(f"\n✅ Найдено треков: {results['count']}")
                for i, track in enumerate(results['results'][:5], 1):
                    print(f"{i}. {track['title']} — {track['artist']}")

            elif choice == "2":
                if results and results['results']:
                    track_url = results['results'][0]['audio_url']
                    self.play(track_url)
                else:
                    print("❌ Сначала выполните поиск")

            elif choice == "3":
                if results and results['results']:
                    track_url = results['results'][0]['audio_url']
                    filename = input("Имя файла (Enter для автоматического): ")
                    self.download(track_url, filename if filename else None)
                else:
                    print("❌ Сначала выполните поиск")

            elif choice == "4":
                name = input("Введите имя артиста: ")
                artist = self.get_artist(name)
                print(f"\n✅ Артист: {artist.get('name', 'Unknown')}")
                print(f"✅ Треков: {len(artist.get('tracks', []))}")
                for i, track in enumerate(artist.get('tracks', [])[:5], 1):
                    print(f"{i}. {track['title']}")

            elif choice == "5":
                artist = input("Артист: ")
                title = input("Название: ")
                self.get_lyrics(artist, title)

            elif choice == "6":
                url = input("URL плейлиста: ")
                playlist = self.get_playlist(url)
                print(f"\n✅ Название: {playlist.get('name', 'Unknown')}")
                print(f"✅ Треков: {len(playlist.get('tracks', []))}")

            elif choice == "7":
                feed = self.get_home_feed()
                charts = feed.get('charts', [])
                print(f"\n✅ Рекомендаций: {len(charts)}")
                for i, track in enumerate(charts[:5], 1):
                    print(f"{i}. {track['title']} — {track['artist']}")

            elif choice == "8":
                query = input("Поиск: ")
                results = self.search(query, limit=3)
                if results['results']:
                    track = results['results'][0]
                    print(f"\n✅ {track['title']} — {track['artist']}")
                    print(f"URL: {track['audio_url']}")
                    self.play(track['audio_url'])

            else:
                print("❌ Неверный выбор")


# Пример использования
if __name__ == "__main__":
    # Создаем плеер
    player = SimpleMusicPlayer()

    # Запускаем интерактивный режим
    player.interactive_mode()

    # Или используем программный режим
    # player.interactive_mode()
    # player.close()
