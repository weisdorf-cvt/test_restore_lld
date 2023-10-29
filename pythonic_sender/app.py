import asyncio
import json
import socket
import subprocess
import threading
import time
import requests
import boto3
import logging
from aio_pika import connect_robust, ExchangeType, IncomingMessage, Message
from flask import Flask, request, jsonify
from config import RABBITMQ_HOST, RABBITMQ_PORT, RABBITMQ_USERNAME, RABBITMQ_PASSWORD, AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_REGION, S3_BUCKET_NAME, CLOUD_ENDPOINT, DEVICE_ID
from io import BytesIO
from botocore.exceptions import NoCredentialsError

# Create an S3 client
#s3 = boto3.client('s3', aws_access_key_id=AWS_ACCESS_KEY_ID, aws_secret_access_key=AWS_SECRET_ACCESS_KEY, region_name=AWS_REGION)

app = Flask(__name__)

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Your S3 bucket name
s3_bucket_name = S3_BUCKET_NAME

s3_object_key = 'server_health_info.json'  # You can adjust the object key as needed

# Define global variable
connection_status = False

# Creates and returns an S3 client.
async def create_s3_client(access_key_id, secret_access_key, region_name):
    """
    Creates and returns an S3 client.

    Args:
        access_key_id (str): AWS access key ID.
        secret_access_key (str): AWS secret access key.
        region_name (str): AWS region name.

    Returns:
        boto3.client: An instance of the S3 client.
    """
    return boto3.client('s3', aws_access_key_id=access_key_id, aws_secret_access_key=secret_access_key, region_name=region_name)


# Periodically checks the connection status and updates the global variable connection_status.
async def update_connection_status():
    """
    Periodically checks the connection status and updates the global variable `connection_status`.
    """
    while True:
        # Check the connection status
        connection_status = await check_connection()
        await asyncio.sleep(5)


#Attempts to connect to a remote server to test the network connection.
async def check_connection():
    """
    Attempts to connect to a remote server to test the network connection.

    Returns:
        bool: True if connected, False otherwise.
    """
    try:
        # Connect to a remote server to test the connection
        socket.create_connection(("www.google.com", 80))
        logger.info("Connected")
        return True
    except OSError:
        logger.error("Not Connected")
        return False


# Connects to RabbitMQ, declares exchanges and queues, and consumes messages.
async def receive_messages(queue_name: str, error_queue_name: str, s3_client) -> None:
    """
    Connects to RabbitMQ, declares exchanges and queues, and consumes messages.

    Args:
        queue_name (str): The name of the queue for normal messages.
        error_queue_name (str): The name of the queue for error messages.
        s3_client (boto3.client): An instance of the S3 client.
    """
    # Connect to RabbitMQ and open a channel
    try:
        connection = await connect_robust("amqp://guest:guest@localhost/")
        channel = await connection.channel()
    except ConnectionError:
        print("Failed to connect to RabbitMQ")
        return

    # Create an exchange and a queue, and bind them together
    exchange = await channel.declare_exchange("images-exchange", ExchangeType.FANOUT)
    queue = await channel.declare_queue(queue_name, durable=False)
    global error_exchange
    global error_queue
    error_exchange = await channel.declare_exchange("error-exchange", ExchangeType.FANOUT)
    error_queue = await channel.declare_queue(error_queue_name, durable=True)

    await queue.bind(exchange)
    await error_queue.bind(error_exchange)

    # Set up a callback to process messages as they are received
    async def message_callback(message: IncomingMessage):
        """
        Callback function to process incoming messages.

        Args:
            message (IncomingMessage): The incoming message.
        """
        # Process the message
        await process_message(message, s3_client)

    # Start consuming messages from the queue
    global connection_status
    connection_status = await check_connection()
    if connection_status:
        await error_queue.consume(message_callback)
    await queue.consume(message_callback)

    # Wait indefinitely
    event = asyncio.Event()
    while not event.is_set():
        try:
            await asyncio.sleep(1)
        except asyncio.CancelledError:
            break

    # Close the channel and connection
    await channel.close()
    await connection.close()


