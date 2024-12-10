#!/bin/bash

# Check if the first argument exists
if [ -z "$1" ]; then
    echo "Error: No argument provided."
    exit 1
fi

# Define the IP address pattern (100.10.x.x)
ip_pattern="^100\.10\.(25[0-5]|2[0-4][0-9]|[0-1]?[0-9]?[0-9])\.(25[0-5]|2[0-4][0-9]|[0-1]?[0-9]?[0-9])$"

# Check if the first argument matches the pattern
if [[ $1 =~ $ip_pattern ]]; then
    echo "The argument is a valid IP address in the format 100.10.x.x"
else
    echo "Error: The argument is not a valid IP address in the format 100.10.x.x"
    exit 1
fi

TARGETIP=$1

FULL_CERT_NAME="fullchain_$TARGETIP.crt"
CERT_KEY="$TARGETIP.key"
CA_CERT_NAME="cvt-lld-ca.pem"

ZIP_NAME="jetson_ssl_$TARGETIP.zip"

echo 'Stopping the lld-prod.service'
systemctl --user stop lld-prod.service

echo 'Sleeping a 3 seconds'
sleep 3

echo 'Installing certification files...'
echo "    Unzipping the certs zip $ZIP_NAME in the ~/Downloads folder"

cd /home/lld/Downloads/
unzip -o -q $ZIP_NAME

backup_and_copy() {
    local src_file=$1
    local dest_file=$2

    if [ -f "$dest_file" ]; then
        echo "    File $dest_file already exists. Creating a backup..."
        echo '1' | sudo -k -S cp "$dest_file" "$dest_file.backup"
    fi

    echo "    Copying $src_file to $dest_file"
    echo '1' | sudo -k -S cp "$src_file" "$dest_file"
    echo '1' | sudo -k -S chown lld:lld "$dest_file"

}

backup_and_copy "$FULL_CERT_NAME" /jetson_ssl/jeston-server-embedded.crt
backup_and_copy "$CERT_KEY" /jetson_ssl/jeston-server-embedded.key
backup_and_copy "$CA_CERT_NAME" /jetson_ssl/client.crt

echo 'Finished installing certification files.'
echo 'Starting the lld-prod.service'
systemctl --user start lld-prod.service &

echo 'Sleeping 3 seconds'
sleep 10

echo 'SSL certificates installation was successful!'

echo 'Deleting temporary files'
echo '1' | sudo -k -S rm "$FULL_CERT_NAME"
echo '1' | sudo -k -S rm "$CERT_KEY"
echo '1' | sudo -k -S rm "$CA_CERT_NAME"

echo "\n\nScript finished, press CTRL-C to exit..."

# echo "Deleting ssl certificates zip: $ZIP_NAME"
# echo '1' | sudo -k -S rm "$ZIP_NAME"
