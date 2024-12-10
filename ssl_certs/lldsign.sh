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
echo "Creating certificates for $TARGETIP"

./self-signed-ssl -d 3650 --no-interaction --ca='./cvt-lld-ca.pem' --ca-key='./cvt-lld-ca.key' -c 'IL' -o 'CVT' -n "$TARGETIP" -a "$TARGETIP"


CERT_DIR="./certs/jetson_$TARGETIP"

echo "Creating $CERT_DIR if it does not exist..."
mkdir -p "$CERT_DIR"

echo "Moving $TARGETIP.crt > $CERT_DIR"
mv "$TARGETIP.crt" "$CERT_DIR"

echo "Moving $TARGETIP.csr > $CERT_DIR"
mv "$TARGETIP.csr" "$CERT_DIR"

echo "Moving $TARGETIP.key > $CERT_DIR"
mv "$TARGETIP.key" "$CERT_DIR"

FULL_CERT_NAME="$CERT_DIR/fullchain_$TARGETIP.crt"
echo "Creating the chained certificate at $FULL_CERT_NAME"
cat "$CERT_DIR/$TARGETIP.crt" cvt-lld-ca.pem > "$FULL_CERT_NAME"

