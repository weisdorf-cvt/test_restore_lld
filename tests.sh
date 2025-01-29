#!/bin/bash

echo -e "\nStarting software testing for a low-level-detections system..."
echo -e "----------------------------------------------------------------------\n"



################################################################################################

# Global variables for the script

# Define a global variable to hold the PID
global_pid=""

################################################################################################

# Implement the functions used in the script

# Function definition at the bottom
wait_for_enter() {
  echo -e "\nPress Enter to continue..."
  read -s
}

# Function to check if a file starts with a specific prefix and output the result
check_exists() {
  local path="$1"
  local description="$2"
  
  # Check if the directory exists before running the find command
  if [ -d "$path" ]; then
    # Check if files start with the given prefix in the directory
    matching_files=$(find "$path" -maxdepth 1 -type f -name "$description*")
    
    if [ ! -z "$matching_files" ]; then
      echo -e " \033[0;32m ✓ Found files $description in $path\033[0m"  # Green checkmark (smaller)
    else
      echo -e " \033[0;31m ✘ No files $description found in $path\033[0m"  # Red cross (smaller)
    fi
  else
    # If directory does not exist, output an error
    echo -e " \033[0;31m ✘ Directory $path does not exist\033[0m"  # Red cross (smaller)
  fi
}

# Function to check if any file matching a prefix has execute permissions
check_execute_permission() {
  local dir_path="$1"
  local prefix="$2"

  # Check if the directory exists
  if [ -d "$dir_path" ]; then
    # Find matching files
    matching_files=$(find "$dir_path" -maxdepth 1 -type f -name "${prefix}*")
    if [ -z "$matching_files" ]; then
      echo -e "\033[0;31m ✘ No files matching '${prefix}*' were found in $dir_path.\033[0m"
    else
      for file in $matching_files; do
        if [ -x "$file" ]; then
          echo -e "\033[0;32m ✓ The file '$file' has execute permissions.\033[0m"
        else
          echo -e "\033[0;31m ✘ The file '$file' does NOT have execute permissions.\033[0m"
        fi
      done
    fi
  else
    echo -e "\033[0;31m ✘ The directory '$dir_path' does not exist.\033[0m"
  fi
}

# Function to check for Ethernet interface based on configuration file
check_ethernet_interface() {
  local config_file="/lld_sw_v1.0.0/lld/config/config.json"
  
  # Extract the IP address from the JSON file using grep and sed
  ip_address=$(grep -oP '"ip_address"\s*:\s*"\K[^"]+' "$config_file")
  
  if [ -n "$ip_address" ]; then
    echo -e " \033[0;32m ✓ Found IP address: $ip_address\033[0m"  # Success (green)
  else
    echo -e " \033[0;31m ✘ IP address not found in the config file\033[0m"  # Failed (red)
  fi
}

# Function to check if a kernel module is loaded
check_kernel_module() {
  local module_name="$1"

  # Use lsmod to check if the module is loaded
  if lsmod | grep -q "^${module_name}"; then
    echo -e "\033[0;32m ✓ Kernel module '${module_name}' is loaded.\033[0m"
  else
    echo -e "\033[0;31m ✗ Kernel module '${module_name}' is not loaded.\033[0m"
  fi
}

# Function to check if two Sony cameras are connected via USB
check_sony_cameras_connected() {
  local sony_id="054c:0da3" # Sony camera USB ID
  local connected_count=0   # Counter for connected cameras

  # Check the number of connected Sony cameras
  connected_count=$(lsusb | grep -c "$sony_id")

  # Output result based on the number of connected cameras
  if [ "$connected_count" -eq 2 ]; then
    echo -e "\033[0;32m ✓ Two Sony cameras are connected via USB.\033[0m"
  elif [ "$connected_count" -lt 2 ]; then
    echo -e "\033[0;31m ✗ Only $connected_count Sony camera(s) are connected. Two are required.\033[0m"
  else
    echo -e "\033[0;31m ✗ More than two Sony cameras are connected. Unexpected state.\033[0m"
  fi
}

