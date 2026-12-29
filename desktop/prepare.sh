#!/bin/bash
# Stage the desktop files without modifying the running desktop.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
out=$(realpath -m "${1:?Supply an empty output directory}")
mkdir -p "$out"
[[ -z $(ls -A "$out") ]] || { echo "Output directory must be empty"; exit 1; }
cd "$out"
python3 "$src/build.py"
python3 "$src/native/generate.py"
python3 "$src/test.py"
app=.local/share/xbox-wireless
mkdir -p .config/{pipewire,wireplumber/wireplumber.conf.d} .local/share/{wireplumber/scripts,applications,gnome-shell/extensions/xbox-wireless@local} "$app"
mv xbox71.wav .config/pipewire/
mv 90-xbox.conf .config/wireplumber/wireplumber.conf.d/
mv xbox-surround.lua .local/share/wireplumber/scripts/
cp "$src/native/xbox.conf" .config/wireplumber/
cp "$src"/xbox-settings/{*.py,*.sh} "$app/"
mv Xbox-7.1-Test.wav "$app/"
cp "$src"/xbox-quick/{*.js,*.json,*.py,*.sh} .local/share/gnome-shell/extensions/xbox-wireless@local/
python3 - "$src" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])/'xbox-settings/local.XboxWireless.desktop'
(Path('.local/share/applications')/p.name).write_text(p.read_text().replace('@HOME@',str(Path.home())))
PY
