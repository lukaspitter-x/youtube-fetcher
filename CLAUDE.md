# youtube-fetcher

YouTube video downloader that fetches video content, metadata, transcripts, comments, and key frames.

## ⚡ Before You Start

**ALWAYS do this before planning or coding:**

1. **Check available skills/commands** in `.claude/skills/` and `.claude/commands/`
2. **Check available agents** in `.claude/agents/` (frame-describer, video-analyzer)
3. **Read the relevant doc/** files if modifying core functionality
4. **Review tests/** to understand expected behavior

### Available Capabilities

| Type | Location | When to Use |
|------|----------|-------------|
| **Skills** | `.claude/skills/newyt.md` | When user provides a YouTube URL |
| **Agents** | `.claude/agents/frame-describer.md` | Deep mode frame analysis |
| **Agents** | `.claude/agents/video-analyzer.md` | Deep mode video synthesis |
| **Hooks** | `.claude/hooks/post-fetch.sh` | Auto-runs after fetch.py |
| **Config** | `scripts/config.py` | All tunable parameters |
| **Tests** | `tests/` | Run before committing changes |

### Quick Reference Commands

```bash
# Fetch video (invoke newyt skill OR run directly)
python scripts/fetch.py "URL" --mode standard

# Re-analyze existing
python scripts/analyze_video.py out/YYMMDD-ytb-slug/ --intent "..."

# Run tests
python -m pytest tests/ -v
```

## Directory Structure

```
├── scripts/
│   ├── fetch.py              # Main fetcher script
│   ├── config.py             # Centralized configuration
│   ├── transcript_utils.py   # Transcript parsing & utilities
│   ├── extract_frames.py     # Frame extraction module
│   ├── correct_transcript.py # Transcript correction module
│   └── analyze_video.py      # Video analysis module
├── tests/                    # Test suite
│   ├── test_transcript_utils.py
│   └── test_config.py
├── doc/                      # Documentation
├── out/                      # Downloaded content (gitignored)
└── .claude/
    └── agents/
        ├── frame-describer.md       # Frame visual analysis agent
        └── video-analyzer.md        # Video synthesis agent
```

## Usage

```bash
# Fast mode - transcript + key frames only (~30 seconds)
python scripts/fetch.py "URL" --mode fast

# Standard mode (default) - adds frame-transcript correlation
python scripts/fetch.py "URL" --mode standard

# Deep mode - full agent analysis (slow, 10+ minutes)
python scripts/fetch.py "URL" --mode deep --intent "Extract key product demos"

# Skip video download (transcript only)
python scripts/fetch.py "URL" --mode fast --skip-video

# Re-analyze existing download
python scripts/analyze_video.py out/YYMMDD-ytb-slug/ --intent "New intent"
```

### Modes

| Mode | Speed | Frames | Output |
|------|-------|--------|--------|
| `fast` | ~30s | Transcript-cued (max 30) | transcript.srt, frames/ |
| `standard` | ~1min | Transcript-cued (max 30) | + frame_correlation.json |
| `deep` | 10+min | Scene detection (all) | + analysis.md via agents |

## Output Structure

```
out/YYMMDD-ytb-<slug>/
├── video.mp4                  # Downloaded video
├── audio.mp3                  # Extracted audio
├── metadata.json              # Video metadata (title, description, etc.)
├── transcript_raw.srt         # Original transcript with timestamps
├── transcript.srt             # Corrected transcript with timestamps
├── comments.json              # Top 20 comments
├── frames/                    # Extracted key frames (transcript-cued in fast/standard)
│   ├── frame_0001_00m10s.jpg
│   ├── frame_0002_00m16s.jpg
│   └── ...
├── frame_correlation.json     # Frame-transcript correlation (standard/deep modes)
├── frames_descriptions.json   # Visual descriptions (deep mode only)
└── analysis.md                # Intent-driven analysis (deep mode only)
```

## Key Features

- **Fast by default**: Standard mode completes in ~1 minute (transcript + key frames + correlation)
- **Transcript Correction**: Fast pattern-based correction (~2 seconds, not slow agents)
- **Transcript-Cued Frames**: Extracts frames at visual cues ("you can see", "look at") - max 30 frames
- **Frame-Transcript Correlation**: `frame_correlation.json` maps each frame to what's being said
- **Resume/Incremental**: Re-running skips already-downloaded files
- **Tiered Modes**: fast → standard → deep (only deep uses slow agents)

## Key Dependencies

- Python 3.9+
- yt-dlp (SABR-enabled build)
- ffmpeg
- imagehash, Pillow (for frame extraction)
- pytest (for testing)
- Claude CLI (only for deep mode analysis)

## Configuration

All configurable values are in `scripts/config.py` and can be overridden via environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `YTF_BROWSER` | `chrome` | Browser for cookie extraction |
| `YTF_MAX_FRAMES_FAST` | `30` | Max frames in fast/standard mode |
| `YTF_MAX_FRAMES_DEEP` | `100` | Max frames in deep mode |
| `YTF_MAX_COMMENTS` | `20` | Number of top comments to save |
| `YTF_FRAME_INTERVAL` | `30` | Fallback frame interval (seconds) |

Example:
```bash
# Use Firefox for cookies and extract more frames
YTF_BROWSER=firefox YTF_MAX_FRAMES_FAST=50 python scripts/fetch.py "URL"
```

## Testing

```bash
# Run all tests
python -m pytest tests/ -v

# Run specific test file
python -m pytest tests/test_transcript_utils.py -v
```

## Naming Conventions

- Output folders: `YYMMDD-ytb-<slug>/`
- Frame files: `frame_NNNN_MMmSSs.jpg`

## Documentation

- `doc/frame-extraction.md` - How frame extraction works
- `doc/transcript-correction.md` - How transcript correction works
- `doc/video-analysis.md` - How intent-driven video analysis works

## Before Making Code Changes

**STOP and check these before writing any code:**

1. **Does a skill already exist?** → Check `.claude/skills/` and `.claude/commands/`
2. **Does an agent handle this?** → Check `.claude/agents/`
3. **Is there documentation?** → Read `doc/` files for the feature area
4. **Are there tests?** → Read `tests/` to understand expected behavior
5. **Is it configurable?** → Check `scripts/config.py` - prefer config over hardcoding

**For YouTube video requests:** Always invoke the `newyt` skill first.

---

## Workflow for Analyzing Videos

When a user asks to analyze a YouTube video:

1. **Default to `--mode standard`** (fast, ~1 minute):
   ```bash
   python scripts/fetch.py "URL" --mode standard
   ```
   This gives: transcript.srt + key frames + frame_correlation.json

2. **If user wants quick fetch only**, use fast mode:
   ```bash
   python scripts/fetch.py "URL" --mode fast
   ```

3. **Only use deep mode if user explicitly requests full agent analysis**:
   ```bash
   python scripts/fetch.py "URL" --mode deep --intent "User's analysis goal"
   ```
   WARNING: Deep mode takes 10+ minutes due to sub-agents.

4. **Expected outputs by mode**:
   - `fast`: transcript.srt, frames/ (transcript-cued, max 30)
   - `standard`: + frame_correlation.json (frame ↔ transcript mapping)
   - `deep`: + frames_descriptions.json, analysis.md (via slow agents)

5. **Prefer manual analysis over deep mode** - Reading transcript.srt and viewing key frames is often faster and more useful than waiting for agents.

6. **For follow-up analysis on existing download**:
   ```bash
   python scripts/analyze_video.py out/YYMMDD-ytb-slug/ --intent "New intent"
   ```

7. **Resume is automatic** - Re-running fetch.py skips already-downloaded files.

## Analysis Pipeline Architecture

```mermaid
flowchart TD
    subgraph Fetch["1. Fetch & Extract"]
        URL[YouTube URL] --> fetch[fetch.py]
        fetch --> video[video.mp4]
        fetch --> transcript[transcript.srt]
        fetch --> frames[frames/*.jpg]
    end

    subgraph Describe["2. Frame Description"]
        frames --> describer[frame-describer agent]
        describer -->|"Read tool (vision)"| vision{{"View each frame"}}
        vision --> manifest["Return manifest:<br/>frames_viewed_with_vision"]

        manifest --> validate{All frames<br/>viewed?}
        validate -->|No| retry[Auto-retry missing]
        retry --> describer
        validate -->|Yes| desc_json[frames_descriptions.json]

        describer -->|"Request extra"| extract1[Extract frame<br/>at timestamp]
        extract1 --> describer
    end

    subgraph Analyze["3. Video Analysis"]
        desc_json --> analyzer[video-analyzer agent]
        transcript --> analyzer
        analyzer --> analysis_draft[Draft analysis.md]

        analyzer -->|"Detect gap"| gap{Frame gap<br/>in transcript?}
        gap -->|Yes| extract2[Extract frame<br/>at timestamp]
        extract2 --> describer2[Describe new frame]
        describer2 --> analyzer

        gap -->|No| final[analysis.md]
        analysis_draft --> final
    end

    subgraph Validate["Validation Checks"]
        V1[Vision manifest]
        V2[Frame count match]
        V3[Description quality]
        V4[No skipped frames]
    end

    Describe -.-> Validate
    Validate -.-> Analyze
```

### Validation System

The analysis pipeline includes robust validation:

1. **Vision Manifest**: Frame-describer agent reports which frames it actually viewed with the Read tool
2. **Count Verification**: Python validates input frame count matches output description count
3. **Auto-Retry**: If frames are missing from vision audit, automatically re-run agent on missing frames
4. **Quality Checks**: Warns on sparse descriptions (<20 chars) or empty visual elements
5. **Additional Frame Requests**: Both agents can request frames at specific timestamps when gaps are detected