# Function to check modem status
check_modem() {
    modem_status=$(mmcli -m 0 2>/dev/null | grep "state" | grep "connected")
    if [ -z "$modem_status" ]; then
        echo -e "\033[0;31m ✗ Modem is not connected.\033[0m"
    else
        echo -e "\033[0;32m ✓ Modem is connected.\033[0m"
    fi
}

# Function to check if the NVMe disk is mounted and has sufficient free space
check_nvme0n1p1_disk() {
  local disk_name="nvme0n1p1"
  local required_space=100 # Minimum required space in GB

  # Check if the disk nvme0n1p1 is mounted
  local mount_info
  mount_info=$(df -h | grep "$disk_name" | awk '{print $6}')

  if [ -z "$mount_info" ]; then
    echo -e "\033[0;31m ✗ Disk '$disk_name' is not mounted.\033[0m"
    return 1
  fi

  # Check available free space on the mounted disk
  local free_space
  free_space=$(df -BG | grep "$disk_name" | awk '{print $4}' | sed 's/G//')

  if [ -z "$free_space" ]; then
    echo -e "\033[0;31m ✗ Could not determine free space for '$disk_name'.\033[0m"
    return 1
  fi

  if [ "$free_space" -ge "$required_space" ]; then
    echo -e "\033[0;32m ✓ Disk '$disk_name' is mounted and has $free_space GB free space (sufficient).\033[0m"
    return 0
  else
    echo -e "\033[0;31m ✗ Disk '$disk_name' has only $free_space GB free space (insufficient).\033[0m"
    return 1
  fi
}

# Function to execute a script in the background without waiting for it to finish
execute_script_in_background() {
  local script_path="$1"
  local argument="$2"

  # Check if the script exists and is executable
  if [ ! -f "$script_path" ]; then
    echo -e "\033[0;31m ✗ Error: $script_path does not exist\033[0m"
    return 1
  elif [ ! -x "$script_path" ]; then
    echo -e "\033[0;31m ✗ Error: $script_path is not executable\033[0m"
    return 1
  fi

  # Attempt to execute the script with the provided argument in the background
  echo -e "\033[0;32m ✓ Executing $script_path with argument $argument in the background\033[0m"
  cd "$(dirname "$script_path")" && nohup bash "$(basename "$script_path")" "$argument" > /dev/null 2>&1 &
  
  # Capture the PID of the last background process
  global_pid=$!

  # Check if the process started successfully
  if kill -0 "$global_pid" > /dev/null 2>&1; then
    echo -e "\033[0;33m ➤ $script_path is running in the background with PID $global_pid\033[0m"
  else
    echo -e "\033[0;31m ✗ Failed to execute $script_path\033[0m"
    return 1
  fi
}

# Function to stop all running processes with a specific script name and argument
stop_all_script_processes() {
    local pids
    pids=$(pgrep -f "start.bash 2")  # Find all processes with the script name and argument
    
    if [ -z "$pids" ]; then
        echo -e "\033[0;31m ✗ No running processes found to stop.\033[0m"
        return 1
    fi

    echo -e "\033[0;33m ➤ Sending SIGINT (signal 2) to processes: $pids\033[0m"
    kill -2 $pids

    local timeout=20
    local start_time=$(date +%s)

    while true; do
        if ! pgrep -f "start.bash 2" > /dev/null; then
            echo -e "\033[0;32m ✓ All processes have been stopped.\033[0m"
            return 0
        fi

        if (( $(date +%s) - start_time >= timeout )); then
            echo -e "\033[0;31m ✗ SIGINT timed out. Sending SIGTERM (signal 15) to processes: $pids\033[0m"
            kill -15 $pids
            start_time=$(date +%s)
        fi

        sleep 1
    done
}

