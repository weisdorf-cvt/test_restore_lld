import threading
import time
import logging
from botocore.exceptions import NoCredentialsError

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Monitor and restart threads if needed.
def monitor_threads(threads, start_event, queue):
    """
    Monitor and restart threads if needed.

    Args:
        threads (list): List of threads to monitor.
        start_event (multiprocessing.Event): Event to wait for threads to be started.
        queue (multiprocessing.Queue): Queue to wait for threads to be started.
    """
    try:
        queue.get()  # Wait for the signal that threads have been started
        start_event.wait()  # Wait for threads to be started

        while True:
            for thread in threads:
                if not thread.is_alive():
                    logger.warning(f"Thread {thread.name} is not running. Restarting...")
                    try:
                        new_thread = threading.Thread(target=thread._target, args=thread._args, daemon=True, name=thread.name)
                        new_thread.start()
                        threads[threads.index(thread)] = new_thread
                        logger.info(f"Thread {thread.name} restarted successfully.")
                    except Exception as e:
                        logger.error(f"Error restarting thread {thread.name}: {e}")

            time.sleep(100)

    except KeyboardInterrupt:
        # Handle KeyboardInterrupt (Ctrl+C) to perform cleanup before exiting
        logger.info("Received KeyboardInterrupt. Performing cleanup...")
        # You may need to add additional cleanup logic here if necessary
    except Exception as e:
        logger.error(f"Error monitoring threads: {e}")

# Start threads from the provided list.
def start_threads(threads, start_event, queue):
    """
    Start threads from the provided list.

    Args:
        threads (list): List of threads to start.
        start_event (multiprocessing.Event): Event to signal when threads have been started.
        queue (multiprocessing.Queue): Queue to wait for threads to be started.
    """
    try:
        for thread in threads:
            thread.start()
            logger.info(f"Thread {thread.name} is running!\n")
        queue.put("Threads started")  # Signal that threads have been started
        start_event.set()  # Signal that threads have been started
    except Exception as e:
        logger.error(f"Error starting threads: {e}")

# Function to stop threads
def stop_threads(threads):
    """
    Stop threads gracefully.

    Args:
        threads (list): List of threads to stop.
    """
    global stop_threads_flag
    stop_threads_flag = True

    try:
        # Wait for each thread to finish
        for thread in threads:
            if thread.is_alive():
                thread.join()
                logger.info(f"Thread {thread.name} has stopped.")
            else:
                logger.warning(f"Thread {thread.name} is not alive. Skipping join.")
    except Exception as e:
        logger.error(f"Error stopping threads: {e}")
'''
@Review:Ben
------------
We probably will not use S3 to communicate between the cloud and The jetson.   
we will use some MTQQ to control and use. using IoT core. 
'''

# Listens to S3 events and activates threads based on the events.
def listen_to_s3_events(s3_client, threads, start_event, queue):
    """
    Listens to S3 events and activates threads based on the events.

    Args:
        s3_client (boto3.client): An instance of the S3 client.
        threads (list): A list of thread instances that may be activated based on S3 events.
        start_event (multiprocessing.Event): An event to signal when threads have been started.
        queue (multiprocessing.Queue): A queue to signal when threads have been started.

    Note:
        This function runs indefinitely, listening for S3 events and activating threads accordingly.
        If an exception occurs during execution, an error message is logged.

    Example:
        listen_to_s3_events(s3_client, threads, start_event, queue)
    """
    try:
        while True:
            # List of S3 events to listen for
            events_to_listen = ["s3:ObjectCreated:*", "s3:ObjectRemoved:*"]

            # Bucket name and prefix (folder) to listen for events
            bucket_name = "your_bucket_name"
            prefix = "your_prefix"

            # Subscribe to S3 event notifications
            s3_client.put_bucket_notification_configuration(
                Bucket=bucket_name,
                NotificationConfiguration={
                    "QueueConfigurations": [
                        {
                            "QueueArn": f"arn:aws:sqs:{s3_client.meta.region_name}:{s3_client.meta.aws_access_key_id}:{queue.name}",
                            "Events": events_to_listen,
                        }
                    ]
                },
            )

            # Wait for S3 events
            start_event.wait()

            # Process S3 events and activate threads accordingly
            while not queue.empty():
                event = queue.get()
                logger.info(f"Received S3 event: {event}")

                # Your logic to activate threads based on S3 events
                # For example, you might check the event type and activate corresponding threads
                start_threads(threads, start_event, queue)
                # Activate threads based on your logic
                # ...

            # Reset the event
            start_event.clear()

            time.sleep(5)

    except NoCredentialsError:
        logger.error("AWS credentials not available. Unable to listen to S3 events.")
    except Exception as e:
        logger.error(f"S3 events listener encountered an error: {e}")
