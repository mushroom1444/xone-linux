from pathlib import Path
import json
def read(p):
 try:return p.read_text().strip()
 except OSError:return ''
usb=next(Path('/sys/bus/usb/drivers/xone-dongle').glob('*:*'),None)
bats=Path('/sys/class/power_supply').glob('gip*')
battery=next((read(p/'capacity_level') for p in bats if 'Headset' in read(p/'model_name')),'')
print(json.dumps(dict(port=usb.name if usb else '',channel=read(Path('/sys/module/xone_dongle/parameters/channel')) or 'Auto',
 clients=read(usb/'active_clients').splitlines()[0] if usb and read(usb/'active_clients') else '',battery=battery,
 pairing=bool(usb and read(usb/'pairing')=='1'))))