# Function to make HTTPS requests for multiple ports (8080 and 8081)
check_https_status_for_server() {
  local ports=("8080" "8081")  # Define the ports to check
  local endpoints=("/" 
    "/get_image"
    "/get_point?x=1000&y=1000&camera_index=0"
    "/get_ignore_zones"
    "/add_critical_area?x=0&y=0&w=1&h=1"
    "/get_ignore_zones_image"
    "/get_ignore_parameters"
    "/restart_ignore_zones"
    "/send_all_static_detections"
    "/unsend_all_static_detections"
    "/get_consumer_info")  # Define the endpoints
  
  # Loop through each port
  for port in "${ports[@]}"; do
    # Loop through each endpoint
    for endpoint in "${endpoints[@]}"; do
      url="https://localhost:$port$endpoint"
      
      # Send a GET request over HTTPS and check the HTTP status code
      status_code=$(curl -s -o /dev/null -w "%{http_code}" --insecure "$url")
      
      if [ "$status_code" -eq 200 ]; then
        echo -e "\033[0;32m ✓ HTTPS request to $url succeeded with status code 200\033[0m"  # Success (green)
      else
        echo -e "\033[0;31m ✘ HTTPS request to $url failed with status code $status_code\033[0m"  # Failed (red)
      fi

      sleep 1  # Add a delay between requests

    done
  done
}

# Function to check HTTPS requests for a specific set of endpoints on port 8085
check_https_status_for_camera() {
  local base_url="https://localhost:8085"
  local endpoints=(
    "/switch_to_p_mode?camera_id=0"                       "/switch_to_p_mode?camera_id=1"
    "/change_af_area_position?camera_id=0&x=0&y=0"        "/change_af_area_position?camera_id=1&x=0&y=0"
    "/switch_to_m_mode?camera_id=0"                       "/switch_to_m_mode?camera_id=1"
    "/change_brightness?camera_id=0&brightness_value=30"  "/change_brightness?camera_id=1&brightness_value=30"
    "/get_camera_brightness?camera_id=0"                  "/get_camera_brightness?camera_id=1"
    "/get_camera_mode?camera_id=0"                        "/get_camera_mode?camera_id=1"
    "/get_f_number?camera_id=0"                           "/get_f_number?camera_id=1"
    "/switch_to_af?camera_id=0"                           "/switch_to_af?camera_id=1"
    "/switch_to_mf?camera_id=0"                           "/switch_to_mf?camera_id=1"
    "/set_focus_position"                     
  )

  # Loop through each endpoint
  for endpoint in "${endpoints[@]}"; do
    url="$base_url$endpoint"
    
    # Send a GET request over HTTPS and check the HTTP status code
    status_code=$(curl -s -o /dev/null -w "%{http_code}" --insecure "$url")
    
    if [ "$status_code" -eq 200 ]; then
      echo -e "\033[0;32m ✓ HTTPS request to $url succeeded with status code 200\033[0m"  # Success (green)
    else
      echo -e "\033[0;31m ✘ HTTPS request to $url failed with status code $status_code\033[0m"  # Failed (red)
    fi

    sleep 1  # Add a delay between requests

  done
}


#!/bin/bash

# Define ANSI colors for better output formatting
GREEN="\033[0;32m"
RED="\033[0;31m"
YELLOW="\033[0;33m"
RESET="\033[0m"

# Logging functions
log_success() {
    echo -e "${GREEN} ✓ $1${RESET}"
}

log_error() {
    echo -e "${RED} ✗ $1${RESET}"
}

log_warning() {
    echo -e "${YELLOW} ➤ $1${RESET}"
}

# Global variable for storing the last background process PID
GLOBAL_PID=""

# Display script start message
echo -e "\n${YELLOW}Starting software testing for the low-level-detections system...${RESET}"
echo -e "----------------------------------------------------------------------\n"

# Function to prompt the user to press Enter before proceeding
wait_for_enter() {
    echo -e "\nPress Enter to continue..."
    read -s
}

