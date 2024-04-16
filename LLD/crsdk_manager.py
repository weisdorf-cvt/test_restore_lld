import logging
import os
import multiprocessing
from multiprocessing import Manager
import subprocess
import sys
import time
from typing import Any
from concurrent_log_handler import ConcurrentRotatingFileHandler

class CrsdkManager:
    """
    CrsdkManager class for managing CrSDK_HTTPS_Server processes.

    Attributes:
        log_file (str): Path to the log file for recording events.
        logger (logging.Logger): Logger instance for handling logs.
        cameras_processes (list): List to store camera process instances.
        manager (multiprocessing.Manager): Manager instance for managing shared resources.
        shutdown_flag (multiprocessing.Value): Flag to signal camera processes to exit gracefully.

    Methods:
       
        check_and_launch_CrSDK_HTTPS_Server(self):
            Checks if the CrSDK_HTTPS_Server program is running, and launches it if not.

    Example usage:
        crsdk_manager = CrsdkManager()
        crsdk_manager.check_and_launch_CrSDK_HTTPS_Server()
    """

    # Constructor method to initialize the CameraManager instance.
    def __init__(self, log_file='./logs/Starting_the_cameras_logs.log'):
        """
        Constructor method to initialize the CameraManager instance.

        Parameters:
            log_file (str): Path to the log file for recording events.
        """
        print(f"Log file path: {log_file}\n")
        self.setup_logger(log_file)
        self.manager = Manager()
        self.cameras_processes = []
        self.shutdown_flag = self.manager.Event()
        self.message_queue = self.manager.Queue()      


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

    # Checks if the C++ program for a specific camera is running, and launches it if not.
    def check_and_launch_CrSDK_HTTPS_Server(self, shutdown_flag, shutdown_event):
        """
        Checks if the CrSDK_HTTPS_Server program is running, and launches it if not.

        Returns:
            tuple: (bool, str) indicating success (True/False) and a message.
        """
        try:
            # Check if the CrSDK_HTTPS_Server program is running
            main_path = "CrSDK_HTTPS_Server"
            build_path = "build/CrSDK_HTTPS_Server"

            if getattr(sys, 'frozen', False):
                # If running in a PyInstaller bundle, adjust the paths
                main_path = os.path.join(sys._MEIPASS, main_path)
                build_path = os.path.join(sys._MEIPASS, build_path)
            else:
                # If running as a script, adjust the paths based on the script location
                main_path = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), main_path)
                build_path = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), build_path)

            while not shutdown_event.is_set():
                # Check if running, launch if not
                if not subprocess.run(['pgrep', '-f', f'{main_path} '], capture_output=True).stdout.strip():
                    # Launch the program in a non-blocking way using Popen
                    process = subprocess.Popen([main_path])
                    print(f"CrSDK_HTTPS_Server program launched successfully.")
                else:
                    print(f"CrSDK_HTTPS_Server program is already running.")

                # Sleep for a while before checking again
                time.sleep(60)

        except subprocess.CalledProcessError as e:
            self.logger.error(f"Error checking and launching CrSDK_HTTPS_Server program at index {index}: {e}")
            return False, f"Error checking and launching CrSDK_HTTPS_Server program at index {index}: {e}"
        except multiprocessing.ProcessError:
            # Handle the exception raised when process.terminate() is called
            pass
        except multiprocessing.BrokenPipeError:
            # Handle BrokenPipeError when the pipe to the subprocess is closed
            pass
        except multiprocessing.Terminated:
            # Handle the Terminate exception and exit the loop
            pass
