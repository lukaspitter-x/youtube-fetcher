#!/usr/bin/env python3
"""
YouTube Video Fetcher - Downloads video content, metadata, transcript, and comments.

Usage:
    python scripts/fetch.py "https://www.youtube.com/watch?v=VIDEO_ID"
"""

import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path


def check_dependencies():
    """Check if required dependencies are available."""
    if not shutil.which("ffmpeg"):
        print("Warning: ffmpeg not found. Audio extraction to mp3 may fail.")
        print("Install with: brew install ffmpeg")


def is_valid_youtube_url(url: str) -> bool:
    """Check if the URL is a valid YouTube URL."""
    patterns = [
        r"^https?://(www\.)?youtube\.com/watch\?v=[\w-]+",
        r"^https?://youtu\.be/[\w-]+",
        r"^https?://(www\.)?youtube\.com/shorts/[\w-]+",
    ]
    return any(re.match(p, url) for p in patterns)


def sanitize_slug(title: str) -> str:
    """Convert title to a URL-friendly slug."""
    slug = title.lower()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"[\s_]+", "-", slug)
    slug = re.sub(r"-+", "-", slug)
    slug = slug.strip("-")
    return slug[:50]


def get_ytdlp_path() -> str:
    """Get the path to yt-dlp, preferring the SABR-enabled version."""
    # Check common Python version bin directories (newest first)
    for version in ["3.13", "3.12", "3.11", "3.10"]:
        sabr_path = Path.home() / f"Library/Python/{version}/bin/yt-dlp"
        if sabr_path.exists():
            return str(sabr_path)
    # Fall back to system PATH
    if shutil.which("yt-dlp"):
        return "yt-dlp"
    raise RuntimeError("yt-dlp not found. Install with: pip install yt-dlp")


def run_ytdlp(args: list, capture_output: bool = True) -> subprocess.CompletedProcess:
    """Run yt-dlp with the given arguments."""
    cmd = [get_ytdlp_path()] + args
    return subprocess.run(cmd, capture_output=capture_output, text=True)


def fetch_metadata(url: str) -> dict:
    """Fetch video metadata using yt-dlp."""
    print("Fetching metadata...")
    result = run_ytdlp(["--cookies-from-browser", "chrome", "--remote-components", "ejs:github", "--dump-json", url])
    if result.returncode != 0:
        print(f"Error fetching metadata: {result.stderr}")
        sys.exit(1)

    data = json.loads(result.stdout)
    return {
        "title": data.get("title"),
        "description": data.get("description"),
        "upload_date": data.get("upload_date"),
        "channel": data.get("channel"),
        "channel_id": data.get("channel_id"),
        "duration": data.get("duration"),
        "view_count": data.get("view_count"),
        "like_count": data.get("like_count"),
        "url": url,
    }


def fetch_transcript(url: str, output_dir: Path) -> bool:
    """Fetch and save video transcript, preferring manual captions."""
    print("Fetching transcript...")

    # Try manual subtitles first
    result = run_ytdlp([
        "--cookies-from-browser", "chrome",
        "--remote-components", "ejs:github",
        "--write-sub",
        "--sub-lang", "en",
        "--sub-format", "srt",
        "--skip-download",
        "-o", str(output_dir / "transcript"),
        url,
    ])

    srt_files = list(output_dir.glob("transcript*.srt"))
    vtt_files = list(output_dir.glob("transcript*.vtt"))

    # If no manual subs, try auto-generated
    if not srt_files and not vtt_files:
        print("  No manual captions, trying auto-generated...")
        result = run_ytdlp([
            "--cookies-from-browser", "chrome",
            "--remote-components", "ejs:github",
            "--write-auto-sub",
            "--sub-lang", "en",
            "--sub-format", "srt",
            "--skip-download",
            "-o", str(output_dir / "transcript"),
            url,
        ])
        srt_files = list(output_dir.glob("transcript*.srt"))
        vtt_files = list(output_dir.glob("transcript*.vtt"))

    if not srt_files and not vtt_files:
        print("  No transcript available for this video.")
        return False

    # Prefer SRT over VTT
    sub_file = srt_files[0] if srt_files else vtt_files[0]
    transcript_text = parse_srt(sub_file)

    transcript_path = output_dir / "transcript.txt"
    transcript_path.write_text(transcript_text)

    for f in output_dir.glob("transcript*.srt"):
        f.unlink()
    for f in output_dir.glob("transcript*.vtt"):
        f.unlink()

    print(f"  Saved transcript ({len(transcript_text)} chars)")
    return True


