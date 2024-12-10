#!/bin/bash

# Check if the first argument exists
if [ -z "$1" ]; then
    echo "Error: No argument provided."
    exit 1
fi

# # Define the IP address pattern (100.10.x.x)
# ip_pattern="^100\.10\.(25[0-5]|2[0-4][0-9]|[0-1]?[0-9]?[0-9])\.(25[0-5]|2[0-4][0-9]|[0-1]?[0-9]?[0-9])$"
#
# # Check if the first argument matches the pattern
# if [[ $1 =~ $ip_pattern ]]; then
#     echo "The argument is a valid IP address in the format 100.10.x.x"
# else
#     echo "Error: The argument is not a valid IP address in the format 100.10.x.x"
#     exit 1
# fi

TARGETIP=$1
CERT_DIR="./certs/jetson_$TARGETIP"
FULL_CERT_NAME="$CERT_DIR/fullchain_$TARGETIP.crt"
CERT_KEY="$CERT_DIR/$TARGETIP.key"

ZIP_NAME="$CERT_DIR/jetson_ssl_$TARGETIP.zip"

echo "Creating zip $ZIP_NAME"
zip -j "$ZIP_NAME" "$FULL_CERT_NAME" "$CERT_KEY" ./cvt-lld-ca.pem

echo "Using 'scp' to copy $ZIP_NAME to $TARGETIP"
echo "scp $ZIP_NAME lld@$TARGETIP:/home/lld/Downloads/"
ZIP_NAME="$CERT_DIR/jetson_ssl_$TARGETIP.zip"
scp "$ZIP_NAME" "lld@$TARGETIP:/home/lld/Downloads/"
