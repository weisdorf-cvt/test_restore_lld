import asyncio
import json
import multiprocessing
import time
import socket
import logging
import psutil
import requests
import configparser
import os
from flask import Flask, request, jsonify
from aio_pika import connect_robust, ExchangeType, IncomingMessage, Message
from botocore.exceptions import NoCredentialsError
from concurrent_log_handler import ConcurrentRotatingFileHandler
from botocore.exceptions import NoCredentialsError
from requests.exceptions import RequestException, ConnectionError
from multiprocessing import Manager

# Import the functions from the files
from camera_manager import CameraManager
from threads_manager import ThreadManager
from s3_cliant_manager import S3ClientManager
from docker_container_manager import DockerContainerManager
from server_manager import ServerManager

# Global flag to indicate threads should stop
stop_threads_flag = False

# Configure logging
log_file = './server_logs.log'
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

'''
@Review:Ben
------------
We load the Key from the Env Variable. 
Consider a logic that will load the requested Keys/token before usage. 
'''
# Global variable to store the `s3_client`
s3_client = S3ClientManager()
logger.info(s3_client)

# Initialize a manager to create shared objects
manager = Manager()
shared_data = manager.dict()

# Variable to track connection status
connection_status = False

# Declare the global variable here
sys_conf = None

# Instantiate the CameraManager class
camera_manager = CameraManager()

# Initialize app as a global variable
app = Flask(__name__)
server_manager = ServerManager(app, camera_manager)

# Sends a POST request to a specified endpoint with the computer's IP address.
def send_IP_to_cloud(action, url):
    """
    Sends a POST request to a specified endpoint with the computer's IP address.

    Args:
        action (str): The action to be included in the request.
        url (str): The URL of the endpoint to send the request to.

    Returns:
        str: A message indicating the status of the request.

    Raises:
        requests.exceptions.RequestException: If there is an issue with the HTTP request.
    """
    # Get the local IP address of the Jetson
    local_ip_address = socket.gethostbyname(socket.gethostname())

    endpoint = "/receive_ip"
    url += endpoint

    # Prepare the data to send in the POST request
    data = {
        'action': action,
        'ip_address': local_ip_address
        # Add more data as needed
    }

    try:
        # Send the POST request to the specified endpoint
        response = requests.post(url, json=data)
        response.raise_for_status()  # Raise an error for bad responses

        return f"Request sent to {url}. Response: {response.text}"

    except requests.exceptions.RequestException as req_err:
        return f"Error sending request to {url}: {req_err}"


# Read configuration values from a configuration file.
def read_config(file_path):
    """
    Read configuration values from a configuration file.

    Parameters:
        - file_path (str): The path to the configuration file. Default is 'config.conf'.

    Returns:
        dict: A dictionary containing the configuration values.
    """
    try:
        config = configparser.ConfigParser()
        config.read(file_path)

        # Extract configuration values into a dictionary
        sys_conf = {
            "aws_access_key_id": config.get('Credentials', 'AWS_ACCESS_KEY_ID'),
            "aws_secret_access_key": config.get('Credentials', 'AWS_SECRET_ACCESS_KEY'),
            "region_name": config.get('Credentials', 'AWS_REGION'),
            "s3_bucket_name": config.get('Credentials','S3_BUCKET_NAME'),
            "device_id": config.get('Credentials','DEVICE_ID'),
            "cloud_endpoint": config.get('Credentials','CLOUD_ENDPOINT'),
            "rabbitmq_host": config.get('Credentials','RABBITMQ_HOST'),
            "rabbitmq_port": config.get('Credentials','RABBITMQ_PORT'),
            "rabbitmq_username": config.get('Credentials','RABBITMQ_USERNAME'),
            "rabbitmq_password": config.get('Credentials','RABBITMQ_PASSWORD'),
            # Add more configuration values as needed
        }

        return {"status": "success", "config": sys_conf}

    except Exception as e:
        error_message = f"Failed to read configuration: {e}"
        logger.error(error_message)
        return {"status": "error", "message": error_message}


# Send results to a cloud endpoint.
def send_results_to_cloud(results, s3_client, cloud_endpoint):
    """
    Send results to a cloud endpoint and upload results to AWS S3.

    Args:
        results (dict): Results to be sent to the cloud.
        s3_cameras_processesclient (boto3.client): An instance of the S3 client.
        cloud_endpoint: cloud endpoint to send the results
    Raises:
        requests.RequestException: If a request to the cloud fails.
    """
    try:
        # Send a POST request with the results to the cloud endpoint
        endpoint = '/receive_results'
        url = cloud_endpoint + endpoint
        response = requests.post(url , json=results)
        response.raise_for_status()
        logger.info("Results sent to the cloud successfully.")

        # Upload results to AWS S3
        bucket_name = 'your-s3-bucket-name'
        object_key = 'path/to/results.json'  # Replace with the desired S3 object key

        # Convert results to JSON string
        results_json = json.dumps(results)

        # Upload to S3
        s3_client.put_object(Body=results_json, Bucket=bucket_name, Key=object_key)

        logger.info("Results uploaded to AWS S3 successfully.")
    except requests.RequestException as e:
        logger.error(f"Error sending results to the cloud: {e}")
        # Handle the error as needed
    except Exception as e:
        logger.error(f"Error uploading results to AWS S3: {e}")
        # Handle the error as needed


