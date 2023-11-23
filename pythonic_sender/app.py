import json
import multiprocessing
import threading
import time
import socket
import logging
from CameraManager import CameraManager
import psutil
import requests
import boto3
import configparser
import os
from flask import Flask, request, jsonify
from aio_pika import connect_robust, ExchangeType, IncomingMessage, Message
from botocore.exceptions import NoCredentialsError
from concurrent_log_handler import ConcurrentRotatingFileHandler
from botocore.exceptions import NoCredentialsError
from requests.exceptions import RequestException, ConnectionError

# Import the functions from the files
from processes import monitor_threads, start_threads, stop_threads, listen_to_s3_events
from docker_functions import check_and_start_docker_container
from cpp_functions import check_and_launch_cpp_program
from threads import update_connection_status_thread, start_flask_app_thread, create_s3_connection_thread, send_periodic_message_thread, receive_messages, check_and_launch_cpp_program_thread, run_async_function
from opening_the_cameras import activate_all_cameras_processes, close_all_cameras_processes, activate_camera_process_by_index, close_camera_process_by_index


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

# Initialize app as a global variable
app = Flask(__name__)

# Variable to track connection status
connection_status = False

# Declare the global variable here
sys_conf = None

# Instantiate the CameraManager class
camera_manager = CameraManager()

'''
@Review:Ben
------------
We load the Key from the Env Variable. 
Consider a logic that will load the requested Keys/token before usage. 
'''
# Global variable to store the `s3_client`
s3_client = None

# Your s3 object key
s3_object_key = 'server_health_info.json'  # You can adjust the object key as needed

# Declare threads as a global variable
threads = []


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

'''
@Review:Ben
------------
need to include the s3 initialization 
'''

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


# Handles incoming POST requests to the '/control' endpoint.
@app.route('/control', methods=['POST'])
def control():
    """
    Handles incoming POST requests to the '/control' endpoint.

    Returns:
        flask.Response: A JSON response indicating the status of the request.
    """
    data = request.get_json()
    action = data.get('action')

    if action:
        result = send_IP_to_cloud(action)
        return jsonify({'result': result})
    else:
        return jsonify({'error': 'Invalid request'})


# Endpoint to get detailed system information
@app.route('/system-info', methods=['GET'])
def system_info():
    """
    Endpoint to get detailed system information.

    Returns:
        dict: System information.
    """
    cpu_percent = psutil.cpu_percent()
    memory_info = psutil.virtual_memory()
    disk_usage = psutil.disk_usage('/')

    total_memory_bytes = memory_info.total

    # Convert total memory from bytes to gigabytes, megabytes, and bytes
    total_memory_gb = total_memory_bytes / (1024 ** 3)  # Bytes to Gigabytes
    total_memory_mb = total_memory_bytes / (1024 ** 2)  # Bytes to Megabytes
    total_memory_bytes_remainder = total_memory_bytes % (1024 ** 2)  # Remaining bytes

    # Format memory values with two decimal places
    total_memory_gb_formatted = '{:.2f}'.format(total_memory_gb)
    total_memory_mb_formatted = '{:.2f}'.format(total_memory_mb)
    total_memory_bytes_remainder_formatted = '{:.2f}'.format(total_memory_bytes_remainder)

    return jsonify({
        'cpu_percent': cpu_percent,
        'memory_info': {
            'total_memory_gb': total_memory_gb_formatted,
            'total_memory_mb': total_memory_mb_formatted,
            'total_memory_bytes_remainder': total_memory_bytes_remainder_formatted,
            'memory_percent': '{:.2f}'.format(memory_info.percent),
        },
        'disk_usage': {
            'total_disk_space': disk_usage.total,
            'used_disk_space': disk_usage.used,
            'free_disk_space': disk_usage.free,
            'disk_percent': disk_usage.percent,
        }
        # Add more details as needed
    })

'''
@Review:Ben
------------
Check inside docker_functions.py 
And fix message. 
'''
# Route to run the Docker container
@app.route('/run_docker_container', methods=['POST'])
def run_docker_container():
    """
    Endpoint to run the docker container.

    Returns:
        tuple: A tuple containing a JSON response and HTTP status code.
    """
    # Run the docker container
    # subprocess.Popen(['../build/main', 'decklink', '0'])
    check_and_start_docker_container()
    #REVIEW---------TOFIX----- its docker not C++
    return jsonify({'message': 'C++ output file launched'}), 200


# Endpoint to activate all camera processes
@app.route('/activate_all_cameras', methods=['POST'])
def activate_all_cameras_endpoint():
    """
    Activates all camera processes.

    Activates all camera processes using the 'activate_all_cameras_processes' function.
    Handles errors and logs messages accordingly.

    Returns:
        JSON: A JSON response containing the status and message.
    """
    return camera_manager.activate_all_cameras_processes()


