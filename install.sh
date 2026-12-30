#! /usr/bin/env bash

set -eu

if [ "$(id -u)" -ne 0 ]; then
    echo 'This script must be run as root!' >&2
    exit 1
fi

if ! [ -x "$(command -v dkms)" ]; then
    echo 'This script requires DKMS!' >&2
    exit 1
fi

if [ -f /usr/local/bin/xow ]; then
    echo 'Please uninstall xow!' >&2
    exit 1
fi

if [ -n "${SUDO_USER:-}" ]; then
    # Run as normal user to prevent "unsafe repository" error
    version=$(sudo -u "$SUDO_USER" git describe --tags 2> /dev/null || echo unknown)
else
    version=unknown
fi

# remove "v" prefix
version=${version##v}

source="/usr/src/xone-$version"
log="/var/lib/dkms/xone/$version/build/make.log"

if [ -n "$(dkms status xone)" ]; then
    echo -e 'Driver is already installed, uninstalling...\n'
    ./uninstall.sh --no-firmware
fi

echo "Installing xone $version..."
# DKMS builds outside the checkout. Exclude stale objects and local files.
mkdir -p "$source"
cp Kbuild dkms.conf LICENSE "$source/"
for dir in auth bus driver transport; do
    mkdir -p "$source/$dir"
    cp "$dir"/*.c "$dir"/*.h "$source/$dir/"
done
find "$source" -type f \( -name dkms.conf -o -name '*.c' \) -exec sed -i "s/#VERSION#/$version/" {} +

# The MAKE line in dkms.conf is required for kernels built using clang.
# Add it if the kernel is built using gcc - i.e. "clang" is in the kernel
# version string.
if [ -n "$(cat /proc/version | grep clang)" ]; then
    echo 'MAKE[0]="make V=1 LLVM=1 -C ${kernel_source_dir}'\
        'M=${dkms_tree}/${PACKAGE_NAME}/${PACKAGE_VERSION}/build"'\
        >> "$source/dkms.conf"
fi

if [ "${1:-}" == --debug ]; then
    echo 'ccflags-y += -DDEBUG' >> "$source/Kbuild"
fi

if dkms install -m xone -v "$version" --force; then
    # The blacklist should be placed in /usr/local/lib/modprobe.d for kmod 29+
    install -D -m 644 install/modprobe.conf /etc/modprobe.d/xone-blacklist.conf

    # Avoid conflicts between xpad and xone
    if lsmod | grep -q '^xpad'; then
        modprobe -r xpad
    fi

    # Avoid conflicts between mt76x2u and xone
    if lsmod | grep -q '^mt76x2u'; then
        modprobe -r mt76x2u
    fi
else
    if [ -r "$log" ]; then
        cat "$log" >&2
    fi

    exit 1
fi

echo -e "\nxone installation finished\n"

# Never run desktop generation as root or install into root's home.
if [[ ${XONE_DESKTOP:-1} != 0 && -n ${SUDO_USER:-} && ${SUDO_USER} != root &&
      -x /usr/bin/gnome-control-center ]]; then
    channel_file=/etc/modprobe.d/90-xbox-initial-channel.conf
    if [[ ! -e $channel_file && ! -L $channel_file ]] &&
       ! modprobe -c | grep -E '^options xone[_-]dongle .*channel=' >/dev/null; then
        printf 'options xone_dongle channel=0\n' > "$channel_file"
    fi
    if ! sudo -H -u "$SUDO_USER" -- /usr/bin/python3 -B desktop/install.py; then
        echo 'Driver installed, desktop setup incomplete. Retry as your user with python3 -B desktop/install.py' >&2
    fi
fi
