# VibeSound Mini API — Complete Guide

## 🎵 What is VibeSound Mini?

VibeSound Mini is a free music search and streaming API. It works with multiple music sources and requires no registration or payment.

**Key Features:**
- 🔍 Search music by title and artist
- 🎧 Stream music
- 📥 Download tracks
- 📋 Get playlists
- 🎤 Get song lyrics
- 🎨 Album artwork

## 🚀 Quick Start

### Step 1: Install Python

```bash
python --version
```

If not installed, download from https://www.python.org/downloads/

### Step 2: Install Dependencies

```bash
pip install httpx
```

### Step 3: First Request

Create `example.py`:

```python
import httpx

# Search music
url = "https://vibesound.duckdns.org/mini/api/search"
params = {"q": "queen", "limit": 5}

response = httpx.get(url, params=params)
data = response.json()

print(f"Tracks found: {data['count']}")
for track in data['results']:
    print(f"- {track['title']} — {track['artist']}")
```

Run:
```bash
python example.py
```

## 📚 Complete Guide

### 1. Search Music

#### Basic Search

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

#### Search with Source Filter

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

### 2. Get Track Information

```python
import httpx

def get_track_info(url: str):
    """Get track information"""
    api_url = "https://vibesound.duckdns.org/mini/api/stream"
    params = {"url": url}

    with httpx.Client() as client:
        response = client.get(api_url, params=params)
        return response.json()

# Usage
track_url = "https://example.com/song.mp3"
info = get_track_info(track_url)
print(f"Title: {info['title']}")
print(f"Artist: {info['artist']}")
print(f"URL: {info['audio_url']}")
```

### 3. Download Track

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

### 4. Get Artist Information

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

### 5. Get Song Lyrics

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

### 6. Get Playlist

```python
import httpx

def get_playlist(url: str):
    """Get playlist"""
    api_url = "https://vibesound.duckdns.org/mini/api/playlist"
    params = {"url": url}

    with httpx.Client() as client:
        response = client.get(api_url, params=params)
        return response.json()

# Usage
playlist_url = "https://example.com/playlist"
playlist = get_playlist(playlist_url)
print(f"Name: {playlist.get('name', 'Unknown')}")
print(f"Tracks: {len(playlist.get('tracks', []))}")
for track in playlist.get('tracks', []):
    print(f"- {track['title']} — {track['artist']}")
```

### 7. Get Home Feed

```python
import httpx

def get_home_feed():
    """Get recommendations"""
    url = "https://vibesound.duckdns.org/mini/api/home"

    with httpx.Client() as client:
        response = client.get(url)
        return response.json()

# Usage
feed = get_home_feed()
print(f"Recommendations: {feed['count']}")
for track in feed['results']:
    print(f"- {track['title']} — {track['artist']}")
```

## 🎨 Complete Example: Music Player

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

## 🔧 Async Requests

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

## ⚠️ Error Handling

Always handle possible errors:

```python
import httpx

def search_music_safe(query: str):
    """Search with error handling"""
    url = "https://vibesound.duckdns.org/mini/api/search"
    params = {"q": query}

    try:
        with httpx.Client(timeout=10.0) as client:
            response = client.get(url, params=params)
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as e:
        print(f"❌ HTTP Error: {e.response.status_code}")
        return None
    except httpx.RequestError as e:
        print(f"❌ Request Error: {e}")
        return None
    except Exception as e:
        print(f"❌ Unknown Error: {e}")
        return None

# Usage
results = search_music_safe("queen")
if results:
    print(f"✅ Success! Found: {results['count']}")
```

## 📊 API Responses

### Search Response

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

### Track Response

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

### Playlist Response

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

## 🎯 Useful Tips

1. **Use `with` block** — Automatically closes connection
2. **Set timeout** — For reliability (recommended 10-30 seconds)
3. **Handle errors** — Check `status_code` and `response.json()`
4. **Use `limit` parameter** — Limit number of results (max 50)
5. **Check `status`** — In download/play responses
6. **Close client** — Use `with` block for sync requests

## 📖 Additional Resources

- **Code examples:** `examples/simple_examples.py`
- **Music player:** `examples/player.py`
- **Beginner guide:** `docs/BEGINNER_GUIDE.md`
- **Official site:** https://vibecatgirl.github.io/vibesound-mini/

## ❓ FAQ

**Q: Does YouTube work?**
A: No, YouTube and YouTube Music are disabled in this API.

**Q: Is it free?**
A: Yes, API is completely free and ad-free.

**Q: What's the max search limit?**
A: Maximum 50 tracks per request.

**Q: Do I need to register?**
A: No, API doesn't require registration.

**Q: What sources are supported?**
A: JioSaavn, Muzofond, Audius, DriveMusic, Hitmos, Archive.org, CCMixter.

## 📝 License

MIT License — Free for any purpose.

---

**Created for beginner developers! 🚀**
