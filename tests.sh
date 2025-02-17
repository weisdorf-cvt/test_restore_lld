#!/bin/bash

echo -e "\nStarting software testing for a low-level-detections system..."
echo -e "----------------------------------------------------------------------\n"



################################################################################################

# Global variables for the script

# Define a global variable to hold the PID
global_pid=""

################################################################################################

# Ask for tester's name
echo -e "\nPlease enter your name:"
read -r tester_name

# Get current date and time
current_datetime=$(date "+%Y-%m-%d %H:%M:%S")

# Output file paths
output_html="/tmp/test_results.html"
output_pdf="test_results.pdf"

# Start HTML file
echo "<html><head><meta charset='UTF-8'><title>Test Results</title></head><body>" > "$output_html"
echo "<h1>Test Results</h1>" >> "$output_html"
echo "<p><strong>Tester:</strong> $tester_name</p>" >> "$output_html"
echo "<p><strong>Date and Time:</strong> $current_datetime</p><hr>" >> "$output_html"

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
      echo "<p style='color:green;'>&#x2713; $description exists in $path</p>" >> "$output_html"
    else
      echo -e " \033[0;31m ✘ No files $description found in $path\033[0m"  # Red cross (smaller)
      echo "<p style='color:red;'>&#x2717; Error: $description does not exist in $path</p>" >> "$output_html"
    fi
  else
    # If directory does not exist, output an error
    echo -e " \033[0;31m ✘ Directory $path does not exist\033[0m"  # Red cross (smaller)
    echo "<p style='color:red;'>&#x2717; Error: Directory $path does not exist</p>" >> "$output_html"
  fi
}

# Function to check if any file matching a prefix has execute permissions
check_execute_permission() {
  local dir_path="$1"
  local prefix="$2"

  if [ -d "$dir_path" ]; then
    matching_files=$(find "$dir_path" -maxdepth 1 -type f -name "${prefix}*")
    if [ -z "$matching_files" ]; then
      echo -e "\033[0;31m ✘ No files matching '${prefix}*' were found in $dir_path.\033[0m"
      echo "<p style='color:red;'>&#x2717; Error: No files matching '${prefix}*' in $dir_path</p>" >> "$output_html"
    else
      for file in $matching_files; do
        if [ -x "$file" ]; then
          echo -e "\033[0;32m ✓ The file '$file' has execute permissions.\033[0m"
          echo "<p style='color:green;'>&#x2713; $file has execute permissions</p>" >> "$output_html"
        else
          echo -e "\033[0;31m ✘ The file '$file' does NOT have execute permissions.\033[0m"
          echo "<p style='color:red;'>&#x2717; Error: $file does NOT have execute permissions</p>" >> "$output_html"
        fi
      done
    fi
  else
    echo -e "\033[0;31m ✘ The directory '$dir_path' does not exist.\033[0m"
    echo "<p style='color:red;'>&#x2717; Error: Directory '$dir_path' does not exist</p>" >> "$output_html"
  fi
}

# Function to check for Ethernet interface based on configuration file
check_ethernet_interface() {
  local config_file="/lld_sw_v1.0.0/lld/config/config.json"
  ip_address=$(grep -oP '"ip_address"\s*:\s*"\K[^"]+' "$config_file")

  if [ -n "$ip_address" ]; then
    echo -e " \033[0;32m ✓ Found IP address: $ip_address\033[0m"
    echo "<p style='color:green;'>&#x2713; Found IP address: $ip_address</p>" >> "$output_html"
  else
    echo -e " \033[0;31m ✘ IP address not found in the config file\033[0m"
    echo "<p style='color:red;'>&#x2717; Error: IP address not found in the config file</p>" >> "$output_html"
  fi
}

