
# Checks if the 'mediamtx' process is running and starts it if not.
if ! ps aux | grep -v "grep" | grep "app.py"; then
  # If the script is not running, run it
  gnome-terminal -- python3 -O /home/nvidia/Projects/Dodrio-local-server/Dodrio-local-server/pythonic_sender/app.py
  #xterm -e "python3 /home/nvidia/Projects/YOLOv7-TRT/pj_tensorrt_det_yolov7/pythonic_sender/async_sender.py"
  echo "running"
fi

# Check if the python script is running
if ! ps aux | grep -v "grep" | grep "mediamtx"; then
  # If the script is not running, run it
  gnome-terminal -- python3 -O /home/nvidia/Projects/Dodrio-local-server/Dodrio-local-server/pythonic_sender/mediamtx
  #xterm -e "python3 /home/nvidia/Projects/YOLOv7-TRT/pj_tensorrt_det_yolov7/pythonic_sender/async_sender.py"
  echo "running"
fi


