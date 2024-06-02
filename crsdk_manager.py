# # import os
# # import signal
# # import subprocess
# # import sys
# # import time
# # import multiprocessing
# # from typing import Tuple

# # class CrsdkManager:
# #     """
# #     Manages the CrSDK_HTTPS_Server processes.
# #     """

# #     def __init__(self, shutdown_event: multiprocessing.Event):
# #         """
# #         Initializes the CrsdkManager instance.
        
# #         Parameters:
# #             shutdown_event (multiprocessing.synchronize.Event): Event object for graceful shutdown.
# #         """
# #         self.shutdown_event = shutdown_event
# #         self.process = None
# #         self.terminal_pid = None
# #         self.process_pid = None

# #     def create_CrSDK_process(self) -> Tuple[bool, str]:
# #         """
# #         Creates a new CrSDK process.
        
# #         Returns:
# #             Tuple[bool, str]: A tuple containing the success flag and a message.
# #         """
# #         try:
# #             self.process = multiprocessing.Process(target=self.check_and_launch_CrSDK_HTTPS_Server, args=(self.shutdown_event,))
# #             self.process.name = "CrSDK process"
# #             return True, "Created CrSDK process"
# #         except Exception as e:
# #             return False, f"Error creating CrSDK process: {e}"

# #     def activate_CrSDK_processes(self) -> Tuple[bool, str]:
# #         """
# #         Activates CrSDK processes by starting each process.

# #         Returns:
# #             Tuple[bool, str]: Status and message indicating success or error.
# #         """
# #         try:
# #             if not self.process:
# #                 return False, "No CrSDK process to activate"

# #             self.process.start()
# #             return True, "Activated CrSDK process"
# #         except Exception as e:
# #             return False, f"Error activating CrSDK process: {e}"
    
# #     def check_and_launch_CrSDK_HTTPS_Server(self, shutdown_event: multiprocessing.Event) -> Tuple[bool, str]:
# #         """
# #         Checks if the CrSDK_HTTPS_Server program is running, and launches it if not. The function
# #         continuously checks the server status and manages its lifecycle, including responding to 
# #         termination signals.
# #         Parameters:
# #             shutdown_event (multiprocessing.synchronize.Event): Event object for graceful shutdown.
# #         Returns:
# #             Tuple[bool, str]: A tuple containing the success flag and a message.
# #         """
# #         try:
# #             main_path = "CrSDK_HTTPS_Server"
            
# #             # Determine the main path based on whether the script is frozen
# #             if getattr(sys, 'frozen', False):
# #                 main_path = os.path.join(sys._MEIPASS, main_path)
# #             else:
# #                 main_path = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), main_path)

# #             while not shutdown_event.is_set():
# #                 if not os.path.exists(main_path):
# #                     return False, f"CrSDK_HTTPS_Server program not found at: {main_path}"

# #                 # Check if the process is already running
# #                 result = subprocess.run(['pgrep', '-fx', main_path], capture_output=True, text=True)
# #                 if not result.stdout:
# #                     # Start the program in a new terminal window using xterm without the -hold option
# #                     self.process = subprocess.Popen(
# #                         ['xterm', '-e', main_path],
# #                         preexec_fn=os.setsid  # Start the process in a new session
# #                     )
# #                     self.terminal_pid = self.process.pid
# #                     time.sleep(1)  # Give the process time to start
# #                     self.process_pid = self._get_child_pid(self.terminal_pid)
# #                     if self.process_pid:
# #                         print(f"CrSDK_HTTPS_Server process launched successfully with PID {self.process_pid} and terminal PID {self.terminal_pid}")
# #                     else:
# #                         print("Failed to get child PID")

# #                     while True:
# #                         if shutdown_event.is_set():
# #                             print("CrSDK process Exiting...")
# #                             self.terminate_CrSDK_HTTPS_Server()
# #                             return

# #                         # Check if the process has terminated
# #                         return_code = self.process.poll()
# #                         if return_code is not None:
# #                             print(f"CrSDK_HTTPS_Server process exited with code {return_code}")
# #                             if return_code == 0:
# #                                 print("CrSDK_HTTPS_Server process exited successfully.")
# #                                 break  # Exit the loop if the process succeeded
# #                             else:
# #                                 print("CrSDK_HTTPS_Server process failed, restarting...")
# #                                 break  # Exit the loop to restart the process
# #                         time.sleep(1)

