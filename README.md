# Dodrio-local-server

Dodrio-local-server is a local server implemented in Python using Flask. It is designed to receive messages from RabbitMQ and send them to AWS.

## Table of Contents
- [Requirements](#requirements)
- [Getting Started](#getting-started)
- [Configuration](#configuration)
- [Usage](#usage)
- [Contributing](#contributing)

## Requirements

Make sure you have the following installed:
- Python 3.x
- [pip](https://pip.pypa.io/en/stable/installation/)
- RabbitMQ server
- AWS credentials configured on your system ([AWS CLI Configuration](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-files.html))

## Getting Started

1. Clone the repository:

    ```bash
    git clone https://github.com/your-username/Dodrio-local-server.git
    cd Dodrio-local-server
    ```

2. Install dependencies:

    ```bash
    pip install -r requirements.txt
    ```

## Configuration

Update the configuration in `config.py` file as needed. This may include RabbitMQ connection details, AWS credentials, and any other project-specific settings.

```python
# config.py

RABBITMQ_HOST = "your_rabbitmq_host"
RABBITMQ_PORT = 5672
RABBITMQ_USERNAME = "your_rabbitmq_username"
RABBITMQ_PASSWORD = "your_rabbitmq_password"

AWS_ACCESS_KEY_ID = "your_aws_access_key_id"
AWS_SECRET_ACCESS_KEY = "your_aws_secret_access_key"
AWS_REGION = "your_aws_region"
CLOUD_ENDPOINT = "http://your-cloud-endpoint"

DEVICE_ID = "your_device_id"
```

## Usage

Run the Flask application:

```bash
python app.py
```

This will start the local server. Visit `http://localhost:5000` in your browser to access the application.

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

7. **Reboot the System**: You can now reboot the system, and after the user lldp1 logs in (or if you have auto-login enabled), the "lld-prod" service should automatically start as a user service.

These steps should help you create and set up the user service unit in systemd for the user lldp`<jetson number>`. Adjust the service unit file and paths as necessary to match your specific configuration.

## Contributing

Feel free to contribute to this project. Fork the repository, make your changes, and submit a pull request.

