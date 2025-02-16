#!/bin/bash

# Ensure the script exits if any command fails
set -e

# Function to check if Ethernet cable is connected
check_cable_connection() {
    local interface=$1
    local cable_status=""

    if command -v ethtool &> /dev/null; then
        cable_status=$(ethtool "$interface" 2>/dev/null | grep "Link detected" | awk '{print $3}')
    fi

    if [ -z "$cable_status" ]; then
        if [ -f "/sys/class/net/$interface/carrier" ]; then
            cable_status=$(cat "/sys/class/net/$interface/carrier")
            if [ "$cable_status" -eq 1 ]; then
                cable_status="yes"
            else
                cable_status="no"
            fi
        fi
    fi

    if [ "$cable_status" == "yes" ]; then
        return 0
    else
        return 1
    fi
}

# Function to check internet connection
check_internet() {
    if ping -c 1 8.8.8.8 &> /dev/null; then
        return 0
    else
        return 1
    fi
}

# Perform initial steps
INTERFACE="eth0"
if [ -n "$1" ]; then
    INTERFACE="$1"
fi


# Step 1
echo -e "\n\n --- Step 1 ---\n"

if check_cable_connection "$INTERFACE"; then
    echo "Ethernet cable is connected." 
else
    echo "Ethernet cable is not connected. Exiting."
    echo "Try changing the connection of the cable to the other port"
    exit 1
fi

if check_internet; then
    echo "Internet connection is available. Starts the installations..."
else
    echo "No internet connection. Exiting."
    exit 1
fi


# Step 2
echo -e "\n\n --- Step 2 ---\n"

echo "Please enter last part of the IP address:"
read -r user_chosen_last_part

base_string="lld_sw_v"
default_version="1.0.0"
read -p "Enter the software version (default: $default_version, press Enter to use default): " user_version

# If the user just presses Enter, use the default version
if [ -z "$user_version" ]; then
    user_version="$default_version"
fi

software_version="${base_string}${user_version}"
echo "The combined software version is: $software_version"


# Step 3
echo -e "\n\n --- Step 3 ---\n"

sudo mkdir -p /jetson_ssl
sudo mkdir -p "/${software_version}"


# Step 4
echo -e "\n\n --- Step 4 ---\n"

echo "Copying the file from Downloads to the destination folder..."
sudo cp -u -r "/home/lld/Downloads/${software_version}.tar.xz" "/${software_version}"


# Step 5
echo -e "\n\n --- Step 5 ---\n"

echo "Extracting files..."
cd "/${software_version}"
sudo tar -xf "${software_version}.tar.xz" -C "/${software_version}"
sudo rm "${software_version}.tar.xz"


# Step 6
echo -e "\n\n --- Step 6 ---\n"

echo "Setting permissions..."
sudo chmod -R 777 /jetson_ssl "/${software_version}"
sudo chown -R lld:lld /jetson_ssl/ "/${software_version}/"


# Step 7
echo -e "\n\n --- Step 7 ---\n"

echo "Adding folders to group 'lld'..."
sudo chgrp -R lld /jetson_ssl "/${software_version}"


# Step 8
echo -e "\n\n --- Step 8 ---\n"

echo "Moving SSL files..."
sudo cp -a "/${software_version}/lld/certificate_files/jeston-server-embedded.key" "/jetson_ssl/jeston-server-embedded.key"
sudo cp -a "/${software_version}/lld/certificate_files/jeston-server-embedded.crt" "/jetson_ssl/jeston-server-embedded.crt"
sudo cp -a "/${software_version}/lld/certificate_files/client.crt" "/jetson_ssl/client.crt"

echo "Installing and configuring Firefox..."
if ! command -v firefox &> /dev/null; then
    sudo apt install firefox -y
fi
sudo mkdir -p /usr/local/share/ca-certificates/extra
sudo cp "/${software_version}/lld/certificate_files/client.crt" /usr/local/share/ca-certificates/extra/client.crt
sudo update-ca-certificates


