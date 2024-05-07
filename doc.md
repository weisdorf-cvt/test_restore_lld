# Process for Receiving and Processing Messages from RabbitMQ

The following is a high-level overview of the process followed by the script:

1. Connect to Azure Blob Storage.
2. Connect to RabbitMQ.
3. Declare an exchange and a queue in RabbitMQ, and bind them together.
4. Declare an error exchange and error queue in RabbitMQ, and bind them together.
5. Start a task to check the connection status.
6. Start consuming messages from the queue.
7. For each message received:
   1. Process the message (decode the image data and upload the image to Azure Blob Storage).
   2. Acknowledge the message.
8. Wait indefinitely.

Here is a more detailed sequence of events:

1. The script imports the necessary libraries and sets up the connection to Azure Blob Storage.
2. The `receive_messages` function is called with the name of the queue as an argument.
3. The function connects to RabbitMQ and opens a channel.
4. The function declares an exchange and a queue, and binds them together. The exchange is of type "fanout" and the queue is not durable.
5. The function also declares an error exchange and error queue, and binds them together. The error exchange is of type "fanout" and the error queue is durable.
6. The function starts a task to run the `update_connection_status` function in the background.
7. The function sets up a callback to process messages as they are received, using the `process_message` function.
8. The function starts consuming messages from the queue using the `consume` method.
9. For each message received:
   1. The `process_message` function is called with the message as an argument.
   2. The function decodes the image data from the message body and uploads the image to Azure Blob Storage.
   3. The function acknowledges the message using the `ack` method.
10. The function enters an infinite loop, sleeping for 1 second at a time.
11. If the script is interrupted, the `CancelledError` exception is caught and the loop is broken.
12. The channel and connection are closed.


# Update Notes

The following updates have been made to the process for receiving and processing messages from RabbitMQ:

1. Connection status and error handling:
- The process now includes a function to check the connection status and handle errors differently by consuming messages from an "error-queue" and processing them in the same way as the other messages.

2. Azure Blob Storage connection:
- The process now uses the azure-storage-blob library to connect to Azure Blob Storage and utilizes environment variables for the account name and key.

3. Environment variables:
- The process now uses environment variables for the Azure Blob Storage account name and key, instead of hardcoding these values into the script. This allows for easier configuration and better security as the sensitive information is not stored in the code.



```
                            +--------------------+
                            |                    |
                            |  Connect to Azure  |
                            |  Blob Storage      |
                            |                    |
                            +----------+---------+
                                       |
                            +----------v---------+
                            |                    |
                            |  Connect to        |
                            |  RabbitMQ          |
                            |                    |
                            +----------+---------+
                                       |
                            +----------v---------+
                            |                    |
                            |  Declare exchange  |
                            |  and queue        |
                            |  Bind them        |
                            |                    |
                            +----------+---------+
                                       |
                            +----------v---------+
                            |                    |
                            |  Declare error     |
                            |  exchange and     |
                            |  error queue      |
                            |  Bind them        |
                            |                    |
                            +----------+---------+
                                       |
                            +----------v---------+
                            |                    |
                            |  Start task to     |
                            |  check connection  |
                            |  status            |
                            |                    |
                            +----------+---------+
                                       |
                            +----------v---------+
                            |                    |
                            |  Start consuming   |
                            |  messages from     |
                            |  queue             |
                            |                    |
                            +----------+---------+
                                       |
                            +----------v---------+
                            |                    |
                            |  Process message   |
                            |  (decode image     |
                            |  data, upload      |
                            |  image to Azure    |
                            |  Blob Storage)     |
                            |  Acknowledge       |
                            |  message           |
                            |                    |
                            +----------+---------+
                                       |
                            +----------v---------+
                            |                    |
                            |  Wait indefinitely  |
                            |                    |
                            +--------------------+

```
