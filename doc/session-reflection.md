# Session Reflection: Pipeline Improvements

## Problems Encountered

### 1. SRT Deleted Before Correction Could Run
**Bug:** `fetch_transcript()` deleted the SRT file after parsing to plain text, so transcript correction never had timestamps to work with.

**Fix applied:** Keep `transcript_raw.srt`, rename instead of delete.

### 2. Transcript Correction Too Slow
**Problem:** Agent-based correction spawned a sub-Claude process with web search. Took minutes for a 14-minute video.

**Fix applied:** Fast pattern-based regex correction (~2 seconds).

### 3. Plain Text Transcript Was Useless
**Problem:** `transcript.txt` stripped timestamps, making frame correlation impossible.

**Fix applied:** Only output `transcript.srt` with timestamps.

### 4. Frame Description Described ALL Frames
**Problem:** Frame-describer analyzed all 98 frames blindly. Wasteful, slow, and most frames were redundant.

**Not yet fixed.**

### 5. No Timestamp Correlation
**Problem:** Frames have timestamps in filenames (`frame_0078_09m40s.jpg`) but analysis doesn't correlate them with transcript segments.

**Not yet fixed.**

### 6. Analysis Pipeline Too Slow for Interactive Use
**Problem:** Two-stage agent pipeline (frame-describer → video-analyzer) takes 10+ minutes. Manual analysis was faster and more useful.

**Workaround:** Skipped agents, wrote analysis directly from transcript.

---

## Proposed Improvements

### 1. Timestamp-Aware Frame Selection
Instead of describing all frames, use transcript to identify key moments:

```python
def find_key_moments(srt_content: str) -> list[int]:
    """Find timestamps where visual content is likely important."""
    key_phrases = [
        r"you can see",
        r"look at",
        r"this is",
        r"here we have",
        r"let me show",
        r"check this out",
        r"on screen",
    ]
    # Also detect: topic changes, new sections, demonstrations
    # Return list of timestamps in seconds
```

Then only describe frames at/near those timestamps.

### 2. Frame-Transcript Correlation Output
New output format that links frames to transcript:

```json
{
  "timestamp_seconds": 590,
  "frame": "frame_0078_09m40s.jpg",
  "transcript_segment": "So if you go here to cursor and we can kind of go to the video research skill...",
  "description": "Cursor editor showing .claude/skills/videoresearch/SKILL.md"
}
```

### 3. Tiered Analysis Modes

```bash
# Fast mode: transcript + key frames only (no agents)
python scripts/fetch.py URL --mode fast

# Standard mode: transcript correction + selective frame description
python scripts/fetch.py URL --mode standard --intent "..."

# Deep mode: full frame analysis + synthesis (current slow approach)
python scripts/fetch.py URL --mode deep --intent "..."
```

### 4. Extensible Correction Patterns
Move patterns to a config file that grows over time:

```yaml
# corrections.yaml
patterns:
  tech_terms:
    - pattern: '\bcloud code\b'
      replacement: 'Claude Code'
      flags: IGNORECASE
    - pattern: '\breotion\b'
      replacement: 'Remotion'

  # Auto-learned from video metadata
  from_title: true  # Extract proper nouns from title
  from_description: true
```

### 5. Resume/Incremental Processing
Don't restart from scratch:

```python
# Check what's already done
if (output_dir / "transcript.srt").exists():
    print("Transcript already corrected, skipping...")

if (output_dir / "frames_descriptions.json").exists():
    existing = json.load(...)
    if existing["intent"] == intent:
        print("Frame descriptions exist for same intent, skipping...")
```

### 6. Configurable Frame Density

```bash
# Sparse: 1 frame per 30 seconds (good for talks/podcasts)
python scripts/fetch.py URL --frame-density sparse

# Normal: scene detection (current default)
python scripts/fetch.py URL --frame-density normal

# Dense: 1 frame per 10 seconds (for fast-paced content)
python scripts/fetch.py URL --frame-density dense
```

### 7. Direct Transcript Query Mode
Sometimes you just want to search the transcript:

```bash
# What tools does he mention?
python scripts/query_transcript.py out/260201-ytb-*/ "what tools"

# Outputs timestamped matches:
# 06:53 - "using Remotion and other stuff"
# 09:49 - "video edit skill. This is kind of using Remotion"
```

### 8. Key Frame Extraction by Transcript Cues
New extraction mode that uses transcript to guide frame selection:

```python
def extract_frames_by_transcript(video_path, srt_path, output_dir):
    """Extract frames at moments referenced in speech."""
    cues = find_visual_cues(srt_path)  # "you can see", "look at", etc.

    for timestamp in cues:
        extract_frame_at(video_path, timestamp, output_dir)
```

---

## Revised Pipeline Architecture

```
fetch.py URL [--intent "..."] [--mode fast|standard|deep]

1. DOWNLOAD
   ├── Video, audio, metadata, comments
   └── Transcript (SRT with timestamps)

2. CORRECT TRANSCRIPT (fast, pattern-based)
   └── Output: transcript.srt

3. EXTRACT FRAMES (configurable density)
   ├── Option A: Scene detection (current)
   ├── Option B: Fixed interval
   └── Option C: Transcript-cued (new)

4. ANALYSIS (mode-dependent)
   │
   ├── FAST MODE (no agents)
   │   └── Output: transcript.srt + frames/ (user analyzes)
   │
   ├── STANDARD MODE
   │   ├── Identify key moments from transcript
   │   ├── Describe only key frames
   │   └── Output: key_frames.json + transcript.srt
   │
   └── DEEP MODE (current slow approach)
       ├── Describe all frames (agent)
       ├── Synthesize analysis (agent)
       └── Output: analysis.md + frames_descriptions.json
```

---

## Priority Order for Implementation

1. **[HIGH]** Frame-transcript correlation (show transcript at each frame timestamp)
2. **[HIGH]** Transcript-cued frame extraction (only extract at visual cues)
3. **[MEDIUM]** Tiered analysis modes (fast/standard/deep)
4. **[MEDIUM]** Resume/incremental processing
5. **[LOW]** Configurable frame density
6. **[LOW]** Transcript query tool

---

## Lessons Learned

1. **Agents are expensive** - Sub-agents spawning Claude processes is slow. Use direct processing when possible.

2. **Timestamps are essential** - Never strip them. Everything should correlate by timestamp.

3. **Selective > exhaustive** - Describing 10 key frames is better than 100 random ones.

4. **Fast iteration beats slow accuracy** - Quick pattern-based correction + manual review beats slow "perfect" agent correction.

5. **Keep raw data** - Always keep original files (transcript_raw.srt) for reprocessing.
