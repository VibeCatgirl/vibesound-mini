# VibeSound Mini API — Beginner's Guide

## 🎓 Welcome!

This guide will help you get started with VibeSound Mini API from scratch.

## 📚 What You'll Learn

- How to install Python
- How to install libraries
- How to make your first request
- How to search for music
- How to download tracks
- How to create your own music player

## 🚀 Step 1: Install Python

### Windows

1. Download Python from official website: https://www.python.org/downloads/
2. Run the installer
3. **Important:** Check "Add Python to PATH"
4. Click "Install Now"

Verify installation:
```bash
python --version
```

### Linux / macOS

```bash
# macOS (via Homebrew)
brew install python3

# Linux (Ubuntu/Debian)
sudo apt update
sudo apt install python3 python3-pip

# Linux (Fedora)
sudo dnf install python3 python3-pip
```

Verify installation:
```bash
python3 --version
```

## 📦 Step 2: Install Libraries

### Install httpx

```bash
pip install httpx
```

### Verify installation

```bash
python -c "import httpx; print('✅ httpx installed')"
```

## 🎵 Step 3: First Request

Create file `hello.py`:

```python
import httpx

# Make request to API
url = "https://vibesound.duckdns.org/mini/api/search"
params = {"q": "queen", "limit": 1}

response = httpx.get(url, params=params)
data = response.json()

print(f"✅ Tracks found: {data['count']}")
print(f"🎵 Title: {data['results'][0]['title']}")
print(f"🎤 Artist: {data['results'][0]['artist']}")
```

Run it:
```bash
python hello.py
```

## 🔍 Step 4: Search for Music

### Simple Search

```python
import httpx

def search_music(query: str, limit: int = 10):
    """Search for music"""
    url = "https://vibesound.duckdns.org/mini/api/search"
    params = {"q": query, "limit": limit}

    with httpx.Client() as client:
        response = client.get(url, params=params)
        return response.json()

# Usage
results = search_music("queen", limit=5)
print(f"Found: {results['count']} tracks")
```

### Search with Source Filter

```python
# Only JioSaavn
results = search_music("queen", limit=10, source="jiosaavn")

# Only Audius
results = search_music("queen", limit=10, source="audius")
```

**Available sources:**
- `jiosaavn` — JioSaavn (India)
- `muzofond` — Muzofond (Russia)
- `audius` — Audius (Global)
- `drivemusic` — DriveMusic
- `hitmos` — Hitmos (Russia)
- `archive` — Archive.org (OSTs, soundtracks)
- `ccmixter` — CCMixter (Creative Commons)

## 📥 Step 5: Download Track

```python
import httpx

def download_track(url: str, filename: str = "track.mp3"):
    """Download a track"""
    api_url = "https://vibesound.duckdns.org/mini/api/download"
    params = {"url": url}

    with httpx.Client() as client:
        response = client.get(api_url, params=params)
        data = response.json()

        if data['status'] == 'download_ready':
            audio_url = data['audio_url']

            # Download the file
            with httpx.Client() as download_client:
                download_response = download_client.get(audio_url)
                with open(filename, 'wb') as f:
                    f.write(download_response.content)

            print(f"✅ File saved: {filename}")
        else:
            print("❌ Error downloading")

# Usage
download_track("https://example.com/song.mp3", "queen_bohemian_rhapsody.mp3")
```

## 🎤 Step 6: Get Artist Information

```python
import httpx

def get_artist(name: str):
    """Get artist information"""
    url = "https://vibesound.duckdns.org/mini/api/artist"
    params = {"name": name}

    with httpx.Client() as client:
        response = client.get(url, params=params)
        return response.json()

# Usage
artist = get_artist("Queen")
print(f"Artist: {artist.get('name', 'Unknown')}")
print("Tracks:")
for track in artist.get('tracks', []):
    print(f"- {track['title']}")
```

## 📝 Step 7: Get Song Lyrics

```python
import httpx

def get_lyrics(artist: str, title: str):
    """Get song lyrics"""
    url = "https://vibesound.duckdns.org/mini/api/lyrics"
    params = {"artist": artist, "title": title}

    with httpx.Client() as client:
        response = client.get(url, params=params)
        return response.json()

# Usage
lyrics = get_lyrics("Queen", "Bohemian Rhapsody")
if lyrics.get('lyrics'):
    print("Lyrics:")
    print(lyrics['lyrics'])
else:
    print("❌ Lyrics not found")
```

## 🎨 Step 8: Create Music Player

Create file `player.py`:

