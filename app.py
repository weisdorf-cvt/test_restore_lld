import asyncio
import multiprocessing
import signal
import time

# Import the functions from the files
from camera_manager import CameraManager
from docker_container_manager import DockerContainerManager
from crsdk_manager import CrsdkManager

num_processes = 2

shutdown_event = multiprocessing.Event()  # Event object for graceful shutdown

# Instantiate the CameraManager class
camera_manager = CameraManager(shutdown_event)

# Instantiate the CrsdkManager class
crsdk_manager = CrsdkManager(shutdown_event)

def create_camera_processes():
    """
    Creates camera processes using the CameraManager.

    Parameters:
        num_processes (int): The number of camera processes to create. Default is 2.

    Returns:
        dict: Status and message.
    """
    global camera_manager
    try:
        # Create camera processes
        for index in range(num_processes):
            camera_manager.create_camera_process(index)
        return True, f"Created {num_processes} camera processes"
    except Exception as e:
        # Handle any other exceptions that might occur
        return False, f"Error creating camera processes: {e}"

def activate_all_cameras():
    """
    Activates all camera processes managed by the CameraManager.

    Returns:
        dict: Status and message.
    """
    global camera_manager
    try:
        # Activate all camera processes
        activation_result = camera_manager.activate_all_cameras_processes()
        return {"status": "success", "message": "Activated all cameras"}, 200
    except Exception as e:
        # Handle any other exceptions that might occur
        return {"status": "error", "message": f"Error activating all cameras: {e}"}, 500

def closing_all_cameras():
    """
    Closing all camera processes managed by the CameraManager.

    Returns:
        dict: Status and message.
    """
    global camera_manager
    try:
        # closing all camera processes
        activation_result = camera_manager.close_all_cameras_processes()
        return {"status": "success", "message": "Closing all cameras"}, 200
    except Exception as e:
        # Handle any other exceptions that might occur
        return {"status": "error", "message": f"Error closing all cameras: {e}"}, 500

def check_and_launch_CrSDK_HTTPS_Server_thread():
    """
    Function to check and launch CrSDK_HTTPS_Server in a separate thread.
    """
    crsdk_manager.check_and_launch_CrSDK_HTTPS_Server()

def signal_handler(sig, frame):
    """
    Signal handler function for graceful shutdown.
    """
    shutdown_event.set()  # Signal graceful shutdown
    print('Graceful shutdown initiated.')

# Register signal handler for graceful shutdown
signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

async def main():
    """
    Main function to run the program.
    """
    try:
        # Initialize DockerContainerManager
        docker_manager = DockerContainerManager()

        # Check and start Docker container
        success, message = docker_manager.check_and_start_docker_container()

        if success:
            success, message = docker_manager.is_rabbitmq_server_up()
            print(f"rabbitmq server startup status: {success}, Message: {message}")
        else:
            print("Failed to create RabbitMQ container")

        # Create camera processes using the CameraManager
        status, message = create_camera_processes()

        if status:
            print(f"Create camera processes status: {status}, Message: {message}")
        else:
            print("Failed to create camera processes")

        # Launch CrSDK_HTTPS_Server function in a separate thread
        check_and_launch_thread = multiprocessing.Process(target=check_and_launch_CrSDK_HTTPS_Server_thread)
        check_and_launch_thread.start()

        # Activate all camera processes managed by the CameraManager
        activate_camera_result_tuple = activate_all_cameras()
        activate_camera_result = activate_camera_result_tuple[0]

        # Check the status in the result
        if activate_camera_result["status"] == "success":
            print("Camera has been activated successfully!")
        else:
            print("Error activating camera:", activate_camera_result["message"])

        # Infinite loop to keep the script running
        while True:
            if shutdown_event.is_set():
                break  # Exit the loop immediately if shutdown_event is set
            time.sleep(1)

    except KeyboardInterrupt:
        print("Script interrupted. Performing cleanup...")
        shutdown_event.set()  # Signal all processes to shut down

    finally:
        # Gracefully terminate camera processes
        for process, _ in camera_manager.cameras_processes:
            if process is not None and process.is_alive():
                print(f"Closing process: {process}")
                process.terminate()
                process.join()

        # Terminate the CrSDK_HTTPS_Server process if running
        if check_and_launch_thread.is_alive():
            check_and_launch_thread.terminate()
            check_and_launch_thread.join()

        print("Script exiting.")
        # Perform any final cleanup here, like closing files or database connections

# Use the if __name__ == "__main__" block to run the script
if __name__ == "__main__":
    asyncio.run(main())
