---
name: newyt
description: "Fetch and optionally analyze a YouTube video. Use when user provides a YouTube URL or asks to download/analyze video content."
argument-hint: "[URL] [--mode fast|standard|deep] [--intent \"...\"]"
---

# YouTube Video Fetcher Skill

Fetch and optionally analyze a YouTube video.

## Usage

Invoke with a YouTube URL:
- `/newyt https://www.youtube.com/watch?v=...`
- `/newyt URL --mode deep --intent "Extract key demos"`

## Mode Selection

| User Intent | Mode | Command |
|-------------|------|---------|
| "fetch", "download", "get" | `standard` | `python3 scripts/fetch.py "URL" --mode standard` |
| "quick", "transcript only" | `fast` | `python3 scripts/fetch.py "URL" --mode fast` |
| "analyze", "extract", "understand", "explain" | `deep` | `python3 scripts/fetch.py "URL" --mode deep --intent "..."` |

## Steps

1. **Parse the URL** from arguments
2. **Determine mode** based on user intent (default: standard)
3. **Run fetch.py** with appropriate flags
4. **Report output directory** after completion
5. **For deep mode**: Summarize key findings from analysis.md

## Expected Outputs

- `fast`: transcript.srt, frames/
- `standard`: + frame_correlation.json
- `deep`: + frames_descriptions.json, analysis.md

## Re-analysis

For existing downloads:
```bash
python scripts/analyze_video.py "OUTPUT_DIR" --intent "New intent"
```
