import os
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

    # Checks if the CrSDK_HTTPS_Server program for a specific camera is running, and launches it if not.
    def check_and_launch_CrSDK_HTTPS_Server(self, shutdown_event):
        try:
            main_path = "CrSDK_HTTPS_Server"
            if getattr(sys, 'frozen', False):
                main_path = os.path.join(sys._MEIPASS, main_path)
            else:
                main_path = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), main_path)

            while not shutdown_event.is_set():
                if not os.path.exists(main_path):
                    print(f"CrSDK_HTTPS_Server program not found at: {main_path}")
                    return False, "CrSDK_HTTPS_Server program not found."

                # Using pgrep with exact matching
                result = subprocess.run(['pgrep', '-fx', main_path], capture_output=True, text=True)
                if not result.stdout:
                    # Launch the program if not found
                    process = subprocess.Popen([main_path])
                    print("CrSDK_HTTPS_Server program launched successfully.")
                else:
                    print("CrSDK_HTTPS_Server program is already running.")

                # Sleep with periodic shutdown check
                for _ in range(60):
                    if shutdown_event.is_set():
                        break
                    time.sleep(1)

        except subprocess.CalledProcessError as e:
            return False, f"Error checking and launching CrSDK_HTTPS_Server program: {e}"
        except Exception as e:
            print(f"Caught an unexpected error: {e}")

        return True, "Operation completed successfully."
