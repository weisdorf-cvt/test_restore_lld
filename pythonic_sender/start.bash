#!/bin/bash

export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u)/bus

echo "--- low-level-detections ---"

echo "DBUS_SESSION_BUS_ADDRESS: $DBUS_SESSION_BUS_ADDRESS"

# Check if the python script is running
if ! ps aux | grep -v "grep" | grep "mediamtx"; then
  # If the script is not running, run it
  gnome-terminal -- bash -c "export DBUS_SESSION_BUS_ADDRESS=$DBUS_SESSION_BUS_ADDRESS; /home/nvidia/Projects/Dodrio-local-server/Dodrio-local-server/pythonic_sender/mediamtx; exec bash"
  #xterm -e "python3 /home/nvidia/Projects/YOLOv7-TRT/pj_tensorrt_det_yolov7/pythonic_sender/async_sender.py"
  echo "app.py running"
fi

# Checks if the 'mediamtx' process is running and starts it if not.
if ! ps aux | grep -v "grep" | grep "app.py"; then
  # If the script is not running, run it
  gnome-terminal -- bash -c "export DBUS_SESSION_BUS_ADDRESS=$DBUS_SESSION_BUS_ADDRESS; python3 -O /home/nvidia/Projects/Dodrio-local-server/Dodrio-local-server/pythonic_sender/app.py; exec bash"
  #xterm -e "python3 /home/nvidia/Projects/YOLOv7-TRT/pj_tensorrt_det_yolov7/pythonic_sender/async_sender.py"
  echo "mediamtx running"
fi



# #!/bin/bash

# export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u)/bus

# echo "--- Low Level Detections ---"
# echo "DBUS_SESSION_BUS_ADDRESS: $DBUS_SESSION_BUS_ADDRESS"

# # File to store PIDs
# pid_file="/tmp/background_processes_pids.txt"

# # Function to stop background processes
# stop_background_processes() {
#   while IFS= read -r pid; do
#     kill "$pid" 2>/dev/null
#     echo "Terminated process with PID $pid"
#   done < "$pid_file"
#   rm -f "$pid_file"
# }

# # Trap to ensure the background processes are stopped on script exit
# trap 'stop_background_processes; exit' EXIT

# # Check if the 'mediamtx' process is running and start it if not
# if ! pgrep -f "mediamtx" > /dev/null; then
#     nohup /home/nvidia/Projects/Dodrio-local-server/Dodrio-local-server/pythonic_sender/mediamtx > /dev/null 2>&1 &
#     echo "$!" >> "$pid_file"
#     echo "mediamtx running"
# fi

# # Check if the 'app.py' process is running and start it if not
# if ! pgrep -f "app.py" > /dev/null; then
#     nohup python3 -O /home/nvidia/Projects/Dodrio-local-server/Dodrio-local-server/pythonic_sender/app.py > /dev/null 2>&1 &
#     echo "$!" >> "$pid_file"
#     echo "app.py running"
# fi


# # Keep the script running (sleep to allow trapping)
# sleep infinity