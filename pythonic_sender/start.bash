
# Check if the python script is running
if ! ps aux | grep -v "grep" | grep "app.py"; then
  # If the script is not running, run it
  gnome-terminal -- python3 -O ./app.py
  #xterm -e "python3 /home/nvidia/Projects/YOLOv7-TRT/pj_tensorrt_det_yolov7/pythonic_sender/async_sender.py"
  echo "running"
fi


