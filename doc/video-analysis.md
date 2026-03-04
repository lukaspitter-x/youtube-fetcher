# Video Analysis Pipeline

Intent-driven visual and transcript analysis for downloaded YouTube videos.

## Overview

The video analysis feature uses a two-stage pipeline where both stages are informed by the user's stated intent:

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  Extracted      │     │  Stage 1:       │     │  Stage 2:       │
│  Frames +       │────▶│  Frame          │────▶│  Video          │
│  Transcript     │     │  Describer      │     │  Analyzer       │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                               │                       │
                               ▼                       ▼
                        frames_descriptions.json   analysis.md
```

## Stage 1: Frame Description

**Agent:** `frame-describer`
**Model:** Sonnet
**Tools:** Read (for viewing frame images)

### What It Does

For each extracted frame, the agent:
1. Views the frame image using the Read tool
2. Extracts visual elements prioritized by user intent:
   - Text on screen (titles, labels, code)
   - URLs and web addresses
   - UI elements (buttons, menus, forms)
   - People and what they're doing
   - Diagrams, charts, flowcharts
3. Assesses how relevant each frame is to the user's intent (High/Medium/Low)
4. Writes a concise description emphasizing intent-relevant content

### Why Sonnet?

The frame-describer uses Sonnet (not Haiku) because accurate visual analysis is critical:

| Task | Haiku | Sonnet |
|------|-------|--------|
| Read small/blurry text | Weak | Good |
| Identify UI elements | Adequate | Better |
| Read code on screen | Weak | Good |
| Extract URLs | Moderate | Good |
| Understand diagrams | Moderate | Better |

Since Stage 2 relies entirely on Stage 1's output, accuracy here is essential. A missed URL or misread text propagates to the final analysis.

### Output: frames_descriptions.json

```json
{
  "intent": "Extract key UI patterns and product demos",
  "generated_at": "2025-02-01T12:00:00Z",
  "frames": [
    {
      "filename": "frame_0001_00m16s.jpg",
      "timestamp_seconds": 16,
      "timestamp_formatted": "00:16",
      "transcript_context": "...what's being said around this time...",
      "visual_elements": {
        "text_on_screen": ["Product Demo", "v2.0"],
        "urls": ["example.com/demo"],
        "ui_elements": ["navigation bar", "search field"],
        "people": ["presenter at desk"],
        "diagrams": [],
        "other": ["laptop screen showing dashboard"]
      },
      "intent_relevance": "High",
      "description": "Presenter introduces product demo, showing dashboard UI"
    }
  ]
}
```

## Stage 2: Video Analysis

**Agent:** `video-analyzer`
**Model:** Sonnet
**Tools:** WebSearch (for context verification)

### What It Does

The agent receives:
- Video metadata (title, description, channel)
- Frame descriptions from Stage 1
- Full transcript with timestamps
- User intent

It then:
1. Correlates visual content with transcript timestamps
2. Identifies key moments relevant to the intent
3. Uses web search to verify claims or add context about products/people/technologies
4. Synthesizes everything into an intent-focused analysis

### Output: analysis.md

```markdown
# Video Analysis: [Video Title]

## Intent
[User's stated analysis goal]

## Summary
[1-2 paragraphs directly addressing the user's intent]

## Key Moments

| Timestamp | Frame | What's Happening |
|-----------|-------|------------------|
| 00:16 | frame_0001 | [Description relevant to intent] |
| 01:42 | frame_0005 | [Description relevant to intent] |

## Detailed Analysis
[Multi-paragraph synthesis addressing the intent]

## Insights
[Key takeaways and recommendations]
```

## Usage

### During Download

```bash
# With explicit intent
python scripts/fetch.py "https://youtube.com/..." --intent "Extract key product demos"

# Interactive prompt for intent
python scripts/fetch.py "https://youtube.com/..." --analyze
```

### Re-analyze Existing Video

```bash
# Analyze with new intent (regenerates both stages)
python scripts/analyze_video.py out/250201-ytb-my-video/ --intent "Summarize main arguments"

# Interactive intent prompt
python scripts/analyze_video.py out/250201-ytb-my-video/
```

## Intent Examples

Good intents are specific about what you want to learn:

| Intent | Best For |
|--------|----------|
| "Extract key product demos and UI patterns" | Product videos, tutorials |
| "Summarize the main arguments and evidence" | Essays, debates, educational |
| "Identify all tools and technologies mentioned" | Tech reviews, dev tutorials |
| "List action items and recommendations" | How-to videos, advice |
| "Extract quotes and key statements" | Interviews, talks |
| "Document the step-by-step process shown" | Tutorials, walkthroughs |

## Re-analysis Behavior

When you re-analyze with a different intent:
- **Stage 1 re-runs**: Frame descriptions are regenerated because they're intent-aware
- **Stage 2 re-runs**: New analysis based on new frame descriptions

This ensures the entire pipeline focuses on your new intent, not just the final synthesis.

## Limitations

1. **Frame count**: Videos with many scene changes produce many frames, which means many Read tool calls in Stage 1
2. **Transcript quality**: Analysis quality depends on transcript accuracy (that's why we correct transcripts first)
3. **Visual complexity**: Very fast-paced videos or those with dense technical diagrams may need multiple analysis passes
4. **Context window**: Very long videos may have transcripts truncated in Stage 2

## File Locations

```
out/YYMMDD-ytb-<slug>/
├── frames/                    # Input: extracted key frames
├── transcript.srt             # Input: corrected transcript
├── metadata.json              # Input: video metadata
├── frames_descriptions.json   # Output: Stage 1
└── analysis.md                # Output: Stage 2
```

## Agent Files

- `.claude/agents/frame-describer.md` - Stage 1 agent definition
- `.claude/agents/video-analyzer.md` - Stage 2 agent definition
