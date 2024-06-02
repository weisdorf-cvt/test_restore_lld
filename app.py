# # import argparse
# # import asyncio
# # import multiprocessing
# # import signal
# # import time

# # # Import the necessary classes from other files
# # from camera_manager import CameraManager
# # from docker_container_manager import DockerContainerManager
# # from crsdk_manager import CrsdkManager

# # # Global event for graceful shutdown
# # shutdown_event = multiprocessing.Event()

# # # Instantiate managers
# # camera_manager = CameraManager(shutdown_event)
# # crsdk_manager = CrsdkManager(shutdown_event)

# # def signal_handler(sig, frame):
# #     """
# #     Signal handler function for graceful shutdown.

# #     Parameters:
# #         sig (int): The signal number.
# #         frame (frame): The current stack frame.
# #     """
# #     shutdown_event.set()  # Signal graceful shutdown

# # # Register signal handlers for graceful shutdown
# # signal.signal(signal.SIGINT, signal_handler)
# # signal.signal(signal.SIGTERM, signal_handler)

# # async def main():
# #     """
# #     Main function to run the program.
# #     """
# #     try:
# #         # Parse command-line arguments
# #         parser = argparse.ArgumentParser(description="Camera Mode Indicator Script")
# #         parser.add_argument("num_cameras", type=int, help="Number of cameras to process")
# #         args = parser.parse_args()
# #         num_cameras = args.num_cameras

# #         # Initialize DockerContainerManager
# #         docker_manager = DockerContainerManager()

# #         # Check and start Docker container
# #         docker_container_success, docker_message = docker_manager.check_and_start_docker_container()

# #         if docker_container_success:
# #             # Check if RabbitMQ server is up
# #             rabbitmq_server_up, rabbitmq_message = docker_manager.is_rabbitmq_server_up()
# #             if rabbitmq_server_up:
# #                 print(rabbitmq_message)
# #             else:
# #                 print(rabbitmq_message)
# #                 return
# #         else:
# #             print("Failed to create RabbitMQ container")
# #             return

# #         # Create CrSDK_HTTPS_Server process
# #         crsdk_process_result, crsdk_process_message = crsdk_manager.create_CrSDK_process()
# #         if crsdk_process_result:
# #             print(crsdk_process_message)
# #         else:
# #             print(crsdk_process_message)
# #             return

# #         # Active CrSDK_HTTPS_Server process
# #         activate_crsdk_result, activate_crsdk_message = crsdk_manager.activate_CrSDK_processes()
# #         if activate_crsdk_result:
# #             print(activate_crsdk_message)
# #         else:
# #             print(activate_crsdk_message)
# #             return  

# #         time.sleep(1)

# #         # Create camera processes
# #         camera_processes_success, camera_processes_message = camera_manager.create_camera_process(num_cameras)
# #         if camera_processes_success:
# #             print(camera_processes_message)
# #         else:
# #             print(camera_processes_message)
# #             return

# #         # Activate all camera processes
# #         activate_camera_result, activate_camera_message  = camera_manager.activate_all_cameras_processes()
# #         if activate_camera_result:
# #             print(activate_camera_message)
# #         else:
# #             print(activate_camera_message)
# #             return

# #         # Infinite loop to keep the script running
# #         while True:
# #             if shutdown_event.is_set():
# #                 print("\nShutdown event set. \nExiting the program...")

# #                 break  # Exit the loop if shutdown event is set
# #             time.sleep(1)

# #     except KeyboardInterrupt:
# #         print("Script interrupted. Performing cleanup...")
# #         shutdown_event.set()  # Signal all processes to shut down

# #     finally:
# #         time.sleep(2)

# #         # # Gracefully terminate CrSDK processes
# #         # if crsdk_manager.process is not None and crsdk_manager.process.is_alive():
# #         #     print(f"Closing CrSDK process: {crsdk_manager.process}")
# #         #     crsdk_manager.process.terminate()
# #         #     crsdk_manager.process.join()
# #         #     crsdk_manager.process.close()
# #         # else:
# #         #     print("CrSDK process is not alive")
            
# #         # Gracefully terminate camera processes
# #         for camera_process, _ in camera_manager.cameras_processes:
# #             if camera_process is not None and camera_process.is_alive():
# #                 print(f"Closing camera process: {camera_process}")
# #                 camera_process.terminate()
# #                 camera_process.join()
# #                 crsdk_manager.process.close()
# #             else:
# #                 print(f"{camera_process.name} is not alive")
            
# #         print("Script exiting.")
# #         # Perform any final cleanup here, like closing files or database connections

