from overlay import adapter,channels,read
import os,subprocess,sys,re
from pathlib import Path
def main():
 m=re.fullmatch(r'xone-wifi://([a-f0-9]{32})/(pair|channel/([0-9]+))',sys.argv[1])
 if not m or not any(read(f)==m[1] for f in Path(os.environ['XDG_RUNTIME_DIR']).glob('xone-wifi-*/session')):return 2
 usb=adapter()
 if not usb or (m[3] and int(m[3]) not in channels):return 3
 data=Path.home()/'.local/share'
 if m[2]=='pair':
  script=data/'gnome-shell/extensions/xbox-wireless@local/pair.sh'
  arg=usb.name
 else:
  script=data/'xbox-wireless/radio.sh'
  arg=str(int(m[3]))
  subprocess.run(['/usr/bin/bash',script.with_name('channel.sh'),arg,'--check'],check=True)
 if not script.is_file():return 4
 return subprocess.call(['/usr/bin/gnome-terminal','--','/usr/bin/bash',str(script),arg])
if __name__=='__main__':sys.exit(main())
