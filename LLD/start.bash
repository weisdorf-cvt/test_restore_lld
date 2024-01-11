#!/bin/bash

export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u)/bus

echo "--- low-level-detections ---"

echo "DBUS_SESSION_BUS_ADDRESS: $DBUS_SESSION_BUS_ADDRESS"

# Check if the python script is running
if ! ps aux | grep -v "grep" | grep "mediamtx"; then
  # If the script is not running, run it
  gnome-terminal -- bash -c "export DBUS_SESSION_BUS_ADDRESS=$DBUS_SESSION_BUS_ADDRESS; /home/nvidia/Projects/Dodrio-local-server/LLD/LLD/mediamtx; exec bash"
  #xterm -e "python3 /home/nvidia/Projects/YOLOv7-TRT/pj_tensorrt_det_yolov7/pythonic_sender/async_sender.py"
  echo "app.py running"
fi

# Checks if the 'mediamtx' process is running and starts it if not.
if ! ps aux | grep -v "grep" | grep "app.py"; then
  # If the script is not running, run it
  gnome-terminal -- bash -c "export DBUS_SESSION_BUS_ADDRESS=$DBUS_SESSION_BUS_ADDRESS; python3 -O /home/nvidia/Projects/Dodrio-local-server/LLD/LLD/app.py; exec bash"
  #xterm -e "python3 /home/nvidia/Projects/YOLOv7-TRT/pj_tensorrt_det_yolov7/pythonic_sender/async_sender.py"
  echo "mediamtx running"
fi


