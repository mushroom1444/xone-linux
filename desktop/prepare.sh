#!/bin/bash
# Stage the desktop files without modifying the running desktop.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
out=$(realpath -m "${1:?Supply an empty output directory}")
mkdir -p "$out"
[[ -z $(ls -A "$out") ]] || { echo "Output directory must be empty"; exit 1; }
cd "$out"
app=.local/share/xbox-wireless
mkdir -p .config/{pipewire,wireplumber/wireplumber.conf.d} .local/share/{wireplumber/scripts,applications,gnome-shell/extensions/xbox-wireless@local} "$app"
if python3 -B "$src/build.py" && python3 "$src/native/generate.py"; then
    mv xbox71.wav .config/pipewire/
    mv 90-xbox.conf .config/wireplumber/wireplumber.conf.d/
    mv xbox-surround.lua .local/share/wireplumber/scripts/
    cp "$src/native/xbox.conf" .config/wireplumber/
else
    echo "Audio profile generation failed. Keeping existing audio settings." >&2
fi
cp "$src"/xbox-settings/{mode.py,*.sh} "$app/"

cp "$src"/xbox-quick/{*.js,*.json,*.py,*.sh} .local/share/gnome-shell/extensions/xbox-wireless@local/
mkdir -p .local/share/xone-wifi-overlay
cp "$src"/wifi-overlay/{action,overlay,extract}.py .local/share/xone-wifi-overlay/
