#!/bin/bash
set -euo pipefail
case ${1:-} in
  0|1|6|11|36|40|44|48|149|153|157|161|165) ch=$1 ;;
  *) exit 2 ;;
esac
modinfo -p xone_dongle | grep -q '^channel:'
if [[ ${2:-} == --check ]]; then exit 0; fi
echo "All devices connected to this adapter will briefly disconnect."
sudo -v
sudo modprobe xone_gip
if [[ -d /sys/module/xone_dongle ]]; then sudo rmmod xone_dongle; fi
sudo modprobe xone_dongle channel="$ch" || { sudo modprobe xone_dongle; exit 1; }
[[ $(cat /sys/module/xone_dongle/parameters/channel) == "$ch" ]]
file=/etc/modprobe.d/90-xbox-initial-channel.conf
if [[ -f $file ]]; then
 printf 'options xone_dongle channel=%s\n' "$ch" | sudo tee "$file" >/dev/null
fi
