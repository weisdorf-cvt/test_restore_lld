import logging
import subprocess

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

'''
@Review:Ben
------------
We need to create a docker image or to use some other logic to run the docker image. 
Explanation: 
we run the docker by the Image ID and not by some other identification which will result inconsistent Image ID when
downloading the Image. 
'''
# Check if the Docker container is running, and start it if not.
def check_and_start_docker_container():
    """
    Check if the Docker container is running, and start it if not.

    Records the result of the operation and sends a POST request to a cloud address.

    Returns:
        tuple: A tuple containing success flag (bool) and a message (str).
    """
    try:
        # Check if the Docker container is running
        if not subprocess.run(['docker', 'container', 'ls', '--format', '{{.Names}}'], capture_output=True, text=True).stdout.strip():
            # If not running, check if it exists
            if subprocess.run(['docker', 'container', 'ls', '-a', '--format', '{{.Names}}'], capture_output=True, text=True).stdout.strip():
                # If it exists, start the Docker container
                subprocess.run(['docker', 'start', 'dodrio-rabbit'])
                logger.info("Docker container started successfully.")
                return True, "Docker container started successfully."
            else:
                # If it does not exist, run the Docker container
                subprocess.run(['sudo', 'docker', 'run', '-d', '--name', 'dodrio-rabbit', '--ip', '0.0.0.0', '-p', '15672:15672', '-p', '5672:5672', '6428099e8157'])
                logger.info("Docker container created and started successfully.")
                return True, "Docker container created and started successfully."
        else:
            logger.info("Docker container is already running.")
            return True, "Docker container is already running."
    except subprocess.CalledProcessError as e:
        logger.error(f"Error checking and starting Docker container: {e}")
        # Handle the error as needed
        return False, f"Error checking and starting Docker container: {e}"
