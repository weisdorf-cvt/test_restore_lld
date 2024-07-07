#!/bin/bash

echo "--- low-level-detections ---"

# # Checks if the 'mediamtx' process is running and starts it if not.
# if ! ps aux | grep -v "grep" | grep "mediamtx"; then
#   # If the mediamtx is not running, run it
#   gnome-terminal -- bash -c "export DBUS_SESSION_BUS_ADDRESS=$DBUS_SESSION_BUS_ADDRESS; /home/nvidia/Projects/Dodrio-local-server/LLD/mediamtx; exec bash"
#   #gnome-terminal -- bash -c "export DBUS_SESSION_BUS_ADDRESS=$DBUS_SESSION_BUS_ADDRESS; /lld_sw_v1.0.0/lld/mediamtx; exec bash"
#   echo "mediamtx running"
# fi

# Check if the python script is running
if ! ps aux | grep -v "grep" | grep "app.py"; then
  # If the app.py is not running, run it
  gnome-terminal -- bash -c "python3 -O /home/nvidia/Projects/LLD-Supervisor/app.py 2; exec bash"
  # gnome-terminal -- bash -c "export DBUS_SESSION_BUS_ADDRESS=$DBUS_SESSION_BUS_ADDRESS; python3 -O /lld_sw_v1.0.0/lld/app.py 2; exec bash"
  echo "app.py running"
fi