def parse_srt(srt_path: Path) -> str:
    """Parse SRT file and extract plain text without timestamps."""
    content = srt_path.read_text(encoding="utf-8", errors="ignore")
    lines = []
    seen = set()

    for line in content.split("\n"):
        line = line.strip()
        if not line:
            continue
        if re.match(r"^\d+$", line):
            continue
        if re.match(r"^\d{2}:\d{2}:\d{2}", line):
            continue
        if line.startswith("WEBVTT") or line.startswith("Kind:") or line.startswith("Language:"):
            continue

        line = re.sub(r"<[^>]+>", "", line)
        line = re.sub(r"\[.*?\]", "", line)

        if line and line not in seen:
            seen.add(line)
            lines.append(line)

    return " ".join(lines)


def fetch_comments(url: str, output_dir: Path) -> bool:
    """Fetch top 20 comments."""
    print("Fetching comments...")

    result = run_ytdlp([
        "--cookies-from-browser", "chrome",
        "--remote-components", "ejs:github",
        "--write-comments",
        "--extractor-args", "youtube:max_comments=100,all,100",
        "--skip-download",
        "--dump-json",
        url,
    ])

    if result.returncode != 0:
        print("  Comments may be disabled for this video.")
        return False

    try:
        data = json.loads(result.stdout)
        comments_data = data.get("comments", [])

        if not comments_data:
            print("  No comments available.")
            return False

        sorted_comments = sorted(
            comments_data,
            key=lambda c: c.get("like_count", 0) or 0,
            reverse=True,
        )[:20]

        comments = [
            {
                "author": c.get("author"),
                "text": c.get("text"),
                "likes": c.get("like_count", 0),
            }
            for c in sorted_comments
        ]

        comments_path = output_dir / "comments.json"
        comments_path.write_text(json.dumps(comments, indent=2, ensure_ascii=False))
        print(f"  Saved {len(comments)} comments")
        return True

    except (json.JSONDecodeError, KeyError) as e:
        print(f"  Error parsing comments: {e}")
        return False


def download_video(url: str, output_dir: Path) -> bool:
    """Download video in best quality mp4 with SABR/HLS fallback."""
    print("Downloading video...")

    # Use browser cookies for authentication, with format fallback chain
    result = run_ytdlp([
        "--cookies-from-browser", "chrome",
        "--remote-components", "ejs:github",
        "-f", "bv*+ba/b",
        "--merge-output-format", "mp4",
        "-o", str(output_dir / "video.mp4"),
        url,
    ], capture_output=False)

    video_path = output_dir / "video.mp4"
    if video_path.exists():
        size_mb = video_path.stat().st_size / (1024 * 1024)
        print(f"  Saved video ({size_mb:.1f} MB)")
        return True

    print("  Video download failed (YouTube may be rate-limiting).")
    print("  Tip: If this persists, try using browser cookies:")
    print("       yt-dlp --cookies-from-browser chrome <url>")
    return False


def download_audio(url: str, output_dir: Path) -> bool:
    """Download audio as mp3 with browser cookie authentication."""
    print("Downloading audio...")

    result = run_ytdlp([
        "--cookies-from-browser", "chrome",
        "--remote-components", "ejs:github",
        "-f", "ba/bestaudio",
        "-x",
        "--audio-format", "mp3",
        "--audio-quality", "0",
        "-o", str(output_dir / "audio.%(ext)s"),
        url,
    ], capture_output=False)

    audio_path = output_dir / "audio.mp3"
    if audio_path.exists():
        size_mb = audio_path.stat().st_size / (1024 * 1024)
        print(f"  Saved audio ({size_mb:.1f} MB)")
        return True

    print("  Audio download failed (YouTube may be rate-limiting).")
    return False


def main():
    if len(sys.argv) != 2:
        print("Usage: python fetch.py <youtube-url>")
        print('Example: python fetch.py "https://www.youtube.com/watch?v=dQw4w9WgXcQ"')
        sys.exit(1)

    url = sys.argv[1]

    if not is_valid_youtube_url(url):
        print(f"Error: Invalid YouTube URL: {url}")
        sys.exit(1)

    check_dependencies()

    metadata = fetch_metadata(url)

    date_str = datetime.now().strftime("%y%m%d")
    slug = sanitize_slug(metadata["title"])
    output_dir = Path(__file__).parent.parent / "out" / f"{date_str}-ytb-{slug}"
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"\nOutput directory: {output_dir}\n")

    metadata_path = output_dir / "metadata.json"
    metadata_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False))
    print(f"Saved metadata.json")

    fetch_transcript(url, output_dir)
    fetch_comments(url, output_dir)
    download_video(url, output_dir)
    download_audio(url, output_dir)

    print("\n" + "=" * 50)
    print("Download complete!")
    print(f"Output: {output_dir}")
    print("\nFiles:")
    for f in sorted(output_dir.iterdir()):
        size = f.stat().st_size
        if size > 1024 * 1024:
            size_str = f"{size / (1024 * 1024):.1f} MB"
        elif size > 1024:
            size_str = f"{size / 1024:.1f} KB"
        else:
            size_str = f"{size} bytes"
        print(f"  {f.name}: {size_str}")


if __name__ == "__main__":
    main()
