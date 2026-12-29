#!/bin/bash
cd -- "$(dirname -- "$0")" || exit 1
if ! bash channel.sh "$1"; then
 read -rp "Could not switch channels. Press Enter to close."
fi