# Endpoint to close all camera processes
@app.route('/close_all_cameras', methods=['POST'])
def close_all_cameras_endpoint():
    """
    Closes all camera processes.

    Closes all camera processes using the 'close_all_cameras_processes' function.
    Handles errors and logs messages accordingly.

    Returns:
        JSON: A JSON response containing the status and message.
    """
    return camera_manager.close_all_cameras_processes()


# Endpoint to activate a camera process by index
@app.route('/activate_camera/<int:index>', methods=['POST'])
def activate_camera_by_index_endpoint(index):
    """
    Activates a camera process by index.

    Activates the camera process at the specified index using the 'activate_camera_process_by_index' function.
    Handles errors and logs messages accordingly.

    Parameters:
        - index (int): Index of the camera process.

    Returns:
        JSON: A JSON response containing the status and message.
    """
    return camera_manager.activate_camera_by_index(index)


# Endpoint to close a camera process by index
@app.route('/close_camera/<int:index>', methods=['POST'])
def close_camera_by_index_endpoint(index):
    """
    Closes a camera process by index.

    Closes the camera process at the specified index using the 'close_camera_process_by_index' function.
    Handles errors and logs messages accordingly.

    Parameters:
        - index (int): Index of the camera process.

    Returns:
        JSON: A JSON response containing the status and message.
    """
    return camera_manager.close_camera_by_index(index)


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

'''
@Review:Ben
------------
Read in the next function the review and then come back to here 
'''
# Run the activation of camera processes.
def run_camera_activation():
    """
    Run the activation of camera processes.

    Creates camera processes, activates them, and captures any errors during the activation.

    Returns:
        Tuple[int, int]: A tuple containing the result (0 for success, 1 for failure) and the status code.
    """
    # A list of processes to open the cameras
    global cameras_processes

    # Process for activating camera number 0
    camera_opening_process_0 = multiprocessing.Process(target=check_and_launch_cpp_program, args=(0,))
    cameras_processes.append(camera_opening_process_0)

    # Process for activating camera number 1
    camera_opening_process_1 = multiprocessing.Process(target=check_and_launch_cpp_program, args=(1,))
    cameras_processes.append(camera_opening_process_1)

    # Process for activating camera number 2
    camera_opening_process_2 = multiprocessing.Process(target=check_and_launch_cpp_program, args=(2,))
    cameras_processes.append(camera_opening_process_2)

    try:
        # Activates all camera processes.
        result, status_code = activate_all_cameras_processes(cameras_processes)

        logger.info("result: %s", result)

        # Check the status code and take further actions
        if status_code == 200:
            logger.info("Activation was successful.")
        else:
            logger.error("Error occurred during activation.")

    except Exception as e:
        # Handle any other exceptions that might occur
        logger.error(f"Error: {e}")

    return result, status_code

