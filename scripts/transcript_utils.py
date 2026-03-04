#!/usr/bin/env python3
"""
Transcript utilities - parsing, querying, and frame correlation.

This is the single source of truth for all transcript/SRT operations.
"""

import re
from pathlib import Path
from dataclasses import dataclass
from typing import Union

from config import KEY_TIMESTAMP_WINDOW


@dataclass
class SRTBlock:
    """A single SRT subtitle block."""
    index: int
    start_seconds: float
    end_seconds: float
    text: str


def parse_srt_timestamp(ts: str) -> float:
    """Convert SRT timestamp (HH:MM:SS,mmm) to seconds."""
    # Handle both comma and period as decimal separator
    ts = ts.replace(',', '.')
    parts = ts.split(':')
    if len(parts) == 3:
        h, m, s = parts
        return int(h) * 3600 + int(m) * 60 + float(s)
    elif len(parts) == 2:
        m, s = parts
        return int(m) * 60 + float(s)
    return float(ts)


def format_timestamp_display(seconds: Union[int, float]) -> str:
    """Format seconds as MM:SS for display in analysis."""
    seconds = int(seconds)
    minutes = seconds // 60
    secs = seconds % 60
    return f"{minutes:02d}:{secs:02d}"


def format_timestamp_filename(seconds: Union[int, float]) -> str:
    """Format seconds as HHhMMmSSs for filenames."""
    seconds = int(seconds)
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    if hours > 0:
        return f"{hours:02d}h{minutes:02d}m{secs:02d}s"
    return f"{minutes:02d}m{secs:02d}s"


def parse_frame_timestamp(filename: str) -> int:
    """Extract timestamp in seconds from frame filename.

    Args:
        filename: Frame filename like 'frame_0001_00m16s.jpg' or 'frame_0001_01h05m30s.jpg'

    Returns:
        Timestamp in seconds
    """
    # Try HHhMMmSSs format first
    match = re.search(r'(\d+)h(\d+)m(\d+)s', filename)
    if match:
        hours = int(match.group(1))
        minutes = int(match.group(2))
        seconds = int(match.group(3))
        return hours * 3600 + minutes * 60 + seconds

    # Fall back to MMmSSs format
    match = re.search(r'(\d+)m(\d+)s', filename)
    if match:
        minutes = int(match.group(1))
        seconds = int(match.group(2))
        return minutes * 60 + seconds

    return 0


# Keep old name as alias for backwards compatibility during transition
parse_timestamp = parse_srt_timestamp


def parse_srt(srt_content: str) -> list[SRTBlock]:
    """Parse SRT content into structured blocks."""
    blocks = []
    current_block = []

    for line in srt_content.split('\n'):
        line = line.strip()
        if not line:
            if current_block:
                blocks.append(current_block)
                current_block = []
        else:
            current_block.append(line)

    if current_block:
        blocks.append(current_block)

    result = []
    for block in blocks:
        if len(block) < 2:
            continue

        # First line should be index
        try:
            index = int(block[0])
        except ValueError:
            continue

        # Second line should be timestamp
        ts_match = re.match(r'(\d{2}:\d{2}:\d{2}[,\.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,\.]\d{3})', block[1])
        if not ts_match:
            continue

        start = parse_timestamp(ts_match.group(1))
        end = parse_timestamp(ts_match.group(2))

        # Rest is text
        text = ' '.join(block[2:])
        text = re.sub(r'<[^>]+>', '', text)  # Remove HTML tags

        result.append(SRTBlock(index=index, start_seconds=start, end_seconds=end, text=text))

    return result


def get_transcript_at_timestamp(blocks: list[SRTBlock], timestamp_seconds: float, window: int = 5) -> str:
    """Get transcript text around a specific timestamp."""
    relevant = []
    for block in blocks:
        # Include blocks within window seconds of timestamp
        if block.start_seconds <= timestamp_seconds + window and block.end_seconds >= timestamp_seconds - window:
            relevant.append(block.text)

    return ' '.join(relevant)


def find_visual_cues(blocks: list[SRTBlock]) -> list[dict]:
    """Find timestamps where visual content is likely being referenced."""
    cue_patterns = [
        (r'\byou can see\b', 'visual reference'),
        (r'\blook at\b', 'visual reference'),
        (r'\bcheck this out\b', 'demonstration'),
        (r'\blet me show\b', 'demonstration'),
        (r'\bhere we have\b', 'visual reference'),
        (r'\bthis is\b', 'introduction'),
        (r'\bon screen\b', 'visual reference'),
        (r'\bif you look\b', 'visual reference'),
        (r'\bwatch\b', 'demonstration'),
        (r'\bscreenshot\b', 'visual reference'),
        (r'\bopen up\b', 'action'),
        (r'\bgo to\b', 'navigation'),
        (r'\bclick\b', 'action'),
        (r'\bzoom in\b', 'visual reference'),
    ]

    cues = []
    for block in blocks:
        text_lower = block.text.lower()
        for pattern, cue_type in cue_patterns:
            if re.search(pattern, text_lower):
                cues.append({
                    'timestamp_seconds': int(block.start_seconds),
                    'type': cue_type,
                    'text': block.text[:100],
                })
                break  # One cue per block

    return cues


