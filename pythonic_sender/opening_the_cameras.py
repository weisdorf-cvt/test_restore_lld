# Configure logging
import logging
import os
from concurrent_log_handler import ConcurrentRotatingFileHandler


log_file = './Starting_the_cameras_logs.log'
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


# Activates all processes in the given list.
def activate_all_cameras_processes(cameras_processes):
    """
    Activates all processes in the given list.

    Properly handles errors by capturing the error and logging it.

    Parameters:
        - processes (list): List of multiprocessing.Process objects.

    Returns:
        None
    """
    for process in cameras_processes:
        try:
            process.start()
        except Exception as e:
            logger.error(f"Error activating process: {e}")


# Closes all processes in the given list.
def close_all_cameras_processes(cameras_processes):
    """
    Closes all processes in the given list.

    Properly handles errors by capturing the error and logging it.

    Parameters:
        - processes (list): List of multiprocessing.Process objects.

    Returns:
        None
    """
    for process in cameras_processes:
        try:
            process.terminate()
            process.join()
        except Exception as e:
            logger.error(f"Error closing process: {e}")


# Activates the process at the specified index in the given list.
def activate_camera_process_by_index(cameras_processes, index):
    """
    Activates the process at the specified index in the given list.

    Parameters:
        - processes (list): List of multiprocessing.Process objects.
        - index (int): Index of the process to activate.

    Properly handles errors by capturing the error and logging it.

    Returns:
        None
    """
    try:
        process = cameras_processes[index]
        process.start()
    except Exception as e:
        logger.error(f"Error activating process at index {index}: {e}")


# Closes the process at the specified index in the given list.
def close_camera_process_by_index(cameras_processes, index):
    """
    Closes the process at the specified index in the given list.

    Parameters:
        - processes (list): List of multiprocessing.Process objects.
        - index (int): Index of the process to close.

    Properly handles errors by capturing the error and logging it.

    Returns:
        None
    """
    try:
        process = cameras_processes[index]
        process.terminate()
        process.join()
    except Exception as e:
        logger.error(f"Error closing process at index {index}: {e}")