# Step 9  
echo -e "\n\n --- Step 9 ---\n"

echo "Installing libusb-1.0-0-dev..."
sudo apt-get install -y git build-essential libusb-1.0-0-dev

echo "Installing dsniff..."
sudo apt-get install -y dsniff
echo "Installing speedtest-cli..."
sudo apt install -y speedtest-cli
echo "Installing sshpass..."
sudo apt-get install -y sshpass

# Function to install a package if not installed
install_package_if_missing() {
    PACKAGE_NAME=$1
    if ! dpkg -s "$PACKAGE_NAME" >/dev/null 2>&1; then
        echo "Installing $PACKAGE_NAME..."
        sudo apt update && sudo apt install -y "$PACKAGE_NAME"
    else
        echo "$PACKAGE_NAME is already installed."
    fi
}

# Check if Python 3 is installed
if ! command -v python3 >/dev/null 2>&1; then
    echo "Python 3 is not installed. Installing..."
    install_package_if_missing python3
else
    echo "Python 3 is already installed."
fi

echo "Installing jetson-stats (jtop)..."

# Check if pip3 is installed
if ! command -v pip3 >/dev/null 2>&1; then
    echo "pip3 is not installed. Installing..."
    install_package_if_missing python3-pip
    echo "Updating pip to the latest version..."
    sudo pip3 install --upgrade pip
else
    echo "pip3 is already installed."
fi

# Install or update jetson-stats
echo "Installing or updating jetson-stats..."
sudo -H pip3 install -U jetson-stats

# Confirm installation
if command -v jtop >/dev/null 2>&1; then
    echo "jetson-stats successfully installed. You can run it using 'jtop'."
else
    echo "Failed to install jetson-stats. Please check for errors."
fi


# Step 10
echo -e "\n\n --- Step 10 ---\n"

INSTALL_PREFIX="/usr/local/openssl-3.2.0"

# Function to install OpenSSL 3.2.0
install_openssl() {
    echo "Installing OpenSSL 3.2.0..."
    cd "/${software_version}/deps_installs/openssl_3.2.0"
    # Configure and install OpenSSL
    ./Configure linux-aarch64 --prefix=$INSTALL_PREFIX
    sudo make -j$(nproc)
    sudo make install
    echo "OpenSSL 3.2.0 installed in $INSTALL_PREFIX."
}

# Function to update symbolic links
update_symlinks() {
    echo "Updating symbolic links to the new OpenSSL libraries..."
    # Link the new libraries
    sudo ln -sf /usr/local/openssl-3.2.0/bin/openssl /usr/bin/openssl
    sudo ln -sf /usr/local/openssl-3.2.0/lib/libssl.so /usr/lib/aarch64-linux-gnu/libssl.so
    sudo ln -sf /usr/local/openssl-3.2.0/lib/libcrypto.so /usr/lib/aarch64-linux-gnu/libcrypto.so
    echo "/usr/local/openssl-3.2.0/lib" | sudo tee /etc/ld.so.conf.d/openssl-3.2.0.conf
    export OPENSSL_ROOT_DIR="/usr/local/openssl-3.2.0"
    export OPENSSL_INCLUDE_DIR="${OPENSSL_ROOT_DIR}/include"
    export OPENSSL_LIBRARIES="${OPENSSL_ROOT_DIR}/lib"
    echo "OPENSSL_ROOT_DIR: $OPENSSL_ROOT_DIR"
    echo "OPENSSL_INCLUDE_DIR: $OPENSSL_INCLUDE_DIR"
    echo "OPENSSL_LIBRARIES: $OPENSSL_LIBRARIES"

    # Update ldconfig
    sudo ldconfig
    echo "Symbolic links updated and ldconfig run."
}

# Run the functions
install_openssl
update_symlinks

# Create a symbolic link for OpenSSL headers in /usr/local/include.
sudo ln -s /usr/local/openssl-3.2.0/include/openssl /usr/local/include/openssl

# Verify installation
openssl version -a
echo "OpenSSL 3.2.0 installation completed."