# #                 else:
# #                     print("CrSDK_HTTPS_Server program is already running.")

# #                 # Wait for 60 seconds before checking again
# #                 for _ in range(60):
# #                     if shutdown_event.is_set():
# #                         print("CrSDK process Exiting...")
# #                         self.terminate_CrSDK_HTTPS_Server()
# #                         return  # Exit the loop immediately if shutdown_event is set
# #                     time.sleep(1)

# #         except subprocess.CalledProcessError as e:
# #             return False, f"Error checking and launching CrSDK_HTTPS_Server program: {e}"
# #         except Exception as e:
# #             return False, f"Caught an unexpected error: {e}"

# #         return True, "Operation completed successfully." 
    
# #     def _get_child_pid(self, parent_pid: int) -> int:
# #         """
# #         Gets the PID of the child process running inside the terminal emulator.

# #         Parameters:
# #             parent_pid (int): The PID of the terminal emulator.

# #         Returns:
# #             int: The PID of the child process, or None if not found.
# #         """
# #         try:
# #             for _ in range(5):  # Retry a few times to ensure the child process has started
# #                 result = subprocess.run(['pgrep', '-P', str(parent_pid)], capture_output=True, text=True)
# #                 if result.stdout:
# #                     return int(result.stdout.strip().split('\n')[0])
# #                 time.sleep(1)  # Wait a bit before retrying
# #             return None
# #         except Exception as e:
# #             print(f"Error getting child PID: {e}")
# #             return None

# #     def terminate_CrSDK_HTTPS_Server(self):
# #         """
# #         Terminates the CrSDK_HTTPS_Server process and closes the terminal window.
# #         """
# #         # First, try to terminate the crsdk process with SIGINT
# #         if self.process_pid:
# #             print(f"Attempting to send SIGINT (signal 2) to crsdk process {self.process_pid}")
# #             success, message = self.send_signal_to_process(self.process_pid, signal.SIGINT)
# #             print(message)
# #             time.sleep(2)  # Give the server process time to handle the signal and terminate gracefully
# #         else:
# #             print("No server PID found to terminate")

# #         # Then, try to terminate the terminal process with SIGTERM
# #         if self.terminal_pid:
# #             print(f"Attempting to send SIGTERM (signal 15) to terminal process {self.terminal_pid}")
# #             success, message = self.send_signal_to_process(-os.getpgid(self.terminal_pid), signal.SIGTERM)
# #             print(message)
# #         else:
# #             print("No terminal PID found to terminate")

# #         # Ensure the process is terminated
# #         if self.process.is_alive():
# #             print(f"Terminating the process: {self.process}")
# #             self.process.terminate()
# #             self.process.join()

# #     @staticmethod
# #     def send_signal_to_process(pid: int, signal_type: int = signal.SIGINT) -> Tuple[bool, str]:
# #         """
# #         Sends a specified signal to a process with the given PID.

# #         Parameters:
# #             pid (int): The process ID to which the signal will be sent.
# #             signal_type (int): The signal type to send (default is SIGINT).

# #         Returns:
# #             Tuple[bool, str]: A tuple containing a success flag (True/False) and a message.
# #         """
# #         try:
# #             # Send the signal to the process
# #             os.kill(pid, signal_type)
# #             return True, f"Successfully sent signal {signal_type} to process {pid}"
# #         except ProcessLookupError:
# #             return False, f"Process {pid} not found"
# #         except PermissionError:
# #             return False, f"Permission denied when sending signal {signal_type} to process {pid}"
# #         except Exception as e:
# #             return False, f"Unexpected error: {e}"




# import os
# import signal
# import subprocess
# import sys
# import time
# import multiprocessing
# from typing import Tuple

# class CrsdkManager:
#     """
#     Manages the CrSDK_HTTPS_Server processes.
#     """

#     def __init__(self, shutdown_event: multiprocessing.Event, start_program_CrSDK: multiprocessing.Event):
#         """
#         Initializes the CrsdkManager instance.
        
