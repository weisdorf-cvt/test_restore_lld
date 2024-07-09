import os
import subprocess
import sys
import time
import multiprocessing 
from typing import List, Tuple
import signal

class CameraManager:
    """
    Manages camera processes.

    Attributes:
        cameras_processes (list): List to store camera process instances.
        shutdown_event (multiprocessing.Event): Event object for graceful shutdown.

    Methods:
        __init__(self, shutdown_event): Constructor method to initialize the CameraManager instance.
        create_camera_process(self, index): Creates a new camera process.
        activate_all_cameras_processes(self): Activates all camera processes.
        close_all_cameras_processes(self): Closes all camera processes.
        activate_camera_by_index(self, index): Activates a specific camera process.
        close_camera_by_index(self, index): Closes a specific camera process.
        check_and_launch_cpp_program(self, index, shutdown_event): Checks and launches the C++ program.
        terminate_camera_process(self, index): Closes a specific camera process.
        send_signal_to_process(self, pid, signal_type): Sends a specified signal to a process with the given PID.

    Example Usage:
        shutdown_event = multiprocessing.Event()  
        camera_manager = CameraManager(shutdown_event)
        camera_manager.create_camera_process(0)
        camera_manager.activate_all_cameras_processes()
        # ... do other operations ...
        camera_manager.close_all_cameras_processes()
    """

    def __init__(self, shutdown_event : multiprocessing.Event, cameras_processes : List[Tuple[multiprocessing.Process, multiprocessing.Event]] = []):
        """
        Initializes the CameraManager instance.

        Parameters:
            shutdown_event (multiprocessing.Event): Event object for graceful shutdown.
            cameras_processes (List[Tuple[multiprocessing.Process, multiprocessing.Event]]): List of tuples containing camera processes and their respective events.
        """
        self.shutdown_event = shutdown_event  # Store the shutdown_event
        self.cameras_processes = cameras_processes

    def create_camera_process(self, num_cameras):
        """
        Creates a new camera process and appends it to the cameras_processes list.

        Parameters:
            num_cameras (int): The number of camera processes to create.

        Returns:
            tuple: (bool, str) indicating success and a message.
        """
        try:
            # Create camera processes
            for index in range(num_cameras):
                camera_process = multiprocessing.Process(target=self.check_and_launch_cpp_program, args=(index, self.shutdown_event))
                camera_process.name = f"camera process {index}"
                self.cameras_processes.append((camera_process, self.shutdown_event))

            return True, f"Created {num_cameras} camera processes"
        except Exception as e:
            return False, f"Error creating camera processes: {e}"

    def activate_all_cameras_processes(self):
        """
        Activates all camera processes by starting each process.

        Returns:
            tuple: (bool, str) indicating success and a message.
        """
        try:
            if not self.cameras_processes:
                return False, f"No cameras to activate"

            print("Activate all cameras...")
            updated_processes = []
            for process, shutdown_event in self.cameras_processes:
                process.start()
                updated_processes.append((process, shutdown_event))

            self.cameras_processes = updated_processes
            return True, "All cameras have been activated successfully"
        except Exception as e:
            print(f"Error activating all cameras: {e}")
            return False, f"Error activating all cameras: {e}"

    def close_all_cameras_processes(self):
        """
        Closes all camera processes by terminating and joining each process.

        Returns:
            dict: Status and message indicating success or error.
        """
        try:
            if not self.cameras_processes:
                return {"status": "error", "message": "No cameras to close"}, 400

            self.shutdown_event.set()

            for process, _ in self.cameras_processes:
                if process.is_alive():
                    process.terminate()
                    process.join(timeout=5)

            return {"status": "success", "message": "Closed all cameras", "data": self.cameras_processes}, 200
        except Exception as e:
            print(f"Error closing all cameras: {e}")
            return {"status": "error", "message": f"Error closing all cameras: {e}"}, 500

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
            print(f"Index {index} is out of range.")
            return {"status": "error", "message": f"Index {index} is out of range."}, 400
        except Exception as e:
            print(f"Error activating camera at index {index}: {e}")
            return {"status": "error", "message": f"Error activating camera at index {index}: {e}"}, 500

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
            print(f"Index {index} is out of range.")
            return {"status": "error", "message": f"Index {index} is out of range."}, 400
        except Exception as e:
            print(f"Error closing camera at index {index}: {e}")
            return {"status": "error", "message": f"Error closing camera at index {index}: {e}"}, 500

    def check_and_launch_cpp_program(self, index, shutdown_event: multiprocessing.Event):
        """
        Checks if the C++ program for a specific camera is running, and launches it if not.

        Parameters:
            index (int): Index of the camera process.
            shutdown_event (multiprocessing.Event): Event object to signal termination.

        Returns:
            tuple: (bool, str) indicating success (True/False) and a message.
        """
        try:
            main_path = "lld_v0.2.2_release_network"
            
            if getattr(sys, 'frozen', False):
                main_path = os.path.join(sys._MEIPASS, main_path)
            else:
                main_path = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), main_path)

            while not shutdown_event.is_set():
                if not os.path.exists(main_path):
                    print(f"C++ program not found at: {main_path}")
                    return 

                if not subprocess.run(['pgrep', '-f', f'{main_path} decklink {index}'], capture_output=True).stdout.strip():
                    process = subprocess.Popen([main_path, 'decklink', str(index)])
                    self.cameras_processes[index] = process
                    print(f"Camera process {index} launched successfully with PID {process.pid}.")

                while True:
                    if shutdown_event.is_set():
                        time.sleep(1)
                        print(f"camera process {index} Exiting...")
                        # self.terminate_camera_process(index)
                        return  # Exit the loop immediately if shutdown_event is set
                    time.sleep(1)

                    # Check if the process has terminated
                    return_code = self.cameras_processes[index].poll()
                    if return_code is not None:
                        print(f"camera process exited with code {return_code}")
                        if return_code == 0:
                            print("camera process exited successfully.")
                            break  # Exit the loop if the process succeeded
                        else:
                            print("camera process failed, restarting...")
                            break  # Exit the loop to restart the process
                    time.sleep(1)

        except subprocess.CalledProcessError as e:
            print(f"Error checking and launching C++ program at index {index}: {e}")
        except (multiprocessing.ProcessError, BrokenPipeError, Exception) as e:
            print(f"Exception occurred: {e}") 
    
    def terminate_camera_process(self, index):
        """
        Terminates the camera process.
        Parameters:
            index (int): Index of the camera process to be terminated.
        """
        process, _ = self.cameras_processes[index]  # Unpack the tuple

        # First, try to terminate the crsdk process with SIGINT
        if process.pid:
            print(f"Attempting to send SIGINT (signal 2) to camera {index} process {process.pid}")
            success, message = self.send_signal_to_process(process.pid, signal.SIGINT)
            print(message)
            time.sleep(2)  # Give the server process time to handle the signal and terminate gracefully
        else:
            print("No server PID found to terminate")

        # Ensure the process is terminated
        if process.is_alive():
            print(f"Terminating the process: {process}")
            process.terminate()
            process.join()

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
