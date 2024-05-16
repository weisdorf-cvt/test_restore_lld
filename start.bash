#!/bin/bash

echo "--- low-level-detections ---"

# Check if the python script is running
if ! ps aux | grep -v "grep" | grep "mediamtx"; then
  # If the script is not running, run it
  gnome-terminal -- bash -c "export DBUS_SESSION_BUS_ADDRESS=$DBUS_SESSION_BUS_ADDRESS; /home/nvidia/Projects/Dodrio-local-server/LLD/mediamtx; exec bash"
  echo "mediamtx running"
fi

# Checks if the 'mediamtx' process is running and starts it if not.
if ! ps aux | grep -v "grep" | grep "app.py"; then
  # If the script is not running, run it
  gnome-terminal -- bash -c "export DBUS_SESSION_BUS_ADDRESS=$DBUS_SESSION_BUS_ADDRESS; python3 -O /home/nvidia/Projects/Dodrio-local-server/LLD/app.py; exec bash"
  echo "app.py running"
fi