def find_topic_changes(blocks: list[SRTBlock], min_gap: float = 3.0) -> list[int]:
    """Find timestamps where there might be topic changes (gaps in speech)."""
    changes = []
    prev_end = 0

    for block in blocks:
        if block.start_seconds - prev_end > min_gap:
            changes.append(int(block.start_seconds))
        prev_end = block.end_seconds

    return changes


def get_key_timestamps(srt_content: str, max_frames: int = None) -> list[dict]:
    """Get key timestamps for frame extraction based on transcript analysis.

    Args:
        srt_content: SRT file content
        max_frames: Maximum frames to return (default from config)

    Returns:
        List of dicts with timestamp_seconds, type, and text
    """
    from config import MAX_FRAMES_FAST

    if max_frames is None:
        max_frames = MAX_FRAMES_FAST

    blocks = parse_srt(srt_content)

    if not blocks:
        return []

    # Find visual cues
    cues = find_visual_cues(blocks)

    # Find topic changes
    topic_changes = find_topic_changes(blocks)

    # Combine and deduplicate (within configurable window)
    all_timestamps = {}

    for cue in cues:
        ts = cue['timestamp_seconds']
        if ts not in all_timestamps:
            all_timestamps[ts] = cue

    for ts in topic_changes:
        if ts not in all_timestamps:
            all_timestamps[ts] = {'timestamp_seconds': ts, 'type': 'topic_change', 'text': ''}

    # Sort by timestamp
    sorted_ts = sorted(all_timestamps.values(), key=lambda x: x['timestamp_seconds'])

    # Deduplicate within window
    deduped = []
    last_ts = -KEY_TIMESTAMP_WINDOW * 2
    for item in sorted_ts:
        if item['timestamp_seconds'] - last_ts >= KEY_TIMESTAMP_WINDOW:
            deduped.append(item)
            last_ts = item['timestamp_seconds']

    # If too many, prioritize visual cues over topic changes
    if len(deduped) > max_frames:
        visual = [x for x in deduped if x['type'] != 'topic_change']
        other = [x for x in deduped if x['type'] == 'topic_change']
        deduped = visual[:max_frames]
        remaining = max_frames - len(deduped)
        if remaining > 0:
            deduped.extend(other[:remaining])
        deduped.sort(key=lambda x: x['timestamp_seconds'])

    return deduped


def correlate_frames_with_transcript(frames_dir: Path, srt_content: str) -> list[dict]:
    """Create frame-transcript correlation for all frames in directory."""
    blocks = parse_srt(srt_content)

    if not blocks:
        return []

    correlations = []

    # Parse frame filenames for timestamps
    for frame_path in sorted(frames_dir.glob("frame_*.jpg")):
        # Extract timestamp from filename like frame_0078_09m40s.jpg
        match = re.search(r'_(\d+)m(\d+)s\.jpg$', frame_path.name)
        if match:
            minutes, seconds = int(match.group(1)), int(match.group(2))
            timestamp = minutes * 60 + seconds

            transcript_text = get_transcript_at_timestamp(blocks, timestamp, window=5)

            correlations.append({
                'frame': frame_path.name,
                'timestamp_seconds': timestamp,
                'timestamp_display': f"{minutes:02d}:{seconds:02d}",
                'transcript': transcript_text,
            })

    return correlations


if __name__ == "__main__":
    import sys
    import json

    if len(sys.argv) < 2:
        print("Usage: python transcript_utils.py <srt_file> [--cues|--correlate <frames_dir>]")
        sys.exit(1)

    srt_path = Path(sys.argv[1])
    srt_content = srt_path.read_text()

    if len(sys.argv) > 2 and sys.argv[2] == "--cues":
        cues = get_key_timestamps(srt_content)
        print(json.dumps(cues, indent=2))
    elif len(sys.argv) > 3 and sys.argv[2] == "--correlate":
        frames_dir = Path(sys.argv[3])
        correlations = correlate_frames_with_transcript(frames_dir, srt_content)
        print(json.dumps(correlations, indent=2))
    else:
        blocks = parse_srt(srt_content)
        print(f"Parsed {len(blocks)} blocks")
        print(f"Duration: {blocks[-1].end_seconds if blocks else 0:.0f} seconds")
