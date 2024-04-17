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
        manager (multiprocessing.Manager): Manager instance for managing shared resources.
        shutdown_flag (multiprocessing.Value): Flag to signal camera processes to exit gracefully.

    Methods:
       
        check_and_launch_CrSDK_HTTPS_Server(self):
            Checks if the CrSDK_HTTPS_Server program is running, and launches it if not.

    Example usage:
        crsdk_manager.check_and_launch_CrSDK_HTTPS_Server()
    """

    # Constructor method to initialize the CameraManager instance.
    def __init__(self):
        """
        Constructor method to initialize the CameraManager instance.
        """
        self.manager = Manager()
        self.message_queue = self.manager.Queue()      

    # Checks if the C++ program for a specific camera is running, and launches it if not.
    def check_and_launch_CrSDK_HTTPS_Server(self, shutdown_event):
        """
        Checks if the CrSDK_HTTPS_Server program is running, and launches it if not.

        Returns:
            tuple: (bool, str) indicating success (True/False) and a message.
        """
        try:
            # Check if the CrSDK_HTTPS_Server program is running
            main_path = "CrSDK_HTTPS_Server"

            if getattr(sys, 'frozen', False):
                # If running in a PyInstaller bundle, adjust the paths
                main_path = os.path.join(sys._MEIPASS, main_path)
            else:
                # If running as a script, adjust the paths based on the script location
                main_path = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), main_path)

            while not shutdown_event.is_set():

                # Check if file exists
                if not os.path.exists(main_path):
                    print(f"CrSDK_HTTPS_Server program not found at: {main_path}")
                    # Optionally, handle the case where the file is missing (e.g., exit)
                    return False, "CrSDK_HTTPS_Server program not found."
            
                # Check if running, launch if not
                # if not subprocess.run(['pgrep', '-f', f'{main_path} '], capture_output=True).stdout.strip():
                if not subprocess.run(['pgrep', '-f', f'{main_path} '], capture_output=True).stdout:
                    # Launch the program in a non-blocking way using Popen
                    process = subprocess.Popen([main_path])
                    print(f"CrSDK_HTTPS_Server program launched successfully.")
                # else:
                    # print(f"CrSDK_HTTPS_Server program is already running.")

                # Sleep for a while before checking again
                time.sleep(60)

        except subprocess.CalledProcessError as e:
            return False, f"Error checking and launching CrSDK_HTTPS_Server program."
        except multiprocessing.ProcessError:
            # Handle the exception raised when process.terminate() is called
            pass
        except multiprocessing.BrokenPipeError:
            # Handle BrokenPipeError when the pipe to the subprocess is closed
            pass
        except multiprocessing.Terminated:
            # Handle the Terminate exception and exit the loop
            pass
