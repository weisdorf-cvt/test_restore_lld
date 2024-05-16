import os
import subprocess
import sys
import time
from typing import Tuple

class CrsdkManager:
    """
    Manages the CrSDK_HTTPS_Server processes.

    Attributes:
        shutdown_event (multiprocessing.Event): Event object for graceful shutdown.

    Methods:
        check_and_launch_CrSDK_HTTPS_Server(shutdown_event): Checks if the CrSDK_HTTPS_Server program is running, and launches it if not.

    Example Usage:
        shutdown_event = multiprocessing.Event()  
        crsdk_manager = CrsdkManager(shutdown_event)
        crsdk_manager.check_and_launch_CrSDK_HTTPS_Server()
    """

    def __init__(self, shutdown_event):
        """
        Initializes the CrsdkManager instance.

        Parameters:
            shutdown_event (multiprocessing.Event): Event object for graceful shutdown.
        """
        self.shutdown_event = shutdown_event  # Store the shutdown_event
       
    # def check_and_launch_CrSDK_HTTPS_Server(self):
    #     """
    #     Checks if the CrSDK_HTTPS_Server program is running, and launches it if not.

    #     Returns:
    #         Tuple[bool, str]: A tuple containing the success flag (bool) and a message (str).
    #     """
    #     try:
    #         main_path = "CrSDK_HTTPS_Server"

    #         # Determine the main path based on whether the script is frozen
    #         if getattr(sys, 'frozen', False):
    #             main_path = os.path.join(sys._MEIPASS, main_path)
    #         else:
    #             main_path = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), main_path)

    #         # Continuously check and launch the CrSDK_HTTPS_Server program
    #         while not self.shutdown_event.is_set():
    #             if not os.path.exists(main_path):
    #                 return False, f"CrSDK_HTTPS_Server program not found at: {main_path}"

    #             # Check if the program is already running
    #             result = subprocess.run(['pgrep', '-fx', main_path], capture_output=True, text=True)
    #             if not result.stdout:
    #                 # Launch the program if not found
    #                 process = subprocess.Popen([main_path])
    #                 print("CrSDK_HTTPS_Server program launched successfully.")
    #             else:
    #                 print("CrSDK_HTTPS_Server program is already running.")

    #             # Check the shutdown event periodically
    #             for _ in range(60):  # Check every 60 seconds
    #                 if self.shutdown_event.is_set():
    #                     return  # Exit the loop immediately if shutdown_event is set
    #                 time.sleep(1)

    #     except subprocess.CalledProcessError as e:
    #         return False, f"Error checking and launching CrSDK_HTTPS_Server program: {e}"
    #     except Exception as e:
    #         print(f"Caught an unexpected error: {e}")

    #     return True, "Operation completed successfully."

    def check_and_launch_CrSDK_HTTPS_Server(self) -> Tuple[bool, str]:
        """
        Checks if the CrSDK_HTTPS_Server program is running, and launches it if not.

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
            while not self.shutdown_event.is_set():
                if not os.path.exists(main_path):
                    return False, f"CrSDK_HTTPS_Server program not found at: {main_path}"

                # Check if the program is already running
                result = subprocess.run(['pgrep', '-fx', main_path], capture_output=True, text=True)
                if not result.stdout:
                    # Launch the program in a new terminal window if not found
                    if sys.platform == "win32":
                        subprocess.Popen(['start', 'cmd', '/k', main_path], shell=True)
                    elif sys.platform == "darwin":
                        subprocess.Popen(['open', '-a', 'Terminal', main_path])
                    else:  # Assuming a Unix-like system
                        subprocess.Popen(['x-terminal-emulator', '-e', main_path])
                    print("CrSDK_HTTPS_Server program launched successfully.")
                else:
                    print("CrSDK_HTTPS_Server program is already running.")

                # Check the shutdown event periodically
                for _ in range(60):  # Check every 60 seconds
                    if self.shutdown_event.is_set():
                        return True, "Shutdown event set. Exiting."
                    time.sleep(1)

        except subprocess.CalledProcessError as e:
            return False, f"Error checking and launching CrSDK_HTTPS_Server program: {e}"
        except Exception as e:
            print(f"Caught an unexpected error: {e}")
            return False, f"Caught an unexpected error: {e}"

        return True, "Operation completed successfully."