# Check if files matching a prefix exist in a given directory
check_exists() {
    local path="$1"
    local description="$2"

    if [[ ! -d "$path" ]]; then
        log_error "Directory $path does not exist"
        return 1
    fi

    local matching_files
    matching_files=$(find "$path" -maxdepth 1 -type f -name "${description}*")

    if [[ -n "$matching_files" ]]; then
        log_success "Found files $description in $path"
    else
        log_error "No files $description found in $path"
    fi
}

# Check if any file matching a prefix has execute permissions
check_execute_permission() {
    local dir_path="$1"
    local prefix="$2"

    if [[ ! -d "$dir_path" ]]; then
        log_error "Directory '$dir_path' does not exist"
        return 1
    fi

    local matching_files
    matching_files=$(find "$dir_path" -maxdepth 1 -type f -name "${prefix}*")

    if [[ -z "$matching_files" ]]; then
        log_error "No files matching '${prefix}*' found in $dir_path"
        return 1
    fi

    for file in $matching_files; do
        if [[ -x "$file" ]]; then
            log_success "The file '$file' has execute permissions."
        else
            log_error "The file '$file' does NOT have execute permissions."
        fi
    done
}

# Check if an Ethernet interface is configured in a JSON file
check_ethernet_interface() {
    local config_file="/lld_sw_v1.0.0/lld/config/config.json"
    local ip_address

    ip_address=$(grep -oP '"ip_address"\s*:\s*"\K[^"]+' "$config_file")

    if [[ -n "$ip_address" ]]; then
        log_success "Found IP address: $ip_address"
    else
        log_error "IP address not found in the config file"
    fi
}

# Check if a kernel module is loaded
check_kernel_module() {
    local module_name="$1"

    if lsmod | grep -q "^${module_name}"; then
        log_success "Kernel module '${module_name}' is loaded."
    else
        log_error "Kernel module '${module_name}' is not loaded."
    fi
}

# Check if two Sony cameras are connected via USB
check_sony_cameras_connected() {
    local sony_id="054c:0da3"
    local connected_count

    connected_count=$(lsusb | grep -c "$sony_id")

    case $connected_count in
        2) log_success "Two Sony cameras are connected via USB." ;;
        1) log_error "Only 1 Sony camera is connected. Two are required." ;;
        0) log_error "No Sony cameras are connected." ;;
        *) log_error "Unexpected number of Sony cameras detected: $connected_count" ;;
    esac
}

# Check modem connection status
check_modem() {
    if mmcli -m 0 2>/dev/null | grep -q "state.*connected"; then
        log_success "Modem is connected."
    else
        log_error "Modem is not connected."
    fi
}

# Check if the NVMe disk is mounted and has enough free space
check_nvme0n1p1_disk() {
    local disk_name="nvme0n1p1"
    local required_space=100

    local mount_info
    mount_info=$(df -h | grep "$disk_name" | awk '{print $6}')

    if [[ -z "$mount_info" ]]; then
        log_error "Disk '$disk_name' is not mounted."
        return 1
    fi

    local free_space
    free_space=$(df -BG | grep "$disk_name" | awk '{print $4}' | sed 's/G//')

    if [[ -z "$free_space" ]]; then
        log_error "Could not determine free space for '$disk_name'."
        return 1
    fi

    if [[ "$free_space" -ge "$required_space" ]]; then
        log_success "Disk '$disk_name' is mounted and has $free_space GB free space (sufficient)."
    else
        log_error "Disk '$disk_name' has only $free_space GB free space (insufficient)."
    fi
}

