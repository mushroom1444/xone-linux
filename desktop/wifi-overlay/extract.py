import subprocess,re
from gi.repository import Gio,GLib
p='/usr/bin/gnome-control-center'
def get_ui():
 for name,off,size in re.findall(r'\.gresource\.(\w+)\s+PROGBITS\s+\w+\s+(\w+)\s+(\w+)',subprocess.check_output(['readelf','-SW',p],text=True)):
  if 'network' not in name:continue
  with open(p,'rb') as f:
   f.seek(int(off,16));r=Gio.Resource.new_from_data(GLib.Bytes.new(f.read(int(size,16))))
  return r.lookup_data('/org/gnome/control-center/network/cc-wifi-panel.ui',0).get_data().decode()
if __name__=='__main__':print(get_ui())
