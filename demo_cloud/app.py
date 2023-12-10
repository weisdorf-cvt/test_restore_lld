import json
import time
from flask import Flask, request, jsonify
from flask_cors import CORS
import logging
import os
import signal
from concurrent_log_handler import ConcurrentRotatingFileHandler
import sys
import socket  # Add this import for UDP communication
import threading

# Configure logging
log_file = './cloud_logs.log'
print(f"Log file path: {log_file}")  # Add this line for debugging

# Check if the log file exists, and if so, delete its contents
if os.path.exists(log_file):
    with open(log_file, 'w'):
        pass  # This will truncate the file, effectively deleting its contents

file_handler = ConcurrentRotatingFileHandler(log_file, 'a', maxBytes=5*1024*1024, backupCount=2)
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
file_handler.setFormatter(formatter)

logger = logging.getLogger(__name__)
logger.addHandler(file_handler)
logger.setLevel(logging.INFO)  # Set the desired logging level

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Initialize counters and variables
message_count = 0
total_message_weight = 0
start_time = time.time()


# Function to handle UDP messages
def handle_udp_message():
    """
    Function to handle UDP messages.

    This function creates a UDP socket, binds it to a specified port,
    and continuously listens for incoming UDP messages. It processes each
    message and logs statistics such as messages per second, total message size,
    and average message size.

    Note: This function runs in an infinite loop. To stop the UDP server, press Ctrl+C.

    Globals:
        - message_count: Counter for the number of received messages.
        - total_message_weight: Accumulated size of all received messages.
        - start_time: Time when the server started.

    Returns:
        None
    """
    global message_count, total_message_weight, start_time

    udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp_port = 5003  # Choose a different port for UDP communication
    udp_socket.bind(('10.147.17.134', udp_port))

    try:
        while True:
            data, addr = udp_socket.recvfrom(1024)  # Adjust buffer size as needed

            logger.info(data)

             # Update counters
            message_count += 1

            # Calculate the size of the JSON data
            message_size = len(json.dumps(data.decode('utf-8')))

            # Calculate elapsed time since the last message
            elapsed_time = time.time() - start_time

            # If less than one second has passed, accumulate the message size
            if elapsed_time < 1:
                total_message_weight += message_size
            else:
                # Log statistics after every second
                avg_message_weight = total_message_weight / message_count
                total_message_weight_kb = total_message_weight / 1024
                avg_message_weight_kb = avg_message_weight / 1024

                # Log statistics to the file
                print('Message received and processed successfully')
                logger.info(f"Messages per second: {message_count / elapsed_time}")
                logger.info(f"Total message size: {total_message_weight_kb} kilobytes")
                logger.info(f"Average message size: {avg_message_weight_kb} kilobytes")

                message_count = 1
                total_message_weight = message_size
                start_time = time.time()

    except KeyboardInterrupt:
        print("Stopping UDP server...")
        udp_socket.close()
        udp_thread.join()  # Wait for the UDP thread to finish
        sys.exit()


# Endpoint to receive messages
@app.route('/receive_message', methods=['POST'])
def receive_message():
    """
    Endpoint to receive messages.

    Expects a JSON payload with message details.

    Example payload:
    {
        "headers": {
            "lat": "string",
            "lon": "string",
            "message_id": "string",
            "sent": "false",
            "sent_time": "string",
            "type": "string"
        },
        "min_coordinates": {"x": 643, "y": 1320},
        "max_coordinates": {"x": 54, "y": 30},
        "body": "base64_encoded_image_or_text"
    }

    Returns:
    JSON: Status of the operation.
    """
    global message_count, total_message_weight, start_time

    try:
        # Retrieve JSON payload from the HTTP POST request
        data = request.get_json()

        # Update counters
        message_count += 1

        # Calculate the size of the JSON data
        message_size = len(json.dumps(data))

        # Calculate elapsed time since the last message
        elapsed_time = time.time() - start_time

        # If less than one second has passed, accumulate the message size
        if elapsed_time < 1:
            total_message_weight += message_size
        else:
            # Log statistics after every second
            avg_message_weight = total_message_weight / message_count
            total_message_weight_kb = total_message_weight / 1024
            avg_message_weight_kb = avg_message_weight / 1024

            # Log statistics to the file
            print(f"\n")
            logger.info(f"Messages per second: {message_count / elapsed_time}")
            logger.info(f"Total message size: {total_message_weight_kb} kilobytes")
            logger.info(f"Average message size: {avg_message_weight_kb} kilobytes")

            # Reset counters and timers
            message_count = 1  # Set to 1 to avoid division by zero
            total_message_weight = message_size
            start_time = time.time()

        # Respond with a success status
        return jsonify({'status': 'success', 'message': 'Message received and processed successfully'})
    except Exception as e:
        # Log error message and respond with a failure status
        print("Error processing message:", str(e))
        logger.error("Error processing message: %s", str(e))
        return jsonify({'status': 'failure', 'message': 'Failed to process the message'}), 500


