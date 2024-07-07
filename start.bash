#!/bin/bash

echo "--- low-level-detections ---"

# Define the script path relative to the script location
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_SCRIPT="$SCRIPT_DIR/app.py"
MEDIAMTX="$SCRIPT_DIR/mediamtx"

# Checks if the 'mediamtx' process is running and starts it if not.
if ! ps aux | grep -v "grep" | grep "mediamtx"; then
  # If the mediamtx is not running, run it
  gnome-terminal -- bash -c "$MEDIAMTX; exec bash"
  echo "mediamtx running"
fi

# Check if the python script is running
if ! pgrep -f "python3 -O $APP_SCRIPT" > /dev/null; then
  # If the app.py is not running, run it
  gnome-terminal -- bash -c "python3 -O \"$APP_SCRIPT\" 2; exec bash"
  echo "app.py running"
else
  echo "app.py is already running"
fi




