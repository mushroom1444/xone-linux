from pathlib import Path
import hashlib,os,sys,subprocess,secrets,re,html,tempfile
try:
 from extract import get_ui,p,GLib
except ImportError:
 if __name__ != "__main__": raise
 os.execv("/usr/bin/gnome-control-center",["gnome-control-center",*sys.argv[1:]])
expected='bdb577804b4491a2c88156ae1b56a0c943ddc084c5012db8e8287a1e917de4cc'
resource='/org/gnome/control-center/network/cc-wifi-panel.ui'
channels=[0,1,6,11,36,40,44,48,149,153,157,161,165]
def read(path):
 try: return Path(path).read_text().strip()
 except OSError:return ''
def adapter():
 return next(Path('/sys/bus/usb/drivers/xone-dongle').glob('*:*'),None)
def label(n):
 return str(n)+(' · 5 GHz' if n>14 else ' · 2.4 GHz') if n else 'Automatic'
def link(text,action,token):
 return f'''<child><object class="GtkLinkButton"><property name="uri">xone-wifi://{token}/{action}</property><property name="label">{text}</property><property name="halign">3</property><property name="valign">3</property></object></child>'''
def layout(token,usb):
 ui=get_ui()
 point='<child><object class="AdwPreferencesGroup" id="rfkill_widget">'
 if ui.count(point)!=1 or 'Visible Networks' not in ui:raise ValueError('Layout changed')
 count=read(usb/'active_clients').splitlines()[0].split()[-1]
 ch=int(read('/sys/module/xone_dongle/parameters/channel') or '0')
 battery=next((read(q/'capacity_level') for q in Path('/sys/class/power_supply').glob('gip*') if 'Headset' in read(q/'model_name')),'')
 state=html.escape(f'Connected devices: {count}'+('   ·   Headset battery: '+battery if battery else ''))
 choices=''.join(link(label(n),'channel/'+str(n),token) for n in channels)
 group=f'''<child><object class="AdwPreferencesGroup" id="xbox_adapter">
 <property name="title">Xbox Wireless Adapter</property>
 <property name="description">Status when Settings opened. Channel changes briefly disconnect Xbox devices.</property>
 <child><object class="AdwActionRow"><property name="title">Initial Channel</property>
 <child><object class="GtkMenuButton"><property name="label">{label(ch)}</property><property name="valign">3</property>
 <property name="popover"><object class="GtkPopover"><property name="child"><object class="GtkScrolledWindow"><property name="min-content-height">275</property><property name="min-content-width">165</property><property name="child"><object class="GtkBox"><property name="orientation">vertical</property>{choices}</object></property></object></property></object></property>
 </object></child></object></child>
 <child><object class="AdwActionRow"><property name="title">{state}</property>{link('Pair New Device…','pair',token)}</object></child>
 </object></child>'''
 return ui.replace(point,group+point)
def launch():
 try:return start()
 except (OSError,ValueError,IndexError,subprocess.SubprocessError,GLib.Error) as e:
  print('Using unmodified Settings:',e,flush=True)
  os.execv(p,[p,*sys.argv[1:]])
def start():
 env=os.environ.copy()
 usb=adapter()
 if not usb or 'G_RESOURCE_OVERLAYS' in env or hashlib.sha256(Path(p).read_bytes()).hexdigest()!=expected:
  print('Using unmodified Settings',flush=True)
  os.execv(p,[p,*sys.argv[1:]])
 runtime=Path(env['XDG_RUNTIME_DIR'])
 with tempfile.TemporaryDirectory(prefix='xone-wifi-',dir=runtime) as d:
  token=secrets.token_hex(16)
  f=Path(d)/'wifi.ui'
  f.write_text(layout(token,usb))
  env['G_RESOURCE_OVERLAYS']=resource+'='+str(f)
  Path(d,'session').write_text(token)
  return subprocess.call([p,*sys.argv[1:]],env=env)
if __name__=='__main__':sys.exit(launch())
