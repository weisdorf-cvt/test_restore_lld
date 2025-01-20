#!/bin/bash

# Function to check if a file starts with a specific prefix and output the result
check_exists() {
  local path="$1"
  local description="$2"
  
  # Check if the directory exists before running the find command
  if [ -d "$path" ]; then
    # Check if files start with the given prefix in the directory
    matching_files=$(find "$path" -maxdepth 1 -type f -name "$description*")
    
    if [ ! -z "$matching_files" ]; then
      echo -e "\033[0;32m ✓ Found files $description in $path\033[0m"  # Green checkmark (smaller)
    else
      echo -e "\033[0;31m ✘ No files $description found in $path\033[0m"  # Red cross (smaller)
    fi
  else
    # If directory does not exist, output an error
    echo -e "\033[0;31m ✘ Directory $path does not exist\033[0m"  # Red cross (smaller)
  fi
}

# Function to check for Ethernet interface based on configuration file
check_ethernet_interface() {
  local config_file="/lld_sw_v1.0.0/lld/config/config.json"
  
  # Extract the IP address from the JSON file using grep and sed
  ip_address=$(grep -oP '"ip_address"\s*:\s*"\K[^"]+' "$config_file")
  
  if [ -n "$ip_address" ]; then
    echo -e "\033[0;32m ✓ Found IP address: $ip_address\033[0m"  # Success (green)
  else
    echo -e "\033[0;31m ✘ IP address not found in the config file\033[0m"  # Failed (red)
  fi
}

# Check for the Ethernet interface based on the configuration file
check_ethernet_interface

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
check_exists "/lld_sw_v1.0.0/deps_installs" "rabbitmq-image.tar.gz"

# 9. Check if start.bash file exists
check_exists "/lld_sw_v1.0.0/lld" "start.bash"

# Execute start.bash with the argument 2 in a new shell in the background
echo -e "\033[0;32m ✓ Executing start.bash with argument 2 in the background\033[0m"
cd /lld_sw_v1.0.0/lld && nohup bash start.bash 2 > /dev/null 2>&1 &

# Wait for 15 seconds before making the HTTPS requests
echo -e "\033[0;32m ✓ Waiting for 60 seconds before checking HTTPS status...\033[0m"
sleep 60

# Function to make HTTPS requests for multiple ports (8080 and 8081)
check_https_status_for_server() {
  local ports=("8080" "8081")  # Define the ports to check
  local endpoints=("/" "/get_image")  # Define the endpoints
  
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
    done
  done
}

# Function to check HTTPS requests for a specific set of endpoints on port 8085
check_https_status_for_camera() {
  local base_url="https://localhost:8085"
  local endpoints=(
    "/switch_to_m_mode?camera_id=0" "/switch_to_m_mode?camera_id=1"
    "/change_brightness?camera_id=0&brightness_value=30" "/change_brightness?camera_id=1&brightness_value=30"
    "/switch_to_p_mode?camera_id=0" "/switch_to_p_mode?camera_id=1"
    "/change_af_area_position?camera_id=0&x=0&y=0" "/change_af_area_position?camera_id=1&x=0&y=0"
    "/get_camera_mode?camera_id=0" "/get_camera_mode?camera_id=1"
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
  done
}

# Check HTTPS status for multiple ports (8080, 8081) and endpoints (/, /get_image)
check_https_status_for_server

# Check HTTPS status for the specified endpoints on port 8085
check_https_status_for_camera


