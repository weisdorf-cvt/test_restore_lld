import os
import signal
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
        check_and_launch_CrSDK_HTTPS_Server(): Checks if the CrSDK_HTTPS_Server program is running, and launches it if not.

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
        self.process = None

    def signal_handler(self, signum, frame):
        """
        Handles incoming signals and sets the shutdown event, terminating the subprocess if it exists.

        Args:
            signum (int): The signal number.
            frame (frame): The current stack frame.
        """
        print("Signal received, terminating subprocess...")
        if self.process:
            try:
                os.killpg(os.getpgid(self.process.pid), signal.SIGTERM)
            except ProcessLookupError:
                print("Subprocess already terminated.")
        self.shutdown_event.set()

    def check_and_launch_CrSDK_HTTPS_Server(self) -> Tuple[bool, str]:
        """
        Checks if the CrSDK_HTTPS_Server program is running, and launches it if not. The function
        continuously checks the server status and manages its lifecycle, including responding to 
        termination signals.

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

            # Register signal handlers for graceful shutdown
            signal.signal(signal.SIGINT, self.signal_handler)
            signal.signal(signal.SIGTERM, self.signal_handler)

            # Continuously check and launch the CrSDK_HTTPS_Server program
            while not self.shutdown_event.is_set():
                if not os.path.exists(main_path):
                    return False, f"CrSDK_HTTPS_Server program not found at: {main_path}"

                # Check if the program is already running
                result = subprocess.run(['pgrep', '-fx', main_path], capture_output=True, text=True)
                if not result.stdout:
                    # Launch the program in a new terminal window if not found
                    if sys.platform == "win32":
                        self.process = subprocess.Popen(['start', 'cmd', '/k', main_path], shell=True, preexec_fn=os.setsid)
                    elif sys.platform == "darwin":
                        self.process = subprocess.Popen(['open', '-a', 'Terminal', main_path], preexec_fn=os.setsid)
                    else:  # Assuming a Unix-like system
                        self.process = subprocess.Popen(['x-terminal-emulator', '-e', main_path], preexec_fn=os.setsid)
                    print("CrSDK_HTTPS_Server program launched successfully.")
                else:
                    print("CrSDK_HTTPS_Server program is already running.")

                # Check the shutdown event periodically
                for _ in range(60):  # Check every 60 seconds
                    if self.shutdown_event.is_set():
                        # Terminate the subprocess if shutdown event is set
                        if self.process:
                            try:
                                os.killpg(os.getpgid(self.process.pid), signal.SIGTERM)
                            except ProcessLookupError:
                                print("Subprocess already terminated.")
                        return True, "Shutdown event set. Exiting."
                    time.sleep(1)

        except subprocess.CalledProcessError as e:
            return False, f"Error checking and launching CrSDK_HTTPS_Server program: {e}"
        except Exception as e:
            print(f"Caught an unexpected error: {e}")
            return False, f"Caught an unexpected error: {e}"

        return True, "Operation completed successfully."
