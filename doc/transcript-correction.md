# Transcript Correction

Fast pattern-based correction of auto-generated YouTube transcript errors.

## Problem

Auto-generated transcripts often contain:
- Misspelled proper nouns (`multbook` → `Maltbook`)
- Words joined together (`onx` → `on X`)
- Phonetically incorrect terms (`cloud code` → `Claude Code`)

## Solution

Fast regex-based correction (~2 seconds) using a pattern list in `correct_transcript.py`.

**Why not AI-based correction?**
- Agent-based correction was too slow (minutes instead of seconds)
- Pattern-based is deterministic and fast
- Patterns can be extended as new errors are discovered

## Usage

```bash
# Automatically runs during fetch.py
python scripts/fetch.py "URL" --mode standard

# Standalone (re-correct existing transcript)
python scripts/correct_transcript.py out/YYMMDD-ytb-<slug>/
```

## How It Works

### Pattern List

Patterns are defined in `correct_transcript.py`:

```python
CORRECTION_PATTERNS = [
    # Tech terms
    (r'\bcloud code\b', 'Claude Code', re.IGNORECASE),
    (r'\breotion\b', 'Remotion', re.IGNORECASE),

    # Project names
    (r'\bmultbook\b', 'Maltbook', re.IGNORECASE),
    (r'\bopenclaw\b', 'OpenClaw', re.IGNORECASE),

    # Platform names
    (r' onx ', ' on X ', 0),
]
```

### Adding New Patterns

Edit `CORRECTION_PATTERNS` in `correct_transcript.py`:

```python
# Format: (regex_pattern, replacement, flags)
(r'\bmisspeled\b', 'misspelled', re.IGNORECASE),
```

### Output

- `transcript_raw.srt` - Original transcript (preserved)
- `transcript.srt` - Corrected transcript with timestamps

## Example

**Before (`transcript_raw.srt`):**
```
3
00:00:03,600 --> 00:00:08,639
research multbook onx report back what
```

**After (`transcript.srt`):**
```
3
00:00:03,600 --> 00:00:08,639
research Maltbook on X report back what
```

## Performance

| Approach | Time | Accuracy |
|----------|------|----------|
| Pattern-based (current) | ~2 seconds | Good for known patterns |
| Agent with web search (removed) | 2-5 minutes | Better for unknown terms |

The speed tradeoff is worth it - unknown terms can be added to patterns as discovered.

## Dependencies

- Python 3.9+ (for regex)
- No external dependencies
