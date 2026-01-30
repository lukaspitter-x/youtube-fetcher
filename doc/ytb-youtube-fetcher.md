# YouTube Video Fetcher

Downloads YouTube video content, metadata, transcripts, and comments.

## Requirements

- **Python 3.12+**
- **yt-dlp** (SABR-enabled build)
- **ffmpeg** (for audio extraction)
- **deno** (JavaScript runtime for challenge solving)
- **Chrome browser** (for cookie authentication)

## Installation

The fetch script automatically finds yt-dlp by checking these locations (in order):
1. `~/Library/Python/3.13/bin/yt-dlp`
2. `~/Library/Python/3.12/bin/yt-dlp`
3. `~/Library/Python/3.11/bin/yt-dlp`
4. `~/Library/Python/3.10/bin/yt-dlp`
5. System PATH (`yt-dlp`)

### Dependencies installed

```bash
# SABR-enabled yt-dlp (from coletdjnz/yt-dlp-dev)
pip3 install --user "yt-dlp @ git+https://github.com/coletdjnz/yt-dlp-dev@feat/youtube/sabr"

# Required for SABR protocol
pip3 install --user protobug

# JavaScript runtime
brew install deno
```

## Usage

### Using the fetch script

```bash
python scripts/fetch.py "https://www.youtube.com/watch?v=VIDEO_ID"
```

This downloads:
- `video.mp4` - Best quality video
- `audio.mp3` - Audio extracted as MP3
- `metadata.json` - Video metadata (title, description, stats)
- `transcript.txt` - Auto-generated or manual subtitles as plain text
- `comments.json` - Top 20 comments by likes

Output directory: `out/YYMMDD-ytb-<slug>/`

### Direct yt-dlp commands

```bash
# Video download
yt-dlp \
  --cookies-from-browser chrome \
  --remote-components ejs:github \
  -f "bv*+ba/b" \
  --merge-output-format mp4 \
  -o "video.mp4" \
  "https://www.youtube.com/watch?v=VIDEO_ID"

# Audio only
yt-dlp \
  --cookies-from-browser chrome \
  -f "ba/bestaudio" \
  -x --audio-format mp3 \
  -o "audio.%(ext)s" \
  "https://www.youtube.com/watch?v=VIDEO_ID"

# Metadata only
yt-dlp \
  --cookies-from-browser chrome \
  --dump-json \
  "https://www.youtube.com/watch?v=VIDEO_ID"
```

## Technical Background

### SABR (Server Adaptive Bit Rate)

YouTube now enforces SABR streaming, blocking traditional download methods. The standard yt-dlp fails with 403 errors.

**Solution**: Use the SABR development build from `coletdjnz/yt-dlp-dev@feat/youtube/sabr`

### Authentication

SABR formats require a **GVS PO Token** for downloading. The easiest workaround is using browser cookies:

```bash
--cookies-from-browser chrome
```

This extracts cookies from Chrome and uses them for authentication.

### Format Selection

| Format | Description |
|--------|-------------|
| `bv*+ba/b` | Best video + best audio, fallback to best combined |
| `ba/bestaudio` | Best audio only |
| `bv[protocol=sabr]+ba[protocol=sabr]` | Force SABR protocol (requires PO token) |

## Troubleshooting

### HTTP 403 Forbidden

YouTube is blocking the download. Solutions:
1. Use `--cookies-from-browser chrome` (recommended)
2. Try a different browser: `--cookies-from-browser firefox`
3. Wait and retry (rate limiting)

### "This stream requires a GVS PO Token"

The SABR stream requires authentication. Use browser cookies as shown above.

### "No supported JavaScript runtime"

Install deno:
```bash
brew install deno
```

### Plugin import errors

If you see errors about `yt_dlp_plugins.extractor.ytse`, uninstall the incompatible plugin:
```bash
pip3 uninstall yt-dlp-ytse
```

## Output Structure

```
out/260129-ytb-video-title/
├── video.mp4        # Full video (MP4)
├── audio.mp3        # Audio track (MP3)
├── metadata.json    # Video metadata
├── transcript.txt   # Plain text transcript
└── comments.json    # Top 20 comments
```

### metadata.json

```json
{
  "title": "Video Title",
  "description": "Video description...",
  "upload_date": "20260123",
  "channel": "Channel Name",
  "channel_id": "UCxxxxx",
  "duration": 207,
  "view_count": 434778,
  "like_count": 19777,
  "url": "https://www.youtube.com/watch?v=xxxxx"
}
```

### comments.json

```json
[
  {
    "author": "Username",
    "text": "Comment text...",
    "likes": 123
  }
]
```

## Related Links

- [yt-dlp SABR PR #13515](https://github.com/yt-dlp/yt-dlp/pull/13515)
- [SABR Issue #12482](https://github.com/yt-dlp/yt-dlp/issues/12482)
- [PO Token Guide](https://github.com/yt-dlp/yt-dlp/wiki/PO-Token-Guide)
- [EJS Wiki](https://github.com/yt-dlp/yt-dlp/wiki/EJS)
