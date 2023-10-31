import asyncio
from io import BytesIO
import json
import multiprocessing
import threading
import time
import socket
import logging
import psutil
import requests
import boto3
import subprocess
import configparser
import os
from flask import Flask, request, jsonify
from aio_pika import connect_robust, ExchangeType, IncomingMessage, Message
from botocore.exceptions import NoCredentialsError

# Import the functions from the files
from processes import monitor_threads, start_threads, stop_threads
from cpp_functions import check_and_launch_cpp_program
from docker_functions import check_and_start_docker_container
from threads import update_connection_status_thread, start_flask_app_thread, create_s3_connection_thread, send_periodic_message_thread, receive_messages_thread

# Global flag to indicate threads should stop
stop_threads_flag = False

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize app as a global variable
app = Flask(__name__)

# Global variable to store the `s3_client`
s3_client = None

# Your s3 object key
s3_object_key = 'server_health_info.json'  # You can adjust the object key as needed


# Read configuration values from a configuration file.
def read_config(file_path='config.conf'):
    """
    Read configuration values from a configuration file.

    Parameters:
        - file_path (str): The path to the configuration file. Default is 'config.conf'.

    Returns:
        - configparser.ConfigParser: A ConfigParser object containing the configuration values.
    """
    config = configparser.ConfigParser()
    config.read(file_path)
    
    config = configparser.ConfigParser()
    config.read(file_path)
   
    return config


# #  Start the Flask app.
# def start_flask_app_thread():
#     """
#     Start the Flask app.

#     Returns:
#         bool: True if the app starts successfully, False otherwise.
#     """
#     try:
#          # Run the Flask app
#         app.run(port=5000)
#         logger.info("Server started in port 5000")
#         return True
#     except Exception as e:
#         logger.error(f"Failed to start Flask app: {e}")
#         return False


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


# # Periodically checks the connection status and updates the global variable connection_status.
# def update_connection_status_thread():
#     """
#     Periodically checks the connection status and updates the global variable `connection_status`.
#     """
#     try:
#         while True:
#             # Check the connection status
#             connection_status = check_connection()
#             time.sleep(5)
#     except Exception as e:
#         logger.error(f"Connection status thread encountered an error: {e}")


# #Attempts to connect to a remote server to test the network connection.
# def check_connection():
#     """
#     Attempts to connect to a remote server to test the network connection.

#     Returns:
#         bool: True if connected, False otherwise.
#     """
#     try:
#         # Connect to a remote server to test the connection
#         socket.create_connection(("www.google.com", 80))
#         logger.info("Internet is connected.")
#         return True
#     except OSError:
#         logger.warning("Internet is not connected.")
#         return False


# # Creates and returns an S3 client.
# async def create_s3_client(access_key_id, secret_access_key, region_name):
#     """
#     Creates and returns an S3 client.

#     Args:
#         access_key_id (str): AWS access key ID.
#         secret_access_key (str): AWS secret access key.
#         region_name (str): AWS region name.

#     Returns:
#         boto3.client: An instance of the S3 client.
#     """
#     return boto3.client('s3', aws_access_key_id=access_key_id, aws_secret_access_key=secret_access_key, region_name=region_name)


# # New thread function for creating S3 connection
# def create_s3_connection_thread(access_key_id, secret_access_key, region_name):
#     """
#     Thread function for creating an S3 connection.

#     Args:
#         access_key_id (str): AWS access key ID.
#         secret_access_key (str): AWS secret access key.
#         region_name (str): AWS region name.

#     Returns:
#         bool: Success status.
#         boto3.client: An instance of the S3 client.    
#     """

#     global s3_client  # Access the global variable
#     success = False

#     try:
#         s3_client = asyncio.run(create_s3_client(access_key_id, secret_access_key, region_name))
#         logger.info("S3 client created successfully.")
#         success = True
#     except Exception as e:
#         logger.error(f"Failed to create S3 client: {e}")

#     return success, s3_client


# # Function to send a periodic message to the cloud about the server's health.
# def send_periodic_message_thread(s3_client, cloud_endpoint, device_id, s3_bucket_name):
#     """
#     Function to send a periodic message to the cloud about the server's health.

#     This function runs in a background thread and sends a message every 10 minutes.

