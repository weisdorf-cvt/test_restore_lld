#!/bin/bash

# Configuration
TARGET_DIR="/ssd/raw_images"  # Replace with the path to your directory
MAX_SIZE_MB=50000                     # Maximum allowed size in MB

# Calculate current directory size in MB
CURRENT_SIZE=$(du -sm "$TARGET_DIR" | awk '{print $1}')

# Check if the directory exceeds the maximum size
if (( CURRENT_SIZE > MAX_SIZE_MB )); then
    echo "Directory size ($CURRENT_SIZE MB) exceeds the maximum allowed size ($MAX_SIZE_MB MB). Cleaning up old files..."

    # Find and delete the oldest files until the size is within the limit
    find "$TARGET_DIR" -type f -printf '%T+ %p\n' | sort | while read -r line; do
        FILE=$(echo "$line" | awk '{print $2}')
        rm -f "$FILE"
        CURRENT_SIZE=$(du -sm "$TARGET_DIR" | awk '{print $1}')
        if (( CURRENT_SIZE <= MAX_SIZE_MB )); then
            echo "Directory size is now within the limit ($CURRENT_SIZE MB)."
            break
        fi
    done
else
    echo "Directory size ($CURRENT_SIZE MB) is within the limit ($MAX_SIZE_MB MB). No action needed."
fi
