import os
import multiprocessing
from multiprocessing import Manager
import subprocess
import sys
import time

class CameraManager:
    """
    CameraManager class for managing camera processes.

    Attributes:
        cameras_processes (list): List to store camera process instances.
        manager (multiprocessing.Manager): Manager instance for managing shared resources.
        shutdown_flag (multiprocessing.Value): Flag to signal camera processes to exit gracefully.

    Methods:
        __init__(self):
            Constructor method to initialize the CameraManager instance.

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
    def __init__(self):
        """
        Constructor method to initialize the CameraManager instance.
        """
        self.manager = Manager()
        self.cameras_processes = []
        self.shutdown_flag = self.manager.Event()
        self.message_queue = self.manager.Queue()      

    # Creates a new camera process and appends it to the cameras_processes list.
    def create_camera_process(self, index):
        """
        Creates a new camera process and appends it to the cameras_processes list.

        Parameters:
            index (int): Index of the camera process.
        """
        try:
            shutdown_event = self.manager.Event()  # Use shared Event
            camera_process = multiprocessing.Process(target=self.check_and_launch_cpp_program, args=(index, self.shutdown_flag, shutdown_event))
            self.cameras_processes.append((camera_process, shutdown_event))
        except Exception as e:
            print(f"Error creating process for camera {index}: {e}", exc_info=True)

    # Activates all camera processes by starting each process.
    def activate_all_cameras_processes(self):
        """
        Activates all camera processes by starting each process.

        Returns:
            dict: Status and message indicating success or error.
        """
        try:
            if not self.cameras_processes:
                return {"status": "error", "message": "No cameras to activate"}

            for process, shutdown_event in self.cameras_processes:
                print(process)
                process.start()

            return {"status": "success", "message": "Activated all cameras"}
        except Exception as e:
            print(f"Error activating all cameras: {e}")
            return {"status": "error", "message": f"Error activating all cameras: {e}"}

    # Closes all camera processes by terminating and joining each process.
    def close_all_cameras_processes(self):
        """
        Closes all camera processes by terminating and joining each process.

        Returns:
            dict: Status and message indicating success or error.
        """
        try:
            if not self.cameras_processes:
                return {"status": "error", "message": "No cameras to close"}, 400

            self.shutdown_flag.set()  # Set the shutdown flag

            for process, _ in self.cameras_processes:  # Ignore the shutdown event
                print(process)
                if process.is_alive():
                    process.terminate()
                    process.join(timeout=5)  # Wait for the process to finish, adjust the timeout value as needed

            return {"status": "success", "message": "Closed all cameras", "data": self.cameras_processes}, 200
        except Exception as e:
            print(f"Error closing all cameras: {e}")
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
            print(f"Index {index} is out of range.")
            return {"status": "error", "message": f"Index {index} is out of range."}, 400
        except Exception as e:
            print(f"Error activating camera at index {index}: {e}")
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
            print(f"Index {index} is out of range.")
            return {"status": "error", "message": f"Index {index} is out of range."}, 400
        except Exception as e:
            print(f"Error closing camera at index {index}: {e}")
            return {"status": "error", "message": f"Error closing camera at index {index}: {e}"}, 500

    # Checks if the C++ program for a specific camera is running, and launches it if not.
    def check_and_launch_cpp_program(self, index, shutdown_flag, shutdown_event):
        """
        Checks if the C++ program for a specific camera is running, and launches it if not.

        Parameters:
            index (int): Index of the camera process.

        Returns:
            tuple: (bool, str) indicating success (True/False) and a message.
        """
        try:
            # Check if the C++ program is running
            main_path = "main_v0.2.0_debug_network"
            build_path = "build/main_v0.2.0_debug_network"

            if getattr(sys, 'frozen', False):
                # If running in a PyInstaller bundle, adjust the paths
                main_path = os.path.join(sys._MEIPASS, main_path)
                build_path = os.path.join(sys._MEIPASS, build_path)
            else:
                # If running as a script, adjust the paths based on the script location
                main_path = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), main_path)
                build_path = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), build_path)

            while not shutdown_event.is_set():

                # Check if file exists
                if not os.path.exists(main_path):
                    print(f"C++  program not found at: {main_path}")
                    # Optionally, handle the case where the file is missing (e.g., exit)
                    return False, "C++ program not found."

                # Check if running, launch if not
                if not subprocess.run(['pgrep', '-f', f'{main_path} decklink {index}'], capture_output=True).stdout.strip():
                    # Launch the program in a non-blocking way using Popen
                    process = subprocess.Popen([main_path, 'decklink', str(index)])
                    print(f"C++ program at index {index} launched successfully.")
                # else:
                #     print(f"C++ program at index {index} is already running.")

                # Sleep for a while before checking again
                time.sleep(30)

        except subprocess.CalledProcessError as e:
            print(f"Error checking and launching C++ program at index {index}: {e}")
            return False, f"Error checking and launching C++ program at index {index}: {e}"
        except multiprocessing.ProcessError:
            # Handle the exception raised when process.terminate() is called
            pass
        except multiprocessing.BrokenPipeError:
            # Handle BrokenPipeError when the pipe to the subprocess is closed
            pass
        except multiprocessing.Terminated:
            # Handle the Terminate exception and exit the loop
            pass
