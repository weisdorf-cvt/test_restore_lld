# Configure logging
import logging
import multiprocessing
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
def activate_all_cameras_processes(processes):
    """
    Activates all processes in the given list.

    Properly handles errors by capturing the error and logging it.

    Parameters:
        - processes (list): List of multiprocessing.Process objects.

    Returns:
        dict: Status and message.
    """
    try:
        for process in processes:
            logger.info(process)
            process.start()
        return {"status": "success", "message": "Activated all cameras"}, 200
    except Exception as e:
        logger.error(f"Error activating all cameras: {e}")
        return {"status": "error", "message": f"Error activating all cameras: {e}"}, 500


# Closes all processes in the given list.
def close_all_cameras_processes(processes):
    """
    Closes all processes in the given list.
    Properly handles errors by capturing the error and logging it.
    Parameters:
        - processes (list): List of multiprocessing.Process objects.
    Returns:
        dict: Status and message.
    """
    logger.info(processes)
    try:
        logger.info(processes)
        for process in processes:
            logger.info(f"Processing {process} of type {type(process)}")
            if isinstance(process, multiprocessing.Process) and process is not None and hasattr(process, 'terminate'):
                logger.info(f"Process is alive: {process.is_alive()}")
                logger.info("Terminating and joining process.")
                try:
                    process.terminate()
                    process.join()
                except Exception as e:
                    logger.error(f"Error terminating and joining process: {e}")
            else:
                logger.warning("Attempted to close a non-Process or NoneType object.")
        return {"status": "success", "message": "Closed all cameras"}, 200
    except Exception as e:
        logger.error(f"Error closing all cameras: {e}")
        return {"status": "error", "message": f"Error closing all cameras: {e}"}, 500

    
# Activates the process at the specified index in the given list.
def activate_camera_process_by_index(processes, index):
    """
    Activates the process at the specified index in the given list.

    Parameters:
        - processes (list): List of multiprocessing.Process objects.
        - index (int): Index of the process to activate.

    Returns:
        dict: Status and message.
    """
    try:
        process = processes[index]
        process.start()
        return {"status": "success", "message": f"Activated camera at index {index}"}, 200
    except IndexError:
        logger.error(f"Index {index} is out of range.")
        return {"status": "error", "message": f"Index {index} is out of range."}, 400
    except Exception as e:
        logger.error(f"Error activating camera at index {index}: {e}")
        return {"status": "error", "message": f"Error activating camera at index {index}: {e}"}, 500


# Closes the process at the specified index in the given list.
def close_camera_process_by_index(processes, index):
    """
    Closes the process at the specified index in the given list.

    Parameters:
        - processes (list): List of multiprocessing.Process objects.
        - index (int): Index of the process to close.

    Returns:
        dict: Status and message.
    """
    try:
        process = processes[index]
        process.terminate()
        process.join()
        return {"status": "success", "message": f"Closed camera at index {index}"}, 200
    except IndexError:
        logger.error(f"Index {index} is out of range.")
        return {"status": "error", "message": f"Index {index} is out of range."}, 400
    except Exception as e:
        logger.error(f"Error closing camera at index {index}: {e}")
        return {"status": "error", "message": f"Error closing camera at index {index}: {e}"}, 500

