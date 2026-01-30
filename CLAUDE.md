# youtube-fetcher

YouTube video downloader that fetches video content, metadata, transcripts, and comments.

## Directory Structure
- `scripts/` - Python scripts
  - `fetch.py` - Main fetcher script
- `doc/` - Documentation
- `out/` - Downloaded content (gitignored)
- `.claude/` - Claude Code configuration

## Usage

```bash
python scripts/fetch.py "https://www.youtube.com/watch?v=VIDEO_ID"
```

## Output Structure

```
out/YYMMDD-ytb-<slug>/
├── video.mp4
├── audio.mp3
├── metadata.json
├── transcript.txt
└── comments.json
```

## Key Dependencies
- Python 3.12+
- yt-dlp (SABR-enabled build)
- ffmpeg

## Naming Conventions
- Output folders: `YYMMDD-ytb-<slug>/`
