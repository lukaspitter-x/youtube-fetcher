#!/usr/bin/env python3
"""
Video Analysis - Intent-driven analysis using frame descriptions and transcript.

Two-stage pipeline:
1. Frame description: Extract visual details from each frame (intent-aware)
2. Video analysis: Synthesize frames + transcript into intent-focused analysis

Validation features:
- Vision manifest verification (audit trail of which frames were viewed)
- Frame count validation (input vs output)
- Auto-retry for missing frames
- Quality checks for sparse descriptions
- Additional frame extraction on request
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

from transcript_utils import (
    parse_srt,
    parse_frame_timestamp,
    format_timestamp_display,
    get_transcript_at_timestamp,
    SRTBlock,
)


def validate_frame_descriptions(frame_files: list[Path], frame_data: dict) -> list[str]:
    """Validate frame descriptions completeness.

    Args:
        frame_files: List of input frame file paths
        frame_data: Parsed frame descriptions from agent

    Returns:
        List of warning messages (empty if all valid)
    """
    warnings = []

    # Check manifest exists
    validation = frame_data.get("validation", {})
    if not validation:
        warnings.append("No validation manifest in agent output")
        return warnings

    # Count check
    input_count = len(frame_files)
    output_count = len(frame_data.get("frames", []))
    received = validation.get("frames_received", 0)
    described = validation.get("frames_described", 0)

    if input_count != output_count:
        warnings.append(f"Frame count mismatch: {input_count} input, {output_count} output")

    if received != described:
        warnings.append(f"Agent received {received} but described {described}")

    # Filename check
    input_names = {f.name for f in frame_files}
    output_names = {f["filename"] for f in frame_data.get("frames", [])}
    missing = input_names - output_names
    if missing:
        warnings.append(f"Missing descriptions for: {missing}")

    # Vision audit
    viewed = set(validation.get("frames_viewed_with_vision", []))
    not_viewed = input_names - viewed
    if not_viewed:
        warnings.append(f"Frames NOT viewed with vision: {not_viewed}")

    # Skipped check
    skipped = validation.get("frames_skipped", [])
    if skipped:
        warnings.append(f"Agent skipped frames: {skipped}")

    # Quality check - sparse descriptions
    for frame in frame_data.get("frames", []):
        desc = frame.get("description", "")
        if len(desc) < 20:
            warnings.append(f"Sparse description ({len(desc)} chars): {frame.get('filename')}")

        # Check for empty visual elements
        visual = frame.get("visual_elements", {})
        if all(not v for v in visual.values()):
            warnings.append(f"No visual elements captured for {frame.get('filename')}")

    return warnings


def extract_frame_at_timestamp(video_path: Path, timestamp: int, output_dir: Path) -> Optional[Path]:
    """Extract a single frame at specific timestamp using ffmpeg.

    Args:
        video_path: Path to video file
        timestamp: Timestamp in seconds
        output_dir: Directory to save extracted frame

    Returns:
        Path to extracted frame, or None if extraction failed
    """
    mins = timestamp // 60
    secs = timestamp % 60
    output_file = output_dir / f"frame_extra_{mins:02d}m{secs:02d}s.jpg"

    result = subprocess.run([
        "ffmpeg", "-y", "-ss", str(timestamp),
        "-i", str(video_path),
        "-frames:v", "1", "-q:v", "2",
        str(output_file)
    ], capture_output=True)

    if result.returncode == 0 and output_file.exists():
        return output_file
    return None


def describe_frames_with_agent(
    frames_dir: Path,
    transcript_srt: str,
    intent: str,
    metadata: dict,
    frame_subset: Optional[list[Path]] = None,
    video_path: Optional[Path] = None,
    max_retries: int = 2
) -> dict:
    """Stage 1: Generate intent-aware frame descriptions with validation.

    Args:
        frames_dir: Path to frames directory
        transcript_srt: SRT transcript content
        intent: User's analysis intent
        metadata: Video metadata dict
        frame_subset: Optional subset of frames to analyze (for retries)
        video_path: Path to video file (for extracting additional frames)
        max_retries: Maximum retry attempts for missing frames

    Returns:
        Dict with frame descriptions (frames_descriptions.json structure)
    """
    # Get frame files to analyze
    if frame_subset:
        frame_files = sorted(frame_subset)
    else:
        frame_files = sorted(frames_dir.glob("frame_*.jpg"))

    if not frame_files:
        return {"error": "No frames found", "frames": [], "validation": {}}

    # Parse transcript for context
    srt_blocks = parse_srt(transcript_srt)

    # Build frame info with context
    frames_info = []
    for frame_path in frame_files:
        timestamp = parse_frame_timestamp(frame_path.name)
        context = get_transcript_at_timestamp(srt_blocks, timestamp, window=10)
        frames_info.append({
            "path": str(frame_path),
            "filename": frame_path.name,
            "timestamp_seconds": timestamp,
            "timestamp_formatted": format_timestamp_display(timestamp),
            "transcript_context": context
        })

    # Build prompt for frame-describer agent
    prompt = f"""## User Intent
{intent}