# # # Use the if __name__ == "__main__" block to run the script
# # if __name__ == "__main__":
# #     asyncio.run(main())



# import argparse
# import asyncio
# import multiprocessing
# import os
# import signal
# import time

# # Import the necessary classes from other files
# from camera_manager import CameraManager
# from docker_container_manager import DockerContainerManager
# from crsdk_manager import CrsdkManager

# # Global events for graceful shutdown and starting CrSDK
# shutdown_event = multiprocessing.Event()
# start_program_CrSDK = multiprocessing.Event()

# # Instantiate managers
# camera_manager = CameraManager(shutdown_event)
# crsdk_manager = CrsdkManager(shutdown_event, start_program_CrSDK)

# def signal_handler(sig, frame):
#     """
#     Signal handler function for graceful shutdown and starting CrSDK.

#     Parameters:
#         sig (int): The signal number.
#         frame (frame): The current stack frame.
#     """
#     if sig in [signal.SIGINT, signal.SIGTERM]:
#         shutdown_event.set()  # Signal graceful shutdown
#     elif sig == signal.SIGQUIT:
#         start_program_CrSDK.set()  # Signal to start CrSDK

# # Register signal handlers
# signal.signal(signal.SIGINT, signal_handler)
# signal.signal(signal.SIGTERM, signal_handler)
# signal.signal(signal.SIGQUIT, signal_handler)

# async def main():
#     """
#     Main function to run the program.
#     """
#     try:
#         # Parse command-line arguments
#         parser = argparse.ArgumentParser(description="Camera Mode Indicator Script")
#         parser.add_argument("num_cameras", type=int, help="Number of cameras to process")
#         args = parser.parse_args()
#         num_cameras = args.num_cameras

#         # Initialize DockerContainerManager
#         docker_manager = DockerContainerManager()

#         # Check and start Docker container
#         docker_container_success, docker_message = docker_manager.check_and_start_docker_container()

#         if docker_container_success:
#             # Check if RabbitMQ server is up
#             rabbitmq_server_up, rabbitmq_message = docker_manager.is_rabbitmq_server_up()
#             if rabbitmq_server_up:
#                 print(rabbitmq_message)
#             else:
#                 print(rabbitmq_message)
#                 return
#         else:
#             print("Failed to create RabbitMQ container")
#             return

#         # Create CrSDK_HTTPS_Server process
#         crsdk_process_result, crsdk_process_message = crsdk_manager.create_CrSDK_process()
#         if crsdk_process_result:
#             print(crsdk_process_message)
#         else:
#             print(crsdk_process_message)
#             return

#         # Active CrSDK_HTTPS_Server process
#         activate_crsdk_result, activate_crsdk_message = crsdk_manager.activate_CrSDK_processes()
#         if activate_crsdk_result:
#             print(activate_crsdk_message)
#         else:
#             print(activate_crsdk_message)
#             return  

#         time.sleep(1)

#         # Create camera processes
#         camera_processes_success, camera_processes_message = camera_manager.create_camera_process(num_cameras)
#         if camera_processes_success:
#             print(camera_processes_message)
#         else:
#             print(camera_processes_message)
#             return

#         # Activate all camera processes
#         activate_camera_result, activate_camera_message  = camera_manager.activate_all_cameras_processes()
#         if activate_camera_result:
#             print(activate_camera_message)
#         else:
#             print(activate_camera_message)
#             return

#         # Infinite loop to keep the script running
#         while True:
#             if shutdown_event.is_set():
#                 print("\nShutdown event set. \nExiting the program...")
#                 break  # Exit the loop if shutdown event is set

#             if start_program_CrSDK.is_set():
#                 # Your logic for starting CrSDK can go here
#                 # Reset the event if you want to allow multiple triggers
#                 # start_program_CrSDK.clear()
#                 crsdk_manager.exited_successfully = False
#                 # time.sleep(1)
#                 # start_program_CrSDK.clear()

#             time.sleep(1)

#     except KeyboardInterrupt:
#         print("Script interrupted. Performing cleanup...")
#         shutdown_event.set()  # Signal all processes to shut down

#     finally:
#         time.sleep(2)

#         # Gracefully terminate CrSDK processes
#         # if crsdk_manager.process is not None and crsdk_manager.process.is_alive():
#         #     print(f"Closing CrSDK process: {crsdk_manager.process}")
#         #     crsdk_manager.process.terminate()
#         #     crsdk_manager.process.join()
#         #     crsdk_manager.process.close()
#         # else:
#         #     print("CrSDK process is not alive")
            
