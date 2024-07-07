# LLD Supervisor

**Project Description: LLD Supervisor**

The LLD Supervisor is a Python-based monitoring and control system designed to manage the execution of the LLD (Low-Level Detection) project. LLD is a C++ image processing and object detection application compiled into an executable file. The LLD Supervisor serves as an essential tool for ensuring the reliability and continuous operation of the LLD process.

**Key Features:**

* **Process Management:**
    - Launches the LLD executable.
    - Continuously monitors the LLD process.
    - Automatically restarts the LLD process if it crashes or terminates unexpectedly.
    - Ensures the LLD application remains operational, maximizing uptime and minimizing disruptions.

* **Message Queue Integration:**
    - Establishes a connection to a message queue (e.g., RabbitMQ).
    - Facilitates communication between the LLD Supervisor and other components of the system.

* **Camera Control:**
    - Launches and manages a separate executable responsible for controlling the camera used by the LLD project.
    - Coordinates camera operations with the LLD process to ensure 

## Table of Contents
- [Requirements](#requirements)
- [Guide: Docker & RabbitMQ](#guide-docker--rabbitmq)
- [Getting Started](#getting-started)
- [Configuration](#configuration)
- [Usage](#usage)
- [Contributing](#contributing)

## Requirements

Make sure you have the following installed:

- Python 3.x
- pip: [https://pip.pypa.io/en/stable/installation/](https://pip.pypa.io/en/stable/installation/)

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
   docker pull itzikhaver1/rabbitmq-image:1.0.0
   ```

4. **Run RabbitMQ (if needed):**
   ```bash
   docker container inspect rabbitmq || sudo docker run -d --name rabbitmq -p 15672:15672 -p 5672:5672 rabbitmq-image:1.0.0
   ```
   *This checks if a container named "rabbitmq" exists, and only runs it if not found.*

## Getting Started

1. Clone the repository:

    ```bash
    git clone https://github.com/itzikChaver/LLD-Supervisor.git
    cd LLD-Supervisor
    ```

2. Install dependencies:

    ```bash
    pip install -r requirements.txt
    ```

## Usage

Run the project:

```bash
python3 app.py <num of cameras>
```
*The number of cameras represents the number of cameras from which the project will continue video and run the image processing on the video*

## Compiling to Executable

In order to compile the project into an executable file, the pyinstaller library must be installed using the command:

```bash
pip install pyinstaller
```

Navigate to this path in the project using the command:

```bash
cd dodrio-local-server/pythonic_sender
```

And finally type the following command:

```bash
pyinstaller --add-binary "./main:." --add-data "./build:./build" --exclude-module build app.py
```

This will create a folder called dist. Inside it is a folder named app in which you can find the executable file.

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

## Contributing

Feel free to contribute to this project. Fork the repository, make your changes, and submit a pull request.

