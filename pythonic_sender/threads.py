import logging
import os
import socket
import time
from flask import Flask
import psutil
from concurrent_log_handler import ConcurrentRotatingFileHandler

# Configure logging
log_file = './threads_logs.log'
print(f"Log file path: {log_file}")  # Add this line for debugging

# Check if the log file exists, and if so, delete its contents
if os.path.exists(log_file):
    with open(log_file, 'w'):
        pass  # This will truncate the file, effectively deleting its contents

file_handler = ConcurrentRotatingFileHandler(log_file, 'a', maxBytes=5*1024*1024, backupCount=2)
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
file_handler.setFormatter(formatter)

logger = logging.getLogger(__name__)
logger.addHandler(file_handler)
logger.setLevel(logging.INFO)  # Set the desired logging level

# Initialize app as a global variable
app = Flask(__name__)


########### thread1 ###########

# Periodically checks the connection status and updates the global variable connection_status.
def update_connection_status_thread():
    """
    Periodically checks the connection status and updates the global variable `connection_status`.
    """
    try:
        while True:
            # Check the connection status
            connection_status = check_connection()
            time.sleep(5)
    except Exception as e:
        logger.error(f"Connection status thread encountered an error: {e}")

#Attempts to connect to a remote server to test the network connection.
def check_connection():
    """
    Attempts to connect to a remote server to test the network connection.

    Returns:
        bool: True if connected, False otherwise.
    """
    try:
        # Connect to a remote server to test the connection
        socket.create_connection(("www.google.com", 80), timeout=5)
        logger.info("Internet is connected.")
        return True
    except (socket.error, socket.timeout) as e:
        logger.warning(f"Internet is not connected. Error: {e}")
        return False
    

########### thread2 ###########

# Start the Flask app.
def start_flask_app_thread(app):
    """
    Start the Flask app.

    Parameters:
        app (Flask): The Flask application instance.

    Returns:
        bool: True if the app starts successfully, False otherwise.
    """
    try:
        # Check if any processes are listening on port 5000
        port_in_use = any(conn.laddr.port == 5000 for conn in psutil.net_connections())

        if port_in_use:
            # Terminate processes listening on port 5000
            for proc in psutil.process_iter(['pid', 'cmdline']):
                try:
                    if f'python {__file__}' in ' '.join(proc.info['cmdline']):
                        # Exclude the current script's process
                        continue
                    for conn in proc.connections():
                        if conn.laddr.port == 5000:
                            print(f"Terminating process {proc.info['pid']} listening on port 5000")
                            proc.terminate()
                            proc.wait()
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    pass

        # Run the Flask app
        app.run(host="10.147.17.134", port=5000)
        logger.info("Server started on port 5000")
        return True
    except Exception as e:
        logger.error(f"Failed to start Flask app: {e}")
        return False
    
# # Start the Flask app.
# def start_flask_app_thread(app):
#     """
#     Start the Flask app.

#     Parameters:
#         app (Flask): The Flask application instance.

#     Returns:
#         bool: True if the app starts successfully, False otherwise.
#     """
#     try:
#         # Check if any processes are listening on port 5000
#         port_in_use = any(conn.laddr.port == 5000 for conn in psutil.net_connections())

#         if port_in_use:
#             # Terminate processes listening on port 5000
#             for proc in psutil.process_iter(['pid', 'cmdline']):
#                 try:
#                     if f'python {__file__}' in ' '.join(proc.info['cmdline']):
#                         # Exclude the current script's process
#                         continue
#                     for conn in proc.connections():
#                         if conn.laddr.port == 5000:
#                             print(f"Terminating process {proc.info['pid']} listening on port 5000")
#                             proc.terminate()
#                             proc.wait()
#                 except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
#                     pass

#         # Run the Flask app using Gunicorn
#         options = {
#             'bind': '10.147.17.134:5000',  # Listen on all public IPs
#             'workers': 4  # Adjust the number of workers based on your needs
#         }

#         class FlaskApp(BaseApplication):
#             def __init__(self, app, options=None):
#                 self.options = options or {}
#                 self.application = app
#                 super(FlaskApp, self).__init__()

#             def load_config(self):
#                 config = {key: value for key, value in self.options.items() if key in self.cfg.settings and value is not None}
#                 for key, value in config.items():
#                     self.cfg.set(key.lower(), value)

#             def load(self):
#                 return self.application

#         FlaskApp(app, options).run()
#         print("Server started on port 5000")
#         return True
#     except Exception as e:
#         print(f"Failed to start Flask app: {e}")
#         return False