#         # Gracefully terminate camera processes
#         for camera_process, _ in camera_manager.cameras_processes:
#             if camera_process is not None and camera_process.is_alive():
#                 print(f"Closing camera process: {camera_process}")
#                 camera_process.terminate()
#                 camera_process.join()
#                 crsdk_manager.process.close()
#             else:
#                 print(f"{camera_process.name} is not alive")
            
#         print("Script exiting.")
#         # Perform any final cleanup here, like closing files or database connections

# # Use the if __name__ == "__main__" block to run the script
# if __name__ == "__main__":
#     print(f"Running script with PID: {os.getpid()}")
#     asyncio.run(main())



import argparse
import asyncio
import multiprocessing
import signal
import time

# Import the necessary classes from other files
from camera_manager import CameraManager
from docker_container_manager import DockerContainerManager
from crsdk_manager import CrsdkManager

# Global event for graceful shutdown
shutdown_event = multiprocessing.Event()

# Instantiate managers
camera_manager = CameraManager(shutdown_event)
crsdk_manager = CrsdkManager(shutdown_event)

def signal_handler(sig, frame):
    """
    Signal handler function for graceful shutdown.

    Parameters:
        sig (int): The signal number.
        frame (frame): The current stack frame.
    """
    shutdown_event.set()  # Signal graceful shutdown

# Register signal handlers for graceful shutdown
signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

async def main():
    """
    Main function to run the program.
    """
    try:
        # Parse command-line arguments
        parser = argparse.ArgumentParser(description="Camera Mode Indicator Script")
        parser.add_argument("num_cameras", type=int, help="Number of cameras to process")
        args = parser.parse_args()
        num_cameras = args.num_cameras

        # Initialize DockerContainerManager
        docker_manager = DockerContainerManager()

        # Check and start Docker container
        docker_container_success, docker_message = docker_manager.check_and_start_docker_container()

        if docker_container_success:
            # Check if RabbitMQ server is up
            rabbitmq_server_up, rabbitmq_message = docker_manager.is_rabbitmq_server_up()
            if rabbitmq_server_up:
                print(rabbitmq_message)
            else:
                print(rabbitmq_message)
                return
        else:
            print("Failed to create RabbitMQ container")
            return

        # Create CrSDK_HTTPS_Server process
        crsdk_process_result, crsdk_process_message = crsdk_manager.create_CrSDK_process()
        if crsdk_process_result:
            print(crsdk_process_message)
        else:
            print(crsdk_process_message)
            return

        # Active CrSDK_HTTPS_Server process
        activate_crsdk_result, activate_crsdk_message = crsdk_manager.activate_CrSDK_processes()
        if activate_crsdk_result:
            print(activate_crsdk_message)
        else:
            print(activate_crsdk_message)
            return  

        time.sleep(1)

        # Create camera processes
        camera_processes_success, camera_processes_message = camera_manager.create_camera_process(num_cameras)
        if camera_processes_success:
            print(camera_processes_message)
        else:
            print(camera_processes_message)
            return

        # Activate all camera processes
        activate_camera_result, activate_camera_message  = camera_manager.activate_all_cameras_processes()
        if activate_camera_result:
            print(activate_camera_message)
        else:
            print(activate_camera_message)
            return

        # Infinite loop to keep the script running
        while True:
            if shutdown_event.is_set():
                print("\nShutdown event set. \nExiting the program...")

                break  # Exit the loop if shutdown event is set
            time.sleep(1)

    except KeyboardInterrupt:
        print("Script interrupted. Performing cleanup...")
        shutdown_event.set()  # Signal all processes to shut down

    finally:
        time.sleep(2)

        # Gracefully terminate CrSDK processes
        if crsdk_manager.process is not None and crsdk_manager.process.is_alive():
            print(f"Closing CrSDK process: {crsdk_manager.process}")
            crsdk_manager.process.terminate()
            crsdk_manager.process.join()
            crsdk_manager.process.close()
        else:
            print("CrSDK process is not alive")
            
        # Gracefully terminate camera processes
        for camera_process, _ in camera_manager.cameras_processes:
            if camera_process is not None and camera_process.is_alive():
                print(f"Closing camera process: {camera_process}")
                camera_process.terminate()
                camera_process.join()
                crsdk_manager.process.close()
            else:
                print(f"{camera_process.name} is not alive")
            
        print("Script exiting.")
        # Perform any final cleanup here, like closing files or database connections

# Use the if __name__ == "__main__" block to run the script
if __name__ == "__main__":
    asyncio.run(main())