## Video Information
Title: {metadata.get('title', 'Unknown')}
Channel: {metadata.get('channel', 'Unknown')}
Description: {metadata.get('description', 'N/A')[:500]}

## Frames to Analyze ({len(frame_files)} total)

Analyze each frame below. Use the Read tool to view each image file.
IMPORTANT: You must use Read on ALL {len(frame_files)} frames and report them in frames_viewed_with_vision.

"""
    for f in frames_info:
        prompt += f"""### Frame: {f['filename']}
- Path: {f['path']}
- Timestamp: {f['timestamp_formatted']}
- Transcript context: "{f['transcript_context'][:200]}..."

"""

    prompt += """
Return your analysis as JSON following the exact format from your instructions.
Include the validation block with frames_received, frames_described, and frames_viewed_with_vision."""

    print(f"  Analyzing {len(frame_files)} frames...")

    result = subprocess.run(
        ["claude", "--print", "--agent", "frame-describer", "--allowedTools", "Read"],
        input=prompt,
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        print(f"Warning: Frame describer agent failed: {result.stderr}")
        return {"error": result.stderr, "frames": [], "validation": {}}

    output = result.stdout.strip()

    # Try to parse JSON from output
    try:
        # Find JSON in output (might have preamble)
        json_match = re.search(r'\{[\s\S]*\}', output)
        if json_match:
            frame_data = json.loads(json_match.group())
        else:
            frame_data = {"frames": [], "validation": {}}
    except json.JSONDecodeError as e:
        print(f"Warning: Could not parse frame descriptions: {e}")
        frame_data = {"frames": [], "raw_output": output, "validation": {}}

    # Validate frame descriptions
    warnings = validate_frame_descriptions(frame_files, frame_data)
    for w in warnings:
        print(f"  Warning: {w}")

    # AUTO-RETRY: Re-run on missing frames
    validation = frame_data.get("validation", {})
    viewed = set(validation.get("frames_viewed_with_vision", []))
    input_names = {f.name for f in frame_files}
    missing = input_names - viewed

    if missing and max_retries > 0:
        print(f"  Auto-retry: {len(missing)} frames need vision analysis...")
        missing_files = [f for f in frame_files if f.name in missing]
        retry_data = describe_frames_with_agent(
            frames_dir, transcript_srt, intent, metadata,
            frame_subset=missing_files,
            video_path=video_path,
            max_retries=max_retries - 1
        )
        # Merge results
        frame_data["frames"].extend(retry_data.get("frames", []))
        if "validation" not in frame_data:
            frame_data["validation"] = {}
        frame_data["validation"]["retried_frames"] = list(missing)

    # Handle additional frame requests from agent
    requests = validation.get("request_additional_frames", [])
    if requests and video_path and video_path.exists():
        print(f"  Extracting {len(requests)} additional frames requested by agent...")
        new_frames = []
        for req in requests:
            ts = req.get("timestamp_seconds", 0)
            reason = req.get("reason", "")
            print(f"    - {ts}s: {reason}")
            new_frame = extract_frame_at_timestamp(video_path, ts, frames_dir)
            if new_frame:
                new_frames.append(new_frame)

        if new_frames:
            # Describe newly extracted frames
            extra_data = describe_frames_with_agent(
                frames_dir, transcript_srt, intent, metadata,
                frame_subset=new_frames,
                video_path=None,  # Don't recurse further
                max_retries=0
            )
            frame_data["frames"].extend(extra_data.get("frames", []))
            if "validation" not in frame_data:
                frame_data["validation"] = {}
            frame_data["validation"]["extra_frames_added"] = [f.name for f in new_frames]

    # Add metadata
    frame_data["intent"] = intent
    frame_data["generated_at"] = datetime.utcnow().isoformat() + "Z"

    return frame_data


def parse_analyzer_output(output: str) -> dict:
    """Parse video-analyzer output, handling both JSON and plain markdown.

    Args:
        output: Raw output from video-analyzer agent

    Returns:
        Dict with 'analysis_markdown' and optional 'request_additional_frames'
    """
    output = output.strip()

    # Try to parse as JSON first
    try:
        json_match = re.search(r'\{[\s\S]*\}', output)
        if json_match:
            data = json.loads(json_match.group())
            if "analysis_markdown" in data:
                return data
    except json.JSONDecodeError:
        pass

    # Fall back to treating entire output as markdown
    return {"analysis_markdown": output, "request_additional_frames": []}


def analyze_video_with_agent(
    output_dir: Path,
    intent: str,
    regenerate_frames: bool = True
) -> tuple[str, dict]:
    """Run full analysis pipeline on a video output directory.

    Args:
        output_dir: Path to video output directory (e.g., out/250201-ytb-slug/)
        intent: User's analysis intent
        regenerate_frames: If True, regenerate frame descriptions even if they exist

    Returns:
        Tuple of (analysis_md, frames_descriptions)
    """
    output_dir = Path(output_dir)

    # Load required files
    metadata_path = output_dir / "metadata.json"
    transcript_path = output_dir / "transcript.srt"
    frames_dir = output_dir / "frames"
    frames_desc_path = output_dir / "frames_descriptions.json"
    video_path = output_dir / "video.mp4"

    if not metadata_path.exists():
        raise FileNotFoundError(f"metadata.json not found in {output_dir}")

    metadata = json.loads(metadata_path.read_text())

    transcript_srt = ""
    if transcript_path.exists():
        transcript_srt = transcript_path.read_text()
    else:
        # Try plain text
        txt_path = output_dir / "transcript.txt"
        if txt_path.exists():
            transcript_srt = txt_path.read_text()

    # Stage 1: Frame descriptions (intent-aware, so regenerate by default)
    print("Stage 1: Generating intent-aware frame descriptions...")

    if frames_dir.exists() and list(frames_dir.glob("frame_*.jpg")):
        frames_data = describe_frames_with_agent(
            frames_dir, transcript_srt, intent, metadata,
            video_path=video_path if video_path.exists() else None
        )

        # Save frame descriptions
        frames_desc_path.write_text(
            json.dumps(frames_data, indent=2, ensure_ascii=False)
        )
        print(f"  Saved: {frames_desc_path.name}")
    else:
        print("  No frames found, skipping frame analysis")
        frames_data = {"frames": [], "intent": intent, "validation": {}}

    # Stage 2: Video analysis with frame request loop
    print("Stage 2: Synthesizing video analysis...")

    max_frame_requests = 2  # Prevent infinite loops
    analysis_md = ""

    for iteration in range(max_frame_requests + 1):
        if iteration > 0:
            print(f"  Re-analyzing with additional frames (iteration {iteration + 1})...")

        # Build prompt for video-analyzer agent
        frames_json = json.dumps(frames_data.get("frames", []), indent=2)

        prompt = f"""## User Intent
{intent}

