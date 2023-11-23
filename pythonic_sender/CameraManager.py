import logging
import os
import multiprocessing
from concurrent_log_handler import ConcurrentRotatingFileHandler

class CameraManager:
    def __init__(self, log_file='./Starting_the_cameras_logs.log'):
        print(f"Log file path: {log_file}")
        self.setup_logger(log_file)
        self.cameras_processes = []

    def setup_logger(self, log_file):
        if os.path.exists(log_file):
            with open(log_file, 'w'):
                pass  # Truncate the file, effectively deleting its contents

        file_handler = ConcurrentRotatingFileHandler(log_file, 'a', maxBytes=5*1024*1024, backupCount=2)
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)

        self.logger = logging.getLogger(__name__)
        self.logger.addHandler(file_handler)
        self.logger.setLevel(logging.INFO)  # Set the desired logging level

    def create_camera_process(self, index):
        try:
            camera_process = multiprocessing.Process(target=self.check_and_launch_cpp_program, args=(index,))
            self.cameras_processes.append(camera_process)
        except Exception as e:
            self.logger.error(f"Error creating process for camera {index}: {e}")

    def activate_all_cameras_processes(self):
        try:
            for process in self.cameras_processes:
                process.start()
            return {"status": "success", "message": "Activated all cameras"}, 200
        except Exception as e:
            self.logger.error(f"Error activating all cameras: {e}")
            return {"status": "error", "message": f"Error activating all cameras: {e}"}, 500

    def close_all_cameras_processes(self):
        try:
            for process in self.cameras_processes:
                if process is not None:
                    process.terminate()
                    process.join()
                else:
                    self.logger.warning("Attempted to close a NoneType process.")
            return {"status": "success", "message": "Closed all cameras"}, 200
        except Exception as e:
            self.logger.error(f"Error closing all cameras: {e}")
            return {"status": "error", "message": f"Error closing all cameras: {e}"}, 500

    def activate_camera_by_index(self, index):
        try:
            process = self.cameras_processes[index]
            process.start()
            return {"status": "success", "message": f"Activated camera at index {index}"}, 200
        except IndexError:
            self.logger.error(f"Index {index} is out of range.")
            return {"status": "error", "message": f"Index {index} is out of range."}, 400
        except Exception as e:
            self.logger.error(f"Error activating camera at index {index}: {e}")
            return {"status": "error", "message": f"Error activating camera at index {index}: {e}"}, 500

    def close_camera_by_index(self, index):
        try:
            process = self.cameras_processes[index]
            process.terminate()
            process.join()
            return {"status": "success", "message": f"Closed camera at index {index}"}, 200
        except IndexError:
            self.logger.error(f"Index {index} is out of range.")
            return {"status": "error", "message": f"Index {index} is out of range."}, 400
        except Exception as e:
            self.logger.error(f"Error closing camera at index {index}: {e}")
            return {"status": "error", "message": f"Error closing camera at index {index}: {e}"}, 500

    def check_and_launch_cpp_program(self, index):
        try:
            # Your existing implementation of check_and_launch_cpp_program
            pass
        except Exception as e:
            self.logger.error(f"Error checking and launching C++ program at index {index}: {e}")
            return False, f"Error checking and launching C++ program at index {index}: {e}"

# Example usage:
camera_manager = CameraManager()
camera_manager.create_camera_process(0)
camera_manager.create_camera_process(1)
camera_manager.create_camera_process(2)
camera_manager.activate_all_cameras_processes()
# ... do other operations ...
camera_manager.close_all_cameras_processes()