# Sending using the TCP protocol
async def process_message(message: IncomingMessage, s3_client) -> None:
    """
    Processes an incoming message by sending it using the TCP protocol.

    Args:
        message (IncomingMessage): The incoming message.
        s3_client (boto3.client): An instance of the S3 client.
    """
    # Get the body and headers from the message
    message_body = message.body
    message_headers = message.headers

    if connection_status:
        try:
            logger.info("Processing message with headers: %s", message_headers)
            print("YAS")

            # Check if message_headers exist before using it
            if message_headers:
                # Create headers for the POST request
                custom_headers = {'Content-Type': 'application/json'}

                # Send the POST request with both message data and headers
                response = requests.post(
                    'http://your-server-url/upload',
                    json=message_body,
                    headers={**custom_headers, **message_headers}
                )

                if response.status_code == 200:
                    logger.info("Data uploaded successfully")
                    print("Data uploaded successfully")
                else:
                    logger.error("Error uploading data - HTTP Status Code: %s", response.status_code)
                    print(f"Error uploading data - HTTP Status Code: {response.status_code}")

                # Use the S3 client to upload the data to an S3 bucket
                s3_object_key = f'{message_headers["type"]}/{message_headers["lat"]}_{message_headers["lon"]}.json'
                s3_client.upload_fileobj(
                    BytesIO(json.dumps(message_body).encode('utf-8')),
                    s3_bucket_name,
                    s3_object_key
                )

                logger.info("Data uploaded to S3 successfully")
                print("Data uploaded to S3 successfully")

        except NoCredentialsError:
            logger.error("AWS credentials not available. Unable to upload data to S3.")
            print("AWS credentials not available. Unable to upload data to S3.")

        except Exception as e:
            logger.error("Error uploading data: %s", e)
            print(f"Error uploading data: {e}")
    else:
        logger.error("CONNECTION ERROR PUBLISHING TO ERROR QUEUE!")
        print("CONNECTION ERROR PUBLISHING TO ERROR QUEUE!")
        await error_queue.bind(error_exchange)
        error_message = Message(body=message_body, headers=message_headers)
        error_message.expiration = 60
        await error_exchange.publish(error_message, routing_key="errors")

    # Acknowledge the message
    await message.ack()


# Sending using the UDP protocol
async def process_udp_message(message: IncomingMessage, s3_client) -> None:
    """
    Processes an incoming message by sending it using the UDP protocol.

    Args:
        message (IncomingMessage): The incoming message.
        s3_client (boto3.client): An instance of the S3 client.
    """
    # Get the body and headers from the message
    message_body = message.body
    message_headers = message.headers

    if connection_status:
        try:
            logger.info("Processing UDP message with headers: %s", message_headers)
            print("YAS")

            # Check if message_headers exist before using it
            if message_headers:
                # Combine headers and body into a dictionary
                data = {'headers': message_headers, 'body': message_body}

                # Convert the dictionary to a JSON string
                json_data = json.dumps(data)

                # Send the data using UDP
                udp_host = '127.0.0.1'  # Replace with the actual UDP server address
                udp_port = 12345  # Replace with the actual UDP server port
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp_socket:
                    udp_socket.sendto(json_data.encode(), (udp_host, udp_port))

                logger.info("Data sent via UDP to %s:%s", udp_host, udp_port)
                print(f"Data sent via UDP to {udp_host}:{udp_port}")

                # Use the S3 client to upload the data to an S3 bucket
                s3_object_key = f'{message_headers["type"]}/{message_headers["lat"]}_{message_headers["lon"]}.json'
                s3_client.upload_fileobj(
                    BytesIO(json.dumps(data).encode('utf-8')),
                    s3_bucket_name,
                    s3_object_key
                )

                logger.info("Data uploaded to S3 successfully")
                print("Data uploaded to S3 successfully")

        except NoCredentialsError:
            logger.error("AWS credentials not available. Unable to upload data to S3.")
            print("AWS credentials not available. Unable to upload data to S3.")

        except Exception as e:
            logger.error("Error sending data via UDP: %s", e)
            print(f"Error sending data via UDP: {e}")
            return
    else:
        logger.error("CONNECTION ERROR PUBLISHING TO ERROR QUEUE!")
        print("CONNECTION ERROR PUBLISHING TO ERROR QUEUE!")

        await error_queue.bind(error_exchange)
        error_message = Message(body=message_body, headers=message_headers)
        error_message.expiration = 60
        await error_exchange.publish(error_message, routing_key="errors")

    # Acknowledge the message
    await message.ack()


