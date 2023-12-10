import asyncio
import os
import boto3
import logging
from concurrent_log_handler import ConcurrentRotatingFileHandler

class S3ClientManager:
    """
    Manages the creation of an S3 client and provides methods for interacting with it.

    Attributes:
        logger (logging.Logger): Logger for recording events.
        s3_client (boto3.client): Instance of the S3 client.

    # Example Usage:
        # Initialize S3ClientManager
        s3_manager = S3ClientManager()

        # Use create_s3_connection to establish an S3 connection
        access_key = 'your_access_key'
        secret_key = 'your_secret_key'
        region = 'your_region'
        success, s3_client_instance = s3_manager.create_s3_connection(access_key, secret_key, region)

        if success:
            # Perform operations using s3_client_instance
            # ...
            pass
        else:
            print("Failed to establish an S3 connection.")
                
    """
    # Initializes the S3ClientManager.
    def __init__(self, log_file='./s3_client.log'):
        """
        Initializes the S3ClientManager.

        Args:
            log_file (str): Path to the log file. Defaults to './s3_client.log'.
        """
        self._configure_logging(log_file)
        self.s3_client = "S3_cliant"

    # Configures logging for the S3 client manager.
    def _configure_logging(self, log_file):
        """
        Configures logging for the S3 client manager.

        Args:
            log_file (str): Path to the log file.
        """
        print(f"Log file path: {log_file}")  # Add this line for debugging

        if os.path.exists(log_file):
            with open(log_file, 'w'):
                pass  # This will truncate the file, effectively deleting its contents

        file_handler = ConcurrentRotatingFileHandler(log_file, 'a', maxBytes=5 * 1024 * 1024, backupCount=2)
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)

        self.logger = logging.getLogger(__name__)
        self.logger.addHandler(file_handler)
        self.logger.setLevel(logging.INFO)  # Set the desired logging level

    # Creates and returns an S3 client.
    def create_s3_client(self, access_key_id, secret_access_key, region_name):
        """
        Creates and returns an S3 client.

        Args:
            access_key_id (str): AWS access key ID.
            secret_access_key (str): AWS secret access key.
            region_name (str): AWS region name.

        Returns:
            boto3.client: An instance of the S3 client.
        """
        try:
            client = boto3.client('s3', aws_access_key_id=access_key_id, aws_secret_access_key=secret_access_key,
                                  region_name=region_name)
            self.logger.info("S3 client created successfully.")
            return client
        except Exception as e:
            self.logger.error(f"Failed to create S3 client: {e}")
            return None

    # Creates an S3 connection and returns the success status and the S3 client instance.
    def create_s3_connection(self, access_key_id, secret_access_key, region_name):
        """
        Creates an S3 connection and returns the success status and the S3 client instance.

        Args:
            access_key_id (str): AWS access key ID.
            secret_access_key (str): AWS secret access key.
            region_name (str): AWS region name.

        Returns:
            Tuple[bool, boto3.client]: Success status and an instance of the S3 client.
        """
        success = False
        self.s3_client = self.create_s3_client(access_key_id, secret_access_key, region_name)
        if self.s3_client:
            success = True
        return success, self.s3_client