#      Args:
#         s3_client (boto3.client): An instance of the S3 client.
#         cloud_endpoint (str): The endpoint to send data to in the cloud.
#         device_id (str): Unique identifier for the server or device.
#         s3_bucket_name (str): The name of the S3 bucket to upload health information to.
#     """
#     while True:
#         try:
#              # Collect information about the server and system
#             server_info = {
#                 'status': 'up',
#                 'timestamp': time.strftime("%Y-%m-%d %H:%M:%S"),
#                 # Add more system/server information as needed
#             }

#             # Replace 'your-cloud-endpoint' with the actual endpoint to send data
#             try:
#                 # Send information to the cloud
#                 response = requests.post(cloud_endpoint, device_id, json=server_info)
#                 response.raise_for_status()  # Raise an error for bad responses
#                 logger.info("Health information sent to the cloud. Response: {response.text}")

#             except Exception as e:
#                 logger.error(f"Error sending health information: {e}")

#             try:
            
#                 # Upload information to S3
#                 s3_client.put_object(
#                     Bucket=s3_bucket_name,
#                     Key=s3_object_key,
#                     Body=json.dumps(server_info),
#                     ContentType='application/json'
#                 )

#                 logger.info("Health information uploaded to S3 successfully")

#             except NoCredentialsError:
#                 logger.error("AWS credentials not available. Unable to upload data to S3.")
#             except Exception as e:
#                  logger.error("Error uploading health information to S3: {e}")


#             # Sleep for 10 minutes
#             time.sleep(600)

#         except Exception as e:
#             import traceback
#             traceback.print_exc()
#             logger.error(f"An error occurred: {e}")


# # Connects to RabbitMQ, declares exchanges and queues, and consumes messages.
# async def receive_messages_thread(queue_name: str, error_queue_name: str, s3_client, s3_bucket_name, cloud_endpoint) -> None:
#     """
#     Connects to RabbitMQ, declares exchanges and queues, and consumes messages.

#     Args:
#         queue_name (str): The name of the queue for normal messages.
#         error_queue_name (str): The name of the queue for error messages.
#         s3_client (boto3.client): An instance of the S3 client.
#         s3_bucket_name (str): The name of the S3 bucket to upload health information to.
#         cloud_endpoint: cloud endpoint to send the messages.
#     """
#     # Connect to RabbitMQ and open a channel
#     try:
#         connection = await connect_robust("amqp://guest:guest@localhost/")
#         channel = await connection.channel()
#     except ConnectionError:
#         logger.error("Failed to connect to RabbitMQ")
#         return

#     # Create an exchange and a queue, and bind them together
#     exchange = await channel.declare_exchange("images-exchange", ExchangeType.FANOUT)
#     queue = await channel.declare_queue(queue_name, durable=False)
#     global error_exchange
#     global error_queue
#     error_exchange = await channel.declare_exchange("error-exchange", ExchangeType.FANOUT)
#     error_queue = await channel.declare_queue(error_queue_name, durable=True)

#     await queue.bind(exchange)
#     await error_queue.bind(error_exchange)

#     # Set up a callback to process messages as they are received
#     async def message_callback(message: IncomingMessage):
#         """
#         Callback function to process incoming messages.

#         Args:
#             message (IncomingMessage): The incoming message.
#         """
#         # Process the message
#         await process_message(message, s3_client, s3_bucket_name, cloud_endpoint)

#     # Start consuming messages from the queue
#     global connection_status
#     connection_status = await check_connection()
#     if connection_status:
#         await error_queue.consume(message_callback)
#     await queue.consume(message_callback)

#     # Wait indefinitely
#     event = asyncio.Event()
#     while not event.is_set():
#         try:
#             await asyncio.sleep(1)
#         except asyncio.CancelledError:
#             break

#     # Close the channel and connection
#     await channel.close()
#     await connection.close()


# # Sending using the TCP protocol
# async def process_message(message: IncomingMessage, s3_client, s3_bucket_name, cloud_endpoint) -> None:
#     """
#     Processes an incoming message by sending it using the TCP protocol.

#     Args:
#         message (IncomingMessage): The incoming message.
#         s3_client (boto3.client): An instance of the S3 client.
#         s3_bucket_name (str): The name of the S3 bucket to upload health information to.
#         cloud_endpoint: cloud endpoint to send the messages.
#     """
#     # Get the body and headers from the message
#     message_body = message.body
#     message_headers = message.headers

#     if connection_status:
#         try:
#             logger.info("Processing message with headers: %s", message_headers)

#             # Check if message_headers exist before using it
#             if message_headers:
#                 # Create headers for the POST request
#                 custom_headers = {'Content-Type': 'application/json'}

