import asyncio
import json
import socket
import requests
from aio_pika import connect_robust, ExchangeType, IncomingMessage, Message
from flask import Flask, request, jsonify

# Set up logging
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Define global variable
connection_status = False

app = Flask(__name__)

# Periodically checks the connection status and updates the global variable connection_status.
async def update_connection_status():
    while True:
        # Check the connection status
        connection_status = await check_connection()
        await asyncio.sleep(5)

# Attempts to connect to a remote server to test the network connection.
async def check_connection():
    try:
        # Connect to a remote server to test the connection
        socket.create_connection(("www.google.com", 80))
        print("Connected")
        return True
    except OSError:
        print("Not Connected")
        return False

# Connects to RabbitMQ, declares exchanges and queues, and consumes messages.
async def receive_messages(queue_name: str, error_queue_name: str) -> None:
    try:
        connection = await connect_robust("amqp://guest:guest@localhost/")
        channel = await connection.channel()
    except ConnectionError:
        print("Failed to connect to RabbitMQ")
        return

    exchange = await channel.declare_exchange("images-exchange", ExchangeType.FANOUT)
    queue = await channel.declare_queue(queue_name, durable=False)
    global error_exchange
    global error_queue
    error_exchange = await channel.declare_exchange("error-exchange", ExchangeType.FANOUT)
    error_queue = await channel.declare_queue(error_queue_name, durable=True)

    await queue.bind(exchange)
    await error_queue.bind(error_exchange)

    async def message_callback(message: IncomingMessage):
        await process_message(message)

    connection_status = await check_connection()
    if connection_status:
        await error_queue.consume(message_callback)
    await queue.consume(message_callback)

    event = asyncio.Event()
    while not event.is_set():
        try:
            await asyncio.sleep(1)
        except asyncio.CancelledError:
            break

    await channel.close()
    await connection.close()

# Sending using the TCP protocol
async def process_message(message: IncomingMessage) -> None:
    message_body = message.body
    message_headers = message.headers

    if connection_status:
        try:
            logger.info("Processing message with headers: %s", message_headers)
            print("YAS")

            if message_headers:
                custom_headers = {'Content-Type': 'application/json'}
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

    await message.ack()

# Sending using the UDP protocol
async def process_udp_message(message: IncomingMessage) -> None:
    message_body = message.body
    message_headers = message.headers

    if connection_status:
        try:
            logger.info("Processing UDP message with headers: %s", message_headers)
            print("YAS")

            if message_headers:
                data = {'headers': message_headers, 'body': message_body}
                json_data = json.dumps(data)

                udp_host = '127.0.0.1'
                udp_port = 12345
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp_socket:
                    udp_socket.sendto(json_data.encode(), (udp_host, udp_port))

                logger.info("Data sent via UDP to %s:%s", udp_host, udp_port)
                print(f"Data sent via UDP to {udp_host}:{udp_port}")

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

    await message.ack()

async def main():
    asyncio.create_task(update_connection_status())
    await receive_messages("images", "errors")

if __name__ == "__main__":
    asyncio.run(main())
