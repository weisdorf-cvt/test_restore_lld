
### **README: File Update Script**

#### **Description:**
This script is designed to transfer a directory of files from a local machine to a remote server and automatically perform the necessary updates and installations. After transferring the files, the script will also run predefined setup scripts on the remote server if they exist.

#### **Requirements:**
1. SSH access to the remote server (you will need the server's IP address).
2. Access to the source directory you wish to transfer.
3. The necessary permissions to run scripts on the remote server.

#### **How to Run the Script:**

1. Ensure that the scripts `setup_cleanup_service.sh` and `setup_nvme_mount.sh` are in the source directory if you want them to be run on the remote server.
2. Upload the script to your system and make it executable:

   ```bash
   chmod +x update_files.sh
   ```

3. Run the script using the following command:

   ```bash
   ./update_files.sh <source_directory> <destination_ip>
   ```

   - **`<source_directory>`**: The name of the directory located in the same location as the script, which you want to transfer.
   - **`<destination_ip>`**: The IP address of the remote server to which you are transferring the files.

#### **Example:**

If you want to transfer a directory called `lld-files` to a remote server with the IP address `192.168.1.100`, run the following command:

```bash
./update_files.sh lld-files 100.10.0.204
```

#### **What the Script Does:**
1. Checks if the source directory and remote server IP address are provided.
2. Verifies if the source directory exists.
3. Compresses the source directory into a `tar` file and transfers it to the remote server.
4. Extracts the contents of the archive on the remote server and places the files directly in the target directory.
5. Sets read, write, and execute permissions on the files in the target directory.
6. Runs the `setup_cleanup_service.sh` and `setup_nvme_mount.sh` scripts if they exist in the target directory.
7. Removes the local archive file.

#### **Possible Errors:**
1. If the source directory or IP address is not provided, the script will display an error message and stop execution.
2. If the source directory does not exist, the script will display an error message and stop execution.
3. If there is an issue transferring or extracting the files on the remote server, the script will display an error message and stop execution.
4. If the scripts `setup_cleanup_service.sh` or `setup_nvme_mount.sh` are not found on the remote server, the script will notify you.

---