# Function to check if a kernel module is loaded
check_kernel_module() {
  local module_name="$1"
  if lsmod | grep -q "^${module_name}"; then
    echo -e "\033[0;32m ✓ Kernel module '${module_name}' is loaded.\033[0m"
    echo "<p style='color:green;'>&#x2713; Kernel module '${module_name}' is loaded</p>" >> "$output_html"
  else
    echo -e "\033[0;31m ✗ Kernel module '${module_name}' is not loaded.\033[0m"
    echo "<p style='color:red;'>&#x2717; Error: Kernel module '${module_name}' is not loaded</p>" >> "$output_html"
  fi
}

# Function to check if two Sony cameras are connected via USB
check_sony_cameras_connected() {
  local sony_id="054c:0da3"
  local connected_count=0
  connected_count=$(lsusb | grep -c "$sony_id")

  if [ "$connected_count" -eq 2 ]; then
    echo -e "\033[0;32m ✓ Two Sony cameras are connected via USB.\033[0m"
    echo "<p style='color:green;'>&#x2713; Two Sony cameras are connected via USB</p>" >> "$output_html"
  elif [ "$connected_count" -lt 2 ]; then
    echo -e "\033[0;31m ✗ Only $connected_count Sony camera(s) are connected. Two are required.\033[0m"
    echo "<p style='color:red;'>&#x2717; Error: Only $connected_count Sony camera(s) are connected</p>" >> "$output_html"
  else
    echo -e "\033[0;31m ✗ More than two Sony cameras are connected. Unexpected state.\033[0m"
    echo "<p style='color:red;'>&#x2717; Error: More than two Sony cameras are connected</p>" >> "$output_html"
  fi
}

# Function to check modem status
check_modem() {
  modem_status=$(mmcli -m 0 2>/dev/null | grep "state" | grep "connected")
  if [ -z "$modem_status" ]; then
    echo -e "\033[0;31m ✗ Modem is not connected.\033[0m"
    echo "<p style='color:red;'>&#x2717; Error: Modem is not connected</p>" >> "$output_html"
  else
    echo -e "\033[0;32m ✓ Modem is connected.\033[0m"
    echo "<p style='color:green;'>&#x2713; Modem is connected</p>" >> "$output_html"
  fi
}

# Function to check if the NVMe disk is mounted and has sufficient free space
check_nvme0n1p1_disk() {
  local disk_name="nvme0n1p1"
  local required_space=100 # Minimum required space in GB

  echo "<h2>Checking NVMe Disk Space</h2>" >> "$output_html"

  # Check if the disk nvme0n1p1 is mounted
  local mount_info
  mount_info=$(df -h | grep "$disk_name" | awk '{print $6}')

  if [ -z "$mount_info" ]; then
    echo -e "\033[0;31m ✗ Disk '$disk_name' is not mounted.\033[0m"
    echo "<p style='color:red;'>&#x2717; Error: Disk '$disk_name' is not mounted</p>" >> "$output_html"
    return 1
  fi

  # Check available free space on the mounted disk
  local free_space
  free_space=$(df -BG | grep "$disk_name" | awk '{print $4}' | sed 's/G//')

  if [ -z "$free_space" ]; then
    echo -e "\033[0;31m ✗ Could not determine free space for '$disk_name'.\033[0m"
    echo "<p style='color:red;'>&#x2717; Error: Could not determine free space for '$disk_name'</p>" >> "$output_html"
    return 1
  fi

  if [ "$free_space" -ge "$required_space" ]; then
    echo -e "\033[0;32m ✓ Disk '$disk_name' is mounted and has $free_space GB free space (sufficient).\033[0m"
    echo "<p style='color:green;'>&#x2713; Disk '$disk_name' has $free_space GB free space (sufficient)</p>" >> "$output_html"
    return 0
  else
    echo -e "\033[0;31m ✗ Disk '$disk_name' has only $free_space GB free space (insufficient).\033[0m"
    echo "<p style='color:red;'>&#x2717; Error: Disk '$disk_name' has only $free_space GB free space (insufficient)</p>" >> "$output_html"
    return 1
  fi
}

