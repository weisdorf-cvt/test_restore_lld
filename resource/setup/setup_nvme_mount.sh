#!/bin/bash

if [[ $(echo '1' | sudo -k -S dmesg | grep -i "avermedia" | wc -l) -lt 1 ]]; then
  echo "This script should ONLY be run on AverMedia boards. It makes dangerous changes to the machine, including formatting the SSD at nvme0n1"
  exit 1
fi

# Step 0: Find and format the SSD device
if [[ $(lsblk | grep -P "nvme0n\d" | wc -l) -gt 1 ]]; then
  echo "Multiple NVMe SSDs found. Please ensure there is only one SSD. Exiting."
  exit 1
fi

if [[ $(lsblk | grep -P "nvme0n\d" | wc -l) -eq 0 ]]; then
  echo "No NVMe SSD found. Exiting."
  exit 1
fi
DEV_NAME=$(lsblk | grep -o -P "nvme0n\d")

echo "Formatting device $DEV_NAME. Note: all data on the device will be lost"
parted --script "/dev/$DEV_NAME" mklabel loop
sudo mkfs -t ext4 "/dev/$DEV_NAME"

# Step 1: Find the UUID of the NVMe SSD
NVME_UUID=$(sudo blkid | grep -P "/dev/nvme[^\s]*:" | grep -P 'UUID="\K[^"]+' -o)
NUM_NVME_DEVICES=$(sudo blkid | grep -P "/dev/nvme[^\s]*:" | grep -P 'UUID="\K[^"]+' -o | wc -l)

if [[ NUM_NVME_DEVICES -eq 0 ]]; then
  echo "No NVMe SSD found. Exiting."
  exit 1
elif [[ $NUM_NVME_DEVICES -gt 1 ]]; then
  echo "Multiple NVMe SSDs found. Please ensure there is only one SSD. Exiting."
  exit 1
fi
if [ -z "$NVME_UUID" ]; then
  echo "No NVMe SSD found. Exiting."
  exit 1
fi

echo "Found NVMe SSD with UUID: $NVME_UUID"

# Step 2: Create the /ssd directory if it doesn't already exist
if [ ! -d "/ssd" ]; then
  echo "/ssd directory not found, creating it."
  sudo mkdir /ssd
fi

# Step 3: Check if the UUID is already in the fstab file
if grep -q "UUID=$NVME_UUID" /etc/fstab; then
  echo "UUID $NVME_UUID already exists in /etc/fstab. Skipping fstab update."
else
  # Step 4: Backup the existing fstab file
  echo "Backing up /etc/fstab to /etc/fstab.bak"
  sudo cp /etc/fstab /etc/fstab.bak

  # Step 5: Update /etc/fstab with the new entry for the NVMe SSD
  echo "Adding entry to /etc/fstab..."
  echo "UUID=$NVME_UUID  /ssd  ext4  defaults  0  2" | sudo tee -a /etc/fstab
fi


# Step 6: Mount the drive to /ssd
echo "Mounting the NVMe SSD to /ssd..."
sudo mount -a

# Verify the mount
if mount | grep -q "/ssd"; then
  echo "NVMe SSD successfully mounted to /ssd."
else
  echo "Failed to mount the NVMe SSD to /ssd."
  exit 1
fi

echo "Script completed successfully."
