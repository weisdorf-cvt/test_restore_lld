# Check if the docker container is running
sudo bash <<EOF
if ! docker container ls | grep -q dodrio-rabbit; then
  # If the container is not running, check if it exists
  if docker container ls -a | grep -q dodrio-rabbit; then
    # If the container exists, start it
    docker start dodrio-rabbit
    # Sleep for a few seconds to allow the container to initialize
    sleep 10
  else
    # If the container does not exist, run it
    sudo docker run -d --name dodrio-rabbit --ip 0.0.0.0 -p 15672:15672 -p 5672:5672 a389a296ebd2
    # Sleep for a few seconds to allow the container to initialize
    sleep 20
  fi
fi
EOF

# Check if the python script is running
if ! ps aux | grep -v "grep" | grep "async_sender.py"; then
  # If the script is not running, run it
  gnome-terminal -- python3 ./async_sender.py
  #xterm -e "python3 /home/nvidia/Projects/YOLOv7-TRT/pj_tensorrt_det_yolov7/pythonic_sender/async_sender.py"
  echo "running"
fi

# Launch the cpp output file
if pgrep -f "./main decklink 0" > /dev/null; then
  if pgrep -f "./main decklink 1" > /dev/null; then
    # If both ./main decklink 0 and ./main decklink 1 are running, launch ../build/main decklink 2
    ../build/main decklink 2
  else
    # If only ./main decklink 0 is running, launch ../build/main decklink 1
    ../build/main decklink 1
  fi
else
  # If ./main decklink 0 is not running, launch ../build/main decklink 0
  ../build/main decklink 0
fi
                                                                                


