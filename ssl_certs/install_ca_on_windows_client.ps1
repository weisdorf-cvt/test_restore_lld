# Ensure that the script is being run with elevated privileges
if (-not (Test-Path 'HKCU:\')) {
    Write-Host "Please run this script as an Administrator."
    exit 1
}

# Define the path to the CA certificate file (assuming it is located in the Downloads folder)
$certificatePath = "$env:USERPROFILE\Downloads\cvt-lld-ca.pem"

# Check if the certificate file exists
if (-not (Test-Path $certificatePath)) {
    Write-Host "The certificate file $certificatePath does not exist. Please ensure it is in the Downloads folder."
    exit 1
}

# Load the certificate from the PEM file
Write-Host "Loading the certificate from $certificatePath..."
$certificate = New-Object System.Security.Cryptography.X509Certificates.X509Certificate2
$certificate.Import($certificatePath)

# Install the certificate in the Trusted Root Certification Authorities store for all users
Write-Host "Installing the certificate into the Trusted Root Certification Authorities store..."

$rootCertStore = New-Object System.Security.Cryptography.X509Certificates.X509Store("Root", "LocalMachine")

# Open the certificate store to add the certificate
$rootCertStore.Open([System.Security.Cryptography.X509Certificates.OpenFlags]::ReadWrite)
$rootCertStore.Add($certificate)
$rootCertStore.Close()

Write-Host "The root certificate has been installed successfully."

# Inform the user to restart applications (especially browsers) for changes to take effect
Write-Host "Please restart your browser (Edge or others) for the changes to take effect."

