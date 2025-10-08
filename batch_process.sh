#!/bin/bash

if [ "$#" -lt 2 ]; then
    echo "Usage: ./batch_process.sh <config.json> <input_dir> [output_dir]"
    echo ""
    echo "Example:"
    echo "  ./batch_process.sh config.json ./videos ./cleaned_videos"
    echo ""
    echo "This will process all MP4 files in ./videos using config.json"
    exit 1
fi

CONFIG_FILE="$1"
INPUT_DIR="$2"
OUTPUT_DIR="${3:-cleaned_videos}"

if [ ! -f "$CONFIG_FILE" ]; then
    echo "❌ Config file not found: $CONFIG_FILE"
    exit 1
fi

if [ ! -d "$INPUT_DIR" ]; then
    echo "❌ Input directory not found: $INPUT_DIR"
    exit 1
fi

# Create output directory
mkdir -p "$OUTPUT_DIR"

echo "🎬 Batch Processing Videos"
echo "Config: $CONFIG_FILE"
echo "Input: $INPUT_DIR"
echo "Output: $OUTPUT_DIR"
echo ""

# Count total videos
TOTAL=$(find "$INPUT_DIR" -maxdepth 1 -type f \( -iname "*.mp4" -o -iname "*.avi" -o -iname "*.mov" -o -iname "*.mkv" \) | wc -l)
CURRENT=0

if [ "$TOTAL" -eq 0 ]; then
    echo "❌ No video files found in $INPUT_DIR"
    exit 1
fi

echo "Found $TOTAL videos to process"
echo ""

# Process each video
find "$INPUT_DIR" -maxdepth 1 -type f \( -iname "*.mp4" -o -iname "*.avi" -o -iname "*.mov" -o -iname "*.mkv" \) | while read video; do
    CURRENT=$((CURRENT + 1))
    FILENAME=$(basename "$video")
    OUTPUT_FILE="$OUTPUT_DIR/clean_${FILENAME}"
    
    echo "[$CURRENT/$TOTAL] Processing: $FILENAME"
    
    python3 remove_logo_regions.py \
        -v "$video" \
        -c "$CONFIG_FILE" \
        -o "$OUTPUT_FILE"
    
    if [ $? -eq 0 ]; then
        echo "✅ Completed: $FILENAME"
    else
        echo "❌ Failed: $FILENAME"
    fi
    
    echo ""
done

echo "🎉 Batch processing complete!"
echo "Output files saved to: $OUTPUT_DIR"