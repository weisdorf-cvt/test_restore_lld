import logging
import subprocess

class DockerContainerManager:
    """
    Manages the Docker container for Dodrio-Rabbit.

    Attributes:
        logger (logging.Logger): Logger for recording events.

    # Example Usage:
        # Initialize DockerContainerManager
        docker_manager = DockerContainerManager()

        # Use check_and_start_docker_container method
        success, message = docker_manager.check_and_start_docker_container()
        print(message)

    """
    # constructor
    def __init__(self):
        """
        Initializes the DockerContainerManager.
        """
        # Configure logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)

    # Check if the Docker container is running, and start it if not.
    def check_and_start_docker_container(self):
        """
        Check if the Docker container is running, and start it if not.

        Records the result of the operation and sends a POST request to a cloud address.

        Returns:
            Tuple[bool, str]: A tuple containing success flag (bool) and a message (str).
        """
        try:
            # Check if the Docker container is running
            if not self._is_docker_container_running():
                # If not running, check if it exists
                if self._does_docker_container_exist():
                    # If it exists, start the Docker container
                    subprocess.run(['docker', 'start', 'dodrio-rabbit'])
                    self.logger.info("Docker container started successfully.")
                    return True, "Docker container started successfully."
                else:
                    # If it does not exist, run the Docker container
                    subprocess.run(['sudo', 'docker', 'run', '-d', '--name', 'dodrio-rabbit', '--ip', '0.0.0.0',
                                    '-p', '15672:15672', '-p', '5672:5672', '6428099e8157'])
                    self.logger.info("Docker container created and started successfully.")
                    return True, "Docker container created and started successfully."
            else:
                self.logger.info("Docker container is already running.")
                return True, "Docker container is already running."
        except subprocess.CalledProcessError as e:
            self.logger.error(f"Error checking and starting Docker container: {e}")
            # Handle the error as needed
            return False, f"Error checking and starting Docker container: {e}"

    # Check if the Docker container is running.
    def _is_docker_container_running(self):
        """
        Check if the Docker container is running.

        Returns:
            bool: True if the Docker container is running, False otherwise.
        """
        print((subprocess.run(['docker', 'container', 'ls', '--format', '{{.Names}}'],
                                   capture_output=True, text=True).stdout.strip()))
        print("\n\n\n\n")
        return bool(subprocess.run(['docker', 'container', 'ls', '--format', '{{.Names}}'],
                                   capture_output=True, text=True).stdout.strip())
    
    # Check if the Docker container exists.
    def _does_docker_container_exist(self):
        """
        Check if the Docker container exists.

        Returns:
            bool: True if the Docker container exists, False otherwise.
        """
        return bool(subprocess.run(['docker', 'container', 'ls', '-a', '--format', '{{.Names}}'],
                                   capture_output=True, text=True).stdout.strip())


