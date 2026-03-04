#!/usr/bin/env python3
"""
Configuration for youtube-fetcher.

Centralizes all configurable values that were previously hardcoded.
"""

import os
import platform
from pathlib import Path

# Browser for cookies (can be overridden via env var)
BROWSER = os.environ.get("YTF_BROWSER", "chrome")

# Frame extraction limits
MAX_FRAMES_FAST = int(os.environ.get("YTF_MAX_FRAMES_FAST", "30"))
MAX_FRAMES_DEEP = int(os.environ.get("YTF_MAX_FRAMES_DEEP", "100"))

# Comment fetching
MAX_COMMENTS = int(os.environ.get("YTF_MAX_COMMENTS", "20"))
COMMENTS_FETCH_LIMIT = int(os.environ.get("YTF_COMMENTS_FETCH_LIMIT", "100"))

# Frame extraction intervals (seconds)
FRAME_INTERVAL_FALLBACK = int(os.environ.get("YTF_FRAME_INTERVAL", "30"))
FRAME_START_OFFSET = int(os.environ.get("YTF_FRAME_START_OFFSET", "10"))

# Transcript correction patterns file (optional external override)
CORRECTION_PATTERNS_FILE = os.environ.get("YTF_PATTERNS_FILE", None)

# Deduplication window for key timestamps (seconds)
KEY_TIMESTAMP_WINDOW = int(os.environ.get("YTF_KEY_TIMESTAMP_WINDOW", "5"))


def get_ytdlp_search_paths() -> list[Path]:
    """Get platform-specific paths to search for yt-dlp."""
    system = platform.system()
    paths = []

    if system == "Darwin":  # macOS
        # Homebrew Python installations
        for version in ["3.13", "3.12", "3.11", "3.10", "3.9"]:
            paths.append(Path.home() / f"Library/Python/{version}/bin/yt-dlp")
        # Homebrew direct
        paths.append(Path("/opt/homebrew/bin/yt-dlp"))
        paths.append(Path("/usr/local/bin/yt-dlp"))

    elif system == "Linux":
        # Common Linux locations
        paths.append(Path.home() / ".local/bin/yt-dlp")
        paths.append(Path("/usr/local/bin/yt-dlp"))
        paths.append(Path("/usr/bin/yt-dlp"))
        # pipx
        paths.append(Path.home() / ".local/pipx/venvs/yt-dlp/bin/yt-dlp")

    elif system == "Windows":
        # Common Windows locations
        paths.append(Path.home() / "AppData/Local/Programs/yt-dlp/yt-dlp.exe")
        paths.append(Path.home() / "scoop/shims/yt-dlp.exe")

    return paths