# Step 11
echo -e "\n\n --- Step 11 ---\n"

if command -v cmake &> /dev/null; then
    echo "CMake is already installed."
else
    echo "CMake is not installed. Installing..."

    # Update package lists (if using a package manager)
    sudo apt update  # For Debian/Ubuntu
    # sudo yum update  # For Fedora/CentOS

    # Install CMake using the package manager
    sudo apt install -y cmake  # For Debian/Ubuntu
    # sudo yum install -y cmake  # For Fedora/CentOS

    # Verify installation
    if command -v cmake &> /dev/null; then
        echo "CMake installed successfully."
    else
        echo "CMake installation failed. Please try manually."
    fi
fi

echo "Navigating to the deps_installs folder..."
cd "/${software_version}/deps_installs"

install_library() {
    local library_name=$1

    echo "Installing $library_name library..."
    cd "$library_name"

    if [ "$library_name" == "uhubctl" ]; then
        echo "The uhubctl library does not need to be compiled. installing..."
        make -j12
        sudo make install
        cd ..
    else
        if [ -d "build" ]; then
            echo "Build directory exists. Installing..."
            cd build
            sudo make install
        else
            echo "Build directory not found. Compiling and installing..."
            mkdir build && cd build
            if [ "$library_name" == "AMQP-CPP" ]; then
                cmake .. -DAMQP-CPP_BUILD_SHARED=ON -DAMQP-CPP_LINUX_TCP=ON
            else
                cmake ..
            fi
            make -j12
            sudo make install
        fi

        cd ../..
    fi

    echo "Cleaning up $library_name files..."
    rm -rf "$library_name"
}

install_library "spdlog-1.14.1"
install_library "AMQP-CPP"
install_library "cpp-httplib"
install_library "CrSDK"
install_library "JetsonGPIO-1.2.5"
install_library "libevent-2.1.12-stable"
install_library "uhubctl"
install_library "fmt-6.1.2"

echo "All libraries installed successfully!"


# Step 12
echo -e "\n\n --- Step 12 ---\n"

sudo apt update
sudo apt install -y build-essential g++ python3-dev wget

# Specify the Boost version
BOOST_VERSION="1_82_0"
BOOST_DIR="boost_$BOOST_VERSION"

cd $BOOST_DIR

# Bootstrap the Boost build system
./bootstrap.sh

# Build and install Boost
sudo ./b2 install --prefix=/usr/local

# Clean up the downloaded files
cd ..

echo "Boost installation completed successfully."


# Step 13
echo -e "\n\n --- Step 13 ---\n"

echo "Installing BlackMagic Decklink SDK..."
cd "/${software_version}/deps_installs/softwares/Blackmagic_Desktop_Video_Linux_12.7.1"
sudo dpkg -i desktopvideo*.deb || echo "Ignoring errors in BlackMagic SDK installation."
sudo apt-get install -f -y


# Step 14
echo -e "\n\n --- Step 14 ---\n"

echo "Verifying BlackMagic Decklink SDK installation..."
if lsmod | grep -q "blackmagic"; then
    echo "BlackMagic SDK installed and loaded successfully."
else
    echo "Failed to verify BlackMagic SDK installation."
fi


# Step 15
echo -e "\n\n --- Step 15 ---\n"

echo "Preparing to install OpenCV..."
install_opencv_dependencies() {
    sudo apt purge libopencv-dev libopencv-python libopencv-samples libopencv* -y || true
    sudo apt install build-essential cmake git libgtk2.0-dev pkg-config libavcodec-dev libavformat-dev libswscale-dev \
    python-dev python-numpy libtbb2 libtbb-dev libjpeg-dev libpng-dev libtiff-dev libdc1394-22-dev python3-pip python3-numpy -y || true
    sudo apt install gstreamer1.0* ubuntu-restricted-extras libgstreamer1.0-dev libgstreamer-plugins-base1.0-dev qt5-default -y || true
}

if ! install_opencv_dependencies; then
    echo "Warning: There were issues installing OpenCV dependencies, but continuing..."
