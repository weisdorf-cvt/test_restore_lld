

### **README: File Update Script**

This PowerShell script automates the deployment of a directory to a remote server using SCP (Secure Copy Protocol) and SSH. It also updates the IP address in a JSON configuration file and executes setup scripts on the remote server.

#### Prerequisites

Before running the script, make sure your Windows system has the following:

1. **PowerShell 5.1 or higher**  
2. **OpenSSH (including ssh and scp commands)**  
3. **tar (for archiving files)**  
4. **JSON support in PowerShell (using ConvertFrom-Json and ConvertTo-Json)**  

---

#### Checking Dependencies

You can check if all required dependencies are installed by running the following commands in PowerShell:

```powershell
# Check PowerShell version
$PSVersionTable.PSVersion
```
You should see a version 5.1 or higher.  

```powershell
# Check if ssh and scp are available
ssh -V
scp
```
You should see the OpenSSH version for `ssh`, and the usage options for `scp`.  

```powershell
# Check if tar is available
tar --version
```
This should display the version of `bsdtar`.  

```powershell
# Check if JSON support is working
'{"key":"value"}' | ConvertFrom-Json
```
This should output an object with `key` and `value`.  

---

#### Installing Missing Dependencies

If any dependencies are missing, follow these steps:

### 1. Install OpenSSH (if missing)
OpenSSH is included in Windows 10 and later but may need to be enabled:
1. Go to **Settings** → **Apps** → **Optional features**.
2. Check if **OpenSSH Client** is installed. If not:
   - Click on **Add a feature**.
   - Search for **OpenSSH Client** and install it.

Alternatively, you can install it via PowerShell (as Administrator):
```powershell
Add-WindowsCapability -Online -Name OpenSSH.Client*
```

### 2. Install tar (if missing)
`tar` is built into Windows 10 and later. If it's not recognized:
- Ensure your system is up to date.
- If still unavailable, install [Git for Windows](https://gitforwindows.org/), which includes `tar` in the Git Bash environment.

### 3. Update PowerShell (if needed)
If you're using an older version of PowerShell:
- Install the latest version of [PowerShell Core](https://github.com/PowerShell/PowerShell).

---

#### Usage

Run the script with the following syntax:
```powershell
.\update_files.ps1 <source_directory> <destination_ip>
```

### Example:
```powershell
.\deploy.ps1 C:\Projects\lld_sw_v1.0.0 192.168.1.100
```

### Parameters:
- `<source_directory>`: The local directory to be deployed.
- `<destination_ip>`: The IP address of the remote server.

### Script Flow:
1. Checks if both arguments are provided.
2. Verifies the existence of the source directory.
3. Converts the Windows-style path to Unix-style for compatibility.
4. Updates the IP address in the `config.json` file within the source directory.
5. Creates a tar archive of the source directory.
6. Transfers the archive to the remote server using `scp`.
7. Extracts the archive on the remote server and sets file permissions.
8. Executes setup scripts on the remote server, if available.
9. Cleans up the local tar file.

---

#### Notes

- Ensure that the remote server has SSH enabled and the user has the necessary permissions.
- You might need to add the remote server's SSH key to the known hosts on the first connection:
```powershell
ssh <username>@<destination_ip>
```

---

#### Troubleshooting

1. **Permission Denied Errors:**  
   - Run PowerShell as Administrator.
   - Ensure you have the necessary SSH key or password access to the remote server.

2. **OpenSSH Not Recognized:**  
   - Verify that `C:\Windows\System32\OpenSSH\` is in your system PATH.

3. **JSON Errors:**  
   - Check the structure of the `config.json` file for proper syntax.

---

#### License
This script is licensed under the MIT License.

