#!/bin/bash
set -eu
cd "$(dirname "$0")"
d=$(mktemp -d)
echo "Test directory $d"
mkdir -p "$d/.local/share/gnome-shell/extensions/xbox-wireless@local" "$d/.local/share/xbox-wireless"
cp ../xbox-quick/pair.sh "$d/.local/share/gnome-shell/extensions/xbox-wireless@local/"
cp ../xbox-settings/{channel.sh,radio.sh} "$d/.local/share/xbox-wireless/"
export XDG_RUNTIME_DIR="$d" XDG_CONFIG_HOME="$d/config" XDG_DATA_HOME="$d/data" XDG_CACHE_HOME="$d/cache" HOME="$d" GSETTINGS_BACKEND=keyfile
unset DISPLAY WAYLAND_DISPLAY DBUS_SESSION_BUS_ADDRESS
mkdir -p "$d/data/applications" "$d/config"
cp *.py "$d/"
cd "$d"
# Exercise the real validation and the helper scripts in the temporary home.
# Substitute the terminal and intercept all privileged commands.
mkdir mock
cat > mock/terminal <<'END'
#!/bin/bash
set -eu
shift
export PATH="$HOME/mock:$PATH"
exec "$@"
END
cat > mock/sudo <<'END'
#!/bin/bash
echo "$@" >> "$HOME/events"
exit 1
END
chmod +x mock/*
sed -i "s|/usr/bin/gnome-terminal|$d/mock/terminal|" action.py
if [[ ${1:-} == fallback ]]; then
 sed -i "s/^expected=.*/expected='mismatched Fedora version'/" overlay.py
 sed -i '/^def find/,$d' probe.py
fi
cat > data/applications/xone-test.desktop <<END
[Desktop Entry]
Name=Xbox Test
Type=Application
NoDisplay=true
Exec=/usr/bin/python3 $d/action.py %u
MimeType=x-scheme-handler/xone-wifi;
END
update-desktop-database data/applications
dbus-run-session -- bash -c '
export XDG_CURRENT_DESKTOP=GNOME GDK_BACKEND=wayland WAYLAND_DISPLAY=wayland-7 GTK_A11Y=atspi
dbus-update-activation-environment WAYLAND_DISPLAY GDK_BACKEND XDG_CURRENT_DESKTOP GTK_A11Y
/usr/libexec/at-spi2-registryd > registry-log 2>&1 &
sleep .5
gnome-shell --headless --wayland --wayland-display=wayland-7 --virtual-monitor 1600x1080 > shell-log 2>&1 &
shellpid=$!
trap "kill $shellpid 2>/dev/null || true" EXIT
sleep 3
python3 overlay.py wifi > app-log 2>&1 &
app=$!
sleep 3
timeout 12 python3 probe.py > probe-log 2>&1
kill $app 2>/dev/null || true
' > session-log 2>&1
head -10 app-log
head -2 registry-log | cut -c1-160
grep -Ei 'app |Xbox|Initial|Automatic|Pair |Wi-Fi|Visible Networks|channel|Error|Traceback|Action|failure' probe-log | head -32
cat events 2>/dev/null || true
if [[ ${1:-} == fallback ]]; then
 grep -q 'Using unmodified Settings' app-log
 grep -q 'Visible Networks' probe-log
 ! grep -q 'Xbox Wireless Adapter' probe-log || exit 1
else
 grep -qx -- '-v' events
 grep -Eq '^/usr/bin/tee /sys/bus/usb/drivers/xone-dongle/.*/pairing$' events
fi
echo PASS
