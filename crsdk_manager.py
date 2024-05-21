# import os
# import subprocess
# import sys
# import time
# from multiprocessing import Process
# from multiprocessing.synchronize import Event
# from typing import Tuple

# class CrsdkManager:
#     """
#     Manages the CrSDK_HTTPS_Server processes.
#     """

#     def __init__(self, shutdown_event: Event):
#         """
#         Initializes the CrsdkManager instance.
        
#         Parameters:
#             shutdown_event (multiprocessing.synchronize.Event): Event object for graceful shutdown.
#         """
#         self.shutdown_event = shutdown_event  # Store the shutdown_event
#         self.process = None

#     def create_CrSDK_process(self) -> Tuple[bool, str]:
#         """
#         Creates a new CrSDK process.
        
#         Returns:
#             Tuple[bool, str]: A tuple containing the success flag and a message.
#         """
#         try:
#             self.process = Process(target=self.check_and_launch_CrSDK_HTTPS_Server, args=(self.shutdown_event,))
#             self.process.name = "CrSDK process" 
#             return True, "Created CrSDK process"
#         except Exception as e:
#             return False, f"Error creating CrSDK process: {e}"

#     def activate_CrSDK_processes(self) -> Tuple[bool, str]:
#         """
#         Activates CrSDK processes by starting each process.

#         Returns:
#             Tuple[bool, str]: Status and message indicating success or error.
#         """
#         try:
#             if not self.process:
#                 return False, "No CrSDK process to activate"

#             self.process.start()
#             return True, "Activated CrSDK process"
#         except Exception as e:
#             return False, f"Error activating CrSDK process: {e}"

#     def check_and_launch_CrSDK_HTTPS_Server(self, shutdown_event: Event) -> Tuple[bool, str]:
#         """
#         Checks if the CrSDK_HTTPS_Server program is running, and launches it if not. The function
#         continuously checks the server status and manages its lifecycle, including responding to 
#         termination signals.

#         Parameters:
#             shutdown_event (multiprocessing.synchronize.Event): Event object for graceful shutdown.

#         Returns:
#             Tuple[bool, str]: A tuple containing the success flag and a message.
#         """
#         try:
#             main_path = "CrSDK_HTTPS_Server"
            
#             # Determine the main path based on whether the script is frozen
#             if getattr(sys, 'frozen', False):
#                 main_path = os.path.join(sys._MEIPASS, main_path)
#             else:
#                 main_path = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), main_path)

#             while not shutdown_event.is_set():
#                 if not os.path.exists(main_path):
#                     return False, f"CrSDK_HTTPS_Server program not found at: {main_path}"

#                 result = subprocess.run(['pgrep', '-fx', main_path], capture_output=True, text=True)
#                 if not result.stdout:
#                     # Start the program in a new terminal window with a process group
#                     self.process = subprocess.Popen(['x-terminal-emulator', '-e', main_path], preexec_fn=os.setsid)
#                     print("CrSDK_HTTPS_Server program launched successfully.")
#                 else:
#                     print("CrSDK_HTTPS_Server program is already running.")

#                 for _ in range(60):
#                     if shutdown_event.is_set():
#                         if self.process:
#                             return  # Exit the loop immediately if shutdown_event is set
#                     time.sleep(1)

#         except subprocess.CalledProcessError as e:
#             return False, f"Error checking and launching CrSDK_HTTPS_Server program: {e}"
#         except Exception as e:
#             return False, f"Caught an unexpected error: {e}"

#         return True, "Operation completed successfully."


import os
import signal
import subprocess
import sys
import time
from multiprocessing import Process
from multiprocessing.synchronize import Event
from typing import Tuple