#         Parameters:
#             shutdown_event (multiprocessing.synchronize.Event): Event object for graceful shutdown.
#             start_program_CrSDK (multiprocessing.synchronize.Event): Event object for Restart the CrSDK program.
#         """
#         self.shutdown_event = shutdown_event
#         self.start_program_CrSDK = start_program_CrSDK
#         self.terminal_process = None
#         self.terminal_pid = None
#         self.process_pid = None
#         self.exited_successfully = False

#     def create_CrSDK_process(self) -> Tuple[bool, str]:
#         """
#         Creates a new CrSDK process.
        
#         Returns:
#             Tuple[bool, str]: A tuple containing the success flag and a message.
#         """
#         try:
#             self.terminal_process = multiprocessing.Process(target=self.check_and_launch_CrSDK_HTTPS_Server, args=(self.shutdown_event, self.start_program_CrSDK,))
#             self.terminal_process.name = "CrSDK process"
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
#             if not self.terminal_process:
#                 return False, "No CrSDK process to activate"

#             self.terminal_process.start()
#             return True, "Activated CrSDK process"
#         except Exception as e:
#             return False, f"Error activating CrSDK process: {e}"

#     def check_and_launch_CrSDK_HTTPS_Server(self, shutdown_event: multiprocessing.Event, start_program_CrSDK: multiprocessing.Event) -> Tuple[bool, str]:
#         """
#         Checks if the CrSDK_HTTPS_Server program is running, and launches it if not. The function
#         continuously checks the server status and manages its lifecycle, including responding to 
#         termination signals.
#         Parameters:
#             shutdown_event (multiprocessing.synchronize.Event): Event object for graceful shutdown.
#             start_program_CrSDK (multiprocessing.synchronize.Event): Event object for Restart the CrSDK program.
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
                

#                 # Check if the process is already running
#                 result = subprocess.run(['pgrep', '-fx', main_path], capture_output=True, text=True)
#                 if not result.stdout:
#                     if not self.exited_successfully or start_program_CrSDK.is_set():

#                         # File to store the exit code
#                         exit_code_file = "/tmp/crsdk_exit_code.txt"
#                         # Start the program in a new terminal window using xterm without the -hold option
#                         terminal_command = f"xterm -e bash -c '{main_path}; echo $? > {exit_code_file}'"
#                         self.terminal_process = subprocess.Popen(terminal_command, shell=True, preexec_fn=os.setsid)
#                         self.terminal_pid = self.terminal_process.pid
#                         time.sleep(1)  # Give the process time to start
#                         self.process_pid = self._get_child_pid(self.terminal_pid)
#                         if self.process_pid:
#                             print(f"CrSDK_HTTPS_Server process launched successfully with PID {self.process_pid} and terminal PID {self.terminal_pid}")
#                         else:
#                             print("Failed to get child PID")

#                         start_program_CrSDK.clear()

#                         while True:
#                             if shutdown_event.is_set():
#                                 print("CrSDK process Exiting...")
#                                 self.terminate_CrSDK_HTTPS_Server()
#                                 return

#                             # Check if the process has terminated
#                             return_code = self.terminal_process.poll()
#                             if return_code is not None:
#                                 # print(f"Terminal process exited with code {return_code}")

#                                 # Read the child process exit code from the file
#                                 if os.path.exists(exit_code_file):
#                                     with open(exit_code_file, 'r') as f:
#                                         child_exit_code = int(f.read().strip())
#                                         print(f"CrSDK_HTTPS_Server process exited with code {child_exit_code}")
#                                         if child_exit_code == 0:
#                                             print("CrSDK_HTTPS_Server process exited successfully.")
#                                             self.exited_successfully = True
#                                             break  # Exit the loop if the process succeeded
#                                         else:
#                                             print("CrSDK_HTTPS_Server process failed, restarting...")
#                                             self.exited_successfully = False
#                                             break  # Exit the loop to restart the process

#                             time.sleep(1)
#                     else:
#                         print(f"\nThe running of the CrSDK_HTTPS_Server program was stopped by the user with a signal from the keyboard.\nPlease press `Ctrl+\` on your keyboard to run the program again")
#                 else:
#                     print("CrSDK_HTTPS_Server program is already running.")

