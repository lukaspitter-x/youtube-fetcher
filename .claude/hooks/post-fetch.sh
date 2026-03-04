#!/bin/bash
# Hook that runs after fetch.py completes
# Reminds to run analysis if not already done

OUTPUT_DIR="$1"

if [ ! -f "$OUTPUT_DIR/analysis.md" ]; then
    echo ""
    echo "Analysis not yet run for this video."
    echo "To analyze, run:"
    echo "  python scripts/analyze_video.py \"$OUTPUT_DIR\" --intent \"Your intent here\""
fi
