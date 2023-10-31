import asyncio
from io import BytesIO
import json
import logging
import socket
import threading
import time
from flask import Flask
import requests
import boto3
from botocore.exceptions import NoCredentialsError
from aio_pika import connect_robust, ExchangeType, IncomingMessage, Message

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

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
        socket.create_connection(("www.google.com", 80))
        logger.info("Internet is connected.")
        return True
    except OSError:
        logger.warning("Internet is not connected.")
        return False


########### thread2 ###########

#  Start the Flask app.
def start_flask_app_thread():
    """
    Start the Flask app.

    Parameters:
        app (Flask): The Flask application instance.

    Returns:
        bool: True if the app starts successfully, False otherwise.
    """
    try:
        # Run the Flask app
        app.run(port=5000)
        logger.info("Server started on port 5000")
        return True
    except Exception as e:
        logger.error(f"Failed to start Flask app: {e}")
        return False


########### thread3 ###########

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

# New thread function for creating S3 connection
def create_s3_connection_thread(access_key_id, secret_access_key, region_name):
    """
    Thread function for creating an S3 connection.

    Args:
        access_key_id (str): AWS access key ID.
        secret_access_key (str): AWS secret access key.
        region_name (str): AWS region name.

    Returns:
        bool: Success status.
        boto3.client: An instance of the S3 client.    
    """

    global s3_client  # Access the global variable
    success = False

    try:
        s3_client = asyncio.run(create_s3_client(access_key_id, secret_access_key, region_name))
        logger.info("S3 client created successfully.")
        success = True
    except Exception as e:
        logger.error(f"Failed to create S3 client: {e}")

    return success, s3_client


########### thread4 ###########