fi

echo "Configuring and installing OpenCV..."
cd "/${software_version}/deps_installs/opencv-4.5.4"

if [ -d "build" ]; then
    echo "Opencv build directory exists. Installing..."       
    cd build
else
    mkdir build && cd build
    cmake -D CMAKE_BUILD_TYPE=RELEASE \
        -D CMAKE_INSTALL_PREFIX=/usr/local \
        -D INSTALL_C_EXAMPLES=ON \
        -D INSTALL_PYTHON_EXAMPLES=ON \
        -D WITH_TBB=ON \
        -D WITH_V4L=ON \
        -D WITH_QT=ON \
        -D WITH_OPENGL=ON \
        -D WITH_GSTREAMER=ON \
        -D BUILD_EXAMPLES=ON ..
    make -j$(nproc)
fi

echo "1" | sudo -S make install
echo "1" | sudo -S ldconfig
echo "OpenCV installed successfully."


# Step 16
echo -e "\n\n --- Step 16 ---\n"

echo "Installing Docker..."
sudo apt update -y
sudo apt install docker.io -y

# Check if Docker is installed and running
if ! command -v docker &> /dev/null; then
    echo "Docker is not installed. Exiting..."
    exit 1
fi

if ! systemctl is-active --quiet docker; then
    echo "Docker service is not running. Exiting..."
    exit 1
fi

sudo usermod -aG docker "$USER"
sudo chmod g+rw /var/run/docker.sock
export DOCKER_HOST=unix:///var/run/docker.sock

# Check DOCKER_HOST value
if [ "$DOCKER_HOST" != "unix:///var/run/docker.sock" ]; then
    echo "Warning: DOCKER_HOST is not set to the expected value (unix:///var/run/docker.sock)"
    echo "Current value: $DOCKER_HOST"
fi

sudo systemctl enable docker
sudo systemctl start docker

echo "Loading RabbitMQ image..."
if ! sudo docker load -i "/${software_version}/deps_installs/rabbitmq-image.tar.xz"; then
    echo "Failed to load RabbitMQ image. Exiting..."
    exit 1
fi

if ! docker container inspect rabbitmq &> /dev/null; then 
    echo "Running RabbitMQ container..."
    container_id=$(sudo docker run -d --name lld-rabbit -p 15672:15672 -p 5672:5672 rabbitmq-image:1.0.0)
else
    echo "RabbitMQ container already exists. Skipping creation."
fi

echo "RabbitMQ container id: $container_id"


# Step 17
echo -e "\n\n --- Step 17 ---\n"

echo "Adding current user to Docker group..."
sudo usermod -aG docker "$USER"
sudo chmod 666 /var/run/docker.sock


# Step 18
echo -e"\n\n --- Step 18 ---\n"

echo "Installing RTSP support for GStreamer..."
sudo apt-get install -y gstreamer1.0-rtsp


# Step 19
echo -e "\n\n --- Step 19 ---\n"

echo "Installing NoMachine..."
cd "/${software_version}/deps_installs"
sudo dpkg -i nomachine_8.11.3_3_arm64.deb
echo "NoMachine installation completed successfully!"


# Step 20
echo -e "\n\n --- Step 20 ---\n"

echo "Creating a fake display..."
sudo apt-get update
sudo apt-get install -y xserver-xorg-video-dummy

echo "Creating Xorg configuration file..."
sudo tee /usr/share/X11/xorg.conf.d/xorg.conf > /dev/null <<EOL
Section "Device"
    Identifier  "Configured Video Device"
    Driver      "dummy"
    VideoRam    16384
EndSection

Section "Monitor"
    Identifier  "Configured Monitor"
    HorizSync 31.5-48.5
    VertRefresh 50-70
EndSection

Section "Screen"
    Identifier  "Default Screen"
    Monitor     "Configured Monitor"
    Device      "Configured Video Device"
    DefaultDepth 24
    SubSection "Display"
        Depth 24
        Modes "1024x800"
    EndSubSection