#                 # Send the POST request with both message data and headers
#                 response = requests.post(
#                     cloud_endpoint + '/upload',
#                     json=message_body,
#                     headers={**custom_headers, **message_headers}
#                 )

#                 if response.status_code == 200:
#                     logger.info("Data uploaded successfully")
#                 else:
#                     logger.error("Error uploading data - HTTP Status Code: %s", response.status_code)

#                 # Use the S3 client to upload the data to an S3 bucket
#                 s3_object_key = f'{message_headers["type"]}/{message_headers["lat"]}_{message_headers["lon"]}.json'
#                 s3_client.upload_fileobj(
#                     BytesIO(json.dumps(message_body).encode('utf-8')),
#                     s3_bucket_name,
#                     s3_object_key
#                 )

#                 logger.info("Data uploaded to S3 successfully")

#         except NoCredentialsError:
#             logger.error("AWS credentials not available. Unable to upload data to S3.")

#         except Exception as e:
#             logger.error("Error uploading data: %s", e)
#     else:
#         logger.error("CONNECTION ERROR PUBLISHING TO ERROR QUEUE!")
#         await error_queue.bind(error_exchange)
#         error_message = Message(body=message_body, headers=message_headers)
#         error_message.expiration = 60
#         await error_exchange.publish(error_message, routing_key="errors")

#     # Acknowledge the message
#     await message.ack()


# # Sending using the UDP protocol
# async def process_udp_message(message: IncomingMessage, s3_client, s3_bucket_name, cloud_endpoint) -> None:
#     """
#     Processes an incoming message by sending it using the UDP protocol.

#     Args:
#         message (IncomingMessage): The incoming message.
#         s3_client (boto3.client): An instance of the S3 client.
#         s3_bucket_name (str): The name of the S3 bucket to upload health information to.
#         cloud_endpoint: cloud endpoint to send the messages.
#     """
#     # Get the body and headers from the message
#     message_body = message.body
#     message_headers = message.headers

#     if connection_status:
#         try:
#             logger.info("Processing UDP message with headers: %s", message_headers)

#             # Check if message_headers exist before using it
#             if message_headers:
#                 # Combine headers and body into a dictionary
#                 data = {'headers': message_headers, 'body': message_body}

#                 # Convert the dictionary to a JSON string
#                 json_data = json.dumps(data)

#                 # Send the data using UDP
#                 udp_host = '127.0.0.1'  # Replace with the actual UDP server address
#                 udp_port = 12345  # Replace with the actual UDP server port
#                 with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp_socket:
#                     # udp_socket.sendto(json_data.encode(), (udp_host, udp_port))
#                     udp_socket.sendto(json_data.encode(), (cloud_endpoint + '/upload'))

#                 logger.info("Data sent via UDP to %s:%s", udp_host, udp_port)
#                 logger.info("Data sent via UDP to %s:%s", cloud_endpoint + '/upload')

#                 # Use the S3 client to upload the data to an S3 bucket
#                 s3_object_key = f'{message_headers["type"]}/{message_headers["lat"]}_{message_headers["lon"]}.json'
#                 s3_client.upload_fileobj(
#                     BytesIO(json.dumps(data).encode('utf-8')),
#                     s3_bucket_name,
#                     s3_object_key
#                 )

#                 logger.info("Data uploaded to S3 successfully")

#         except NoCredentialsError:
#             logger.error("AWS credentials not available. Unable to upload data to S3.")

#         except Exception as e:
#             logger.error("Error sending data via UDP: %s", e)
#             return
#     else:
#         logger.error("CONNECTION ERROR PUBLISHING TO ERROR QUEUE!")

#         await error_queue.bind(error_exchange)
#         error_message = Message(body=message_body, headers=message_headers)
#         error_message.expiration = 60
#         await error_exchange.publish(error_message, routing_key="errors")

#     # Acknowledge the message
#     await message.ack()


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
    return jsonify({'message': 'C++ output file launched'}), 200


# # Check if the Docker container is running, and start it if not.
# def check_and_start_docker_container():
#     """
#     Check if the Docker container is running, and start it if not.

#     Records the result of the operation and sends a POST request to a cloud address.