# Function to send a periodic message to the cloud about the server's health.
def send_periodic_message_thread(s3_client, cloud_endpoint, device_id, s3_bucket_name, s3_object_key):
    """
    Function to send a periodic message to the cloud about the server's health.

    This function runs in a background thread and sends a message every 10 minutes.

     Args:
        s3_client (boto3.client): An instance of the S3 client.
        cloud_endpoint (str): The endpoint to send data to in the cloud.
        device_id (str): Unique identifier for the server or device.
        s3_bucket_name (str): The name of the S3 bucket to upload health information to.
        s3_object_key: Your s3 object key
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
            try:
                # Send information to the cloud
                response = requests.post(cloud_endpoint, device_id, json=server_info)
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


########### thread5 ###########


# # Connects to RabbitMQ, declares exchanges and queues, and consumes messages.
# async def receive_messages(queue_name: str, error_queue_name: str, s3_client, s3_bucket_name, cloud_endpoint) -> None:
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

def receive_messages(queue_name: str, error_queue_name: str, s3_client, s3_bucket_name, cloud_endpoint) -> None:
    """
    Connects to RabbitMQ, declares exchanges and queues, and consumes messages.

    Args:
        queue_name (str): The name of the queue for normal messages.
        error_queue_name (str): The name of the queue for error messages.
        s3_client (boto3.client): An instance of the S3 client.
        s3_bucket_name (str): The name of the S3 bucket to upload health information to.
        cloud_endpoint: cloud endpoint to send the messages.
    """
    # Connect to RabbitMQ and open a channel
    try:
        connection = connect_robust("amqp://guest:guest@localhost/")
        channel = connection.channel()
    except ConnectionError:
        logger.error("Failed to connect to RabbitMQ")
        return

    # Create an exchange and a queue, and bind them together
    exchange = channel.declare_exchange("images-exchange", ExchangeType.FANOUT)
    queue = channel.declare_queue(queue_name, durable=False)
    global error_exchange
    global error_queue
    error_exchange = channel.declare_exchange("error-exchange", ExchangeType.FANOUT)
    error_queue = channel.declare_queue(error_queue_name, durable=True)

    queue.bind(exchange)
    error_queue.bind(error_exchange)

    # Set up a callback to process messages as they are received
    def message_callback(message: IncomingMessage):
        """
        Callback function to process incoming messages.

        Args:
            message (IncomingMessage): The incoming message.
        """
        # Process the message
        process_message(message, s3_client, s3_bucket_name, cloud_endpoint)

    # Start consuming messages from the queue
    global connection_status
    connection_status = check_connection()
    if connection_status:
        error_queue.consume(message_callback)
    queue.consume(message_callback)

    # Wait indefinitely
    event = threading.Event()
    while not event.is_set():
        try:
            time.sleep(1)
        except KeyboardInterrupt:
            break

    # Close the channel and connection
    channel.close()
    connection.close()

# Sending using the TCP protocol
def process_message(message: IncomingMessage, s3_client, s3_bucket_name, cloud_endpoint) -> None:
    """
    Processes an incoming message by sending it using the TCP protocol.

    Args:
        message (IncomingMessage): The incoming message.
        s3_client (boto3.client): An instance of the S3 client.
        s3_bucket_name (str): The name of the S3 bucket to upload health information to.
        cloud_endpoint: cloud endpoint to send the messages.
    """
    # Get the body and headers from the message
    message_body = message.body
    message_headers = message.headers

    if connection_status:
        try:
            logger.info("Processing message with headers: %s", message_headers)

            # Check if message_headers exist before using it
            if message_headers:
                # Create headers for the POST request
                custom_headers = {'Content-Type': 'application/json'}

                # Send the POST request with both message data and headers
                response = requests.post(
                    cloud_endpoint + '/upload',
                    json=message_body,
                    headers={**custom_headers, **message_headers}
                )

                if response.status_code == 200:
                    logger.info("Data uploaded successfully")
                else:
                    logger.error("Error uploading data - HTTP Status Code: %s", response.status_code)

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
            logger.error("Error uploading data: %s", e)
    else:
        logger.error("CONNECTION ERROR PUBLISHING TO ERROR QUEUE!")
        error_queue.bind(error_exchange)
        error_message = Message(body=message_body, headers=message_headers)
        error_message.expiration = 60
        error_exchange.publish(error_message, routing_key="errors")

    # Acknowledge the message
    message.ack()


# Sending using the UDP protocol
def process_udp_message(message: IncomingMessage, s3_client, s3_bucket_name, cloud_endpoint) -> None:
    """
    Processes an incoming message by sending it using the UDP protocol.

    Args:
        message (IncomingMessage): The incoming message.
        s3_client (boto3.client): An instance of the S3 client.
        s3_bucket_name (str): The name of the S3 bucket to upload health information to.
        cloud_endpoint: cloud endpoint to send the messages.
    """
    # Get the body and headers from the message
    message_body = message.body
    message_headers = message.headers

    if connection_status:
        try:
            logger.info("Processing UDP message with headers: %s", message_headers)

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
                    # udp_socket.sendto(json_data.encode(), (udp_host, udp_port))
                    udp_socket.sendto(json_data.encode(), (cloud_endpoint + '/upload'))

                logger.info("Data sent via UDP to %s:%s", udp_host, udp_port)
                logger.info("Data sent via UDP to %s:%s", cloud_endpoint + '/upload')

                # Use the S3 client to upload the data to an S3 bucket
                s3_object_key = f'{message_headers["type"]}/{message_headers["lat"]}_{message_headers["lon"]}.json'
                s3_client.upload_fileobj(
                    BytesIO(json.dumps(data).encode('utf-8')),
                    s3_bucket_name,
                    s3_object_key
                )

                logger.info("Data uploaded to S3 successfully")

        except NoCredentialsError:
            logger.error("AWS credentials not available. Unable to upload data to S3.")

        except Exception as e:
            logger.error("Error sending data via UDP: %s", e)
            return
    else:
        logger.error("CONNECTION ERROR PUBLISHING TO ERROR QUEUE!")

        error_queue.bind(error_exchange)
        error_message = Message(body=message_body, headers=message_headers)
        error_message.expiration = 60
        error_exchange.publish(error_message, routing_key="errors")

    # Acknowledge the message
    message.ack()

