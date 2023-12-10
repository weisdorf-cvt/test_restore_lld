import asyncio
from io import BytesIO
import json
import logging
import os
import socket
import threading
import time
from flask import Flask
import requests
from aio_pika import connect_robust, ExchangeType, IncomingMessage, Message
from requests.exceptions import RequestException, ConnectionError
from botocore.exceptions import NoCredentialsError
import psutil
import traceback
from concurrent_log_handler import ConcurrentRotatingFileHandler
import asyncio
import base64
import gzip
import chardet
import websockets

# Configure logging
log_file = './threads_logs.log'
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


########### thread1 ###########

# Periodically checks the connection status and updates the global variable connection_status.
def update_connection_status_thread():
    """
    Periodically checks the connection status and updates the global variable `connection_status`.
    """
    try:
        while True:
            # Check the connection status
            connection_status = check_connection()
            time.sleep(5)
    except Exception as e:
        logger.error(f"Connection status thread encountered an error: {e}")

#Attempts to connect to a remote server to test the network connection.
def check_connection():
    """
    Attempts to connect to a remote server to test the network connection.

    Returns:
        bool: True if connected, False otherwise.
    """
    try:
        # Connect to a remote server to test the connection
        socket.create_connection(("www.google.com", 80), timeout=5)
        logger.info("Internet is connected.")
        return True
    except (socket.error, socket.timeout) as e:
        logger.warning(f"Internet is not connected. Error: {e}")
        return False
    

########### thread2 ###########

# Start the Flask app.
def start_flask_app_thread(app):
    """
    Start the Flask app.

    Parameters:
        app (Flask): The Flask application instance.

    Returns:
        bool: True if the app starts successfully, False otherwise.
    """
    try:
        # Check if any processes are listening on port 5000
        port_in_use = any(conn.laddr.port == 5000 for conn in psutil.net_connections())

        if port_in_use:
            # Terminate processes listening on port 5000
            for proc in psutil.process_iter(['pid', 'cmdline']):
                try:
                    if f'python {__file__}' in ' '.join(proc.info['cmdline']):
                        # Exclude the current script's process
                        continue
                    for conn in proc.connections():
                        if conn.laddr.port == 5000:
                            print(f"Terminating process {proc.info['pid']} listening on port 5000")
                            proc.terminate()
                            proc.wait()
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    pass

        # Run the Flask app
        app.run(port=5000)
        logger.info("Server started on port 5000")
        return True
    except Exception as e:
        logger.error(f"Failed to start Flask app: {e}")
        return False
    

########### thread3 ###########

# Function to send a periodic message to the cloud about the server's health.
def send_periodic_message_thread(s3_client, cloud_endpoint, device_id, s3_bucket_name):
    """
    Function to send a periodic message to the cloud about the server's health.

    This function runs in a background thread and sends a message every 10 minutes.

     Args:
        s3_client (boto3.client): An instance of the S3 client.
        cloud_endpoint (str): The endpoint to send data to in the cloud.
        device_id (str): Unique identifier for the server or device.
        s3_bucket_name (str): The name of the S3 bucket to upload health information to.
    """
    # Your s3 object key
    s3_object_key = 'server_health_info.json'  # You can adjust the object key as needed

    while True:
        try:
             # Collect information about the server and system
            server_info = {
                'status': 'up',
                'timestamp': time.strftime("%Y-%m-%d %H:%M:%S"),
                # Add more system/server information as needed
            }

            # Replace 'your-cloud-endpoint' with the actual endpoint to send data
            try:
                # Send information to the cloud
                endpoint = '/receive_health'
                url = cloud_endpoint + endpoint
                print("Sending request to:", url)  # Add this line

                response = requests.post(url, json=server_info, headers={'Device-ID': device_id})
                response.raise_for_status()  # Raise an error for bad responses
                logger.info("Health information sent to the cloud. Response: {response.text}")

            except Exception as e:
                logger.error(f"Error sending health information: {e}")

            try:
            
                # Upload information to S3
                s3_client.put_object(
                    Bucket=s3_bucket_name,
                    Key=s3_object_key,
                    Body=json.dumps(server_info),
                    ContentType='application/json'
                )

                logger.info("Health information uploaded to S3 successfully")

            except NoCredentialsError:
                logger.error("AWS credentials not available. Unable to upload data to S3.")
            except Exception as e:
                 logger.error("Error uploading health information to S3: {e}")


            # Sleep for 10 minutes
            time.sleep(600)

        except Exception as e:
            import traceback
            traceback.print_exc()
            logger.error(f"An error occurred: {e}")


