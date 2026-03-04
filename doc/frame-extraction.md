# Frame Extraction

Extracts meaningful frames from videos using a hybrid approach that balances coverage with deduplication.

Frames are timestamped to correlate with the [corrected transcript](transcript-correction.md).

## Usage

```bash
# Standalone
python scripts/extract_frames.py <video_path> [output_dir] [content_type]

# Examples
python scripts/extract_frames.py video.mp4 frames/
python scripts/extract_frames.py video.mp4 frames/ lecture
```

Automatically runs after video download when using `fetch.py`.

## Output

Frames are saved with timestamps in filenames:

```
frames/
├── frame_0001_00m00s.jpg
├── frame_0002_00m16s.jpg
├── frame_0003_01m23s.jpg
└── frame_0004_01h05m30s.jpg  (for videos over 1 hour)
```

## How It Works

### Step 1: Scene Detection

Uses FFmpeg's scene change filter to find candidate frames:

```bash
ffmpeg -i video.mp4 -vf "select='gt(scene,0.3)'" -vsync vfr frame_%04d.jpg
```

The threshold (0.3 default) determines sensitivity:
- Lower (0.1-0.2): More frames, catches subtle changes
- Higher (0.4-0.5): Fewer frames, only major cuts

### Step 2: Perceptual Hash Deduplication

Removes visually similar frames using `imagehash`:

```python
from imagehash import phash
from PIL import Image

hash1 = phash(Image.open("frame1.jpg"))
hash2 = phash(Image.open("frame2.jpg"))
difference = hash1 - hash2  # Hamming distance
```

Frames with hash difference ≤ threshold are considered duplicates:
- 0-5: Nearly identical
- 5-10: Similar
- 10+: Meaningfully different

### Step 3: Minimum Coverage Guarantee

Ensures at least one frame exists, and fills gaps if scene detection found too few frames:

- Extracts frames at regular intervals (e.g., every 10 seconds)
- Only adds interval frames if total count is below expected minimum

## Content Presets

| Preset | Scene Threshold | Hash Threshold | Min Interval |
|--------|-----------------|----------------|--------------|
| default | 0.3 | 8 | 10s |
| lecture | 0.15 | 5 | 60s |
| tutorial | 0.2 | 6 | 15s |
| documentary | 0.3 | 8 | 10s |
| action | 0.5 | 12 | 2s |

**Choosing a preset:**
- `lecture` - Slide-based content, few visual changes
- `tutorial` - Screen recordings, UI demos
- `documentary` - Mixed content, interviews + b-roll
- `action` - Fast cuts, sports, music videos

## Dependencies

```bash
pip install imagehash Pillow
```

Requires `ffmpeg` in PATH.

## Configuration

Pass a custom config dict to `extract_frames()`:

```python
from extract_frames import extract_frames

config = {
    "scene_threshold": 0.25,
    "hash_threshold": 10,
    "min_interval_seconds": 20,
}

frames = extract_frames(video_path, output_dir, config)
```
