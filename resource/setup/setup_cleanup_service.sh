#!/bin/bash

# Configuration
SERVICE_NAME="cleanup_directory"
SCRIPT_PATH="/lld_sw_v1.0.0/lld/cleanup_directory.sh"

# Check if the script exists
if [[ ! -f "$SCRIPT_PATH" ]]; then
    echo "Error: The script $SCRIPT_PATH does not exist. Please ensure the file is present."
    exit 1
fi

# Create the systemd service file
echo "Creating systemd service file..."
cat <<EOF | sudo tee /etc/systemd/system/$SERVICE_NAME.service > /dev/null
[Unit]
Description=Cleanup Directory Service
Wants=$SERVICE_NAME.timer

[Service]
Type=oneshot
ExecStart=$SCRIPT_PATH
EOF

# Create the systemd timer file
echo "Creating systemd timer file..."
cat <<EOF | sudo tee /etc/systemd/system/$SERVICE_NAME.timer > /dev/null
[Unit]
Description=Run Cleanup Directory Service Daily

[Timer]
OnCalendar=daily
Persistent=true

[Install]
WantedBy=timers.target
EOF

# Reload systemd daemon
echo "Reloading systemd daemon..."
sudo systemctl daemon-reload

# Enable and start the timer
echo "Enabling and starting the timer..."
sudo systemctl enable $SERVICE_NAME.timer
sudo systemctl start $SERVICE_NAME.timer

# Verify the timer is active
echo "Verifying the timer..."
systemctl list-timers --all | grep $SERVICE_NAME

echo "Setup complete! The $SERVICE_NAME.timer is now configured to run daily."