# Health check route
@app.route('/health', methods=['GET'])
def health_check():
    """
    Health check route to determine if the server is active.
    """
    if connection_status:
        return jsonify({'status': 'ok', 'device ID' : DEVICE_ID}), 200
    else:
        return jsonify({'status': 'error', 'message': 'Connection error',  'device ID' : DEVICE_ID}), 500


# Function to send a periodic message to the cloud about the server's health.
def send_periodic_message(s3_client):
    """
    Function to send a periodic message to the cloud about the server's health.

    This function runs in a background thread and sends a message every 10 minutes.

     Args:
        s3_client (boto3.client): An instance of the S3 client.
    """
    while True:
        try:
             # Collect information about the server and system
            server_info = {
                'status': 'up',
                'timestamp': time.strftime("%Y-%m-%d %H:%M:%S"),
                # Add more system/server information as needed
            }

            # Replace 'your-cloud-endpoint' with the actual endpoint to send data
            cloud_endpoint = CLOUD_ENDPOINT
            device_id = DEVICE_ID
            try:
                # Send information to the cloud
                response = requests.post(cloud_endpoint, device_id, json=server_info)
                response.raise_for_status()  # Raise an error for bad responses

                print(f"Health information sent to the cloud. Response: {response.text}")

            except Exception as e:
                print(f"Error sending health information: {e}")

            try:
            
                # Upload information to S3
                s3_client.put_object(
                    Bucket=s3_bucket_name,
                    Key=s3_object_key,
                    Body=json.dumps(server_info),
                    ContentType='application/json'
                )

                print("Health information uploaded to S3 successfully")

            except NoCredentialsError:
                print("AWS credentials not available. Unable to upload data to S3.")
            except Exception as e:
                print(f"Error uploading health information to S3: {e}")


            # Sleep for 10 minutes
            time.sleep(600)

        except Exception as e:
            import traceback
            traceback.print_exc()
            print(f"An error occurred: {e}")


# Set up a handler for thread exceptions
def thread_exception_handler(args):
    print(f"Exception in thread: {args.exception}")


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


# Check if the Docker container is running, and start it if not.
def check_and_start_docker_container():
    """
    Check if the Docker container is running, and start it if not.

    Records the result of the operation and sends a POST request to a cloud address.

    Returns:
        tuple: A tuple containing success flag (bool) and a message (str).
    """
    try:
        # Check if the Docker container is running
        if not subprocess.run(['docker', 'container', 'ls', '--format', '{{.Names}}'], capture_output=True, text=True).stdout.strip():
            # If not running, check if it exists
            if subprocess.run(['docker', 'container', 'ls', '-a', '--format', '{{.Names}}'], capture_output=True, text=True).stdout.strip():
                # If it exists, start the Docker container
                subprocess.run(['docker', 'start', 'dodrio-rabbit'])
                logger.info("Docker container started successfully.")
                return True, "Docker container started successfully."
            else:
                # If it does not exist, run the Docker container
                subprocess.run(['sudo', 'docker', 'run', '-d', '--name', 'dodrio-rabbit', '--ip', '0.0.0.0', '-p' , '15672:15672', '-p', '5672:5672', 'a389a296ebd2'])
                logger.info("Docker container created and started successfully.")
                return True, "Docker container created and started successfully."
        else:
            logger.info("Docker container is already running.")
            return True, "Docker container is already running."
    except subprocess.CalledProcessError as e:
        logger.error(f"Error checking and starting Docker container: {e}")
        # Handle the error as needed
        return False, f"Error checking and starting Docker container: {e}"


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


