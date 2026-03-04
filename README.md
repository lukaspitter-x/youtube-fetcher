# YouTube Fetcher

A Claude Code-powered tool that downloads YouTube videos and lets you **focus on exactly what you care about**. Tell it what you're looking for — a specific feature demo, the main arguments, a tutorial's key steps — and it extracts just that from the video.

## Why This Exists

Watching a 45-minute video to find the 3 minutes that matter is a waste of time. With YouTube Fetcher, you set an **intent** and the tool does the rest:

```
/newyt https://youtube.com/watch?v=... --mode deep --intent "Extract the pricing model and comparison to competitors"
```

It downloads the video, pulls the transcript, grabs key frames, and then **analyzes everything through the lens of your intent** — producing a focused `analysis.md` that answers exactly what you asked.

Even without deep mode, the transcript + key frames give you everything you need to skim a video in seconds instead of watching it in full.

## What It Does

1. Downloads video, audio, metadata, and comments
2. Fetches and corrects the transcript (with timestamps)
3. Extracts key frames at visually relevant moments ("look at this", "you can see", etc.)
4. Maps frames to transcript segments so you know what's being said at each frame
5. In deep mode: runs Claude sub-agents to produce an **intent-focused analysis** of the entire video

## How to Trigger in Claude Code

### The Easy Way: Just Paste a URL

In a Claude Code session, simply paste a YouTube URL or say something like:

```
Fetch this video: https://www.youtube.com/watch?v=VIDEO_ID
```

Claude Code will automatically invoke the `newyt` skill and run the fetcher.

### Using the Skill Command

```
/newyt https://www.youtube.com/watch?v=VIDEO_ID
/newyt https://www.youtube.com/watch?v=VIDEO_ID --mode deep --intent "Extract product demos"
```

### Running Directly

```bash
python scripts/fetch.py "https://www.youtube.com/watch?v=VIDEO_ID"
python scripts/fetch.py "URL" --mode fast      # Transcript + frames only
python scripts/fetch.py "URL" --mode deep --intent "Summarize key arguments"
```

## Modes

| Mode | Speed | What You Get |
|------|-------|--------------|
| **fast** | ~30s | Transcript + key frames |
| **standard** (default) | ~1min | + frame-transcript correlation |
| **deep** | 10+ min | + **intent-driven analysis** via Claude sub-agents |

- **fast/standard**: Great for skimming — read the transcript, browse key frames
- **deep + intent**: The power move. Set an intent like `"How does the auth system work?"` and get a focused `analysis.md` that pulls together transcript quotes, frame references, and synthesis — all answering your specific question

## Output

Everything goes into `out/YYMMDD-ytb-<slug>/`:

```
out/260304-ytb-my-video/
├── video.mp4                  # Full video
├── audio.mp3                  # Extracted audio
├── metadata.json              # Title, description, stats
├── transcript_raw.srt         # Original transcript
├── transcript.srt             # Corrected transcript
├── comments.json              # Top 20 comments
├── frames/                    # Key frames (transcript-cued)
│   ├── frame_0001_00m10s.jpg
│   └── ...
├── frame_correlation.json     # Frame ↔ transcript mapping (standard/deep)
├── frames_descriptions.json   # AI frame descriptions (deep only)
└── analysis.md                # AI analysis (deep only)
```

## Setup

```bash
# Install Python dependencies
pip install -r requirements.txt

# Install system dependencies
brew install ffmpeg    # macOS
# apt install ffmpeg   # Linux

# yt-dlp (SABR-enabled build recommended)
pip install yt-dlp
```

### Requirements

- Python 3.9+
- yt-dlp
- ffmpeg
- imagehash, Pillow (for frame extraction)
- Chrome browser (for cookie-based authentication)
- Claude Code CLI (only needed for deep mode)

## Configuration

All settings live in `scripts/config.py` and can be overridden with environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `YTF_BROWSER` | `chrome` | Browser for cookie extraction |
| `YTF_MAX_FRAMES_FAST` | `30` | Max frames in fast/standard mode |
| `YTF_MAX_FRAMES_DEEP` | `100` | Max frames in deep mode |
| `YTF_MAX_COMMENTS` | `20` | Number of comments to fetch |
| `YTF_FRAME_INTERVAL` | `30` | Fallback frame interval (seconds) |

```bash
YTF_BROWSER=firefox YTF_MAX_FRAMES_FAST=50 python scripts/fetch.py "URL"
```

## Key Features

- **Resume support**: Re-running on the same URL skips already-downloaded files
- **Transcript correction**: Fast pattern-based fixing of common speech-to-text errors
- **Smart frame extraction**: Picks frames at moments the speaker references visuals
- **Frame-transcript correlation**: Know exactly what's being said at each frame
- **Tiered modes**: Pay only for the analysis depth you need

## Re-Analyzing Existing Downloads

```bash
python scripts/analyze_video.py out/YYMMDD-ytb-slug/ --intent "New analysis angle"
```

## Testing

```bash
python -m pytest tests/ -v
```
