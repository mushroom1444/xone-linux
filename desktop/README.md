# Xbox Wireless desktop integration

This branch adds an optional initial radio channel to xone. The firmware retains its fallback list. Use channel 0 for automatic selection. The supported choices are 1, 6, 11, 36, 40, 44, 48, 149, 153, 157, 161 and 165. Use a channel permitted in your region. Check the installed driver with `modinfo -p xone_dongle`. The app updates the initial channel across boots only when an administrator has created /etc/modprobe.d/90-xbox-initial-channel.conf for that option.
Auto (channel 0) adds about two seconds at adapter initialization. It samples each channel for 130 ms and chooses the lowest fraction of busy airtime, breaking ties by calibrated transmit power. With fewer than two usable readings it falls back to power alone. Manual selection skips the survey. This estimates local radio activity at the adapter and cannot guarantee clean audio at the headset. The driver does not periodically rescan during playback. Check the startup result with `journalctl -k -b -g "Auto survey"`.


The driver change is already in transport/mt76.c. Do not apply a second DKMS channel patch. An existing installation that uses a DKMS patch can stay in place without installing this fork.

## Desktop files

Tested with Fedora 45, GNOME 51, PipeWire 1.6, WirePlumber 0.5.19 and the MediaTek Xbox adapter 045e:02e6. Check the card name with `pactl list short cards`. The rules target alsa_card.usb-MediaTek_Inc._XBOX_ACC_000000000-00. Other card identifiers require adapting the rules and controls.

Run `bash desktop/prepare.sh /tmp/xbox-stage` from the repository with an empty staging directory. Run as the intended desktop user. The generator needs Python 3, NumPy, OpenAL Soft's 48 kHz Default HRTF.mhr, the PipeWire 7.1 HeSuVi template, espeak-ng and FFmpeg. It generates binaural filters and an eight-channel test track locally. No firmware or recordings are bundled.

Review the staged .config and .local trees before copying those two trees into your home directory. Back up files with matching names. The two intermediate filter templates at the staging root are build inputs only. Disable older standalone surround services before switching. Reload the user WirePlumber service, then select the Xbox output and its configuration in GNOME Sound. Sign out and back in to discover the extension and enable xbox-wireless@local in Extensions. The companion app uses GTK 4, libadwaita, PyGObject, pactl, pw-play and GNOME Terminal. Pairing and channel changes require administrator authentication.

To revert the audio integration, move ~/.config/wireplumber/wireplumber.conf.d/90-xbox.conf out of that directory and restart the user WirePlumber service. Disable the extension separately. This does not change the kernel driver.

## GNOME 51 Quick Settings

Open the Wi-Fi dropdown in the top-right menu. When the Xbox adapter is present, an Xbox Wireless Adapter section appears below All Networks. It shows the connected device count, headset battery when reported, and initial channel. Select the channel or settings row to open the companion app. Pairing uses the Xbox adapter and prompts in Terminal.

The standalone Xbox tile remains available independently of Wi-Fi. The Wi-Fi shortcut uses a private GNOME Shell interface and may need updating on other Shell versions. Sign out and back in after installing an updated extension to load the new JavaScript.
