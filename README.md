# YouTube Fetcher

Downloads YouTube video content, metadata, transcripts, and comments.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt
brew install ffmpeg deno

# Download a video
python scripts/fetch.py "https://www.youtube.com/watch?v=VIDEO_ID"
```

## What Gets Downloaded

- `video.mp4` - Best quality video
- `audio.mp3` - Audio extracted as MP3
- `metadata.json` - Video metadata (title, description, stats)
- `transcript.txt` - Auto-generated or manual subtitles
- `comments.json` - Top 20 comments by likes

## Requirements

- Python 3.12+
- yt-dlp (SABR-enabled build recommended)
- ffmpeg
- deno
- Chrome browser (for cookie authentication)

See `doc/ytb-youtube-fetcher.md` for detailed documentation and troubleshooting.
