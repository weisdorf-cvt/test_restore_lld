import asyncio
import os
import threading
import multiprocessing
import time
import logging
from concurrent_log_handler import ConcurrentRotatingFileHandler
import websockets

from threads import receive_messages, run_async_function, send_periodic_message_thread, start_flask_app_thread, update_connection_status_thread, handle_connection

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

        def run_handle_connection():    
            run the handle_connection function in a separate thread.
            
        initialize_threads(self):
            Initializes and adds threads to the global list.

        start_monitoring_process(self):
            Start a separate process to monitor and restart threads.

        start_threads(self):
            Start threads from the provided list.

        monitor_threads_process(self):
            Monitor and restart threads if needed.

        monitor_threads(self):
            Monitor and restart threads if needed.

        stop_threads(self):
            Stop threads gracefully.
        
        stop_monitoring_process(self):
            Stop the monitoring process.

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
    def __init__(self, sys_conf, s3_client, app, start_event, queue, log_file='./thread_manager_logs.log'):
        """
        Initializes a ThreadManager instance.

        Args:
            sys_conf (dict): System configuration settings.
            s3_client: The S3 client instance.
            app: The Flask app instance.
            start_event (multiprocessing.Event): Event to signal when threads have been started.
            queue (multiprocessing.Queue): Queue to wait for threads to be started.
            log_file (str): Path to the log file for recording events.
            start_process = A process for running the threads.
            monitor_process = A process for monitoring the threads.
        """
        self.threads = []
        self.stop_threads_flag = False
        self.sys_conf = sys_conf
        self.s3_client = s3_client
        self.app = app
        self.start_event = start_event
        self.queue = queue
        self.setup_logger(log_file)
        self.cameras_processes = []
        self.start_process = None
        self.monitor_process = None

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

    # Function to run the handle_connection function in a separate thread.
    def run_handle_connection():
        """
        Function to run the handle_connection function in a separate thread.

        This function creates a new asyncio event loop and sets it as the current event loop.
        It then sets up a WebSocket server using the websockets library, binding it to a specific
        IP address and port. The handle_connection function is specified as the callback function
        to handle incoming WebSocket connections.

        Note:
            The handle_connection function is assumed to be defined elsewhere in the code.

        The event loop runs until the WebSocket server is complete, handling incoming connections
        and managing communication with connected clients.

        Example:
            To use this function in a separate thread, create a threading.Thread object with
            target=run_handle_connection and start the thread.

            Example:
            ```python
            handle_connection_thread = threading.Thread(target=run_handle_connection)
            handle_connection_thread.start()
            ```

        """
        loop = asyncio.new_event_loop()  # Create a new asyncio event loop
        asyncio.set_event_loop(loop)      # Set the new event loop as the current event loop

        # Set up a WebSocket server with the handle_connection function as the callback
        server = websockets.serve(
            handle_connection,
            "10.147.17.134",  # IP address to bind to
            5002              # Port number
        )

        loop.run_until_complete(server)  # Run until the server is complete
        loop.run_forever()               # Continue running the event loop indefinitely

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

            # Add thread for sending periodic messages
            periodic_thread = threading.Thread(target=send_periodic_message_thread, daemon=True, args=(self.s3_client, self.sys_conf["cloud_endpoint"], self.sys_conf["device_id"], self.sys_conf["s3_bucket_name"]), name="periodic_thread")
            self.threads.append(periodic_thread)
            
            # Add thread for receive_messages
            receive_messages_thread = threading.Thread(target=run_async_function, args=(receive_messages, "images", "errors", self.s3_client, self.sys_conf["s3_bucket_name"], self.sys_conf["cloud_endpoint"]), daemon=True, name="receive-messages-thread")
            self.threads.append(receive_messages_thread)

            # Create a thread to run handle_connection
            handle_connection_thread = threading.Thread(target=self.run_handle_connection, daemon=True, name="handle_connection_thread")
            self.threads.append(handle_connection_thread)

            print(self.threads)

            return {"status": "success", "message": "Initialized all threads"}, 200

        except Exception as e:
            self.logger.error(f"Error initializing threads: {e}")
            return {"status": "error", "message": f"Error initializing threads: {e}"}, 500

    # Start a separate process to monitor and restart threads.
    def start_threads_process(self):
        """
        Start a separate process to start threads.
        """
        # Create a multiprocessing process to run monitor_threads
        print("\n")
        self.logger.info("starting threads...")
        self.start_process = multiprocessing.Process(target=self.start_threads)
        self.start_process.start()

    # Start threads from the provided list.
    def start_threads(self):
        """
        Start threads from the provided list.

        Returns:
            dict: Status and message.
        """
        try:
            for thread in self.threads:
                self.logger.info(f"started: {thread.name} \n")

            for thread in self.threads:
                thread.start()
                self.logger.info(f"Thread {thread.name} is running!\n")
            self.queue.put("Threads started")  # Signal that threads have been started
            self.start_event.set()  # Signal that threads have been started
            return {"status": "success", "message": "Started all threads"}, 200
        except Exception as e:
            self.logger.error(f"Error starting threads: {e}")
            return {"status": "error", "message": f"Error starting threads: {e}"}, 500

    # Start a separate process to monitor and restart threads.
    def start_monitoring_process(self):
        """
        Start a separate process to monitor and restart threads.
        """
        # Create a multiprocessing process to run monitor_threads
        self.logger.info("monitoring threads...\n")
        self.monitor_process = multiprocessing.Process(target=self.monitor_threads_process)
        self.monitor_process.start()

    # Monitor and restart threads if needed.
    def monitor_threads_process(self):
        """
        Monitor and restart threads if needed.

        This function runs in a separate process to avoid blocking the main program.

        Raises:
            KeyboardInterrupt: If the user interrupts the program (Ctrl+C).
            Exception: If an unexpected error occurs during thread monitoring.
        """
        try:
            self.queue.get()  # Wait for the signal that threads have been started
            self.start_event.wait()  # Wait for threads to be started

            while not self.stop_threads_flag:
                for thread in self.threads:
                    if not thread.is_alive():
                        self.logger.warning(f"Thread {thread.name} is not running. Restarting...")
                        try:
                            new_thread = threading.Thread(target=thread._target, args=thread._args, daemon=True,
                                                            name=thread.name)
                            new_thread.start()
                            self.threads[self.threads.index(thread)] = new_thread
                            self.logger.info(f"Thread {thread.name} restarted successfully.")
                        except Exception as e:
                            self.logger.error(f"Error restarting thread {thread.name}: {e}")

                time.sleep(10)

        except KeyboardInterrupt:
            self.logger.info("Received KeyboardInterrupt. Performing cleanup...")
            # Handle KeyboardInterrupt (Ctrl+C) to perform cleanup before exiting
            # You may need to add additional cleanup logic here if necessary
        except Exception as e:
            self.logger.error(f"Error monitoring threads: {e}")

    # Stop the monitoring process.
    def stop_monitoring_process(self):
        """
        Stop the monitoring process.
        """
        # Set the stop_threads_flag to True to terminate the monitoring process
        self.stop_threads_flag = True
        
        # Wait for the monitoring process to finish
        self.monitor_process.join()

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
