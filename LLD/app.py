import asyncio
import multiprocessing
import signal
import time
import logging
import os
from concurrent_log_handler import ConcurrentRotatingFileHandler

# Import the functions from the files
from camera_manager import CameraManager
from docker_container_manager import DockerContainerManager
from crsdk_manager import CrsdkManager

# Configure logging
log_file = './logs/server_logs.log'
print(f"Log file path: {log_file}")  # Add this line for debugging

shutdown_event = multiprocessing.Event()  # Create the event object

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


def check_and_launch_CrSDK_HTTPS_Server_thread(crsdk_manager, shutdown_event):
    """
    Function to check and launch CrSDK_HTTPS_Server in a separate thread.

    Args:
        crsdk_manager (CrsdkManager): Instance of the CrsdkManager class.
        shutdown_event (multiprocessing.Event): Event object to signal termination.
    """
    crsdk_manager.check_and_launch_CrSDK_HTTPS_Server(shutdown_event)


def signal_handler(sig, frame):
    print('Signal received: ', sig)
    shutdown_event.set()  # Assuming shutdown_event is accessible here
    print('Graceful shutdown initiated.')

signal.signal(signal.SIGINT, signal_handler)



# Main function to run the program.
async def main():
    """
    Main function to run the program.
    """

    # Use the global variables
    global camera_manager

    try:

        # Initialize DockerContainerManager
        docker_manager = DockerContainerManager()

        # Use check_and_start_docker_container method
        success, message = docker_manager.check_and_start_docker_container()

        if success:
            success, message = docker_manager.is_rabbitmq_server_up()
            logger.info(f"Success: {success}, Message: {message}\n")

        else:
            logger.error("failed to create RabbitMQ container\n")   

        # Creates camera processes using the CameraManager.
        create_camera_result = create_camera_processes()
        logger.info(create_camera_result)

        crsdk_manager = CrsdkManager()

        # Launch the CrSDK_HTTPS_Server function in a separate thread
        check_and_launch_thread = multiprocessing.Process(target=check_and_launch_CrSDK_HTTPS_Server_thread, args=(crsdk_manager, shutdown_event))
        check_and_launch_thread.start()

        # Activates all camera processes managed by the CameraManager.
        activate_camera_result_tuple = activate_all_cameras()

        # Access the dictionary part of the tuple
        activate_camera_result = activate_camera_result_tuple[0]

        # Check the status in the result
        if activate_camera_result["status"] == "success":
            logger.info("Camera has been activated successfully!")
        else:
            logger.error("Error activating camera: %s", activate_camera_result["message"])

        # Infinite loop to keep the script running
        while not shutdown_event.is_set():
            # logger.info("Main process working...")
            time.sleep(60)


    except KeyboardInterrupt:
        logger.info("Script interrupted. Performing cleanup...")
        shutdown_event.set()  # Signal all processes to shut down

        # Change these lines in your main function
        for process, _ in camera_manager.cameras_processes:
            if process is not None and process.is_alive():
                    
                logger.info(f"closing process: {process}")

                # Terminate processes
                process.terminate()

                # Join processes
                process.join()

    finally:
        logger.info("Script exiting.")
        # Perform any final cleanup here, like closing files or database connections


# Use the if __name__ == "__main__" block to run the script
if __name__ == "__main__":
    asyncio.run(main())