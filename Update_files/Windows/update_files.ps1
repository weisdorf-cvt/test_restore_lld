<# 
Script Name: Deploy-LldFiles.ps1
Usage: .\Deploy-LldFiles.ps1 <source_directory> <destination_ip>
#>

param (
    [Parameter(Mandatory = $true)]
    [string]$SourceDir,

    [Parameter(Mandatory = $true)]
    [string]$DestIP
)

# Variables
$DestDir = "/lld_sw_v1.0.0/lld"
$UserName = "lld"
$ConfigFile = Join-Path -Path $SourceDir -ChildPath "config\config.json"
$TarFile = "lld-files.tar"

# Check if the source directory exists
if (-Not (Test-Path -Path $SourceDir -PathType Container)) {
    Write-Error "Error: Source directory '$SourceDir' does not exist."
    exit 1
}

# Check if the configuration JSON file exists
if (-Not (Test-Path -Path $ConfigFile -PathType Leaf)) {
    Write-Error "Error: JSON file '$ConfigFile' does not exist."
    exit 1
}

# Update the JSON file with the new IP address using PowerShell's JSON cmdlets
try {
    $jsonContent = Get-Content -Path $ConfigFile -Raw | ConvertFrom-Json
    $jsonContent.ip_address = $DestIP
    $jsonContent | ConvertTo-Json -Depth 10 | Set-Content -Path $ConfigFile
    Write-Output "Updated IP address in $ConfigFile to $DestIP successfully."
}
catch {
    Write-Error "Error updating IP address in $ConfigFile: $_"
    exit 1
}

# Create a tar archive of the directory
Write-Output "Creating a tar archive of the '$SourceDir' directory..."
# בדיקה האם הפקודה tar קיימת, אחרת ניתן להשתמש בכלי חלופי או להודיע על שגיאה
try {
    tar -cf $TarFile -C $SourceDir .
}
catch {
    Write-Error "Error creating tar archive: $_"
    exit 1
}

# Wait 10 seconds
Start-Sleep -Seconds 10

# Transfer the tar file to the destination server using scp
Write-Output "Transferring the archive to the destination server at IP: $DestIP..."
try {
    scp $TarFile "$UserName@$DestIP:/tmp/$TarFile"
}
catch {
    Write-Error "Error transferring the archive to the destination server: $_"
    exit 1
}

# Extract the tar file on the destination server and set permissions
Write-Output "Extracting files and setting permissions on the destination server..."
$remoteExtractCommand = @"
tar -xf /tmp/$TarFile -C $DestDir &&
tar -tf /tmp/$TarFile | sed 's|^\./||' | while read file; do chmod 777 "$DestDir/\$file"; done &&
rm /tmp/$TarFile
"@

try {
    ssh "$UserName@$DestIP" $remoteExtractCommand
}
catch {
    Write-Error "Error extracting files or setting permissions on the destination server: $_"
    exit 1
}

# Execute the setup scripts on the destination server
Write-Output "Executing setup scripts on the destination server..."
$remoteSetupCommand = @"
if [ -f $DestDir/setup_cleanup_service.sh ]; then
  chmod +x $DestDir/setup_cleanup_service.sh &&
  $DestDir/setup_cleanup_service.sh
else
  echo 'Error: setup_cleanup_service.sh not found.'
fi

if [ -f $DestDir/setup_nvme_mount.sh ]; then
  chmod +x $DestDir/setup_nvme_mount.sh &&
  $DestDir/setup_nvme_mount.sh
else
  echo 'Error: setup_nvme_mount.sh not found.'
fi
"@

try {
    ssh "$UserName@$DestIP" $remoteSetupCommand
}
catch {
    Write-Error "Error executing setup scripts on the destination server: $_"
    exit 1
}

# Remove the local tar file
try {
    Remove-Item -Path $TarFile -Force
}
catch {
    Write-Warning "Warning: Could not remove local tar file $TarFile: $_"
}

Write-Output "Files successfully transferred, extracted, permissions set, and setup scripts executed at $DestIP:$DestDir."