## Video Metadata
{json.dumps(metadata, indent=2)}

## Frame Descriptions
{frames_json}

## Full Transcript
{transcript_srt[:15000]}

Synthesize this information into a comprehensive analysis that addresses the user's intent.
Return as JSON with analysis_markdown and optional request_additional_frames array."""

        result = subprocess.run(
            ["claude", "--print", "--agent", "video-analyzer", "--allowedTools", "WebSearch"],
            input=prompt,
            capture_output=True,
            text=True
        )

        if result.returncode != 0:
            print(f"Warning: Video analyzer agent failed: {result.stderr}")
            analysis_md = f"# Analysis Failed\n\nError: {result.stderr}"
            break

        # Parse output
        parsed = parse_analyzer_output(result.stdout)
        analysis_md = parsed.get("analysis_markdown", result.stdout.strip())

        # Check for additional frame requests
        frame_requests = parsed.get("request_additional_frames", [])
        if not frame_requests or iteration == max_frame_requests:
            break

        # Extract and describe requested frames
        if video_path.exists():
            print(f"  Video analyzer requested {len(frame_requests)} additional frames...")
            new_frames = []
            for req in frame_requests:
                ts = req.get("timestamp_seconds", 0)
                reason = req.get("reason", "")
                print(f"    - {ts}s: {reason}")
                new_frame = extract_frame_at_timestamp(video_path, ts, frames_dir)
                if new_frame:
                    new_frames.append(new_frame)

            if new_frames:
                # Describe newly extracted frames
                extra_data = describe_frames_with_agent(
                    frames_dir, transcript_srt, intent, metadata,
                    frame_subset=new_frames,
                    video_path=None,
                    max_retries=0
                )
                frames_data["frames"].extend(extra_data.get("frames", []))

                # Update validation
                if "validation" not in frames_data:
                    frames_data["validation"] = {}
                existing_extra = frames_data["validation"].get("analyzer_requested_frames", [])
                frames_data["validation"]["analyzer_requested_frames"] = (
                    existing_extra + [f.name for f in new_frames]
                )

                # Save updated frame descriptions
                frames_desc_path.write_text(
                    json.dumps(frames_data, indent=2, ensure_ascii=False)
                )
        else:
            print("  Cannot extract frames: video.mp4 not found")
            break

    # Save analysis
    analysis_path = output_dir / "analysis.md"
    analysis_path.write_text(analysis_md)
    print(f"  Saved: {analysis_path.name}")

    return analysis_md, frames_data


def main():
    """CLI entry point for standalone analysis."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Analyze a downloaded YouTube video with intent-driven frame analysis"
    )
    parser.add_argument(
        "output_dir",
        type=Path,
        help="Path to video output directory (e.g., out/250201-ytb-my-video/)"
    )
    parser.add_argument(
        "--intent", "-i",
        type=str,
        help="Analysis intent (what you want to understand from the video)"
    )

    args = parser.parse_args()

    if not args.output_dir.exists():
        print(f"Error: Directory not found: {args.output_dir}")
        sys.exit(1)

    # Get intent interactively if not provided
    intent = args.intent
    if not intent:
        print("What would you like to analyze in this video?")
        print("Examples:")
        print("  - 'Extract key product demos and UI patterns'")
        print("  - 'Summarize the main arguments and evidence'")
        print("  - 'Identify all tools and technologies mentioned'")
        print()
        intent = input("Intent: ").strip()

        if not intent:
            print("Error: Intent is required")
            sys.exit(1)

    print(f"\nAnalyzing: {args.output_dir}")
    print(f"Intent: {intent}\n")

    analysis_md, frames_data = analyze_video_with_agent(args.output_dir, intent)

    print("\n" + "=" * 50)
    print("Analysis complete!")
    print(f"Output: {args.output_dir}")
    print("\nGenerated files:")
    print(f"  - frames_descriptions.json ({len(frames_data.get('frames', []))} frames)")
    print(f"  - analysis.md")


if __name__ == "__main__":
    main()
