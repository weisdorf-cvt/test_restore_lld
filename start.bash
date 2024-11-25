#!/bin/bash

# Array to store terminal PIDs
declare camera_process_name="lld_v0.4.1_release_network"
declare CrSDK_process_name="CrSDK_HTTPS_Server_v1.0.0"

declare -a terminal_pids
declare -a camera_pids
shutdown_flag=0
cleanup_done=0

# Log file paths
camera_log_file="logs/cameras.log"
sdk_log_file="logs/cameraSDK.log"


# Function to handle termination signals
cleanup() {
 	if [[ $cleanup_done -eq 1 ]]; then
        echo "Cleanup performed. Exiting."
        return
    fi
    echo "Caught termination signal. Shutting down..."

    terminate_processes() {
    
        local process_name=$1
  	 cleanup_done=1
    
        # List processes by name and get PIDs
        pids=$(ps -aux | grep "$process_name" | grep -v grep | awk '{print $2}' | sort)

        if [[ -n "$pids" ]]; then
            for pid in $pids; do
              
                echo '1' | sudo -S  kill -SIGINT $pid > /dev/null 2>&1
                
                if [[ "$process_name" == "$CrSDK_process_name" ]]; then
                    sleep 5 # Wait 5 seconds for CrSDK processes
                else
                    sleep 1 # Wait 1 second for other processes
                fi
                
                # Check if the process is still running
                if ps -p $pid > /dev/null; then
                
                   echo '1' | sudo -S  kill -SIGTERM $pid > /dev/null 2>&1
       
                fi
            done
            	    echo "Terminating ($process_name)"
   
        fi
    }

    # Terminate camera processes
    terminate_processes "$camera_process_name"

    # Terminate CrSDK processes
    terminate_processes "$CrSDK_process_name"

    exit 0
}

# Trap termination signals
trap cleanup SIGINT SIGTERM EXIT

# Function to start the CrSDK process
start_crsdk_process() {

 # Check if log folder exists, if not, create it
    log_folder=$(dirname "$camera_log_file")
    if [[ ! -d $log_folder ]]; then
        mkdir -p "$log_folder"
    fi

    gnome-terminal -- bash -c "
        trap 'exit' SIGINT SIGTERM

        while true; do

            # Start the cameraSDK process without sudo permissions
            #./$CrSDK_process_name

            # Start the camera process with sudo permissions
            echo '1' | sudo -S ./$CrSDK_process_name 

           
            crsdk_exit_code=\$?
            echo 'CrSDK process exited with code \$crsdk_exit_code'
            if [[ \$crsdk_exit_code -ne 1 || $shutdown_flag -eq 1 ]]; then
                break
            fi
            echo \"\$(date '+%Y-%m-%d %H:%M:%S') - CrSDK process exited with code \$crsdk_exit_code\" >> $sdk_log_file
            echo 'CrSDK process returned 1, restarting...'
            sleep 1
        done
    " &
    crsdk_terminal_pid=$!
    terminal_pids+=($crsdk_terminal_pid)
  
}

# Function to start a camera process
start_camera_process() {
    local index=$1
    
     # Check if log folder exists, if not, create it
    log_folder=$(dirname "$camera_log_file")
    if [[ ! -d $log_folder ]]; then
        mkdir -p "$log_folder"
    fi
    
    gnome-terminal -- bash -c "
        trap 'exit' SIGINT SIGTERM
        while true; do

            # Start the camera process with sudo permissions
            echo '1' | sudo -S ./$camera_process_name decklink $index 

            # Start the camera process without sudo permissions
            # ./$camera_process_name decklink $index 

            camera_exit_code=\$?
            echo 'Camera process $index exited with code \$camera_exit_code'
            if [[ $shutdown_flag -eq 1 ]]; then
                break
            fi
            # Log the crash
            echo \"\$(date '+%Y-%m-%d %H:%M:%S') - Camera process $index exited with code \$camera_exit_code\" >> $camera_log_file
            echo 'Camera process $index stopped. Restarting...'
            sleep 1
        done
    " &
    camera_terminal_pid=$!
    terminal_pids+=($camera_terminal_pid)
    camera_pids[$index]=$camera_terminal_pid
}

# Function to activate all camera processes
activate_all_camera_processes() {
    local num_cameras=$1
    
    for ((i=0; i<num_cameras; i++)); do
        start_camera_process $i
        if [ "$i" -eq 0 ]; then
            sleep 15  # Wait for 15 seconds only when i is 0
        fi
    done
}

# Function to check if gnome-terminal can be opened with the current DISPLAY
check_gnome_terminal_display() {
    local test_display=$1
    DISPLAY=$test_display gnome-terminal -- bash -c "exit" > /dev/null 2>&1
    if [[ $? -eq 0 ]]; then
        echo "$test_display"
    else
        echo ""
    fi
}

# Main function to manage the script execution
main() {
    if [[ $# -ne 1 ]]; then
        echo "Usage: $0 <num_cameras>"
        exit 1
    fi

    local num_cameras=$1

    # Check if gnome-terminal can be opened with :1
    local display_to_use=$(check_gnome_terminal_display ":1")

    if [[ -z "$display_to_use" ]]; then
        echo "DISPLAY=:1 failed. Testing DISPLAY=:0..."
        display_to_use=$(check_gnome_terminal_display ":0")

        if [[ -z "$display_to_use" ]]; then
            echo "Failed to open gnome-terminal with both DISPLAY=:1 and DISPLAY=:0. Exiting."
            exit 1
        fi
    fi

    export DISPLAY=$display_to_use
    echo "Using DISPLAY=$DISPLAY"

    # Start camera processes
    activate_all_camera_processes $num_cameras

    # Start and manage CrSDK process
    start_crsdk_process

    # Infinite loop to keep the script running
    while [[ $shutdown_flag -eq 0 ]]; do
        sleep 1
    done

    echo "Shutdown event set. Exiting the program..."

    # Cleanup will be called automatically due to trap
}

# Start the main function
main "$@"
