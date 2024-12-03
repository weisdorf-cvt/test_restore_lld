![LLD Supervisor](assets/cvt.png)  


# LLD Supervisor


**Project Description: LLD Supervisor**

The LLD Supervisor is a bash script-based monitoring and control system designed to manage the execution of the LLD (Low-Level Detection) project. LLD is a C++ image processing and object detection application compiled into an executable file. The LLD Supervisor ensures the reliability and continuous operation of the LLD process.

**Key Features:**

- **Process Management:**

  - Launches the LLD executable and the CrSDK.
  - Continuously monitors these processes.
  - Automatically restarts any process if it crashes or terminates unexpectedly.
  - Ensures the LLD application remains operational, maximizing uptime and minimizing disruptions.

- **Message Queue Integration:**

  - The connection to the message queue (e.g., RabbitMQ) is handled directly from the C++ application.
  - Facilitates communication between the LLD and other components of the system.

- **Camera Control:**
  - Manages the camera control executable to ensure proper coordination with the LLD process.

## Requirements

Ensure you have the following installed:

- Docker
- C++ compiler for building the LLD and CrSDK executables

## Getting Started

Clone the repository:
  ```bash
  git clone https://github.com/itzikChaver/LLD-Supervisor.git
  cd LLD-Supervisor
  ```

### Working with Submodules

1. **Cloning a Project with Submodules**:
   If someone clones your repository, they must use:
   ```bash
   git clone --recursive <repository-url>
   ```
   Or, after a regular clone:
   ```bash
   git submodule update --init --recursive
   ```

2. **Updating Submodules**:
   To fetch the latest changes in the submodule:
   ```bash
   cd frontend
   git pull origin main
   ```

   Then, commit the updated submodule reference in the main repository:
   For example for the "frontend" submodule
   ```bash
   cd ..
   git add frontend
   git commit -m "Update submodule frontend"
   ```

## Usage

Run the project:
  ```bash
  ./start_test.bash <num_of_cameras>
  ```
This script launches the LLD executable, CrSDK, and camera control processes. It continuously monitors these processes and restarts them if they crash or exit unexpectedly. Additionally, it logs information about process exits and restarts to designated log files.
 
## Guide: Docker & RabbitMQ

1. **Update & Install:**
   ```bash
   sudo apt update -y && sudo apt install docker.io -y
   ```

2. **User Setup:**
   ```bash
   sudo usermod -aG docker $USER
   sudo chmod g+rw /var/run/docker.sock
   ```
   *Log out and back in for changes to take effect.*

3. **Load or pull RabbitMQ Image:**
   ```bash
   sudo docker load -i "rabbitmq-image.tar.gz"
   ```
   *Replace with the actual path to your image file.*

   Or pull the image from the remote repository in case it cannot be loaded
   ```bash
   docker pull itzikhaver/lld-rabbit:latest
   ```

4. **Run RabbitMQ (if needed):**
   ```bash
   docker container inspect rabbitmq || sudo docker run -d --name rabbitmq -p 15672:15672 -p 5672:5672 rabbitmq-image:1.0.0
   ```
   *This checks if a container named "rabbitmq" exists, and only runs it if not found.*


## AutoRun guide

1. **Log into the System**: Log in to your Linux system as the user `lldp-<jetson-number>`.
- EDIT `<jetson-number>` to be current number of jetson in the configurations for lld-prod.
1. **Create systemd User Directory**: Check if the `~/.config/systemd/user` directory exists for the user `lldp-<jetson-number>`. If it doesn't, create it with the following command:

```bash
mkdir -p ~/.config/systemd/user
```

3. **Create User Service Unit File**: Now, create a user service unit file named `lld-prod.service` within the `~/.config/systemd/user` directory using a text editor like `nano`:

```bash
nano ~/.config/systemd/user/lld-prod.service
```

4. **Define the Service Unit**: Inside the `lld-prod.service` file, define the user service unit as follows:

```ini
[Unit]
Description=lld-<jetson>-prod auto start the software

[Service]
ExecStart=/lld_sw_<version>/lld/start.bash
Restart=always
WorkingDirectory=/lld_sw_<version>/lld/

[Install]
WantedBy=default.target
```
EDIT `<version>` that will fit to the current version of lld-prod.

1. **Save and Exit**: Save the changes in the text editor and exit.

2. **Enable and Start the User Service**: To enable the user service to start at boot and start it immediately, run the following commands:

```bash
systemctl --user enable lld-prod.service
systemctl --user start lld-prod.service
```

7. **Reboot the System**: You can now reboot the system, and after the user lldp logs in (or if you have auto-login enabled), the "lld-prod" service should automatically start as a user service.

These steps should help you create and set up the user service unit in systemd for the user lldp`<jetson number>`. Adjust the service unit file and paths as necessary to match your specific configuration.

## Script Details: start_test.bash

This script is responsible for launching and managing the LLD project components. Here's a breakdown of its functionalities:

* **Process Management:**
    * Starts the LLD executable and CrSDK.
    * Activates camera control processes based on the provided number of cameras.
    * Continuously monitors all processes.
    * Restarts any crashed or terminated process automatically.
* **Logging:**
    * Logs process exits and restarts with timestamps to dedicated log files for cameras (`logs/cameras.log`) and CrSDK (`logs/cameraSDK.log`). 
* **Error Handling:**
    * Traps termination signals (SIGINT, SIGTERM) and initiates a clean shutdown process.
    * Terminates running processes gracefully during shutdown.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
