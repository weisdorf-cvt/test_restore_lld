import os
from multiprocessing import Manager
import subprocess
import sys
import time

class CrsdkManager:
    """
    Manages the CrSDK_HTTPS_Server processes.

    Attributes:
        manager (multiprocessing.Manager): Manager instance for managing shared resources.
        message_queue (multiprocessing.Queue): Queue for inter-process communication.

    Methods:
        check_and_launch_CrSDK_HTTPS_Server(shutdown_event):
            Checks if the CrSDK_HTTPS_Server program is running, and launches it if not.

    Example Usage:
        crsdk_manager = CrsdkManager()
        crsdk_manager.check_and_launch_CrSDK_HTTPS_Server(shutdown_event)
    """

    def __init__(self):
        """
        Initializes the CrsdkManager instance.
        """
        self.manager = Manager()
        self.message_queue = self.manager.Queue()      

    def check_and_launch_CrSDK_HTTPS_Server(self, shutdown_event):
        """
        Checks if the CrSDK_HTTPS_Server program is running, and launches it if not.

        Args:
            shutdown_event (multiprocessing.Event): Event object to signal termination.

        Returns:
            Tuple[bool, str]: A tuple containing the success flag (bool) and a message (str).
        """
        try:
            main_path = "CrSDK_HTTPS_Server"

            # Determine the main path based on whether the script is frozen
            if getattr(sys, 'frozen', False):
                main_path = os.path.join(sys._MEIPASS, main_path)
            else:
                main_path = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), main_path)

            # Continuously check and launch the CrSDK_HTTPS_Server program
            while not shutdown_event.is_set():
                if not os.path.exists(main_path):
                    return False, f"CrSDK_HTTPS_Server program not found at: {main_path}"

                # Check if the program is already running
                result = subprocess.run(['pgrep', '-fx', main_path], capture_output=True, text=True)
                if not result.stdout:
                    # Launch the program if not found
                    process = subprocess.Popen([main_path])
                    print("CrSDK_HTTPS_Server program launched successfully.")
                else:
                    print("CrSDK_HTTPS_Server program is already running.")

                # Sleep for a specified duration
                for _ in range(60):
                    if shutdown_event.is_set():
                        break
                    time.sleep(1)

        except subprocess.CalledProcessError as e:
            return False, f"Error checking and launching CrSDK_HTTPS_Server program: {e}"
        except Exception as e:
            print(f"Caught an unexpected error: {e}")

        return True, "Operation completed successfully."