EndSection
EOL

echo "Creating a fake display was successful."


# Step 21
echo -e "\n\n --- Step 21 ---\n"

echo "Adding ZeroTier repository and installing ZeroTier One..."
sudo apt install curl -y
curl -s https://download.zerotier.com/contact%40zerotier.com.gpg | sudo gpg --dearmor -o /usr/share/keyrings/zerotier-archive-keyring.gpg
echo 'deb [signed-by=/usr/share/keyrings/zerotier-archive-keyring.gpg] http://download.zerotier.com/debian/buster buster main' | sudo tee /etc/apt/sources.list.d/zerotier.list
sudo apt update
sudo apt install zerotier-one -y
sudo systemctl enable zerotier-one
sudo systemctl start zerotier-one
echo "ZeroTier installed and service started."
sudo zerotier-cli join a0cbf4b62ad7afac
echo "Attempted to join the ZeroTier network. Please verify connection with 'zerotier-cli listnetworks'."
# Print ZeroTier address
ZEROTIER_ADDRESS=$(sudo zerotier-cli info | awk '{print $3}')
echo "ZeroTier Address: $ZEROTIER_ADDRESS"

# Step 22
echo -e "\n\n --- Step 22 --- \n"

echo "Installing SSH..."
sudo apt update
sudo apt install openssh-server -y
sudo systemctl status ssh --no-pager


# Step 23
echo -e "\n\n --- Step 23 ---\n"

echo "Disable automatic updates..."
if ! dpkg -s unattended-upgrades &> /dev/null; then
echo "unattended-upgrades is not installed. Installing..."
sudo apt-get update
sudo apt-get install --allow-change-held-packages -y unattended-upgrades
else
echo "unattended-upgrades is already installed."
fi
sudo apt-mark unhold unattended-upgrades
sudo systemctl stop unattended-upgrades || true
sudo systemctl disable unattended-upgrades
if [ -f /etc/apt/apt.conf.d/20auto-upgrades ]; then
sudo rm /etc/apt/apt.conf.d/20auto-upgrades
fi
sudo sed -i 's/Update-Package-Lists "1"/Update-Package-Lists "0"/' /etc/apt/apt.conf.d/10periodic
sudo apt-mark hold unattended-upgrades
echo "Automatic updates have been disabled."


# Step 24
echo -e "\n\n --- Step 24 ---\n"

# Adding the user to the plugdev group
echo "Adding the user 'lld' to the 'plugdev' group..."
sudo usermod -aG plugdev lld

# Creating udev rules
echo "Creating udev rules..."
UDEV_RULES_FILE="/etc/udev/rules.d/99-usb.rules"

# Checking if the rules file already exists and backing it up if it does
if [ -f "$UDEV_RULES_FILE" ]; then
    echo "Backing up existing udev rules file..."
    sudo cp "$UDEV_RULES_FILE" "$UDEV_RULES_FILE.bak"
fi

# Writing the new rules
echo 'SUBSYSTEM=="usb", GROUP="plugdev", MODE="0666"' | sudo tee "$UDEV_RULES_FILE"

# Reloading udev rules
echo "Reloading udev rules..."
sudo udevadm control --reload-rules
sudo udevadm trigger

# Inform the user to log out and log back in
echo "Please log out and log back in as the 'lld' user to apply the group changes."

# Testing uhubctl without needing a password
echo "Testing uhubctl without needing a password..."
if /usr/sbin/uhubctl; then
    echo "uhubctl ran successfully without sudo."
else
    echo "uhubctl failed to run without sudo. You might still need to use sudo for this command."
fi


# Step 25
echo -e "\n\n --- Step 25 ---\n"

# Registration in Cellcom network
echo "Network registration and connection to Cellcom network..."

# Global flag to track LTE modem presence
lte_modem_present=false

