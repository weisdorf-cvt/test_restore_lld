#!/bin/bash

MODEM_AT_DEVICE="/dev/ttyUSB2"


authenticate_sudo()
{
    echo "1" | sudo -S true >/dev/null 2>&1
}


run_as_sudo()
{
    local command="$1"
    echo "1" | sudo -S bash -c "$command" >/dev/null 2>&1
}

send_at_command()
{
    local command="$1"
    response=$(echo -e "$command\r" | sudo socat - "$MODEM_AT_DEVICE")
    # echo "Response from command '$command': $response"  # Print the full response
    sleep 1
    echo "$response"
}

check_modem_status()
{
    response=$(send_at_command "AT")
    if [[ "$response" == *"OK"* ]]; then
        echo "Modem is active"
        return 0
    else
        echo "Modem is not active, waking it up..."
        return 1
    fi
}

wake_up_modem()
{
    echo "Waking up the modem..."
    send_at_command "AT"
}

attach_to_network()
{
    echo "Attaching to the network..."
    send_at_command "AT+CGATT=1"
}


register_with_network() {
    echo "Registering with the network..."
    send_at_command "AT+CREG=2"
}

check_internet_connectivity()
{
    echo "Checking internet connectivity..."
    response=$(send_at_command "AT+CGPADDR=1")
    if [[ "$response" == *"OK"* && "$response" != *"0.0.0.0"* ]]; then
        echo "Internet connectivity confirmed"
        IP_ADDRESS=$(echo "$response" | grep -oP '(?<=\").*?(?=\")')
        echo "Assigned IP address: $IP_ADDRESS"
        return 0
    else
        echo "No IP address assigned, indicating no internet connectivity"
        return 1
    fi
}

display_network_info()
{
    echo "Fetching ISP and IP information..."
    send_at_command "AT+COPS?"
    send_at_command "AT+CGPADDR=1"
}

configure_ip_address()
{
    if [ -z "$IP_ADDRESS" ]; then
        echo "IP address not found, skipping configuration."
        return
    fi
    # Remove any unwanted characters or whitespace from IP_ADDRESS
    IP_ADDRESS_CLEAN=$(echo "$IP_ADDRESS" | tr -d '[:space:]')
    echo "Configuring IP address for wwan0..."
    sudo ip link set wwan0 up
    sudo ip addr flush dev wwan0
    sudo ip addr add "$IP_ADDRESS_CLEAN/32" dev wwan0
    ip addr show wwan0 | grep "$IP_ADDRESS_CLEAN"
    ifconfig | grep "$IP_ADDRESS_CLEAN"
}

main()
{
    echo "Starting script" >> /var/log/initialize_modem.log
    echo "Authenticating sudo..."
    authenticate_sudo

    echo "Initializing LTE Modem..."

    if ! check_modem_status; then
        wake_up_modem
    fi

    attach_to_network
    register_with_network

    if check_internet_connectivity; then
        echo "Modem successfully initialized and connected to the internet"
        display_network_info
        configure_ip_address
    else
        echo "Failed to connect to the internet"
    fi
    echo "Modem successfully initialized and connected to the internet" >> /var/log/initialize_modem.log

}

main