#                 # Wait for 60 seconds before checking again
#                 for _ in range(10):
#                     if shutdown_event.is_set():
#                         print("CrSDK process Exiting...")
#                         self.terminate_CrSDK_HTTPS_Server()
#                         return  # Exit the loop immediately if shutdown_event is set
#                     time.sleep(1)

#         except subprocess.CalledProcessError as e:
#             return False, f"Error checking and launching CrSDK_HTTPS_Server program: {e}"
#         except Exception as e:
#             return False, f"Caught an unexpected error: {e}"

#         return True, "Operation completed successfully."

#     def _get_child_pid(self, parent_pid: int) -> int:
#         """
#         Gets the PID of the child process running inside the terminal emulator.

#         Parameters:
#             parent_pid (int): The PID of the terminal emulator.

#         Returns:
#             int: The PID of the child process, or None if not found.
#         """
#         try:
#             for _ in range(5):  # Retry a few times to ensure the child process has started
#                 result = subprocess.run(['pgrep', '-P', str(parent_pid)], capture_output=True, text=True)
#                 if result.stdout:
#                     return int(result.stdout.strip().split('\n')[0])
#                 time.sleep(1)  # Wait a bit before retrying
#             return None
#         except Exception as e:
#             print(f"Error getting child PID: {e}")
#             return None

#     def terminate_CrSDK_HTTPS_Server(self):
#         """
#         Terminates the CrSDK_HTTPS_Server process and closes the terminal window.
#         """
#         # First, try to terminate the crsdk process with SIGINT
#         if self.process_pid:
#             print(f"Attempting to send SIGINT (signal 2) to crsdk process {self.process_pid}")
#             success, message = self.send_signal_to_process(self.process_pid, signal.SIGINT)
#             print(message)
#             time.sleep(2)  # Give the server process time to handle the signal and terminate gracefully
#         else:
#             print("No server PID found to terminate")

#         # Then, try to terminate the terminal process with SIGTERM
#         if self.terminal_pid:
#             print(f"Attempting to send SIGTERM (signal 15) to terminal process {self.terminal_pid}")
#             success, message = self.send_signal_to_process(os.getpgid(self.terminal_pid), signal.SIGTERM)
#             print(message)
#         else:
#             print("No terminal PID found to terminate")

#         # File to store the exit code
#         exit_code_file = "/tmp/crsdk_exit_code.txt"
        
#         # Check if the process has terminated
#         return_code = self.terminal_process.poll()
#         if return_code is not None:
#             # Read the child process exit code from the file
#             if os.path.exists(exit_code_file):
#                 with open(exit_code_file, 'r') as f:
#                     child_exit_code = int(f.read().strip())
#                     print(f"CrSDK_HTTPS_Server process exited with code {child_exit_code}")
#                     if child_exit_code == 0:
#                         print("CrSDK_HTTPS_Server process exited successfully.")
#                     else:
#                         print("CrSDK_HTTPS_Server process failed")

#         # Ensure the process is terminated
#         if self.terminal_process.is_alive():
#             print(f"Terminating the process: {self.terminal_process}")
#             self.terminal_process.terminate()
#             self.terminal_process.join()

#     @staticmethod
#     def send_signal_to_process(pid: int, signal_type: int = signal.SIGINT) -> Tuple[bool, str]:
#         """
#         Sends a specified signal to a process with the given PID.

#         Parameters:
#             pid (int): The process ID to which the signal will be sent.
#             signal_type (int): The signal type to send (default is SIGINT).

#         Returns:
#             Tuple[bool, str]: A tuple containing a success flag (True/False) and a message.
#         """
#         try:
#             # Send the signal to the process
#             os.kill(pid, signal_type)
#             return True, f"Successfully sent signal {signal_type} to process {pid}"
#         except ProcessLookupError:
#             return False, f"Process {pid} not found"
#         except PermissionError:
#             return False, f"Permission denied when sending signal {signal_type} to process {pid}"
#         except Exception as e:
#             return False, f"Unexpected error: {e}"




import os
import signal
import subprocess
import sys
import time
import multiprocessing
from typing import Tuple