# Function to execute a script in the background without waiting for it to finish
execute_script_in_background() {
  local script_path="$1"
  local argument="$2"

  echo "<h2>Executing Script in Background</h2>" >> "$output_html"

  # Check if the script exists and is executable
  if [ ! -f "$script_path" ]; then
    echo -e "\033[0;31m ✗ Error: $script_path does not exist\033[0m"
    echo "<p style='color:red;'>&#x2717; Error: Error: $script_path does not exist</p>" >> "$output_html"
    return 1
  elif [ ! -x "$script_path" ]; then
    echo -e "\033[0;31m ✗ Error: $script_path is not executable\033[0m"
    echo "<p style='color:red;'>&#x2717; Error: Error: $script_path is not executable</p>" >> "$output_html"
    return 1
  fi

  # Attempt to execute the script with the provided argument in the background
  echo -e "\033[0;32m ✓ Executing $script_path with argument $argument in the background\033[0m"
  echo "<p style='color:green;'>&#x2713; Executing $script_path with argument $argument in the background</p>" >> "$output_html"

  cd "$(dirname "$script_path")" && nohup bash "$(basename "$script_path")" "$argument" > /dev/null 2>&1 &
  global_pid=$!

  # Check if the process started successfully
  if kill -0 "$global_pid" > /dev/null 2>&1; then
    echo -e "\033[0;33m ➤ $script_path is running in the background with PID $global_pid\033[0m"
    echo "<p style='color:orange;'>➤ $script_path is running with PID $global_pid</p>" >> "$output_html"
  else
    echo -e "\033[0;31m ✗ Failed to execute $script_path\033[0m"
    echo "<p style='color:red;'>&#x2717; Error: Failed to execute $script_path</p>" >> "$output_html"
    return 1
  fi
}

# Function to stop all running processes with a specific script name and argument
stop_all_script_processes() {
  echo "<h2>Stopping Background Processes</h2>" >> "$output_html"

  local pids
  pids=$(pgrep -f "start.bash 2") 

  if [ -z "$pids" ]; then
    echo -e "\033[0;31m ✗ No running processes found to stop.\033[0m"
    echo "<p style='color:red;'>&#x2717; Error: No running processes found to stop</p>" >> "$output_html"
    return 1
  fi

  echo -e "\033[0;33m ➤ Sending SIGINT to processes: $pids\033[0m"
  echo "<p style='color:orange;'>➤ Sending SIGINT to processes: $pids</p>" >> "$output_html"
  kill -2 $pids
}

# Function to make HTTPS requests for multiple ports (8080 and 8081)
check_https_status_for_server() {
  echo "<h2>Checking HTTPS Status for Server</h2>" >> "$output_html"

  local ports=("8080" "8081")  
  local endpoints=(
    "/" 
    "/check_status"
    "/get_version"
    "/get_image"
    "/get_point?x=1000&y=1000&camera_index=0"
    "/get_ignore_zones"
    "/add_critical_area?x=0&y=0&w=1&h=1"
    "/get_ignore_zones_image"
    "/get_ignore_parameters"
    "/restart_ignore_zones"
    "/send_all_static_detections"
    "/unsend_all_static_detections"
    "/get_consumer_info"
    )  # Define the endpoints
  
  for port in "${ports[@]}"; do
    for endpoint in "${endpoints[@]}"; do
      url="https://localhost:$port$endpoint"
      status_code=$(curl -s -o /dev/null -w "%{http_code}" --insecure "$url")

      if [ "$status_code" -eq 200 ]; then
        echo -e "\033[0;32m ✓ HTTPS request to $url succeeded with status code 200\033[0m"
        echo "<p style='color:green;'>&#x2713; HTTPS request to $url succeeded (200)</p>" >> "$output_html"
      else
        echo -e "\033[0;31m ✗ HTTPS request to $url failed with status code $status_code\033[0m"
        echo "<p style='color:red;'>&#x2717; Error: HTTPS request to $url failed with status code  ($status_code)</p>" >> "$output_html"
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
      echo "<p style='color:green;'>&#x2713; HTTPS request to $url succeeded with status code 200</p>" >> "$output_html"
    else
      echo -e "\033[0;31m ✘ HTTPS request to $url failed with status code $status_code\033[0m"  # Failed (red)
      echo "<p style='color:red;'>&#x2717; Error: HTTPS request to $url failed with status code ($status_code)</p>" >> "$output_html"
    fi

    sleep 1  # Add a delay between requests

  done
}