# Endpoint to receive operation results
@app.route('/receive_results', methods=['POST'])
def receive_results():
    """
    Endpoint to receive operation results.

    Expects a JSON payload with results details.

    Example payload:
    {
        "docker_container_status": "success",
        "cpp_program_status": "success"
    }

    Returns:
    JSON: Status of the operation.
    """
    try:
        data = request.get_json()
        # Process the received data
        docker_status = data.get('docker_container_status')
        cpp_status = data.get('cpp_program_status')

        if docker_status == 'success' and cpp_status == 'success':
            print("All operations successful")
            return jsonify({'status': 'success', 'message': 'All operations successful'})
        else:
            print("Some operations failed")
            return jsonify({'status': 'failure', 'message': 'Some operations failed'}), 500
    except Exception as e:
        print("Error processing results:", str(e))
        return jsonify({'status': 'failure', 'message': 'Failed to process the results'}), 500


# Endpoint to receive device IP address
@app.route('/receive_ip', methods=['POST'])
def receive_ip():
    """
    Endpoint to receive device IP address.

    Expects a JSON payload with the IP address.

    Example payload:
    {
        "ip_address": "192.168.1.1"
    }

    Returns:
    JSON: Status of the operation.
    """
    try:
        ip_address = request.json.get('ip_address')
        # Process the received IP address
        print("Received IP address:", ip_address)
        # You can add your validation logic here

        return jsonify({'status': 'success', 'message': 'IP address received and processed successfully'})
    except Exception as e:
        print("Error processing IP address:", str(e))
        return jsonify({'status': 'failure', 'message': 'Failed to process the IP address'}), 500


# Define the new endpoint to receive periodic health messages
@app.route('/receive_health', methods=['POST'])
def receive_health():
    """
    Endpoint to receive periodic health messages.

    Expects a JSON payload with health details.

    Example payload:
    {
        "status": "up",
        "timestamp": "2023-11-07 15:30:00",
        // Add more system/server information as needed
    }

    Returns:
    JSON: Status of the operation.
    """
    try:
        data = request.get_json()
        # Process the received health data
        # You can validate and print the contents here
        print("Received health information:", data)
        return jsonify({'status': 'success', 'message': 'Health information received and processed successfully'})
    except Exception as e:
        print("Error processing health information:", str(e))
        return jsonify({'status': 'failure', 'message': 'Failed to process the health information'}), 500


# Check if the specified port is already in use.
def is_port_in_use(port):
    """
    Check if the specified port is already in use.

    Parameters:
        - port (int): The port number to check.

    Returns:
        bool: True if the port is in use, False otherwise.
    """
    try:
        os.system(f"lsof -i:{port}")
        return True
    except:
        return False


# Kill the process using the specified port.
def kill_process_using_port(port):
    """
    Kill the process using the specified port.

    Parameters:
        - port (int): The port number of the process to be killed.
    """
    try:
        os.system(f"fuser -k {port}/tcp")
        print(f"Killed process using port {port}")
    except:
        print(f"Failed to kill process using port {port}")


# Run the Flask application.
def run_flask_app(port):
    """
    Run the Flask application.

    This function starts the Flask application on the specified port.

    Parameters:
        - port (int): The port number on which the Flask app will run.

    Returns:
        None
    """
    app.run(port=port, use_reloader=False, threaded=True)

if __name__ == '__main__':
    # Start the UDP message handler in a separate thread
    udp_thread = threading.Thread(target=handle_udp_message)
    udp_thread.daemon = True  # Set the thread as daemon
    udp_thread.start()
    logger.info(f"UDP message handler started ")
    print(f"UDP message handler started ")
    port = 5001

    # Check if the port is in use
    if is_port_in_use(port):
        # Kill the process using the port
        kill_process_using_port(port)

    # # Start the Flask app in a separate thread
    # flask_thread = threading.Thread(target=run_flask_app, args=(port,))
    # flask_thread.daemon = True  # Set the thread as daemon
    # flask_thread.start()


    # Run the Flask app
    app.run(port=port, use_reloader=False, threaded=True)

    # The following lines will be executed immediately
    logger.info(f"Server started on port {port}")
    print(f"Server started on port {port}")
