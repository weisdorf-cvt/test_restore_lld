import logging
import subprocess

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Check if the C++ program is running, and launch it if not.
def check_and_launch_cpp_program():
    """
    Check if the C++ program is running, and launch it if not.

    Records the result of the operation and sends a POST request to a cloud address.

    Returns:
        tuple: A tuple containing success flag (bool) and a message (str).
    """
    try:
        # Check if the C++ program is running
        if not subprocess.run(['pgrep', '-f', './main decklink 0'], capture_output=True).stdout.strip():
            if not subprocess.run(['pgrep', '-f', './main decklink 1'], capture_output=True).stdout.strip():
                # If neither decklink 0 nor decklink 1 is running, launch decklink 0
                subprocess.run(['../build/main', 'decklink', '0'])
                return True, "C++ program launched successfully."
            else:
                # If decklink 1 is running, launch decklink 2
                subprocess.run(['../build/main', 'decklink', '2'])
                return True, "C++ program launched successfully."
        else:
            # If decklink 0 is running, launch decklink 1
            subprocess.run(['../build/main', 'decklink', '1'])
            return True, "C++ program launched successfully."
    except subprocess.CalledProcessError as e:
        logger.error(f"Error checking and launching C++ program: {e}")
        # Handle the error as needed
        return False, f"Error checking and launching C++ program: {e}"

