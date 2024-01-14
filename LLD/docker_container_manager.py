import logging
import docker
import pika 
import time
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
        # Configure the pika logger to suppress log messages
        pika_logger = logging.getLogger('pika')
        pika_logger.setLevel(logging.CRITICAL)  # 
        # Initialize Docker client
        self.docker_client = docker.from_env()

    # Check if the Docker container is running, and start it if not.
    def check_and_start_docker_container(self):
        """
        Check if the Docker container is running, and start it if not.

        Returns:
            Tuple[bool, str]: A tuple containing success flag (bool) and a message (str).
        """
        try:
            # Check if the Docker container is running
            if not self._is_docker_container_running():
                # If not running, check if it exists
                if self._does_docker_container_exist():
                    # If it exists, start the Docker container
                    self.docker_client.containers.get('lld-rabbit').start()
                    self.logger.info("Docker container started successfully.")
                    return True, "Docker container started successfully."
                else:
                    # If it does not exist, run the Docker container
                    self.docker_client.containers.run(
                        'rabbitmq:3-management',
                        name='lld-rabbit',
                        detach=True,
                        ports={'15672/tcp': 15672, '5672/tcp': 5672},
                        
                    )
                    self.logger.info("Docker container created and started successfully.")
                    return True, "Docker container created and started successfully."
            else:
                self.logger.info("Docker container is already running.")
                return True, "Docker container is already running."
        except docker.errors.APIError as e:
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
        containers = self.docker_client.containers.list(filters={'name': 'lld-rabbit'})
        return bool(containers)
    
    # Check if the Docker container exists.
    def _does_docker_container_exist(self):
        """
        Check if the Docker container exists.

        Returns:
            bool: True if the Docker container exists, False otherwise.
        """
        try:
            _ = self.docker_client.containers.get('lld-rabbit')
            return True
        except docker.errors.NotFound:
            return False
        
    def is_rabbitmq_server_up(self):
        self.logger.info("Testing conneciton with local rabbitmq server")
        while True:
            try:
                # Set the RabbitMQ server connection parameters
                connection_params = pika.ConnectionParameters(
                    host='localhost',  # Replace with your RabbitMQ server's hostname or IP
                    port=5672,         # Replace with your RabbitMQ server's port
                )

                # Try to establish a connection to RabbitMQ
                connection = pika.BlockingConnection(connection_params)
                connection.close()
                return True, "Connection to RabbitMQ succeed"
            except Exception as e:
                print(f"Connection to RabbitMQ failed")
                time.sleep(2)  # Wait for 2 seconds before the next attempt