# Execute a script in the background
execute_script_in_background() {
    local script_path="$1"
    local argument="$2"

    if [[ ! -f "$script_path" ]]; then
        log_error "$script_path does not exist."
        return 1
    elif [[ ! -x "$script_path" ]]; then
        log_error "$script_path is not executable."
        return 1
    fi

    log_success "Executing $script_path with argument $argument in the background."
    cd "$(dirname "$script_path")" && nohup bash "$(basename "$script_path")" "$argument" > /dev/null 2>&1 &

    GLOBAL_PID=$!

    if kill -0 "$GLOBAL_PID" > /dev/null 2>&1; then
        log_warning "$script_path is running in the background with PID $GLOBAL_PID."
    else
        log_error "Failed to execute $script_path."
        return 1
    fi
}

# Stop all running processes with a specific script name and argument
stop_all_script_processes() {
    local pids
    pids=$(pgrep -f "start.bash 2")

    if [[ -z "$pids" ]]; then
        log_error "No running processes found to stop."
        return 1
    fi

    log_warning "Sending SIGINT (signal 2) to processes: $pids"
    kill -2 $pids

    local timeout=20
    local start_time=$(date +%s)

    while true; do
        if ! pgrep -f "start.bash 2" > /dev/null; then
            log_success "All processes have been stopped."
            return 0
        fi

        if (( $(date +%s) - start_time >= timeout )); then
            log_error "SIGINT timed out. Sending SIGTERM (signal 15) to processes: $pids"
            kill -15 $pids
            return 1
        fi

        sleep 1
    done
}


#########################################################################################################

echo -e "\n1. Checking the integrity of directories and files..."

# Check for files starting with lld_v in /lld directory
check_exists "/lld_sw_v1.0.0/lld" "lld_v"

# Check for files starting with CrSDK-HTTPS-Server in /lld directory
check_exists "/lld_sw_v1.0.0/lld" "CrSDK_HTTPS_Server_v"

# 1. Check files in /lld/pipelines (only if the directory exists)
check_exists "/lld_sw_v1.0.0/lld/pipelines" "decklink_pipeline_config.txt"
check_exists "/lld_sw_v1.0.0/lld/pipelines" "tcp_gstreamer_pipeline.txt"
check_exists "/lld_sw_v1.0.0/lld/pipelines" "rtmp_gstreamer_pipeline.txt"
check_exists "/lld_sw_v1.0.0/lld/pipelines" "udp_gstreamer_pipeline.txt"

# 2. Check files in /lld/certificate_files
check_exists "/lld_sw_v1.0.0/lld/certificate_files" "client.crt"
check_exists "/lld_sw_v1.0.0/lld/certificate_files" "jeston-server-embedded.crt"
check_exists "/lld_sw_v1.0.0/lld/certificate_files" "jeston-server-embedded.key"

# 3. Check specific files with versions (only check the base name)
check_exists "/lld_sw_v1.0.0/lld" "libCr_Core.so"
check_exists "/lld_sw_v1.0.0/lld" "libmonitor_protocol_pf.so"
check_exists "/lld_sw_v1.0.0/lld" "libmonitor_protocol.so"

# 4. Check files in /lld/mediamtx_files
check_exists "/lld_sw_v1.0.0/lld/mediamtx_files" "mediamtx"
check_exists "/lld_sw_v1.0.0/lld/mediamtx_files" "mediamtx.yml"

# 6. Check files in /lld/resource/model
check_exists "/lld_sw_v1.0.0/lld/resource/model" "label_coco.txt"
check_exists "/lld_sw_v1.0.0/lld/resource/model" "yolov7-tiny_shimmy_4K_fp16.trt"

# 7. Check if config.json file exists
check_exists "/lld_sw_v1.0.0/lld/config" "config.json"

# 8. Check if rabbitmq-image.tar.gz file exists
check_exists "/lld_sw_v1.0.0/deps_installs" "rabbitmq-image.tar.xz"

# 9. Check if start.bash file exists
check_exists "/lld_sw_v1.0.0/lld" "start.bash"

# 10. Check if Camera-settings.DAT file exists
check_exists "/lld_sw_v1.0.0/lld" "Camera-settings.DAT"