# Worker thread function.
def worker_thread(thread_name):
    """
    Worker thread function.

    Args:
        thread_name (str): Name of the thread.
    """
    try:
        while True:
            logger.info(f"Thread {thread_name} working...")
            time.sleep(1)
    except Exception as e:
        logger.error(f"Thread {thread_name} encountered an error: {e}")


# Creates camera processes using the CameraManager.
def create_camera_processes( num_processes=2):
    """
    Creates camera processes using the CameraManager.

    Parameters:
        - num_processes (int): The number of camera processes to create. Default is 3.

    Returns:
        dict: Status and message.
    """
    global camera_manager
    try:
        # Create camera processes
        for index in range(num_processes):
            camera_manager.create_camera_process(index)
        return {"status": "success", "message": f"Created {num_processes} camera processes"}, 200
    except Exception as e:
        # Handle any other exceptions that might occur
        logger.error(f"Error creating camera processes: {e}")
        return {"status": "error", "message": f"Error creating camera processes: {e}"}, 500


# Activates all camera processes managed by the CameraManager.
def activate_all_cameras():
    """
    Activates all camera processes managed by the CameraManager.

    Returns:
        dict: Status and message.
    """
    global camera_manager
    try:
        # Activate all camera processes
        activation_result = camera_manager.activate_all_cameras_processes()
        logger.info(activation_result)
        logger.info(camera_manager.cameras_processes)
        return {"status": "success", "message": "Activated all cameras"}, 200
    except Exception as e:
        # Handle any other exceptions that might occur
        logger.error(f"Error activating all cameras: {e}")
        return {"status": "error", "message": f"Error activating all cameras: {e}"}, 500


# Main function to run the program.
async def main():
    """
    Main function to run the program.
    """

    global sys_conf  # Use the global variable
    global camera_manager

    config_path = "~/Projects/Dodrio-local-server/Dodrio-local-server/pythonic_sender/config.conf"
    expanded_path = os.path.abspath(os.path.expanduser(config_path))
    logger.info(f"Absolute path to config file: {expanded_path}")

    result = read_config(expanded_path)

    if result["status"] == "success":
        sys_conf = result["config"]
      
    else:
        # Handle the error
        logger.error(result["message"])
        # Handle the error as needed, e.g., exit the script or use default values

    try:

        # Sends a POST request to a cloud endpoint with the computer's IP address.
        action_to_send = "some_action"

        # Access configuration values
        cloud_endpoint = sys_conf["cloud_endpoint"]
        
        result_message = send_IP_to_cloud(action_to_send, cloud_endpoint)
        logger.info(result_message)

        # Initialize DockerContainerManager
        docker_manager = DockerContainerManager()

        # Use check_and_start_docker_container method
        success, message = docker_manager.check_and_start_docker_container()
        logger.info(f"Success: {success}, Message: {message}")

        # Create an event to signal when threads have been started
        start_event = multiprocessing.Event()

         # Create a queue to signal when threads have been started
        queue = multiprocessing.Queue()

        # Instantiate the ThreadManager class
        threads_manager = ThreadManager(sys_conf, s3_client, app, start_event, queue)

        # Initializes and adds threads to the global list.
        threads_manager.initialize_threads()

        # Start threads from the provided list.
        threads_manager.start_threads_process()

        # Monitor and restart threads if needed.
        threads_manager.start_monitoring_process()

        # Creates camera processes using the CameraManager.
        create_camera_result = create_camera_processes()
        logger.info(create_camera_result)

        # Activates all camera processes managed by the CameraManager.
        activate_camera_result = activate_all_cameras()
        if activate_camera_result == 200:
            logger.info("All cameras have been activated successfully!")
        else:
            logger.error("Error cameras activated: %s", activate_camera_result)
        

        # Start the process to listen to S3 events
        # listen_to_s3_events_process = multiprocessing.Process(target=listen_to_s3_events, args=(s3_client, threads, start_event, queue))
        # listen_to_s3_events_process.start()

        # Assuming you want to send the results to the cloud
        # results = {'docker_container_status': 'success', 'cpp_program_status': 'success'}
        # send_results_to_cloud(results, s3_client, cloud_endpoint)

         # Infinite loop to keep the script running
        while True:
            logger.info("Main process working...")
            time.sleep(60)


    except KeyboardInterrupt:
        logger.info("Script interrupted. Performing cleanup...")
        # Stop the threads when interrupted
        threads_manager.stop_threads()

        # Change these lines in your main function
        for process in camera_manager.cameras_processes:
            if process is not None:
                if process.is_alive():
                    logger.info(f"closing process: {process}")

                    # Terminate processes
                    process.terminate()

                    # Join processes
                    process.join()

    finally:
        logger.info("Script exiting.")


# Use the if __name__ == "__main__" block to run the script
if __name__ == "__main__":
    asyncio.run(main())