class CrsdkManager:
    """
    Manages the CrSDK_HTTPS_Server processes.
    """

    def __init__(self, shutdown_event: Event):
        """
        Initializes the CrsdkManager instance.
        
        Parameters:
            shutdown_event (multiprocessing.synchronize.Event): Event object for graceful shutdown.
        """
        self.shutdown_event = shutdown_event
        self.terminal_pid = None
        self.server_pid = None

    def create_CrSDK_process(self) -> Tuple[bool, str]:
        """
        Creates a new CrSDK process.
        
        Returns:
            Tuple[bool, str]: A tuple containing the success flag and a message.
        """
        try:
            self.process = Process(target=self.check_and_launch_CrSDK_HTTPS_Server, args=(self.shutdown_event,))
            self.process.name = "CrSDK process" 
            return True, "Created CrSDK process"
        except Exception as e:
            return False, f"Error creating CrSDK process: {e}"

    def activate_CrSDK_processes(self) -> Tuple[bool, str]:
        """
        Activates CrSDK processes by starting each process.

        Returns:
            Tuple[bool, str]: Status and message indicating success or error.
        """
        try:
            if not self.process:
                return False, "No CrSDK process to activate"

            self.process.start()
            return True, "Activated CrSDK process"
        except Exception as e:
            return False, f"Error activating CrSDK process: {e}"

    def check_and_launch_CrSDK_HTTPS_Server(self, shutdown_event: Event) -> Tuple[bool, str]:
        """
        Checks if the CrSDK_HTTPS_Server program is running, and launches it if not. The function
        continuously checks the server status and manages its lifecycle, including responding to 
        termination signals.

        Parameters:
            shutdown_event (multiprocessing.synchronize.Event): Event object for graceful shutdown.

        Returns:
            Tuple[bool, str]: A tuple containing the success flag and a message.
        """
        try:
            main_path = "CrSDK_HTTPS_Server"
            
            # Determine the main path based on whether the script is frozen
            if getattr(sys, 'frozen', False):
                main_path = os.path.join(sys._MEIPASS, main_path)
            else:
                main_path = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), main_path)

            while not shutdown_event.is_set():
                if not os.path.exists(main_path):
                    return False, f"CrSDK_HTTPS_Server program not found at: {main_path}"

                result = subprocess.run(['pgrep', '-fx', main_path], capture_output=True, text=True)
                if not result.stdout:
                    # Start the program in a new terminal window using xterm
                    terminal_process = subprocess.Popen(['xterm', '-e', main_path])
                    self.terminal_pid = terminal_process.pid
                    time.sleep(1)  # Give the process time to start
                    self.server_pid = self._get_child_pid(self.terminal_pid)
                    print(f"CrSDK_HTTPS_Server program launched successfully with terminal PID {self.terminal_pid} and server PID {self.server_pid}")
                for _ in range(60):
                    if shutdown_event.is_set():
                        self.terminate_CrSDK_HTTPS_Server()
                        return True, "Shutdown event set. Exiting."
                    time.sleep(1)

        except subprocess.CalledProcessError as e:
            return False, f"Error checking and launching CrSDK_HTTPS_Server program: {e}"
        except Exception as e:
            return False, f"Caught an unexpected error: {e}"

        return True, "Operation completed successfully."

    def _get_child_pid(self, parent_pid: int) -> int:
        """
        Gets the PID of the child process running inside the terminal emulator.

        Parameters:
            parent_pid (int): The PID of the terminal emulator.

        Returns:
            int: The PID of the child process, or None if not found.
        """
        try:
            result = subprocess.run(['pgrep', '-P', str(parent_pid)], capture_output=True, text=True)
            if result.stdout:
                return int(result.stdout.strip().split('\n')[0])
            else:
                return None
        except Exception as e:
            print(f"Error getting child PID: {e}")
            return None

    def terminate_CrSDK_HTTPS_Server(self):
        """
        Terminates the CrSDK_HTTPS_Server process and closes the terminal window.
        """
        # First, try to terminate the server process with SIGINT
        if self.server_pid:
            print(f"Attempting to send SIGINT (signal 2) to server process {self.server_pid}")
            success, message = self.send_signal_to_process(self.server_pid, signal.SIGINT)
            print(message)
        else:
            print("No server PID found to terminate")

        # Then, try to terminate the terminal process with SIGTERM
        if self.terminal_pid:
            print(f"Attempting to send SIGTERM (signal 15) to terminal process {self.terminal_pid}")
            success, message = self.send_signal_to_process(self.terminal_pid, signal.SIGTERM)
            print(message)
        else:
            print("No terminal PID found to terminate")

    @staticmethod
    def send_signal_to_process(pid: int, signal_type: int = signal.SIGINT) -> Tuple[bool, str]:
        """
        Sends a specified signal to a process with the given PID.

        Parameters:
            pid (int): The process ID to which the signal will be sent.
            signal_type (int): The signal type to send (default is SIGINT).

        Returns:
            Tuple[bool, str]: A tuple containing a success flag (True/False) and a message.
        """
        try:
            # Send the signal to the process
            os.kill(pid, signal_type)
            return True, f"Successfully sent signal {signal_type} to process {pid}"
        except ProcessLookupError:
            return False, f"Process {pid} not found"
        except PermissionError:
            return False, f"Permission denied when sending signal {signal_type} to process {pid}"
        except Exception as e:
            return False, f"Unexpected error: {e}"
