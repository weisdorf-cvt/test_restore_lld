
import threading
import time
import logging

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
    queue.get()  # Wait for the signal that threads have been started
    start_event.wait()  # Wait for threads to be started
    try:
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
            time.sleep(5)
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
            logger.info(f"Thread {thread.name} is running!")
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
            thread.join()
            logger.info(f"Thread {thread.name} has stopped.")
    except Exception as e:
        logger.error(f"Error stopping threads: {e}")

