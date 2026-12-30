# SPDX-License-Identifier: GPL-2.0-or-later
"""Install desktop components for the invoking user only."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

src = Path(__file__).resolve().parent
home = Path.home().resolve()
share = home / '.local/share'
apps = share / 'applications'
overlay = share / 'xone-wifi-overlay'
marker = 'X-XoneOverlay=true'
names = ('org.gnome.Settings.desktop', 'gnome-wifi-panel.desktop', 'xone-wifi-action.desktop')


def stage_overlay(stage):
    sys.path.insert(0, str(src / 'wifi-overlay'))
    import overlay as ui
    import hashlib
    if hashlib.sha256(Path(ui.p).read_bytes()).hexdigest() != ui.expected:
        print('Untested GNOME Settings build. Skipping Wi-Fi overlay.')
        return
    if not shutil.which('update-desktop-database') or not shutil.which('gnome-terminal'):
        raise SystemExit('Install desktop-file-utils and gnome-terminal first.')
    ui.get_ui()
    for name in names:
        path = apps / name
        if path.exists() and marker not in path.read_text().splitlines():
            raise SystemExit(f'Keeping unrelated launcher {path}. Overlay installation cancelled.')
    dest = stage / apps.relative_to(home)
    dest.mkdir(parents=True, exist_ok=True)
    # Use a quoted argument in desktop Exec lines, never a shell command.
    if any(c in str(home) for c in '%"\\$\x60\n\r'):
        raise SystemExit('Unsupported character in home path')
    for name in names[:2]:
        original = (Path('/usr/share/applications') / name).read_text()
        if 'Exec=gnome-control-center' not in original:
            raise SystemExit(f'Unexpected GNOME launcher {name}')
        text = original.replace('[Desktop Entry]', '[Desktop Entry]\n' + marker, 1)
        text = text.replace('DBusActivatable=true', 'DBusActivatable=false')
        text = text.replace('Exec=gnome-control-center', f'Exec=/usr/bin/python3 -B "{overlay}/overlay.py"')
        (dest / name).write_text(text)
    (dest / names[2]).write_text(f"""[Desktop Entry]
Type=Application
Name=Xbox Wireless Action
NoDisplay=true
{marker}
Exec=/usr/bin/python3 -B "{overlay}/action.py" %u
MimeType=x-scheme-handler/xone-wifi;
""")


def apply(stage):
    backup = home / '.local/state/xone-desktop/backups' / str(time.time_ns())
    changes = []
    for folder in ('.config', '.local'):
        for file in (stage / folder).rglob('*'):
            if not file.is_file():
                continue
            rel = file.relative_to(stage)
            dst = home / rel
            if dst.is_symlink() or not dst.resolve().is_relative_to(home):
                raise SystemExit(f'Unexpected destination {dst}')
            if dst.exists():
                if dst.read_bytes() == file.read_bytes():
                    continue
                (backup / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(dst, backup / rel)
            changes.append((file, dst))
    for file, dst in changes:
        dst.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=dst.parent, delete=False) as tmp:
            tmp.write(file.read_bytes())
        os.replace(tmp.name, dst)
    if backup.exists():
        print('Previous files saved in', backup)
    if (apps / names[2]).exists():
        subprocess.run(['update-desktop-database', apps], check=True)
    print('Desktop files updated:', len(changes))


if __name__ == '__main__':
    if os.geteuid() == 0:
        raise SystemExit('Run desktop setup without sudo.')
    if sys.argv[1:] == ['--remove-overlay']:
        for name in names:
            path = apps / name
            if path.is_file() and marker in path.read_text().splitlines():
                path.unlink()
        for name in ('overlay.py', 'action.py', 'extract.py', '.installed'):
            (overlay / name).unlink(missing_ok=True)
        subprocess.run(['update-desktop-database', apps], check=True)
    else:
        with tempfile.TemporaryDirectory() as d:
            stage = Path(d)
            subprocess.run(['bash', src / 'prepare.sh', stage], check=True)
            stage_overlay(stage)
            apply(stage)
        print('Reopen Settings from Activities. Sign out and back in for audio and Quick Settings.')