# Check if the C++ program is running, and launch it if not.
def check_and_launch_cpp_program():
    """
    Check if the C++ program is running, and launch it if not.

    Records the result of the operation and sends a POST request to a cloud address.

    Returns:
        tuple: A tuple containing success flag (bool) and a message (str).
    """
    try:
        # Check if the C++ program is running
        if not subprocess.run(['pgrep', '-f', './main decklink 0'], capture_output=True).stdout.strip():
            if not subprocess.run(['pgrep', '-f', './main decklink 1'], capture_output=True).stdout.strip():
                # If neither decklink 0 nor decklink 1 is running, launch decklink 0
                subprocess.run(['../build/main', 'decklink', '0'])
                return True, "C++ program launched successfully."
            else:
                # If decklink 1 is running, launch decklink 2
                subprocess.run(['../build/main', 'decklink', '2'])
                return True, "C++ program launched successfully."
        else:
            # If decklink 0 is running, launch decklink 1
            subprocess.run(['../build/main', 'decklink', '1'])
            return True, "C++ program launched successfully."
    except subprocess.CalledProcessError as e:
        logger.error(f"Error checking and launching C++ program: {e}")
        # Handle the error as needed
        return False, f"Error checking and launching C++ program: {e}"


# Send results to a cloud endpoint.
def send_results_to_cloud(results, s3_client):
    """
    Send results to a cloud endpoint and upload results to AWS S3.

    Args:
        results (dict): Results to be sent to the cloud.
        s3_client (boto3.client): An instance of the S3 client.

    Raises:
        requests.RequestException: If a request to the cloud fails.
    """
    # Assuming you have a cloud endpoint to send the results
    cloud_endpoint = 'http://your-cloud-endpoint'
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


# Entry point of the application.
async def main():
    """
    Entry point of the application.
    """
    try:

        logger.info("Server started in port 5000")

        # Updating the Internet connection status
        await update_connection_status()

        # # Create an S3 client using the function
        s3_client = await create_s3_client(AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_REGION)

        # Start the background thread for sending periodic messages
        periodic_thread = threading.Thread(target=send_periodic_message, args=(s3_client,))
        periodic_thread.daemon = True
        periodic_thread.start()

        # Check and start the Docker container
        success, message = check_and_start_docker_container()
        print(f"Success: {success}, Message: {message}")()

        # Check and launch the C++ program
        success, message = check_and_launch_cpp_program()
        print(f"Success: {success}, Message: {message}")
        
        # Assuming you want to send the results to the cloud
        results = {'docker_container_status': 'success', 'cpp_program_status': 'success'}
        send_results_to_cloud(results, s3_client)

        # Sending information about the server to the cloud
        send_periodic_message(s3_client)

        asyncio.create_task(update_connection_status())
        await receive_messages("images", "errors", s3_client)

    except KeyboardInterrupt:
        print("Script interrupted. Performing cleanup...")
        # Add any cleanup or termination actions here
    finally:
        print("Script exiting.")


# Use the if __name__ == "__main__" block to run the asyncio event loop
if __name__ == "__main__":
    try:
        # Use asyncio.run(main()) to run the main function
        asyncio.run(main())
    except KeyboardInterrupt:
        # Handle KeyboardInterrupt separately if needed
        print("Script interrupted. Performing cleanup...")
    finally:
        print("Script exiting.")