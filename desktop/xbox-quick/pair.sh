#!/bin/bash
set -eu
[[ $1 =~ ^[0-9]+-[0-9.]+:[0-9]+\.[0-9]+$ ]]
path="/sys/bus/usb/drivers/xone-dongle/$1/pairing"
[[ -f $path ]]
echo "Start Xbox pairing for up to 60 seconds. Press the pair button on your device."
printf '1\n' | sudo /usr/bin/tee "$path" >/dev/null || read -rp "Pairing failed. Press Enter to close."
