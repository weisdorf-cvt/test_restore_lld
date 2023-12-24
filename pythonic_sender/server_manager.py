import json
import logging
import re
import subprocess
from flask import Flask, request, jsonify
import psutil

class ServerManager:
    """
    Manages server-related functionalities.

    This class provides methods to handle various server operations, such as checking and starting Docker containers,
    handling incoming POST requests, and managing camera processes.

    Attributes:
        app (Flask): The Flask app instance.
        logger (logging.Logger): Logger for recording events.

    Methods:
        - controls: Handles incoming POST requests to the '/control' endpoint.
        - system_info: Endpoint to get detailed system information.
        - activate_all_cameras_endpoint: Endpoint to activate all camera processes.
        - close_all_cameras_endpoint: Endpoint to close all camera processes.
        - activate_camera_by_index_endpoint: Endpoint to activate a camera process by index.
        - close_camera_by_index_endpoint: Endpoint to close a camera process by index.
    """

    # constructor
    def __init__(self, app, camera_manager):
        """
        Initializes the ServerManager.

        Args:
            app (Flask): The Flask app instance.
        """
        self.app = app
        self.camera_manager = camera_manager
        self.logger = logging.getLogger(__name__)

        # Register routes
        self.app.add_url_rule('/control', 'controls', self.controls, methods=['POST'])
        self.app.add_url_rule('/system-info', 'system_info', self.system_info, methods=['GET'])
        self.app.add_url_rule('/activate_all_cameras', 'activate_all_cameras', self.activate_all_cameras_endpoint, methods=['POST'])
        self.app.add_url_rule('/close_all_cameras', 'close_all_cameras', self.close_all_cameras_endpoint, methods=['POST'])
        self.app.add_url_rule('/activate_camera/<int:index>', 'activate_camera_by_index', self.activate_camera_by_index_endpoint, methods=['POST'])
        self.app.add_url_rule('/close_camera/<int:index>', 'close_camera_by_index', self.close_camera_by_index_endpoint, methods=['POST'])

    # Handles incoming POST requests to the '/control' endpoint.
    def controls(self):
        """
        Handles incoming POST requests to the '/control' endpoint.

        Returns:
            flask.Response: A JSON response indicating the status of the request.
        """
        data = request.get_json()
        action = data.get('action')

        if action:
            result = self.send_IP_to_cloud(action)
            return jsonify({'result': result})
        else:
            return jsonify({'error': 'Invalid request'})

    # Endpoint to get detailed system information.
    def system_info(self):
        """
        Endpoint to get detailed system information.

        Returns:
            dict: System information.
        """
        try:
           # Get CPU and GPU temperatures
            cpu_temp = self.get_cpu_temperature()  # Function to get CPU temperature (explained below)
            gpu_temp = self.get_gpu_temperature()  # Function to get GPU temperature (explained below)

            cpu_percent = psutil.cpu_percent()
            memory_info = psutil.virtual_memory()
            disk_usage = psutil.disk_usage('/')

            total_memory_bytes = memory_info.total

            # Convert total memory from bytes to gigabytes, megabytes, and bytes
            total_memory_gb = total_memory_bytes / (1024 ** 3)  # Bytes to Gigabytes
            total_memory_mb = total_memory_bytes / (1024 ** 2)  # Bytes to Megabytes
            total_memory_bytes_remainder = total_memory_bytes % (1024 ** 2)  # Remaining bytes

            # Format memory values with two decimal places
            total_memory_gb_formatted = '{:.2f}'.format(total_memory_gb)
            total_memory_mb_formatted = '{:.2f}'.format(total_memory_mb)
            total_memory_bytes_remainder_formatted = '{:.2f}'.format(total_memory_bytes_remainder)

            return jsonify({
                'temperature_info': {
                    'cpu_temp': cpu_temp,
                    'gpu_temp': gpu_temp,
                },   
                'cpu_percent': cpu_percent,
                'memory_info': {
                    'total_memory_gb': total_memory_gb_formatted,
                    'total_memory_mb': total_memory_mb_formatted,
                    'total_memory_bytes_remainder': total_memory_bytes_remainder_formatted,
                    'memory_percent': '{:.2f}'.format(memory_info.percent),
                },
                'disk_usage': {
                    'total_disk_space': disk_usage.total,
                    'used_disk_space': disk_usage.used,
                    'free_disk_space': disk_usage.free,
                    'disk_percent': disk_usage.percent,
                }
                # Add more details as needed
            })
        except Exception as e:
            return jsonify({'error': f"An error occurred: {str(e)}"}), 500
    
    # Retrieves GPU temperature from the '/sys/devices/virtual/thermal/thermal_zone1/temp' file.
    def get_gpu_temperature(self):
        """
        Retrieves GPU temperature from the '/sys/devices/virtual/thermal/thermal_zone0/temp' file.

        Returns:
            float: GPU temperature in Celsius.
        """
        try:
            # Read GPU temperature from the thermal zone file
            with open("/sys/devices/virtual/thermal/thermal_zone1/temp", "r") as file:
                temperature_raw = file.read()

            # Convert temperature to degrees Celsius
            temperature_celsius = float(temperature_raw) / 1000.0

            return temperature_celsius
        except Exception as e:
            raise RuntimeError(f"Error reading GPU temperature: {e}")

    # Get the CPU temperature on a Jetson device.
    def get_cpu_temperature(self):
        """
        Get the CPU temperature on a Jetson device.

        Returns:
            float: CPU temperature in degrees Celsius.
        """
        try:
            # Read CPU temperature from the thermal zone file
            with open("/sys/devices/virtual/thermal/thermal_zone0/temp", "r") as file:
                temperature_raw = file.read()

            # Convert temperature to degrees Celsius
            temperature_celsius = float(temperature_raw) / 1000.0

            return temperature_celsius
        except Exception as e:
            raise RuntimeError(f"Error reading CPU temperature: {e}")

    # Activates all camera processes.
    def activate_all_cameras_endpoint(self):
        """
        Activates all camera processes.

        Activates all camera processes using the 'activate_all_cameras_processes' function.
        Handles errors and logs messages accordingly.

        Returns:
            JSON: A JSON response containing the status and message.
        """
        result = self.camera_manager.activate_all_cameras_processes()
        result['cameras_processes'] = list(result['cameras_processes'])  # Convert managed list to a regular list
        return jsonify(result)

    # Closes all camera processes.
    def close_all_cameras_endpoint(self):
        """
        Closes all camera processes.

        Closes all camera processes using the 'close_all_cameras_processes' function.
        Handles errors and logs messages accordingly.

        Returns:
            JSON: A JSON response containing the status and message.
        """
        try:
            # Assuming cameras_manager is an instance of your CameraManager class
            result = self.camera_manager.close_all_cameras_processes()

            # Convert managed list to a regular list for JSON serialization
            result['data']['cameras_processes'] = [list(process) for process in result['data']['cameras_processes']]
            
            self.app.logger.info(f"result: {result}")
            return result
        except Exception as e:
            # Log any exceptions that occur during the process termination
            self.app.logger.error(f"Error in close_cameras endpoint: {e}")
            
            # More detailed logging for debugging
            if 'data' in result and 'cameras_processes' in result['data']:
                self.app.logger.error(f"Cameras processes: {result['data']['cameras_processes']}")
            else:
                self.app.logger.error(f"No cameras_processes data in the result")

            return {"status": "error", "message": f"Error in close_cameras endpoint: {e}"}, 500


    # Activates a camera process by index.
    def activate_camera_by_index_endpoint(self, index):
        """
        Activates a camera process by index.

        Activates the camera process at the specified index using the 'activate_camera_process_by_index' function.
        Handles errors and logs messages accordingly.

        Parameters:
            - index (int): Index of the camera process.

        Returns:
            JSON: A JSON response containing the status and message.
        """
        return self.camera_manager.activate_camera_by_index(index)

    # Closes a camera process by index.
    def close_camera_by_index_endpoint(self, index):
        """
        Closes a camera process by index.

        Closes the camera process at the specified index using the 'close_camera_process_by_index' function.
        Handles errors and logs messages accordingly.

        Parameters:
            - index (int): Index of the camera process.

        Returns:
            JSON: A JSON response containing the status and message.
        """
        return self.camera_manager.close_camera_by_index(index)
