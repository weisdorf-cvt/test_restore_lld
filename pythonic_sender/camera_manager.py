import logging
import os
import multiprocessing
import subprocess
import sys
from concurrent_log_handler import ConcurrentRotatingFileHandler

class CameraManager:
    """
    CameraManager class for managing camera processes.

    Attributes:
        log_file (str): Path to the log file for recording events.
        logger (logging.Logger): Logger instance for handling logs.
        cameras_processes (list): List to store camera process instances.

    Methods:
        __init__(self, log_file='./Starting_the_cameras_logs.log'):
            Constructor method to initialize the CameraManager instance.

        setup_logger(self, log_file):
            Configures the logger with a file handler for logging events.

        create_camera_process(self, index):
            Creates a new camera process and appends it to the cameras_processes list.

        activate_all_cameras_processes(self):
            Activates all camera processes by starting each process.

        close_all_cameras_processes(self):
            Closes all camera processes by terminating and joining each process.

        activate_camera_by_index(self, index):
            Activates a specific camera process by starting the corresponding process.

        close_camera_by_index(self, index):
            Closes a specific camera process by terminating and joining the corresponding process.

        check_and_launch_cpp_program(self, index):
            Checks if the C++ program for a specific camera is running, and launches it if not.

    Example usage:
        camera_manager = CameraManager()
        camera_manager.create_camera_process(0)
        camera_manager.create_camera_process(1)
        camera_manager.create_camera_process(2)
        camera_manager.activate_all_cameras_processes()
        # ... do other operations ...
        camera_manager.close_all_cameras_processes()
    """
    # Constructor method to initialize the CameraManager instance.
    def __init__(self, log_file='./Starting_the_cameras_logs.log'):
        """
        Constructor method to initialize the CameraManager instance.

        Parameters:
            log_file (str): Path to the log file for recording events.
        """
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

    # Creates a new camera process and appends it to the cameras_processes list.
    def create_camera_process(self, index):
        """
        Creates a new camera process and appends it to the cameras_processes list.

        Parameters:
            index (int): Index of the camera process.
        """
        try:
            camera_process = multiprocessing.Process(target=self.check_and_launch_cpp_program, args=(index,))
            self.cameras_processes.append(camera_process)
        except Exception as e:
            self.logger.error(f"Error creating process for camera {index}: {e}", exc_info=True)

    # Activates all camera processes by starting each process.
    def activate_all_cameras_processes(self):
        """
        Activates all camera processes by starting each process.

        Returns:
            dict: Status and message indicating success or error.
        """
        try:
            for process in self.cameras_processes:
                self.logger.info(process)
                process.start()
            return {"status": "success", "message": "Activated all cameras"}, 200
        except Exception as e:
            self.logger.error(f"Error activating all cameras: {e}")
            return {"status": "error", "message": f"Error activating all cameras: {e}"}, 500
        
    # Closes all camera processes by terminating and joining each process.
    def close_all_cameras_processes(self):
        """
        Closes all camera processes by terminating and joining each process.

        Returns:
            dict: Status and message indicating success or error.
        """
        try:
            for process in self.cameras_processes:
                if process is not None:
                    process.terminate()
                    process.join()
                else:
                    self.logger.warning("Attempted to close a NoneType process.")
            return {"status": "success", "message": "Closed all cameras"}, 200
        except Exception as e:
            self.logger.error(f"Error closing all cameras: {e}")
            return {"status": "error", "message": f"Error closing all cameras: {e}"}, 500

    # Activates a specific camera process by starting the corresponding process.
    def activate_camera_by_index(self, index):
        """
        Activates a specific camera process by starting the corresponding process.

        Parameters:
            index (int): Index of the camera process to be activated.

        Returns:
            dict: Status and message indicating success or error.
        """
        try:
            process = self.cameras_processes[index]
            process.start()
            return {"status": "success", "message": f"Activated camera at index {index}"}, 200
        except IndexError:
            self.logger.error(f"Index {index} is out of range.")
            return {"status": "error", "message": f"Index {index} is out of range."}, 400
        except Exception as e:
            self.logger.error(f"Error activating camera at index {index}: {e}")
            return {"status": "error", "message": f"Error activating camera at index {index}: {e}"}, 500

    # Closes a specific camera process by terminating and joining the corresponding process.
    def close_camera_by_index(self, index):
        """
        Closes a specific camera process by terminating and joining the corresponding process.

        Parameters:
            index (int): Index of the camera process to be closed.

        Returns:
            dict: Status and message indicating success or error.
        """
        try:
            process = self.cameras_processes[index]
            process.terminate()
            process.join()
            return {"status": "success", "message": f"Closed camera at index {index}"}, 200
        except IndexError:
            self.logger.error(f"Index {index} is out of range.")
            return {"status": "error", "message": f"Index {index} is out of range."}, 400
        except Exception as e:
            self.logger.error(f"Error closing camera at index {index}: {e}")
            return {"status": "error", "message": f"Error closing camera at index {index}: {e}"}, 500

    # Checks if the C++ program for a specific camera is running, and launches it if not.
    def check_and_launch_cpp_program(self, index):
        """
        Checks if the C++ program for a specific camera is running, and launches it if not.

        Parameters:
            index (int): Index of the camera process.

        Returns:
            tuple: (bool, str) indicating success (True/False) and a message.
        """
        try:
            # Check if the C++ program is running
            main_path = "main"
            build_path = "build/main"

            if getattr(sys, 'frozen', False):
                # If running in a PyInstaller bundle, adjust the paths
                main_path = os.path.join(sys._MEIPASS, main_path)
                build_path = os.path.join(sys._MEIPASS, build_path)
            else:
                # If running as a script, adjust the paths based on the script location
                main_path = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), main_path)
                build_path = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), build_path)

            if not subprocess.run(['pgrep', '-f', f'{main_path} decklink {index}'], capture_output=True).stdout.strip():
                # If not running, launch the C++ program
                print("\n\n\n\n Current camera index for TESTING ",  index, " | \n\n\n\n\n\n")
                subprocess.run([build_path, 'decklink', str(index)])
                return True, f"C++ program at index {index} launched successfully."
            else:
                return False, f"C++ program at index {index} is already running."
        except subprocess.CalledProcessError as e:
            self.logger.error(f"Error checking and launching C++ program at index {index}: {e}")
            return False, f"Error checking and launching C++ program at index {index}: {e}"