# Frame Extraction Research

## Approach 1: FFmpeg Scene Detection (Recommended for Simplicity)

### Using the `select` Filter
```bash
# Extract frames where scene changes by more than 40%
ffmpeg -i video.mp4 -vf "select='gt(scene,0.4)'" -vsync vfr frame_%04d.jpg

# Lower threshold (0.1-0.2) = more frames, captures subtle changes
# Higher threshold (0.4-0.5) = fewer frames, only major scene cuts
```

### Using the `scdet` Filter (More Control)
```bash
# t=threshold (0-100, default 10), s=1 passes only scene-change frames
ffmpeg -f lavfi -i "movie=video.mp4,scdet=s=1:t=14" -vsync vfr frame_%04d.jpg
```

**Threshold Guidelines:**
| Content Type | select threshold | scdet threshold |
|--------------|------------------|-----------------|
| Lectures/slides | 0.1 - 0.2 | 5 - 10 |
| Talking head | 0.2 - 0.3 | 10 - 15 |
| Documentary | 0.3 - 0.4 | 15 - 20 |
| Action/sports | 0.4 - 0.5 | 20 - 30 |

---

## Approach 2: PySceneDetect (More Sophisticated)

```python
from scenedetect import detect, ContentDetector, AdaptiveDetector

# ContentDetector: Fixed threshold (default 27.0)
scenes = detect('video.mp4', ContentDetector(threshold=27.0))

# AdaptiveDetector: Rolling average - better for camera motion
scenes = detect('video.mp4', AdaptiveDetector())
```

**When to use which:**
- **ContentDetector**: Clean cuts, stable camera, controlled content
- **AdaptiveDetector**: Camera motion, gradual transitions, variable lighting

---

## Approach 3: Perceptual Hashing (Frame Similarity)

For detecting duplicate/near-duplicate frames even after transformations:

```python
from imagehash import phash
from PIL import Image

def frames_are_similar(frame1_path, frame2_path, threshold=5):
    hash1 = phash(Image.open(frame1_path))
    hash2 = phash(Image.open(frame2_path))
    return hash1 - hash2 < threshold  # Hamming distance
```

**Hash types:**
- **pHash** (perceptual): Best for general similarity, robust to resizing/compression
- **dHash** (difference): Faster, good for detecting motion between frames
- **aHash** (average): Simplest, prone to false positives

**Hamming distance thresholds:**
- 0-5: Nearly identical frames (skip)
- 5-10: Similar frames (likely skip)
- 10+: Meaningfully different (keep)

---

## Approach 4: Hybrid Strategy (Implemented)

A two-pass approach:

### Pass 1: Scene Detection
Extract candidate frames at scene boundaries using FFmpeg:
```bash
ffmpeg -i video.mp4 -vf "select='gt(scene,0.3)'" -vsync vfr candidates/frame_%04d.jpg
```

### Pass 2: Similarity Deduplication
Remove visually similar frames using perceptual hashing:
```python
def deduplicate_frames(frame_paths, threshold=8):
    unique_frames = []
    last_hash = None
    for path in frame_paths:
        current_hash = phash(Image.open(path))
        if last_hash is None or (current_hash - last_hash) > threshold:
            unique_frames.append(path)
            last_hash = current_hash
    return unique_frames
```

### Pass 3: Minimum Interval Guarantee
Ensure at least one frame every N seconds for context:
- Lectures: 1 frame per 30-60 seconds minimum
- Tutorials: 1 frame per 10-20 seconds minimum
- General: 1 frame per 5-10 seconds minimum

---

## Content-Type Specific Configurations

| Video Type | Scene Threshold | Hash Threshold | Min Interval | Notes |
|------------|-----------------|----------------|--------------|-------|
| Lecture/slides | 0.15 | 5 | 60s | Focus on slide changes |
| Tutorial | 0.2 | 6 | 15s | Capture UI/code changes |
| Documentary | 0.3 | 8 | 10s | Balance coverage |
| Action | 0.5 | 12 | 2s | High motion tolerance |

---

## Sources

- [FFmpeg scdet filter documentation](https://ayosec.github.io/ffmpeg-filters-docs/6.0/Filters/Video/scdet.html)
- [FFmpeg scene detection notes](https://gist.github.com/dudewheresmycode/054c8de34762091b43530af248b369e7)
- [PySceneDetect ContentDetector](https://www.scenedetect.com/docs/latest/api/detectors.html)
- [pHash library](https://www.phash.org/)
- [Frame sampling for VLMs](https://research.momentslab.com/blog-posts/frame-sampling-vlm)