# 11. Check if setup_cleanup_service.sh file exists
check_exists "/lld_sw_v1.0.0/lld" "setup_cleanup_service.sh"

# 12. Check if cleanup_directory.sh file exists
check_exists "/lld_sw_v1.0.0/lld" "cleanup_directory.sh"

# 13. Check if setup_nvme_mount.sh file exists
check_exists "/lld_sw_v1.0.0/lld" "setup_nvme_mount.sh"

# 14. Check files in /lld/CrAdapter (only if the CrAdapter directory exists)
check_exists "/lld_sw_v1.0.0/lld/CrAdapter" "libCr_PTP_IP.so"
check_exists "/lld_sw_v1.0.0/lld/CrAdapter" "libCr_PTP_USB.so"
check_exists "/lld_sw_v1.0.0/lld/CrAdapter" "libssh2.so"
check_exists "/lld_sw_v1.0.0/lld/CrAdapter" "libusb-1.0.so"

#########################################################################################################

# Checking whether files have executable permissions
wait_for_enter
echo -e "\n2. Checking whether files have executable permissions..."
check_execute_permission "/lld_sw_v1.0.0/lld" "lld_v"
check_execute_permission "/lld_sw_v1.0.0/lld" "CrSDK_HTTPS_Server_v"

#########################################################################################################

# Check for kernel module availability
wait_for_enter
echo -e "\n3. Checking kernel module availability..."
check_kernel_module "blackmagic_io"

#########################################################################################################

# Check for NVMe disk space availability
wait_for_enter
echo -e "\n4. Checking NVMe disk status..."
check_nvme0n1p1_disk

#########################################################################################################

# Check for connected Sony cameras
echo -e "\n5. Checking for connected Sony cameras..."

# Prompt the user to decide if the test should be executed
echo -e " Is this a check for system readiness? (yes/no):"
read -r user_response

# Convert response to lowercase to handle "Yes/yes/YES"
user_response=$(echo "$user_response" | tr '[:upper:]' '[:lower:]')

if [ "$user_response" == "yes" ]; then
  echo -e "\nChecking for connected Sony cameras:"
  check_sony_cameras_connected
else
  echo -e "\033[0;33mSkipping the Sony camera connection check.\033[0m"
fi

#########################################################################################################

# Check for the Ethernet interface based on the configuration file
wait_for_enter
echo -e "\n6. Checking the local IP address..."
check_ethernet_interface

#########################################################################################################

# Check for modem connection status
wait_for_enter
echo -e "\n7. Checking the modem connection..."
check_modem

#########################################################################################################

# Execute start.bash with the argument 2 in a new shell in the background
wait_for_enter
echo -e "\n8. Checking the starting the low-level-detections system with start.bash script..."
execute_script_in_background "/lld_sw_v1.0.0/lld/start.bash" 2

# Wait for 15 seconds before making the HTTPS requests
echo -e "\033[0;32m ✓ Waiting for 40 seconds before checking HTTPS status...\033[0m"
sleep 40

#########################################################################################################

# Check HTTPS status for multiple ports (8080, 8081) and endpoints (/, /get_image)
wait_for_enter
echo -e "\n9. Checking HTTPS status for multiple ports 8080, 8081 (low-level-detections)..."
check_https_status_for_server

#########################################################################################################

# Check HTTPS status for the specified endpoints on port 8085
wait_for_enter
echo -e "\n10. Checking HTTPS status for specific endpoints on port 8085 (CrSDK_HTTPS_Server file)..."
check_https_status_for_camera

#########################################################################################################

# Stop the background process if it is still running
echo -e "\n11. Stopping the background process if it is still running..."

# Check if the background process is still running
if pgrep -f "start.bash 2" > /dev/null; then
  stop_all_script_processes
else
  echo -e "\033[0;33mNo background process found to stop.\033[0m"
fi

#########################################################################################################

echo -e "\nAll software tests for the low-level-detections system have been completed successfully.\n"

#########################################################################################################

