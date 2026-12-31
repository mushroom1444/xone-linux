# Xbox Wireless in GNOME

Run [the standard installer](../README.md#installation) from your desktop account. It installs the desktop files for the user who ran sudo. No standalone Xbox application is required. A root-only install skips desktop setup.

## Compatibility and dependencies

The tested setup uses Fedora 45, GNOME 51, PipeWire 1.6, WirePlumber 0.5.19 and adapter `045e:02e6`. Use the default GNOME data and configuration directories.

- The Wi-Fi controls require GNOME Control Center, Python 3 with PyGObject, binutils (`readelf`), desktop-file-utils and GNOME Terminal.
- The sound profiles need NumPy, OpenAL Soft’s 48 kHz `Default HRTF.mhr`, PipeWire’s HeSuVi 7.1 filter template and WirePlumber. Quick Settings audio switching uses `pactl`.
- Check `pactl list short cards` for `alsa_card.usb-MediaTek_Inc._XBOX_ACC_000000000-00`. USB cable mode also recognizes Microsoft 045e:0b32 with the ALSA name Microsoft Xbox Headset, independent of serial number. Select Xbox Headset (USB Cable) in Sound and choose a stereo or virtual surround profile with Mono Input. Wired and wireless profiles are stored separately.

## Settings → Wi-Fi

Connect the adapter, close all Settings windows and launch **Settings** from Activities. The per-user launchers load a temporary Wi-Fi page overlay into GNOME Control Center. Opening Settings directly from a terminal or another launcher can bypass it. Existing unrelated launcher overrides are preserved.

The Xbox section shows connected device count, headset battery when reported, **Initial Channel** and **Pair New Device**. Reopen Settings to refresh the snapshot. Pairing and channel changes request administrator authentication in Terminal. Changing channels briefly disconnects Xbox devices.

The overlay checks the exact tested Control Center binary. A Fedora update that changes it disables the overlay until the new build is checked. Regular Settings remains available. No Fedora package files are replaced.

## Automatic channel selection

Channel `0` means Automatic. At adapter initialization the driver samples each channel for 130 ms, adding about two seconds. It ranks valid samples by busy airtime and breaks ties by calibrated transmit power. With fewer than two valid readings it falls back to power. The firmware retains its own fallback list.

This estimates activity at the adapter. It cannot measure audible headset noise or guarantee an interference-free connection. The driver does not periodically rescan during playback. Check the startup result with

```bash
journalctl -k -b -g 'Auto survey'
```

Manual selection skips the survey. Choose a permitted local channel from 1, 6, 11, 36, 40, 44, 48, 149, 153, 157, 161 or 165. Changes persist when `/etc/modprobe.d/90-xbox-initial-channel.conf` exists. The installer preserves existing overrides.

## Sound and Quick Settings

Sign out and back in after installation. Choose the Xbox headset in **Settings → Sound** and select Stereo, Virtual 5.1 or Virtual 7.1. PipeWire renders surround to two earcups using binaural filters. This does not activate Dolby Atmos. If audio generation fails, existing audio files stay in place.

### Tone and peak control

Both surround profiles keep the original virtual speaker positions and binaural filters. A matching EQ on each ear lifts bass (+4.5 dB low shelf at 185 Hz), reduces low-mid buildup (−1.2 dB at 480 Hz) and softens high treble (−1.5 dB high shelf at 11 kHz). These settings compensate for some of the bass roll-off in the software filters. They are not a measurement of the headset itself. Stereo is unchanged.

After EQ, the existing +6 dB boost feeds a stereo-linked limiter with a −1 dBFS sample ceiling. The detector holds peaks for about 11 ms at 48 kHz and smooths the return to normal gain. Both ears receive the same reduction. The detector adds no lookahead delay to the audio path. Downstream volume boosts can still clip. Start at a low volume.

Run `bash tests/surround.sh` from the repository root to check the EQ, relative level and phase between ears for each input channel, sustained overload distortion, gain recovery and peak limits in an isolated PipeWire session. To check your own directional accuracy, repeat the same listening test at a matched volume.

## Repair or remove the overlay

From the repository root, run `python3 -B desktop/install.py` as your normal user to reinstall desktop files without rebuilding the driver. Changed files are backed up under `~/.local/state/xone-desktop/backups/`.

To remove only the overlay, close Settings and run

```bash
python3 -B desktop/install.py --remove-overlay
```

Reopen Settings from Activities. A full reinstall restores the overlay on supported builds. Disable the Shell extension separately in Extensions. To disable the audio profiles, move `~/.config/wireplumber/wireplumber.conf.d/90-xbox.conf` out of that directory and sign out and back in. Driver removal alone leaves user preferences intact.