# Check if LTE modem is connected
check_lte_modem_presence() {
    echo "Checking if LTE modem is connected..."
    
    # Use mmcli to check for available modems
    modem_count=$(mmcli -L | grep "Modem" | wc -l)
    
    if [ "$modem_count" -eq 0 ]; then
        echo "No LTE modem detected. Skipping LTE-related steps."
        lte_modem_present=false
    else
        echo "LTE modem detected. Proceeding with LTE-related steps."
        lte_modem_present=true
    fi
}

# Check if already connected
check_connection() {
    if [ "$lte_modem_present" = false ]; then
        echo "Skipping connection check as no LTE modem is present."
        return
    fi
    
    nmcli device status | grep wwan | grep connected > /dev/null 2>&1
    if [ $? -eq 0 ]; then
        echo "Already connected to cellular network."
        return
    fi
}

# Check modem status
check_modem() {
    if [ "$lte_modem_present" = false ]; then
        echo "Skipping modem check as no LTE modem is present."
        return
    fi

    modem_status=$(mmcli -m 0 | grep "state" | grep "connected")
    if [ -z "$modem_status" ]; then
        echo "Modem is not connected. Proceeding to registration."
    else
        echo "Modem is already connected."
    fi
}

# Check SIM card status
check_sim() {
    if [ "$lte_modem_present" = false ]; then
        echo "Skipping SIM check as no LTE modem is present."
        return
    fi

    sim_status=$(mmcli -m 0 | grep "SIM")
    if [ -z "$sim_status" ]; then
        echo "No active SIM found. Please check your SIM card."
    else
        echo "SIM card is active."
    fi
}

# Register to Cellcom network
register_to_network() {
    if [ "$lte_modem_present" = false ]; then
        echo "Skipping network registration as no LTE modem is present."
        return
    fi

    echo "Attempting to register to network (Cellcom)..."
    mmcli -m 0 --3gpp-register-in-operator="42502"
    
    if [ $? -eq 0 ]; then
        echo "Successfully registered to Cellcom network."
        
        nmcli connection show "CellCom Default" > /dev/null 2>&1
        if [ $? -ne 0 ]; then
            echo "Creating connection profile for CellCom Default..."
            nmcli connection add type gsm ifname cdc-wdm0 con-name "CellCom Default" apn internetg
            
            if [ $? -eq 0 ]; then
                echo "Successfully created connection profile for CellCom Default."
            else
                echo "Failed to create connection profile."
            fi
        else
            echo "Connection profile 'CellCom Default' already exists."
        fi
    else
        echo "Failed to register to Cellcom network."
    fi
}

# Connect to the network via NetworkManager
connect_to_network() {
    if [ "$lte_modem_present" = false ]; then
        echo "Skipping network connection as no LTE modem is present."
        return
    fi

    echo "Connecting to the cellular network..."
    nmcli connection up "CellCom Default"

    if [ $? -eq 0 ]; then
        echo "Connected to the cellular network."
    else
        echo "Failed to connect to the network."
    fi
}

# Function to edit the NetworkManager connection file
edit_nmconnection_file() {
    if [ "$lte_modem_present" = false ]; then
        echo "Skipping connection file modification as no LTE modem is present."
        return
    fi

    nm_file="/etc/NetworkManager/system-connections/CellCom Default.nmconnection"

    if [ -f "$nm_file" ]; then
        echo "Modifying NetworkManager connection file to enable autoconnect..."
        sudo sed -i 's/autoconnect=false/autoconnect=true/g' "$nm_file"

        if grep -q "autoconnect=true" "$nm_file"; then
            echo "Successfully updated autoconnect to true in the nmconnection file."
        else
            echo "Failed to update the nmconnection file."
        fi
    else
        echo "NetworkManager connection file not found: $nm_file"
    fi
}

# Script execution
check_lte_modem_presence
check_connection
check_modem
check_sim
register_to_network
connect_to_network
edit_nmconnection_file

echo "Network registration and connection complete."


# Step 26
echo -e "\n\n --- Step 26 ---\n"

# Check if user_chosen_last_part is set
if [ -z "$user_chosen_last_part" ]; then
  echo "Error: user_chosen_last_part is not set."
  exit 1