```python
import httpx

class SimpleMusicPlayer:
    """Simple music player"""

    def __init__(self):
        self.client = httpx.Client()

    def search(self, query: str, limit: int = 10):
        """Search for music"""
        url = "https://vibesound.duckdns.org/mini/api/search"
        params = {"q": query, "limit": limit}

        response = self.client.get(url, params=params)
        return response.json()

    def play(self, track_url: str):
        """Play a track"""
        api_url = "https://vibesound.duckdns.org/mini/api/stream"
        params = {"url": track_url}

        response = self.client.get(api_url, params=params)
        data = response.json()

        if data['status'] == 'ready':
            print(f"🎵 Playing: {data['title']}")
            print(f"URL: {data['audio_url']}")
            return data['audio_url']
        else:
            print("❌ Error getting track")
            return None

    def download(self, track_url: str, filename: str = None):
        """Download a track"""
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
            print(f"✅ Downloaded: {filename}")
            return filename
        else:
            print("❌ Error downloading")
            return None

    def close(self):
        """Close client"""
        self.client.close()

# Usage
if __name__ == "__main__":
    player = SimpleMusicPlayer()

    # Search
    results = player.search("queen", limit=5)
    print(f"Found tracks: {results['count']}")

    # Play
    if results['results']:
        first_track = results['results'][0]
        player.play(first_track['audio_url'])

    # Download
    player.download(first_track['audio_url'], "queen.mp3")

    player.close()
```

## 🎮 Step 9: Interactive Mode

Create file `interactive.py`:

```python
import httpx

def main():
    """Interactive mode"""
    print("🎵 VibeSound Mini Player")
    print("=" * 50)

    player = httpx.Client()

    while True:
        print("\nChoose action:")
        print("1. 🔍 Search")
        print("2. 🎵 Play")
        print("3. 📥 Download")
        print("0. 🚪 Exit")

        choice = input("\nYour choice (0-3): ")

        if choice == "0":
            break
        elif choice == "1":
            query = input("Search: ")
            results = player.get(
                "https://vibesound.duckdns.org/mini/api/search",
                params={"q": query, "limit": 5}
            )
            print(f"Found: {results['count']}")
            for i, track in enumerate(results['results'][:5], 1):
                print(f"{i}. {track['title']} — {track['artist']}")

        elif choice == "2":
            query = input("Search: ")
            results = player.get(
                "https://vibesound.duckdns.org/mini/api/search",
                params={"q": query, "limit": 1}
            )
            if results['results']:
                track = results['results'][0]
                print(f"Playing: {track['title']}")
                print(f"URL: {track['audio_url']}")

        elif choice == "3":
            query = input("Search: ")
            results = player.get(
                "https://vibesound.duckdns.org/mini/api/search",
                params={"q": query, "limit": 1}
            )
            if results['results']:
                track = results['results'][0]
                filename = input("Filename (Enter for auto): ")
                player.get(
                    "https://vibesound.duckdns.org/mini/api/download",
                    params={"url": track['audio_url']}
                )
                print("Downloading...")

    player.close()

if __name__ == "__main__":
    main()
```

## 📊 Step 10: Async Requests

```python
import httpx
import asyncio

async def async_search(query: str):
    """Async search"""
    url = "https://vibesound.duckdns.org/mini/api/search"
    params = {"q": query}

    async with httpx.AsyncClient() as client:
        response = await client.get(url, params=params)
        return response.json()

async def main():
    results = await async_search("queen")
    print(f"Found: {results['count']}")

asyncio.run(main())
```

## 🎯 Useful Tips

1. **Use `with` block** — Automatically closes connection
2. **Set timeout** — For reliability (recommended 10-30 seconds)
3. **Handle errors** — Check `status_code`
4. **Use `limit` parameter** — Limit number of results
5. **Check `status`** — In download/play responses

## 📖 Additional Resources

- **Code examples:** `examples/simple_examples.py`
- **Music player:** `examples/player.py`
- **Full documentation:** `docs/STARTER_GUIDE.md`
- **Official site:** https://vibecatgirl.github.io/vibesound-mini/

## ❓ FAQ

**Q: How do I install Python?**
A: Download from https://www.python.org/downloads/ and check "Add Python to PATH"

**Q: How do I install libraries?**
A: Use `pip install httpx`

**Q: How do I run examples?**
A: `python examples/player.py`

**Q: What is httpx?**
A: Python library for HTTP requests

**Q: Do I need to register?**
A: No, API is completely free

## 🎉 Congratulations!

You just created your first music player in Python!

Now you can:
- ✅ Search for music
- ✅ Download tracks
- ✅ Get artist information
- ✅ Get song lyrics
- ✅ Create your own applications

Keep learning and experimenting! 🚀
