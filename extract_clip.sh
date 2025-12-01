#!/bin/bash
# Extract a short clip from a video for testing with Amazon Nova

INPUT_VIDEO="${1:-test-video/video.mp4}"
OUTPUT_VIDEO="${2:-test-video/video-clip.mp4}"
DURATION="${3:-30}"  # Default 30 seconds
START_TIME="${4:-0}"  # Start from beginning

echo "🎬 Extracting ${DURATION} second clip from ${INPUT_VIDEO}..."
echo "📍 Starting at ${START_TIME} seconds"
echo "💾 Output: ${OUTPUT_VIDEO}"
echo ""

# Check if ffmpeg is installed
if ! command -v ffmpeg &> /dev/null; then
    echo "❌ Error: ffmpeg is not installed"
    echo ""
    echo "To install ffmpeg on macOS:"
    echo "  brew install ffmpeg"
    echo ""
    exit 1
fi

# Extract clip
ffmpeg -i "${INPUT_VIDEO}" \
    -ss "${START_TIME}" \
    -t "${DURATION}" \
    -c:v libx264 \
    -crf 23 \
    -preset medium \
    -c:a aac \
    -b:a 128k \
    -y \
    "${OUTPUT_VIDEO}" 2>&1 | grep -E "(Duration|time=|size=)" || true

echo ""

# Check if output was created
if [ -f "${OUTPUT_VIDEO}" ]; then
    OUTPUT_SIZE=$(du -h "${OUTPUT_VIDEO}" | cut -f1)
    echo "✅ Clip created successfully!"
    echo "📊 Size: ${OUTPUT_SIZE}"
    echo ""
    echo "To analyze this clip, run:"
    echo "  python3 simple_video_analyzer.py ${OUTPUT_VIDEO}"
else
    echo "❌ Failed to create clip"
    exit 1
fi

