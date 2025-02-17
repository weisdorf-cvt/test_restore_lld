#!/bin/bash

# Check if both arguments (source directory and destination IP) are provided
if [ "$#" -ne 2 ]; then
  echo "Usage: $0 <source_directory> <destination_ip>"
  exit 1
fi

SOURCE_DIR="$1"
DEST_IP="$2"
DEST_DIR="/lld_sw_v1.0.0/lld"
USER_NAME="lld"
CONFIG_FILE="$SOURCE_DIR/config/config.json"


# Check if the source directory exists in the current directory
if [ ! -d "$SOURCE_DIR" ]; then
  echo "Error: Source directory '$SOURCE_DIR' does not exist in the current directory."
  exit 1
fi

# Convert Windows-style path to Unix-style path for compatibility with tools like Cygwin or WSL
SOURCE_DIR_UNIX=$(echo "$SOURCE_DIR" | sed 's|\\|/|g' | sed 's|C:|/mnt/c|')

if [ ! -f "$CONFIG_FILE" ]; then
  echo "Error: JSON file '$CONFIG_FILE' does not exist."
  exit 1
fi

jq --arg ip "$DEST_IP" '.ip_address = $ip' "$CONFIG_FILE" > "$CONFIG_FILE.tmp" && mv "$CONFIG_FILE.tmp" "$CONFIG_FILE"

if [ $? -eq 0 ]; then
  echo "Updated IP address in $CONFIG_FILE to $DEST_IP successfully."
else
  echo "Error updating IP address in $CONFIG_FILE."
  exit 1
fi

# Create a tar archive of the directory
echo "Creating a tar archive of the $SOURCE_DIR_UNIX directory..."
tar -cf lld-files.tar -C "$SOURCE_DIR_UNIX" .

sleep 10

# Transfer the tar file to the destination server
echo "Transferring the archive to the destination server at the IP address: $DEST_IP..."
scp lld-files.tar "$USER_NAME@$DEST_IP:/tmp/lld-files.tar"

if [ $? -ne 0 ]; then
  echo "Error transferring the archive to the destination server."
  exit 1
fi

# Extract the tar file on the destination server and set permissions
echo "Extracting files and setting permissions on the destination server..."
ssh "$USER_NAME@$DEST_IP" "
  tar -xf /tmp/lld-files.tar -C $DEST_DIR &&
  tar -tf /tmp/lld-files.tar | sed 's|^\./||' | while read file; do chmod 777 \"$DEST_DIR/\$file\"; done &&
  rm /tmp/lld-files.tar
"

if [ $? -ne 0 ]; then
  echo "Error extracting the files or setting permissions on the destination server."
  exit 1
fi

# Execute the setup scripts on the destination server
echo "Executing setup scripts on the destination server..."
ssh "$USER_NAME@$DEST_IP" "
  if [ -f $DEST_DIR/setup_cleanup_service.sh ]; then
    chmod +x $DEST_DIR/setup_cleanup_service.sh &&
    $DEST_DIR/setup_cleanup_service.sh
  else
    echo 'Error: setup_cleanup_service.sh not found.'
  fi

  if [ -f $DEST_DIR/setup_nvme_mount.sh ]; then
    chmod +x $DEST_DIR/setup_nvme_mount.sh &&
    $DEST_DIR/setup_nvme_mount.sh
  else
    echo 'Error: setup_nvme_mount.sh not found.'
  fi
"

if [ $? -ne 0 ]; then
  echo "Error executing the setup scripts on the destination server."
  exit 1
fi

# Remove the tar file locally
rm -f lld-files.tar

echo "Files successfully transferred, extracted, permissions set, and setup scripts executed at $DEST_IP:$DEST_DIR."