#     Returns:
#         tuple: A tuple containing success flag (bool) and a message (str).
#     """
#     try:
#         # Check if the Docker container is running
#         if not subprocess.run(['docker', 'container', 'ls', '--format', '{{.Names}}'], capture_output=True, text=True).stdout.strip():
#             # If not running, check if it exists
#             if subprocess.run(['docker', 'container', 'ls', '-a', '--format', '{{.Names}}'], capture_output=True, text=True).stdout.strip():
#                 # If it exists, start the Docker container
#                 subprocess.run(['docker', 'start', 'dodrio-rabbit'])
#                 logger.info("Docker container started successfully.")
#                 return True, "Docker container started successfully."
#             else:
#                 # If it does not exist, run the Docker container
#                 subprocess.run(['sudo', 'docker', 'run', '-d', '--name', 'dodrio-rabbit', '--ip', '0.0.0.0', '-p' , '15672:15672', '-p', '5672:5672', 'a389a296ebd2'])
#                 logger.info("Docker container created and started successfully.")
#                 return True, "Docker container created and started successfully."
#         else:
#             logger.info("Docker container is already running.")
#             return True, "Docker container is already running."
#     except subprocess.CalledProcessError as e:
#         logger.error(f"Error checking and starting Docker container: {e}")
#         # Handle the error as needed
#         return False, f"Error checking and starting Docker container: {e}"


# Route to run the C++ output file
@app.route('/run_cpp_output', methods=['POST'])
def run_cpp_output():
    """
    Endpoint to run the C++ output file.

    Returns:
        tuple: A tuple containing a JSON response and HTTP status code.
    """
    # Run the C++ output file
    # subprocess.Popen(['../build/main', 'decklink', '0'])
    check_and_launch_cpp_program()
    return jsonify({'message': 'C++ output file launched'}), 200


# # Check if the C++ program is running, and launch it if not.
# def check_and_launch_cpp_program():
#     """
#     Check if the C++ program is running, and launch it if not.

#     Records the result of the operation and sends a POST request to a cloud address.

#     Returns:
#         tuple: A tuple containing success flag (bool) and a message (str).
#     """
#     try:
#         # Check if the C++ program is running
#         if not subprocess.run(['pgrep', '-f', './main decklink 0'], capture_output=True).stdout.strip():
#             if not subprocess.run(['pgrep', '-f', './main decklink 1'], capture_output=True).stdout.strip():
#                 # If neither decklink 0 nor decklink 1 is running, launch decklink 0
#                 subprocess.run(['../build/main', 'decklink', '0'])
#                 return True, "C++ program launched successfully."
#             else:
#                 # If decklink 1 is running, launch decklink 2
#                 subprocess.run(['../build/main', 'decklink', '2'])
#                 return True, "C++ program launched successfully."
#         else:
#             # If decklink 0 is running, launch decklink 1
#             subprocess.run(['../build/main', 'decklink', '1'])
#             return True, "C++ program launched successfully."
#     except subprocess.CalledProcessError as e:
#         logger.error(f"Error checking and launching C++ program: {e}")
#         # Handle the error as needed
#         return False, f"Error checking and launching C++ program: {e}"


# Send results to a cloud endpoint.
def send_results_to_cloud(results, s3_client, cloud_endpoint):
    """
    Send results to a cloud endpoint and upload results to AWS S3.

    Args:
        results (dict): Results to be sent to the cloud.
        s3_client (boto3.client): An instance of the S3 client.
        cloud_endpoint: cloud endpoint to send the results
    Raises:
        requests.RequestException: If a request to the cloud fails.
    """
    try:
        # Send a POST request with the results to the cloud endpoint
        response = requests.post(cloud_endpoint, json=results)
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


# # Start threads from the provided list.
# def start_threads(threads, start_event, queue):
#     """
#     Start threads from the provided list.

#     Args:
#         threads (list): List of threads to start.
#         start_event (multiprocessing.Event): Event to signal when threads have been started.
#         queue (multiprocessing.Queue): Queue to wait for threads to be started.
#     """
#     try:
#         for thread in threads:
#             thread.start()
#             logger.info(f"Thread {thread.name} is running!")
#         queue.put("Threads started")  # Signal that threads have been started
#         start_event.set()  # Signal that threads have been started
#     except Exception as e:
#         logger.error(f"Error starting threads: {e}")


# # Function to stop threads
# def stop_threads(threads):
#     """
#     Stop threads gracefully.

#     Args:
#         threads (list): List of threads to stop.
#     """
#     global stop_threads_flag
#     stop_threads_flag = True

#     try:
#         # Wait for each thread to finish
#         for thread in threads:
#             thread.join()
#             logger.info(f"Thread {thread.name} has stopped.")
#     except Exception as e:
#         logger.error(f"Error stopping threads: {e}")