class CrsdkManager:
    """
    Manages the CrSDK_HTTPS_Server processes.
    """

    def __init__(self, shutdown_event: multiprocessing.Event):
        """
        Initializes the CrsdkManager instance.
        
        Parameters:
            shutdown_event (multiprocessing.synchronize.Event): Event object for graceful shutdown.
        """
        self.shutdown_event = shutdown_event
        self.process = None
        self.terminal_pid = None
        self.process_pid = None

    def create_CrSDK_process(self) -> Tuple[bool, str]:
        """
        Creates a new CrSDK process.
        
        Returns:
            Tuple[bool, str]: A tuple containing the success flag and a message.
        """
        try:
            self.process = multiprocessing.Process(target=self.check_and_launch_CrSDK_HTTPS_Server, args=(self.shutdown_event,))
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
    
    def check_and_launch_CrSDK_HTTPS_Server(self, shutdown_event: multiprocessing.Event) -> Tuple[bool, str]:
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

                # Check if the process is already running
                result = subprocess.run(['pgrep', '-fx', main_path], capture_output=True, text=True)
                if not result.stdout:
                    # Start the program in a new terminal window using xterm without the -hold option
                    self.process = subprocess.Popen(
                        ['xterm', '-e', main_path],
                        preexec_fn=os.setsid  # Start the process in a new session
                    )
                    self.terminal_pid = self.process.pid
                    time.sleep(1)  # Give the process time to start
                    self.process_pid = self._get_child_pid(self.terminal_pid)
                    if self.process_pid:
                        print(f"CrSDK_HTTPS_Server process launched successfully with PID {self.process_pid} and terminal PID {self.terminal_pid}")
                    else:
                        print("Failed to get child PID")

                    while True:
                        if shutdown_event.is_set():
                            print("CrSDK process Exiting...")
                            self.terminate_CrSDK_HTTPS_Server()
                            return

                        # Check if the process has terminated
                        return_code = self.process.poll()
                        if return_code is not None:
                            print(f"CrSDK_HTTPS_Server process exited with code {return_code}")
                            if return_code == 0:
                                print("CrSDK_HTTPS_Server process exited successfully.")
                                break  # Exit the loop if the process succeeded
                            else:
                                print("CrSDK_HTTPS_Server process failed, restarting...")
                                break  # Exit the loop to restart the process
                        time.sleep(1)

                else:
                    print("CrSDK_HTTPS_Server program is already running.")

                # Wait for 60 seconds before checking again
                for _ in range(60):
                    if shutdown_event.is_set():
                        print("CrSDK process Exiting...")
                        self.terminate_CrSDK_HTTPS_Server()
                        return  # Exit the loop immediately if shutdown_event is set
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
            for _ in range(5):  # Retry a few times to ensure the child process has started
                result = subprocess.run(['pgrep', '-P', str(parent_pid)], capture_output=True, text=True)
                if result.stdout:
                    return int(result.stdout.strip().split('\n')[0])
                time.sleep(1)  # Wait a bit before retrying
            return None
        except Exception as e:
            print(f"Error getting child PID: {e}")
            return None

    def terminate_CrSDK_HTTPS_Server(self):
        """
        Terminates the CrSDK_HTTPS_Server process and closes the terminal window.
        """
        # First, try to terminate the crsdk process with SIGINT
        if self.process_pid:
            print(f"Attempting to send SIGINT (signal 2) to crsdk process {self.process_pid}")
            success, message = self.send_signal_to_process(self.process_pid, signal.SIGINT)
            print(message)
            time.sleep(2)  # Give the server process time to handle the signal and terminate gracefully
        else:
            print("No server PID found to terminate")

        # Then, try to terminate the terminal process with SIGTERM
        if self.terminal_pid:
            print(f"Attempting to send SIGTERM (signal 15) to terminal process {self.terminal_pid}")
            success, message = self.send_signal_to_process(-os.getpgid(self.terminal_pid), signal.SIGTERM)
            print(message)
        else:
            print("No terminal PID found to terminate")

        # Ensure the process is terminated
        if self.process.is_alive():
            print(f"Terminating the process: {self.process}")
            self.process.terminate()
            self.process.join()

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