#!/bin/bash

# Define the array of strings
strings=("100.10.0.211" "100.10.0.212" "100.10.0.213" "100.10.0.214" "100.10.0.221" "100.10.0.222" "100.10.0.223" "100.10.0.224" "100.10.0.231" "100.10.0.232" "100.10.0.233" "100.10.0.234" "100.10.0.241" "100.10.0.242" "100.10.0.243" "100.10.0.244" "100.10.0.251" "100.10.0.252" "100.10.0.253" "100.10.0.254")

# Loop through the array and execute ./script <string> for each element
for str in "${strings[@]}"; do
    ./lldsign.sh "$str"
    ./copy_to_jetson.sh "$str"
done