'''
@Review:Ben
------------
not bad:
periodic_thread = threading.Thread(target=send_periodic_message_thread, daemon=True, args=(s3_client, cloud_endpoint, device_id, s3_bucket_name, s3_object_key), name="periodic_thread")
threads.append(periodic_thread)

can be better:
threads.append(threading.Thread(target=send_periodic_message_thread, daemon=True, args=(s3_client, cloud_endpoint, device_id, s3_bucket_name, s3_object_key), name="periodic_thread"))

explenation:
I understand that you assing a varibale to make it clear to the person that will read the code and it will be clear to him
but if he read the code there is a name for the thread. Like periodic_thread in thread.Thead(... name="Avi Zarmin Thread" )
And we can diractrly append it to the dictonary and avoid assing extra variable in the funtion 

go back the the function before
'''
# Initializes and adds threads to the global list.
def initialize_threads():
    """
    Initializes and adds threads to the global list.

    Returns:
        dict: Status and message.
    """
    global threads

   
    s3_bucket_name = sys_conf["s3_bucket_name"]
    device_id = sys_conf["device_id"]
    cloud_endpoint = sys_conf["cloud_endpoint"]

    try:
        # Add thread for checking internet connection
        internet_check_thread = threading.Thread(target=update_connection_status_thread, daemon=True, name="Internet-Check")
        threads.append(internet_check_thread)

        # Add Flask thread to the list
        flask_thread = threading.Thread(target=start_flask_app_thread, daemon=True, args=(app,), name="flask-thread")
        threads.append(flask_thread)

        # Add thread for creating S3 connection
        s3_connection_thread = threading.Thread(target=create_s3_connection_thread, daemon=True, args=("your_access_key", "your_secret_key", "your_region"), name="s3-connection-thread")
        # threads.append(s3_connection_thread)

        # Add thread for sending periodic messages
        periodic_thread = threading.Thread(target=send_periodic_message_thread, daemon=True, args=(s3_client, cloud_endpoint, device_id, s3_bucket_name, s3_object_key), name="periodic_thread")
        threads.append(periodic_thread)
        

        # Add thread for checking and launching the C++ program
        # cpp_program_thread = threading.Thread(target=check_and_launch_cpp_program_thread, daemon=True, name="Cpp-Program-Thread")
        # threads.append(cpp_program_thread)

        # Add thread for receive_messages
        receive_messages_thread = threading.Thread(
            target=run_async_function,
            args=(receive_messages, "images", "errors", s3_client, s3_bucket_name, cloud_endpoint),
            daemon=True,
            name="receive-messages-thread"
        )
        threads.append(receive_messages_thread)

        return {"status": "success", "message": "Initialized all threads"}, 200

    except Exception as e:
        logger.error(f"Error initializing threads: {e}")
        return {"status": "error", "message": f"Error initializing threads: {e}"}, 500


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
def create_camera_processes(camera_manager, num_processes=3):
    """
    Creates camera processes using the CameraManager.

    Parameters:
        - camera_manager (CameraManager): An instance of the CameraManager class.
        - num_processes (int): The number of camera processes to create. Default is 3.

    Returns:
        dict: Status and message.
    """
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
def activate_all_cameras(camera_manager):
    """
    Activates all camera processes managed by the CameraManager.

    Parameters:
        - camera_manager (CameraManager): An instance of the CameraManager class.

    Returns:
        dict: Status and message.
    """
    try:
        # Activate all camera processes
        activation_result = camera_manager.activate_all_cameras_processes()
        logger.info(activation_result)
        return {"status": "success", "message": "Activated all cameras"}, 200
    except Exception as e:
        # Handle any other exceptions that might occur
        logger.error(f"Error activating all cameras: {e}")
        return {"status": "error", "message": f"Error activating all cameras: {e}"}, 500


'''
@Review:Ben
------------
same like before.. you can use dictonaty if you want it to be more clear to you like we did with sys conf. 
example for that:
processes = {}

# Create processes and store them in the 'processes' dictionary
processes["start_process"] = multiprocessing.Process(target=start_threads, args=(threads, start_event, queue))
processes["monitor_process"] = multiprocessing.Process(target=monitor_threads, args=(threads, start_event, queue))

# Start processes using the dictionary
for name, process in processes.items():
    process.start()

# ...

# Terminate processes using the dictionary
for name, process in processes.items():
    process.terminate()

now about this:
cloud_endpoint = sys_conf["cloud_endpoint"]
result_message = send_IP_to_cloud(action_to_send, cloud_endpoint)

its can be this:
result_message = send_IP_to_cloud(action_to_send, sys_conf["cloud_endpoint"])

we load it to sys_conf because of that. its provide interface 
to use the configurations.
'''
# Main function to run the program.
def main():
    """
    Main function to run the program.
    """

    global sys_conf  # Use the global variable
    global camera_manager

    # Declare the variable here
    start_process = None
    monitor_process = None
    receive_messages_thread = None  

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

        # Check and start the Docker container
        success, message = check_and_start_docker_container()
        logger.info(f"Success: {success}, Message: {message}")
        
        # Initializes and adds threads to the global list.
        result, status_code = initialize_threads()

        # Check the status code and take further actions
        if status_code == 200:
            logger.info("Initialization of threads was successful: %s", result)
        else:
            logger.error("Error occurred during thread initialization: %s", result)
        
        # Create an event to signal when threads have been started
        start_event = multiprocessing.Event()

         # Create a queue to signal when threads have been started
        queue = multiprocessing.Queue()

        # Create a process to start threads
        start_process = multiprocessing.Process(target=start_threads, args=(threads, start_event, queue))
        start_process.start()

        # Create a process to monitor and restart threads
        monitor_process = multiprocessing.Process(target=monitor_threads, args=(threads, start_event, queue))
        monitor_process.start()

        # Creates camera processes using the CameraManager.
        create_result = create_camera_processes(camera_manager)
        logger.info(create_result)

        # Activates all camera processes managed by the CameraManager.
        activate_result = activate_all_cameras(camera_manager)
        logger.info(activate_result)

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
        stop_threads(threads)
        # Change these lines in your main function
        # Terminate processes
        for process in camera_manager.cameras_processes:
            process.terminate()
        # Join processes
        for process in camera_manager.cameras_processes:
            process.join()

    finally:
        # Cleanup: Terminate processes
        if start_process:
            start_process.terminate()
        if monitor_process:
            monitor_process.terminate()
        logger.info("Script exiting.")


# Use the if __name__ == "__main__" block to run the script
if __name__ == "__main__":
    main()