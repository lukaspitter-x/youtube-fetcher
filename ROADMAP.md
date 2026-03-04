# Roadmap

## Current Features

- **URL Validation** - Supports youtube.com/watch, youtu.be, and youtube.com/shorts URLs
- **Metadata Fetching** - Title, description, channel, duration, view count, like count
- **Transcript Fetching** - Downloads manual captions (preferred) or auto-generated subtitles
- **Transcript Correction** - Fast pattern-based regex fixes common misspellings
- **Comments Fetching** - Retrieves top 20 comments sorted by likes
- **Video Download** - Best quality MP4 with SABR/HLS support
- **Audio Download** - Extracted MP3 audio track
- **Frame Extraction** - Scene detection + perceptual hash deduplication, timestamps in filenames
- **Intent-Driven Video Analysis** - Two-stage pipeline combining visual frame analysis with transcript
- **Organized Output** - Files saved to `out/YYMMDD-ytb-<slug>/` structure

## Completed

- [x] Extract frames from video
- [x] Transcribe video with timestamps
- [x] Fix automatic transcription for spelling errors
- [x] Analyze frames visually together with transcription context
- [x] Create comprehensive video analysis for user interrogation

## TODO

### High Priority (from session reflection)
- [x] **Frame-transcript correlation** - Show transcript segment for each frame timestamp
- [x] **Transcript-cued frame extraction** - Only extract frames at visual cues ("you can see", "look at")
- [x] **Tiered analysis modes** - `--mode fast|standard|deep` for speed vs depth tradeoff

### Medium Priority
- [x] **Resume/incremental processing** - Don't restart if files already exist
- [ ] **Extensible correction patterns** - Load patterns from YAML config file
- [ ] **Transcript query tool** - Search transcript with timestamped results

### Lower Priority
- [ ] Batch processing - analyze multiple videos
- [ ] Custom frame extraction intervals (sparse/normal/dense)
- [ ] Export analysis to different formats (PDF, HTML)
- [ ] Chapter detection from transcript/visual cues

## Session Learnings (2025-02-01)

Key insights from analyzing a 14-minute YouTube video:

1. **Agents are slow** - Sub-agent approach (spawning Claude processes) takes minutes. Direct processing is faster.
2. **Timestamps are essential** - Never strip them. All analysis should correlate by timestamp.
3. **Selective beats exhaustive** - 10 key frames > 100 random frames
4. **Keep raw data** - Always preserve originals (transcript_raw.srt) for reprocessing

See `doc/session-reflection.md` for detailed analysis.
