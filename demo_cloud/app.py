import json
import time
from flask import Flask, request, jsonify
from flask_cors import CORS
import logging
import os
import signal
from concurrent_log_handler import ConcurrentRotatingFileHandler
import sys
# Configure logging
log_file = './cloud_logs.log'
print(f"Log file path: {log_file}")  # Add this line for debugging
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

        #  # Retrieve raw UDP data from the request
        # udp_data = request.get_data()

        # # Decode the UDP data (assuming it's JSON)
        # decoded_data = udp_data.decode('utf-8')

        # # Convert the decoded data to a Python dictionary
        # data = json.loads(decoded_data)


        # Update counters
        message_count += 1

        # total_message_weight += len(str(data))  # Modify this based on the actual data size

        # total_message_weight += sys.getsizeof(str(data))

        # Calculate the size of the JSON data
        message_size = len(json.dumps(data))
        total_message_weight += message_size

        # Calculate elapsed time
        elapsed_time = time.time() - start_time

        # Check if 10 seconds have passed
        if elapsed_time >= 10:
            # Calculate average message weight
            avg_message_weight = total_message_weight / message_count

            # Convert total message weight to kilobytes
            total_message_weight_kb = total_message_weight / 1024

            # Calculate average message weight in kilobytes
            avg_message_weight_kb = avg_message_weight / 1024

            # Log statistics to the file
            logger.info(f"Messages per second: {message_count / elapsed_time}")
            logger.info(f"Average message weight: {avg_message_weight} bytes")
            logger.info(f"Total message weight: {total_message_weight_kb} kilobytes")
            logger.info(f"Average message weight: {avg_message_weight_kb} kilobytes")

            # Reset counters and timers
            message_count = 0
            total_message_weight = 0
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

if __name__ == '__main__':
    port = 5001

    # Check if the port is in use
    if is_port_in_use(port):
        # Kill the process using the port
        kill_process_using_port(port)

    # Start the Flask app
    app.run(port=port)
    logger.info(f"Server started on port {port}")