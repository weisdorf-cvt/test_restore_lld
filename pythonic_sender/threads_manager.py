import os
import threading
import multiprocessing
import time
import logging
from concurrent_log_handler import ConcurrentRotatingFileHandler

from threads import receive_messages, run_async_function, send_periodic_message_thread, start_flask_app_thread, update_connection_status_thread

class ThreadManager:
    """
    ThreadManager is a class that facilitates the management of threads in a multi-threaded application.

    Attributes:
        threads (list): A list to store all the threads managed by the ThreadManager.
        stop_threads_flag (bool): A flag to control the termination of threads.
        sys_conf (dict): System configuration settings.
        s3_client: The S3 client instance.
        app: The Flask app instance.
        start_event (multiprocessing.Event): Event to signal when threads have been started.
        queue (multiprocessing.Queue): Queue to wait for threads to be started.

    Methods:
        __init__(self, sys_conf, s3_client, app, start_event, queue):
            Initializes a ThreadManager instance.

        setup_logger(self, log_file):
            Configures the logger with a file handler for logging events.
            
        initialize_threads(self):
            Initializes and adds threads to the global list.

        start_threads(self):
            Start threads from the provided list.

        monitor_threads(self):
            Monitor and restart threads if needed.

        stop_threads(self):
            Stop threads gracefully.

    Example usage:
        sys_conf = {"s3_bucket_name": "your_bucket_name", "device_id": "your_device_id", "cloud_endpoint": "your_cloud_endpoint"}
        s3_client = # Your S3 client
        app = # Your Flask app
        start_event = multiprocessing.Event()
        queue = multiprocessing.Queue()

        thread_manager = ThreadManager(sys_conf, s3_client, app, start_event, queue)
        thread_manager.initialize_threads()
        start_result = thread_manager.start_threads()

        ... do other operations ...

        Stop threads when needed
        thread_manager.stop_threads()
    """
    def __init__(self, sys_conf, s3_client, app, start_event, queue, log_file='tShread_manager./_logs.log'):
        """
        Initializes a ThreadManager instance.

        Args:
            sys_conf (dict): System configuration settings.
            s3_client: The S3 client instance.
            app: The Flask app instance.
            start_event (multiprocessing.Event): Event to signal when threads have been started.
            queue (multiprocessing.Queue): Queue to wait for threads to be started.
            log_file (str): Path to the log file for recording events.
        """
        self.threads = []
        self.stop_threads_flag = False
        self.sys_conf = sys_conf
        self.s3_client = s3_client
        self.app = app
        self.start_event = start_event
        self.queue = queue
        print(f"Log file path: {log_file}")
        self.setup_logger(log_file)
        self.cameras_processes = []

    # Configures the logger with a file handler for logging events.
    def setup_logger(self, log_file):
        """
        Configures the logger with a file handler for logging events.

        Parameters:
            log_file (str): Path to the log file for recording events.
        """
        if os.path.exists(log_file):
            with open(log_file, 'w'):
                pass  # Truncate the file, effectively deleting its contents

        file_handler = ConcurrentRotatingFileHandler(log_file, 'a', maxBytes=5*1024*1024, backupCount=2)
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)

        self.logger = logging.getLogger(__name__)
        self.logger.addHandler(file_handler)
        self.logger.setLevel(logging.INFO)  # Set the desired logging level

    # Initializes and adds threads to the global list.
    def initialize_threads(self):
        """
        Initializes and adds threads to the global list.

        Returns:
            dict: Status and message.
        """
        try:
            # Add thread for checking internet connection
            internet_check_thread = threading.Thread(target=update_connection_status_thread, daemon=True, name="Internet-Check")
            self.threads.append(internet_check_thread)

            # Add Flask thread to the list
            flask_thread = threading.Thread(target=start_flask_app_thread, daemon=True, args=(self.app,), name="flask-thread")
            self.threads.append(flask_thread)

            # Add thread for creating S3 connection
            # s3_connection_thread = threading.Thread(target=create_s3_connection_thread, daemon=True, args=("your_access_key", "your_secret_key", "your_region"), name="s3-connection-thread")
            # threads.append(s3_connection_thread)

            # Add thread for sending periodic messages
            periodic_thread = threading.Thread(target=send_periodic_message_thread, daemon=True, args=(self.s3_client, self.cloud_endpoint, self.device_id, self.s3_bucket_name, self.s3_object_key), name="periodic_thread")
            self.threads.append(periodic_thread)
            
            # Add thread for receive_messages
            receive_messages_thread = threading.Thread(target=run_async_function, args=(receive_messages, "images", "errors", self.s3_client, self.s3_bucket_name, self.Scloud_endpoint), daemon=True, name="receive-messages-thread")
            self.threads.append(receive_messages_thread)

            return {"status": "success", "message": "Initialized all threads"}, 200

        except Exception as e:
            self.logger.error(f"Error initializing threads: {e}")
            return {"status": "error", "message": f"Error initializing threads: {e}"}, 500

    # Start threads from the provided list.
    def start_threads(self):
        """
        Start threads from the provided list.

        Returns:
            dict: Status and message.
        """
        try:
            for thread in self.threads:
                thread.start()
                self.logger.info(f"Thread {thread.name} is running!\n")
            self.queue.put("Threads started")  # Signal that threads have been started
            self.start_event.set()  # Signal that threads have been started
            return {"status": "success", "message": "Started all threads"}, 200
        except Exception as e:
            self.logger.error(f"Error starting threads: {e}")
            return {"status": "error", "message": f"Error starting threads: {e}"}, 500

    # Monitor and restart threads if needed.
    def monitor_threads(self):
        """
        Monitor and restart threads if needed.
        """
        try:
            self.queue.get()  # Wait for the signal that threads have been started
            self.start_event.wait()  # Wait for threads to be started

            while not self.stop_threads_flag:
                for thread in self.threads:
                    if not thread.is_alive():
                        self.logger.warning(f"Thread {thread.name} is not running. Restarting...")
                        try:
                            new_thread = threading.Thread(target=thread._target, args=thread._args, daemon=True, name=thread.name)
                            new_thread.start()
                            self.threads[self.threads.index(thread)] = new_thread
                            self.logger.info(f"Thread {thread.name} restarted successfully.")
                        except Exception as e:
                            self.logger.error(f"Error restarting thread {thread.name}: {e}")

                time.sleep(100)

        except KeyboardInterrupt:
            self.logger.info("Received KeyboardInterrupt. Performing cleanup...")
            # Handle KeyboardInterrupt (Ctrl+C) to perform cleanup before exiting
            # You may need to add additional cleanup logic here if necessary
        except Exception as e:
            self.logger.error(f"Error monitoring threads: {e}")

    # Stop threads gracefully.
    def stop_threads(self):
        """
        Stop threads gracefully.
        """
        try:
            for thread in self.threads:
                if thread.is_alive():
                    thread.join()
                    self.logger.info(f"Thread {thread.name} has stopped.")
                else:
                    self.logger.warning(f"Thread {thread.name} is not alive. Skipping join.")
        except Exception as e:
            self.logger.error(f"Error stopping threads: {e}")
