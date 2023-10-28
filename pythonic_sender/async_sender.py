import asyncio
import os
import socket
import datetime
import socket
import time
import requests
from aio_pika import connect_robust, ExchangeType, IncomingMessage, Message


async def update_connection_status():
    """
    Periodically checks the connection status and updates the global variable `connection_status`.
    """
    while True:
        # Check the connection status
        connection_status = await check_connection()
        await asyncio.sleep(5)


async def check_connection():
    """
    Attempts to connect to a remote server to test the network connection.

    Returns:
        bool: True if connected, False otherwise.
    """
    try:
        # Connect to a remote server to test the connection
        socket.create_connection(("www.google.com", 80))
        print("Connected")
        return True
    except OSError:
        print("Not Connected")
        return False


async def receive_messages(queue_name: str, error_queue_name: str) -> None:
    """
    Connects to RabbitMQ, declares exchanges and queues, and consumes messages.

    Args:
        queue_name (str): The name of the queue for normal messages.
        error_queue_name (str): The name of the queue for error messages.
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
        await process_message(message)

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
async def process_message(message: IncomingMessage) -> None:
    """
    Processes an incoming message by sending it using the TCP protocol.

    Args:
        message (IncomingMessage): The incoming message.
    """
    # Get the body and headers from the message
    message_body = message.body
    message_headers = message.headers

    time_stamp = datetime.datetime.now().strftime("%Y-%m-%d%H:%M:%S.%f")
    image_name = f"image-{time_stamp}.jpg"

    if connection_status:
        try:
            print("YAS")

            # Check if message_headers exists before using it
            if message_headers:
                # Modify this code to send a POST request with the image
                image_file = open(image_name, 'rb')  # Open the image file

                # Create headers for the POST request
                custom_headers = {'Content-Type': 'multipart/form-data'}

                 # Check if message_body exists before using it
                files = {'image': (image_name, image_file)} if message_body else None

                 # Send the POST request with both image data and headers
                response = requests.post(
                    'http://your-server-url/upload',
                    files=files,
                    headers={**custom_headers, **message_headers}
                )

            if response.status_code == 200:
                print("Image uploaded successfully")
            else:
                print(f"Error uploading image - HTTP Status Code: {response.status_code}")

            image_file.close()  # Close the image file

        except Exception as e:
            print(f"Error uploading image: {e}")
    else:
        print(f"CONNECTION ERROR PUBLISHING TO ERROR QUEUE! {image_name}")
        await error_queue.bind(error_exchange)
        error_message = Message(body=message_body, headers=message_headers)
        error_message.expiration = 60
        await error_exchange.publish(error_message, routing_key="errors")

    # Acknowledge the message
    await message.ack()


# Sending using the UDP protocol
async def process_udp_message(message: IncomingMessage) -> None:
    """
    Processes an incoming message by sending it using the UDP protocol.

    Args:
        message (IncomingMessage): The incoming message.
    """
    # Get the body and headers from the message
    message_body = message.body
    message_headers = message.headers

    # Upload the image to Azure Blob Storage
    time_stamp = datetime.datetime.now().strftime("%Y-%m-%d%H:%M:%S.%f")
    image_name = f"image-{time_stamp}.jpg"
    if connection_status:
        try:
            print("YAS")

             # Check if message_headers exists before using it
            if message_headers:
                # Send the image using UDP
                udp_host = '127.0.0.1'  # Replace with the actual UDP server address
                udp_port = 12345  # Replace with the actual UDP server port
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp_socket:
                    with open(image_name, 'rb') as image_file:
                        image_data = image_file.read()
                        udp_socket.sendto(image_data, (udp_host, udp_port))

            print(f"Image sent via UDP to {udp_host}:{udp_port}")

        except Exception as e:
            print(f"Error sending image via UDP: {e}")
            return
    else:
        print(f"CONNECTION ERROR PUBLISHING TO ERROR QUEUE! {image_name}")
        await error_queue.bind(error_exchange)
        error_message = Message(body=message_body, headers=message_headers)
        error_message.expiration = 60
        await error_exchange.publish(error_message, routing_key="errors")

    # Acknowledge the message
    await message.ack()


async def main():
    """
    Entry point of the application.
    """
    # Run the connection status updater in a separate task
    asyncio.create_task(update_connection_status())

    # Run the message receiver
    await receive_messages("images", "errors")

if __name__ == "__main__":
    asyncio.run(main())