#########################################################################################################

echo -e "\n1. Checking the integrity of directories and files..."
echo "<h2>1. Checking the integrity of directories and files...</h2>" >> "$output_html"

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
echo "<h2>2. Checking whether files have executable permissions...</h2>" >> "$output_html"
check_execute_permission "/lld_sw_v1.0.0/lld" "lld_v"
check_execute_permission "/lld_sw_v1.0.0/lld" "CrSDK_HTTPS_Server_v"

#########################################################################################################

# Check for kernel module availability
wait_for_enter
echo -e "\n3. Checking kernel module availability..."
echo "<h2>3. Checking kernel module availability...</h2>" >> "$output_html"
check_kernel_module "blackmagic_io"

#########################################################################################################

# Check for NVMe disk space availability
wait_for_enter
echo -e "\n4. Checking NVMe disk status..."
echo "<h2>4. Checking NVMe disk status...</h2>" >> "$output_html"
check_nvme0n1p1_disk

#########################################################################################################

# Check for connected Sony cameras
echo -e "\n5. Checking for connected Sony cameras..."
echo "<h2>5. Checking for connected Sony cameras...</h2>" >> "$output_html"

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
echo "<h2>6. Checking the local IP address...</h2>" >> "$output_html"

check_ethernet_interface

#########################################################################################################

# Check for modem connection status
wait_for_enter
echo -e "\n7. Checking the modem connection..."
echo "<h2>7. Checking the modem connection...</h2>" >> "$output_html"

check_modem

#########################################################################################################

# Execute start.bash with the argument 2 in a new shell in the background
wait_for_enter
echo -e "\n8. Checking the starting the low-level-detections system with start.bash script..."
echo "<h2>8. Checking the starting the low-level-detections system with start.bash script...</h2>" >> "$output_html"

execute_script_in_background "/lld_sw_v1.0.0/lld/start.bash" 2

# Wait for 15 seconds before making the HTTPS requests
echo -e "\033[0;32m ✓ Waiting for 60 seconds before checking HTTPS status...\033[0m"
sleep 60

#########################################################################################################

# Check HTTPS status for multiple ports (8080, 8081) and endpoints (/, /get_image)
wait_for_enter
echo -e "\n9. Checking HTTPS status for multiple ports 8080, 8081 (low-level-detections)..."
echo "<h2>9. Checking HTTPS status for multiple ports 8080, 8081 (low-level-detections)...</h2>" >> "$output_html"

check_https_status_for_server

#########################################################################################################

# Check HTTPS status for the specified endpoints on port 8085
wait_for_enter
echo -e "\n10. Checking HTTPS status for specific endpoints on port 8085 (CrSDK_HTTPS_Server file)..."
echo "<h2>10. Checking HTTPS status for specific endpoints on port 8085 (CrSDK_HTTPS_Server file)..</h2>" >> "$output_html"

check_https_status_for_camera

#########################################################################################################

# Stop the background process if it is still running
wait_for_enter
echo -e "\n11. Stopping the background process if it is still running..."
echo "<h2>11. Stopping the background process if it is still running...</h2>" >> "$output_html"

# Check if the background process is still running
if pgrep -f "start.bash 2" > /dev/null; then
  stop_all_script_processes
else
  echo -e "\033[0;33mNo background process found to stop.\033[0m"
fi

#########################################################################################################

# Finish HTML file and convert to PDF
echo "</body></html>" >> "$output_html"
wkhtmltopdf "$output_html" "$output_pdf"

echo -e "\nAll software tests have been completed successfully."
echo "The test results have been saved as $output_pdf."

#########################################################################################################