########### thread4 ###########

# Run an asynchronous function in a dedicated event loop.
def run_async_function(async_function, *args):
    """
    Run an asynchronous function in a dedicated event loop.

    Parameters:
        async_function (callable): The asynchronous function to run.
        *args: Arguments to pass to the asynchronous function.

    Note:
        This function creates a new asyncio event loop, sets it as the current loop,
        runs the provided asynchronous function, and then closes the event loop.

    Example:
        To run an asynchronous function 'async_function' with arguments 'arg1' and 'arg2':
        >>> run_async_function(async_function, arg1, arg2)

    Warning:
        Mixing asyncio and threading introduces complexity. Ensure proper error handling
        in the asynchronous function, and be aware of potential issues related to thread safety
        and the Global Interpreter Lock (GIL) in CPython.
    """
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(async_function(*args))
    finally:
        loop.close()


# Function to receive messages from RabbitMQ
async def receive_messages(queue_name: str, error_queue_name: str, s3_client, s3_bucket_name, cloud_endpoint) -> None:
    """
    Connects to RabbitMQ, declares exchanges and queues, and consumes messages.

    Args:
        queue_name (str): The name of the queue for normal messages.
        error_queue_name (str): The name of the queue for error messages.
        s3_client (boto3.client): An instance of the S3 client.
        s3_bucket_name (str): The name of the S3 bucket to upload health information to.
        cloud_endpoint: cloud endpoint to send the messages.
    """
    global connection_status

    # Connect to RabbitMQ and open a channel
    try:
        connection = await connect_robust("amqp://guest:guest@localhost/")
        channel = await connection.channel()
        logger.info("connect to RabbitMQ")
    except ConnectionError:
        logger.error("Failed to connect to RabbitMQ")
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
            message (IncomingMessage): The incoming message.p
        """
        # Process the message
        try:
            # process_message_udp(message, s3_client, s3_bucket_name, cloud_endpoint)
            await process_message_websocket(message, s3_client, s3_bucket_name, cloud_endpoint)
        except Exception:
            logger.error("Exception in process_message:\n%s", traceback.format_exc())

    # Start consuming messages from the queue
    connection_status = check_connection()
    if connection_status:
        await error_queue.consume(message_callback)
    await queue.consume(message_callback)

    # Wait indefinitely
    event = threading.Event()
    while not event.is_set():
        try:
            await asyncio.sleep(1)
        except KeyboardInterrupt:
            break

    # Close the channel and connection
    await channel.close()
    await connection.close()


# Processes an incoming message by sending it using the WebSocket protocol.
async def process_message_websocket(message, s3_client, s3_bucket_name, cloud_endpoint):
    """
    Processes an incoming message by sending it using the WebSocket protocol.

    Args:
        message (IncomingMessage): The incoming message.
        s3_client (boto3.client): An instance of the S3 client.
        s3_bucket_name (str): The name of the S3 bucket to upload health information to.
        cloud_endpoint: Cloud endpoint to send the messages.
    """
    Does_s3_object_exist = False
    message_body = message.body
    message_headers = message.headers

    if connection_status:
        try:
            logger.info("Processing message with headers: %s", message_headers)

            if message_headers:
                # Encode the base64 byte data
                encoded_message_body = base64.b64encode(message_body).decode("utf-8")

                # Combine headers and body into a dictionary
                data = {'headers': message_headers, 'body': encoded_message_body}

                # Convert the dictionary to a JSON string
                json_data = json.dumps(data)

                # Form the WebSocket address
                ws_address = 'ws://10.147.17.134:5002'  # Update with your actual WebSocket server address

                try:
                    # Connect to the WebSocket server
                    async with websockets.connect(ws_address) as ws:
                        # Send the data using WebSocket
                        await ws.send(json_data)

                except websockets.exceptions.WebSocketException as e:
                    logger.error(f"Error connecting to WebSocket server: {e}")
                    # Handle the connection error as needed

                logger.info("Data sent via WebSocket to %s", ws_address)
                # Check if s3_object exists
                if Does_s3_object_exist:
                    # Use the S3 client to upload the data to an S3 bucket
                    s3_object_key = f'{message_headers["type"]}/{message_headers["lat"]}_{message_headers["lon"]}.json'
                    s3_client.upload_fileobj(
                        BytesIO(json.dumps(message_body).encode('utf-8')),
                        s3_bucket_name,
                        s3_object_key
                    )
                    logger.info("Data uploaded to S3 successfully")

        except NoCredentialsError:
            logger.error("AWS credentials not available. Unable to upload data to S3.")
        except Exception as e:
            logger.error("Error sending data via WebSocket: %s", e)
    else:
        # Handle connection error and publish to the error queue
        logger.error("CONNECTION ERROR PUBLISHING TO ERROR QUEUE!")
        error_queue.bind(error_exchange)
        error_message = Message(body=message_body, headers=message_headers)
        error_message.expiration = 60
        error_exchange.publish(error_message, routing_key="errors")

    # Acknowledge the message
    message.ack()


# Processes an incoming message by sending it using the TCP protocol.
def process_message_tcp(message: IncomingMessage, s3_client, s3_bucket_name, cloud_endpoint) -> None:
    """
    Processes an incoming message by sending it using the TCP protocol.

    Args:
        message (IncomingMessage): The incoming message.
        s3_client (boto3.client): An instance of the S3 client.
        s3_bucket_name (str): The name of the S3 bucket to upload health information to.
        cloud_endpoint: cloud endpoint to send the messages.
    """
    Does_s3_object_exist = False

    # Get the body and headers from the message
    message_body = message.body
    message_headers = message.headers

    if connection_status:
        try:
            logger.info("Processing message with headers: %s", message_headers)

            # Check if message_headers exist before using it
            if message_headers:

                # Check if s3_object exists
                if Does_s3_object_exist:

                #     # Use the S3 client to upload the data to an S3 bucket
                #     s3_object_key = f'{message_headers["type"]}/{message_headers["lat"]}_{message_headers["lon"]}.json'
                #     s3_client.upload_fileobj(
                #         BytesIO(json.dumps(message_body).encode('utf-8')),
                #         s3_bucket_name,
                #         s3_object_key
                #     )
                    logger.info("Data uploaded to S3 successfully")
                    
                else:

                    # Encode the base64 byte data
                    Encoded_message_body = base64.b64encode(message_body).decode("utf-8").encode("utf-8")

                    # Create headers for the POST request
                    custom_headers = {'Content-Type': 'application/json'}

                    endpoint = '/receive_message'
                    url = cloud_endpoint + endpoint

                    # Send the POST request with both message data and headers
                    response = requests.post(
                        url,
                        json=Encoded_message_body,
                        headers={**custom_headers, **message_headers}
                    )

                    if response.status_code == 200:
                        logger.info("Data uploaded successfully")
                        logger.info("Response content: %s", response.text)
                    else:
                        logger.error("Error uploading data - HTTP Status Code: %s", response.status_code)
                        logger.error("Response content: %s", response.text)

        except NoCredentialsError:
            logger.error("AWS credentials not available. Unable to upload data to S3.")

        except ConnectionError as ce:
            logger.error("Connection error while sending data: %s", ce)

        except RequestException as re:
            logger.error("Error uploading data: %s", re)

    else:
        logger.error("CONNECTION ERROR PUBLISHING TO ERROR QUEUE!")
        error_queue.bind(error_exchange)
        error_message = Message(body=message_body, headers=message_headers)
        error_message.expiration = 60
        error_exchange.publish(error_message, routing_key="errors")

    # Acknowledge the message
    message.ack()


# Processes an incoming message by sending it using the UDP protocol.
def process_message_udp(message: IncomingMessage, s3_client, s3_bucket_name, cloud_endpoint) -> None:
    """
    Processes an incoming message by sending it using the UDP protocol.

    Args:
        message (IncomingMessage): The incoming message.
        s3_client (boto3.client): An instance of the S3 client.
        s3_bucket_name (str): The name of the S3 bucket to upload health information to.
        cloud_endpoint: Cloud endpoint to send the messages.
    """
    Does_s3_object_exist = False
    message_body = message.body
    message_headers = message.headers

    if connection_status:
        try:
            logger.info("Processing message with headers: %s", message_headers)

            if message_headers:
                # Encode the base64 byte data
                encoded_message_body = base64.b64encode(message_body).decode("utf-8")

                # Combine headers and body into a dictionary
                data = {'headers': message_headers, 'body': encoded_message_body}

                # Convert the dictionary to a JSON string
                json_data = json.dumps(data)

                # Form the UDP address and port
                udp_address = '10.147.17.134'  # Update with your actual UDP server address
                udp_port = 5003  # Update with your actual UDP server port

                # Send the data using UDP
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp_socket:
                    udp_socket.sendto(json_data.encode(), (udp_address, udp_port))

                logger.info("Data sent via UDP to %s:%s", udp_address, udp_port)

                # Check if s3_object exists
                if Does_s3_object_exist:

                    # Use the S3 client to upload the data to an S3 bucket
                    s3_object_key = f'{message_headers["type"]}/{message_headers["lat"]}_{message_headers["lon"]}.json'
                    s3_client.upload_fileobj(
                        BytesIO(json.dumps(message_body).encode('utf-8')),
                        s3_bucket_name,
                        s3_object_key
                    )
                    logger.info("Data uploaded to S3 successfully")
                    

        except NoCredentialsError:
            logger.error("AWS credentials not available. Unable to upload data to S3.")
        except Exception as e:
            logger.error("Error sending data via UDP: %s", e)
    else:
        # Handle connection error and publish to the error queue
        logger.error("CONNECTION ERROR PUBLISHING TO ERROR QUEUE!")
        error_queue.bind(error_exchange)
        error_message = Message(body=message_body, headers=message_headers)
        error_message.expiration = 60
        error_exchange.publish(error_message, routing_key="errors")

    # Acknowledge the message
    message.ack()


########### thread5 ###########


# Handles a WebSocket connection.
async def handle_connection(websocket, path):
    """
    Handles a WebSocket connection.

    Args:
        websocket (websockets.WebSocketServerProtocol): The WebSocket connection.
        path (str): The path of the WebSocket connection.

    This function is called whenever a new WebSocket connection is established.
    It receives the WebSocket connection object and the connection path.

    Inside the function, it enters a loop to continuously wait for messages from the client.
    Upon receiving a message, you can process it or perform any desired actions.

    If the client closes the connection, the function catches the ConnectionClosedOK exception
    and prints a message indicating the closure.

    Note:
        This is a basic example, and you can customize the behavior of this function based on
        the requirements of your WebSocket application.
    """
    print(f"New connection from {websocket.remote_address}")

    try:
        while True:
            # Wait for a message from the client
            message = await websocket.recv()

            # Here, you can process the received message or perform any other actions.

            # Send a response back to the client
            response = f"Server received: {message}"
            await websocket.send(response)

    except websockets.exceptions.ConnectionClosedOK:
        # The client has closed the connection
        print(f"Connection closed by {websocket.remote_address}")
