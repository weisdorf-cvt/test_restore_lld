import logging
import os
import docker
import pika
import time

class DockerContainerManager:
    """
    Manages the Docker container for Dodrio-Rabbit.

    Attributes:
        logger (logging.Logger): Logger for recording events.
        docker_client (docker.DockerClient): Docker client for interacting with Docker.

    Example Usage:
        Initialize DockerContainerManager:
        docker_manager = DockerContainerManager()

        Use check_and_start_docker_container method:
        success, message = docker_manager.check_and_start_docker_container()
        print(message)
    """

    def __init__(self):
        """
        Initializes the DockerContainerManager.
        """
        # Configure logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
        
        # Configure the pika logger to suppress log messages
        pika_logger = logging.getLogger('pika')
        pika_logger.setLevel(logging.CRITICAL)
        
        # Initialize Docker client with explicit URL
        self.docker_client = docker.DockerClient(base_url='unix://var/run/docker.sock')

    def check_and_start_docker_container(self):
        """
        Check if the Docker container is running, and start it if not.

        Returns:
            Tuple[bool, str]: A tuple containing success flag (bool) and a message (str).
        """
        try:
            if not self._is_docker_container_running():
                if self._does_docker_container_exist():
                    self.docker_client.containers.get('lld-rabbit').start()
                    self.logger.info("Docker container started successfully.")
                    return True, "Docker container started successfully."
                else:
                    self.docker_client.containers.run(
                        'rabbitmq-image:1.0.0',
                        name='lld-rabbit',
                        detach=True,
                        ports={'15672/tcp': 15672, '5672/tcp': 5672},
                        group_add=[os.getgid()]
                    )
                    self.logger.info("Docker container created and started successfully.")
                    return True, "Docker container created and started successfully."
            else:
                self.logger.info("Docker container is already running.")
                return True, "Docker container is already running."
        except docker.errors.APIError as e:
            self.logger.error(f"Error checking and starting Docker container: {e}")
            return False, f"Error checking and starting Docker container: {e}"

    def _is_docker_container_running(self):
        """
        Check if the Docker container is running.

        Returns:
            bool: True if the Docker container is running, False otherwise.
        """
        containers = self.docker_client.containers.list(filters={'name': 'lld-rabbit'})
        return bool(containers)
    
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
        """
        Test connection with local RabbitMQ server.

        Returns:
            Tuple[bool, str]: A tuple containing success flag (bool) and a message (str).
        """
        self.logger.info("Testing connection with local RabbitMQ server...")
        while True:
            try:
                connection_params = pika.ConnectionParameters(
                    host='localhost',
                    port=5672
                )
                connection = pika.BlockingConnection(connection_params)
                connection.close()
                return True, "Connection to RabbitMQ succeeded"
            except Exception as e:
                print(f"Connection to RabbitMQ failed")
                time.sleep(2)
