import asyncio
import configparser
import multiprocessing
import time
import logging
import os
from flask import Flask
from concurrent_log_handler import ConcurrentRotatingFileHandler

# Import the functions from the files
from camera_manager import CameraManager
from threads_manager import ThreadManager
from docker_container_manager import DockerContainerManager
from server_manager import ServerManager
from crsdk_manager import CrsdkManager

# Global flag to indicate threads should stop
stop_threads_flag = False

# Declare the global variable here
sys_conf = None

# Configure logging
log_file = './server_logs.log'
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

# Instantiate the CameraManager class
camera_manager = CameraManager()


# Read configuration values from a configuration file.
def read_config(file_path):
    """
    Read configuration values from a configuration file.

    Parameters:
        - file_path (str): The path to the configuration file. Default is 'config.conf'.

    Returns:
        dict: A dictionary containing the configuration values.
    """
    try:
        config = configparser.ConfigParser()
        config.read(file_path)

        # Extract configuration values into a dictionary
        sys_conf = {
            "host": config.get('Credentials', 'HOST'),
            # Add more configuration values as needed
        }

        return {"status": "success", "config": sys_conf}

    except Exception as e:
        error_message = f"Failed to read configuration: {e}"
        logger.error(error_message)
        return {"status": "error", "message": error_message}


# Creates camera processes using the CameraManager.
def create_camera_processes( num_processes=2):
    """
    Creates camera processes using the CameraManager.

    Parameters:
        - num_processes (int): The number of camera processes to create. Default is 3.

    Returns:
        dict: Status and message.
    """
    global camera_manager
    try:
        # Create camera processes
        for index in range(num_processes):
            camera_manager.create_camera_process(index)
        return {"status": "success", "message": f"Created {num_processes} camera processes"}, 200
    except Exception as e:
        # Handle any other exceptions that might occur
        logger.error(f"Error creating camera processes: {e}")
        return {"status": "error", "message": f"Error creating camera processes: {e}"}, 500


# Activates all camera processes managed by the CameraManager.
def activate_all_cameras():
    """
    Activates all camera processes managed by the CameraManager.

    Returns:
        dict: Status and message.
    """
    global camera_manager
    try:
        # Activate all camera processes
        activation_result = camera_manager.activate_all_cameras_processes()
        logger.info(activation_result)
        logger.info(camera_manager.cameras_processes)
        return {"status": "success", "message": "Activated all cameras"}, 200
    except Exception as e:
        # Handle any other exceptions that might occur
        logger.error(f"Error activating all cameras: {e}")
        return {"status": "error", "message": f"Error activating all cameras: {e}"}, 500


# Activates all camera processes managed by the CameraManager.
def closing_all_cameras():
    """
    closing all camera processes managed by the CameraManager.

    Returns:
        dict: Status and message.
    """
    global camera_manager
    try:
        # closing all camera processes
        activation_result = camera_manager.close_all_cameras_processes()
        logger.info(activation_result)
        logger.info(camera_manager.cameras_processes)
        return {"status": "success", "message": "closing all cameras"}, 200
    except Exception as e:
        # Handle any other exceptions that might occur
        logger.error(f"Error activating all cameras: {e}")
        return {"status": "error", "message": f"Error closing all cameras: {e}"}, 500


# Main function to run the program.
async def main():
    """
    Main function to run the program.
    """

    # Use the global variables
    global camera_manager
    sys_conf = None

    try:

        config_path = "~/Projects/Dodrio-local-server/Dodrio-local-server/pythonic_sender/config.conf"
        expanded_path = os.path.abspath(os.path.expanduser(config_path))
        logger.info(f"Absolute path to config file: {expanded_path}")

        result = read_config(expanded_path)

        if result["status"] == "success":
            sys_conf = result["config"]
        
        else:
            # Handle the error
            logger.error(result["message"])
            # Handle the error as needed, e.g., exit the script or use default values


        # Initialize DockerContainerManager
        docker_manager = DockerContainerManager()

        # Use check_and_start_docker_container method
        success, message = docker_manager.check_and_start_docker_container()
        logger.info(f"Success: {success}, Message: {message}")

        # Initialize CrsdkManager
        crsdk_manager = CrsdkManager()
        crsdk_manager.check_and_launch_CrSDK_HTTPS_Server()

        # Initialize app as a global variable
        app = Flask(__name__)
        server_manager = ServerManager(app, camera_manager)

        # Create an event to signal when threads have been started
        start_event = multiprocessing.Event()

         # Create a queue to signal when threads have been started
        queue = multiprocessing.Queue()

        # Instantiate the ThreadManager class
        threads_manager = ThreadManager(sys_conf, app, start_event, queue)

        # Initializes and adds threads to the global list.
        threads_manager.initialize_threads()

        # Start threads from the provided list.
        threads_manager.start_threads_process()

        # Monitor and restart threads if needed.
        threads_manager.start_monitoring_process()

        # Creates camera processes using the CameraManager.
        create_camera_result = create_camera_processes()
        logger.info(create_camera_result)

        # Activates all camera processes managed by the CameraManager.
        activate_camera_result_tuple = activate_all_cameras()

        # Access the dictionary part of the tuple
        activate_camera_result = activate_camera_result_tuple[0]

        # Check the status in the result
        if activate_camera_result["status"] == "success":
            logger.info("Camera has been activated successfully!")
        else:
            logger.error("Error activating camera: %s", activate_camera_result["message"])

        # # Pause for one minute (5 seconds)
        # time.sleep(5)

        # # Closes all camera processes managed by the CameraManager.
        # closing_camera_result_tuple = closing_all_cameras()
        
        # # Access the dictionary part of the tuple
        # closing_camera_result = closing_camera_result_tuple[0]

        # # Check the status in the result
        # if closing_camera_result["status"] == "success":
        #     logger.info("All cameras have been closed successfully!")
        # else:
        #     logger.error("Error closing cameras: %s", closing_camera_result["message"])

         # Infinite loop to keep the script running
        while True:
            logger.info("Main process working...")
            # logger.info(camera_manager.cameras_processes)
            logger.info(server_manager.camera_manager.cameras_processes)
            time.sleep(60)


    except KeyboardInterrupt:
        logger.info("Script interrupted. Performing cleanup...")
        # Stop the threads when interrupted
        threads_manager.stop_threads()

        # Change these lines in your main function
        for process, _ in camera_manager.cameras_processes:
            if process is not None:
                if process.is_alive():
                    logger.info(f"closing process: {process}")

                    # Terminate processes
                    process.terminate()

                    # Join processes
                    process.join()

    finally:
        logger.info("Script exiting.")


# Use the if __name__ == "__main__" block to run the script
if __name__ == "__main__":
    asyncio.run(main())