# # Monitor and restart threads if needed.
# def monitor_threads(threads, start_event, queue):
#     """
#     Monitor and restart threads if needed.

#     Args:
#         threads (list): List of threads to monitor.
#         start_event (multiprocessing.Event): Event to wait for threads to be started.
#         queue (multiprocessing.Queue): Queue to wait for threads to be started.
#     """
#     queue.get()  # Wait for the signal that threads have been started
#     start_event.wait()  # Wait for threads to be started
#     try:
#         while True:
#             for thread in threads:
#                 if not thread.is_alive():
#                     logger.warning(f"Thread {thread.name} is not running. Restarting...")
#                     try:
#                         new_thread = threading.Thread(target=thread._target, args=thread._args, daemon=True, name=thread.name)
#                         new_thread.start()
#                         threads[threads.index(thread)] = new_thread
#                         logger.info(f"Thread {thread.name} restarted successfully.")
#                     except Exception as e:
#                         logger.error(f"Error restarting thread {thread.name}: {e}")
#             time.sleep(5)
#     except Exception as e:
#         logger.error(f"Error monitoring threads: {e}")


# Main function to run the program.
def main():
    """
    Main function to run the program.
    """
    # Declare the variable here
    start_process = None
    monitor_process = None
    receive_messages_thread = None  

    try:

        # Read the configuration
        config = read_config()

        # Access configuration values
        aws_access_key_id = config.get('Credentials', 'AWS_ACCESS_KEY_ID')
        aws_secret_access_key = config.get('Credentials', 'AWS_SECRET_ACCESS_KEY')
        region_name = config.get('Credentials', 'AWS_REGION')
        s3_bucket_name = config.get('Credentials','S3_BUCKET_NAME')
        device_id = config.get('Credentials','DEVICE_ID')
        cloud_endpoint = config.get('Credentials','CLOUD_ENDPOINT')
        rabbitmq_host = config.get('Credentials','RABBITMQ_HOST')
        rabbitmq_port = config.get('Credentials','RABBITMQ_PORT')
        rabbitmq_username = config.get('Credentials','RABBITMQ_USERNAME')
        rabbitmq_password = config.get('Credentials','RABBITMQ_PASSWORD')

    except Exception as e:
        logger.error(f"Failed to access values from the configuration: {e}")
        # Handle the error as needed, e.g., exit the script or use default values

    try:

        # Check and start the Docker container
        success, message = check_and_start_docker_container()
        logger.info(f"Success: {success}, Message: {message}")

        # Check and launch the C++ program
        success, message = check_and_launch_cpp_program()
        logger.info(f"Success: {success}, Message: {message}")
        
        # List of threads
        threads = []

         # Add thread for checking internet connection
        internet_check_thread = threading.Thread(target=update_connection_status_thread, daemon=True, name="Internet-Check")
        threads.append(internet_check_thread)

        # Add Flask thread to the list
        flask_thread = threading.Thread(target=start_flask_app_thread, daemon=True, args=(app), name="flask-thread")
        threads.append(flask_thread)

        # Add thread for creating S3 connection
        s3_connection_thread = threading.Thread(target=create_s3_connection_thread, daemon=True, args=("your_access_key", "your_secret_key", "your_region"), name="s3-connection-thread")
        threads.append(s3_connection_thread)

        # Add thread forfor sending periodic messages
        periodic_thread = threading.Thread(target=send_periodic_message_thread, daemon=True, args=(s3_client, cloud_endpoint, device_id, s3_bucket_name, s3_object_key), name="periodic_thread")
        threads.append(periodic_thread)

        # asyncio.create_task(update_connection_status_thread())

         # Add thread for receive_messages
        receive_messages_thread = threading.Thread(
            target=receive_messages_thread,
            args=("images", "errors", s3_client, s3_bucket_name, cloud_endpoint),
            daemon=True,
            name="receive-messages-thread"
        )
        threads.append(receive_messages_thread)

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

        # Assuming you want to send the results to the cloud
        results = {'docker_container_status': 'success', 'cpp_program_status': 'success'}
        send_results_to_cloud(results, s3_client, cloud_endpoint)


         # Infinite loop to keep the script running
        while True:
            logger.info("Main process working...")
            time.sleep(60)


    except KeyboardInterrupt:
        logger.info("Script interrupted. Performing cleanup...")
        # Stop the threads when interrupted
        stop_threads(threads)
        # Add any cleanup or termination actions here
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

