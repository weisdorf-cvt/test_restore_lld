import logging
import subprocess
import time

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# # Check if the C++ program is running, and launch it if not.
# def check_and_launch_cpp_program(index):
#     """
#     Check if the C++ program is running, and launch it if not.

#     Records the result of the operation and sends a POST request to a cloud address.

#     Returns:
#         tuple: A tuple containing success flag (bool) and a message (str).
#     """
#     try:
#         # Check if the C++ program is running
#         if not subprocess.run(['pgrep', '-f', f'./main decklink {index}'], capture_output=True).stdout.strip():
#             # If not running, launch the C++ program
#             subprocess.run(['../build/main', 'decklink', str(index)])
#             return True, f"C++ program at index {index} launched successfully."
#         else:
#             return False, f"C++ program at index {index} is already running."
#     except subprocess.CalledProcessError as e:
#         # Handle the error as needed
#         return False, f"Error checking and launching C++ program at index {index}: {e}"


# Check if the C++ program is running, and launch it if not.
def check_and_launch_cpp_program(index):
     """
     Check if the C++ program is running, and launch it if not.

     Records the result of the operation and sends a POST request to a cloud address.

     Returns:
         tuple: A tuple containing success flag (bool) and a message (str).
     """
     try:
         # Check if the C++ program is running
         if not subprocess.run(['pgrep', '-f', f'./main decklink {index}'], capture_output=True).stdout.strip():
             # If not running, launch the C++ program
             subprocess.run(['../build/main', 'decklink', str(index)])
             return True, f"C++ program at index {index} launched successfully."
         else:
             return False, f"C++ program at index {index} is already running."
     except subprocess.CalledProcessError as e:
         # Handle the error as needed
         return False, f"Error checking and launching C++ program at index {index}: {e}"
   