fi

# Manually setting the IP address
echo "Setting IP address manually to 100.10.0.$user_chosen_last_part..."

# Define the static IP address
static_ip="100.10.0.$user_chosen_last_part"
subnet_mask="24"  # Change to your subnet mask if needed (e.g., 255.255.255.0 = /24)

# Connection name (modify if your connection has a different name)
connection_name=$(nmcli device show eth0 | grep -o -E "GENERAL.CONNECTION:[^\w]+(.+)$" | awk -F": " '{print $2}' | sed 's/^[ \t]*//')

# Set up the static IP using nmcli
echo "Configuring static IPv4 address $static_ip for connection '$connection_name'..."

nmcli con mod "$connection_name" ipv4.method manual \
    ipv4.addresses "$static_ip/$subnet_mask" \
    ipv6.method ignore
if [ $? -ne 0 ]; then
  echo "Error: Failed to add IP address."
  exit 1
fi

# Restart the connection
echo "Applying changes and restarting the connection..."
nmcli con down "$connection_name"
nmcli con up "$connection_name"

# Verify the new settings
echo "Configuration complete. Verifying connection details:"
nmcli con show "$connection_name" | grep ipv4.addresses
if [ $? -ne 0 ]; then
  echo "Error: Failed to add IP address."
  exit 1
fi

# Verifying the IP address configuration
echo "Verifying IP address configuration..."
if ip addr show eth0 | grep "100.10.0.$user_chosen_last_part/24"; then
  echo "IP address is correctly configured."
else
  echo "IP address configuration failed."
  exit 1
fi

# Define the file path
config_file="/${software_version}/lld/config.json"

# Print a message
echo "Adding IP address to configuration file..."

# Write the IP address in JSON format
echo "{ \"ip_address\": \"100.10.0.$user_chosen_last_part\" }" > "$config_file"

# Print a success message
echo "IP address $ip_address has been added to $config_file in JSON format."


# Step 27
echo -e "\n\n --- Step 27 ---\n"

# Path to the setup_nvme_mount.sh script
SCRIPT_PATH="/${software_version}/lld/setup_nvme_mount.sh"

# Check if the script exists
if [ ! -f "$SCRIPT_PATH" ]; then
  echo "Error: Script $SCRIPT_PATH not found."
  exit 1
fi

# Run the script and wait for it to finish
echo "Running $SCRIPT_PATH..."
sudo bash "$SCRIPT_PATH"

# Check the execution status
if [ $? -eq 0 ]; then
  echo "Script $SCRIPT_PATH completed successfully."
else
  echo "Script $SCRIPT_PATH failed."
  exit 1
fi


# Step 28
echo -e "\n\n --- Step 28 ---\n"

# Configuration
SERVICE_NAME="cleanup_directory"
SCRIPT_PATH="/${software_version}/lld/cleanup_directory.sh"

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


# Step 29
echo -e "\n\n --- Step 29 ---\n"

echo "Creating systemd user directory..."
mkdir -p ~/.config/systemd/user
echo "Creating service unit file..."
cat > ~/.config/systemd/user/lld-prod.service <<EOF
[Unit]
Description=lld-prod auto start the software
After=multi-user.target

[Service]
ExecStartPre=/bin/sleep 10
Type=oneshot
ExecStart=/${software_version}/lld/start.bash 2
WorkingDirectory=/${software_version}/lld/

[Install]
WantedBy=default.target
EOF

echo "You have to change the automatic connection in the settings manually. Please follow the instructions:"
echo "1. Go to Setting-> Users"
echo "2. Unlock to change settings"
echo "3. Change the authentication login to authentic login"
echo "Press the enter key on the keyboard to continue the installation after changing the settings"
read -p ""

systemctl --user enable lld-prod.service

echo "Service setup complete. Please ensure automatic login is configured if necessary."
echo "All steps completed successfully!"

echo "Deletes the contents of the downloads folder"
rm -rf ~/Downloads/*

systemctl --user start lld-prod.service
