import mode,gi,json,subprocess as sp,sys
from pathlib import Path
gi.require_version('Gtk','4.0')
gi.require_version('Adw','1')
from gi.repository import Adw,Gtk,GLib
root=Path(__file__).resolve().parent
physical='alsa_output.usb-MediaTek_Inc._XBOX_ACC_000000000-00.stereo-fallback'
targets=[physical,'xbox51','xbox71']
channels=[0,1,6,11,36,40,44,48,149,153,157,161,165]
def pactl(*args):
 return sp.check_output(['pactl',*args],text=True,timeout=2).strip()
def read(path,default=''):
 try:return Path(path).read_text().strip()
 except OSError:return default
def button(label,fn):
 b=Gtk.Button(label=label,valign=Gtk.Align.CENTER)
 b.connect('clicked',fn)
 return b
class Panel(Adw.ApplicationWindow):
 def __init__(self,app):
  super().__init__(application=app,title='Xbox Wireless Adapter for Linux',default_width=950,default_height=745)
  self.updating=True
  self.test=None
  self.busy=None
  self.last=None
  self.target=None
  self.overlay=Adw.ToastOverlay()
  self.set_content(self.overlay)
  split=Adw.OverlaySplitView(show_sidebar=True,min_sidebar_width=200,max_sidebar_width=240)
  self.overlay.set_child(split)
  nav=Adw.ToolbarView()
  nav.add_top_bar(Adw.HeaderBar(title_widget=Adw.WindowTitle(title='Connections')))
  links=Gtk.ListBox(css_classes=['navigation-sidebar'],margin_top=8)
  for title,icon,key in [('Wi-Fi','network-wireless-symbolic','wifi'),('Bluetooth','bluetooth-symbolic','bluetooth'),('Xbox Wireless','audio-headset-symbolic',''),('Sound','audio-volume-high-symbolic','sound')]:
   row=Adw.ActionRow(title=title,activatable=True)
   row.add_prefix(Gtk.Image(icon_name=icon))
   if key:
    row.add_suffix(Gtk.Image(icon_name='adw-external-link-symbolic',css_classes=['dim-label']))
    row.set_selectable(False)
    row.connect('activated',lambda r,k=key:sp.Popen(['gnome-control-center',k]))
   links.append(row)
   if not key:links.select_row(row)
  nav.set_content(links)
  split.set_sidebar(nav)
  view=Adw.ToolbarView()
  view.add_top_bar(Adw.HeaderBar(title_widget=Adw.WindowTitle(title='Xbox Wireless Adapter for Linux')))
  self.page=Adw.PreferencesPage()
  view.set_content(self.page)
  split.set_content(view)
  out=self.group('Output')
  self.play=button('Test…',self.toggle)
  out.set_header_suffix(self.play)
  self.device=Adw.ActionRow(title='Xbox Wireless Headset')
  self.device.add_prefix(Gtk.Image(icon_name='audio-headphones-symbolic'))
  out.add(self.device)
  self.mode=Adw.ComboRow(title='Configuration',model=Gtk.StringList.new(['Stereo','Virtual 5.1','Virtual 7.1','Other system output']))
  out.add(self.mode)
  self.mode.connect('notify::selected',self.select)
  self.vol=self.slider(out,'Output Volume','sink')
  mic=self.group('Input')
  self.mic=self.slider(mic,'Microphone Volume','source')
  radio=self.group('Xbox Wireless Adapter', 'Changing the initial channel briefly disconnects all Xbox wireless devices. Administrator authentication opens in Terminal. The selection resets on reboot.')
  if Path('/etc/modprobe.d/90-xbox-initial-channel.conf').exists():
   radio.set_description('Changing channels briefly disconnects all Xbox devices. Authenticate in Terminal to save the selection.')
  self.apply=button('Apply',self.change)
  radio.set_header_suffix(self.apply)
  self.status=Adw.ActionRow(title='Adapter')
  radio.add(self.status)
  self.channel=Adw.ComboRow(title='Initial Channel',model=Gtk.StringList.new(['Automatic']+[f'{c}  ·  {"2.4" if c<12 else "5"} GHz' for c in channels[1:]]))
  radio.add(self.channel)
  self.channel.connect('notify::selected',lambda *_:self.check())
  self.refresh()
  self.timer=GLib.timeout_add_seconds(2,self.refresh)
  self.connect('close-request',self.close_panel)
 def close_panel(self,*_):
  GLib.source_remove(self.timer)
  self.stop()
  return False
 def group(self,title,desc=None):
  g=Adw.PreferencesGroup(title=title)
  if desc:g.set_description(desc)
  self.page.add(g)
  return g
 def toast(self,s):self.overlay.add_toast(Adw.Toast(title=s))
 def slider(self,g,title,kind):
  row=Adw.ActionRow(title=title)
  mute=Gtk.Button(valign=Gtk.Align.CENTER,css_classes=['flat'],tooltip_text='Toggle mute')
  scale=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0,100,1)
  scale.set_size_request(185,-1)
  scale.set_hexpand(True)
  row.add_suffix(mute);row.add_suffix(scale)
  g.add(row)
  def update(op,val):
   if self.updating or not row.name_:return
   try:pactl('set-'+kind+'-'+op,row.name_,val)
   except sp.SubprocessError:self.toast('Audio device unavailable')
  mute.connect('clicked',lambda b:(update('mute','toggle'),self.refresh()))
  scale.connect('value-changed',lambda s:update('volume',f'{round(s.get_value())}%'))
  def sync(node):
   row.name_=node and node['name']
   row.set_sensitive(bool(node))
   if not node:return
   level=round(max(v['value'] for v in node['volume'].values())*100/65536)
   scale.set_value(level)
   mute.set_icon_name(('audio-volume-' if kind=='sink' else 'microphone-sensitivity-')+('muted' if node['mute'] else 'high')+'-symbolic')
   row.set_subtitle('Muted' if node['mute'] else f'{level}%')
  return sync
 def select(self,row,*_):
  if self.updating:return
  self.stop()
  i=row.get_selected()
  if i==3:sp.Popen(['gnome-control-center','sound'])
  else:
   try:mode.select(i)
   except (sp.SubprocessError, RuntimeError):self.toast('Could not select the output')
  self.refresh()
 def stop(self):
  if self.test and self.test.poll() is None:self.test.terminate()
  self.test=None
  self.play.set_label('Test…')
 def toggle(self,*_):
  if self.test:self.stop();return
  self.test=sp.Popen(['pw-play','--target='+self.target,str(root/'Xbox-7.1-Test.wav')])
  self.play.set_label('Stop')
 def check(self):
  self.apply.set_sensitive(bool(self.port) and not self.busy and self.channel.get_selected()<len(channels) and channels[self.channel.get_selected()]!=self.last)
 def change(self,*_):
  c=channels[self.channel.get_selected()]
  result=sp.run(['bash',str(root/'channel.sh'),str(c),'--check'],capture_output=True)
  if result.returncode:self.toast('Driver needs rebuilding for this kernel');return
  self.stop()
  self.busy=sp.Popen(['gnome-terminal','--wait','--','bash',str(root/'radio.sh'),str(c)])
  self.check()
 def refresh(self):
  self.updating=True
  try:
   self.port=next(Path('/sys/bus/usb/drivers/xone-dongle').glob('*:*'),None)
   c=int(read('/sys/module/xone_dongle/parameters/channel','0'))
   if self.busy and self.busy.poll() is not None:self.busy=None
   if self.last!=c and not self.busy:
    self.last=c
    self.channel.set_selected(channels.index(c) if c in channels else 0)
   self.channel.set_sensitive(bool(self.port) and not self.busy)
   self.check()
   state='Automatic' if not c else f'Initial channel {c}'
   self.status.set_subtitle(f'USB {self.port.name.split(":")[0]}  ·  {state}' if self.port else 'Disconnected')
   sinks={s['name']:s for s in json.loads(pactl('-f','json','list','sinks'))}
   source=next((s for s in json.loads(pactl('-f','json','list','sources')) if s['name'].startswith('alsa_input.') and 'XBOX_ACC' in s['name']),None)
   default=pactl('get-default-sink')
   self.mode.set_selected(targets.index(default) if default in targets else 3)
   connected=any(t in sinks for t in targets)
   self.mode.set_sensitive(connected)
   self.target=default if connected and default in targets else None
   battery=next((read(p/'capacity_level') for p in Path('/sys/class/power_supply').glob('gip*') if 'Headset' in read(p/'model_name')),'')
   self.device.set_subtitle(('Connected'+('  ·  Battery '+battery.lower() if battery else '')) if connected else 'Disconnected')
   self.vol(sinks.get(self.target));self.mic(source)
   self.play.set_sensitive(bool(self.target))
   if self.test and (self.test.poll() is not None or not self.target):self.stop()
  except (sp.SubprocessError,ValueError):
   self.device.set_subtitle('Waiting for PipeWire')
  finally:self.updating=False
  return True
def activate(app):
 win=app.get_active_window() or Panel(app)
 if '--check' in sys.argv:
  print(win.device.get_subtitle(),win.target,win.status.get_subtitle(),flush=True)
  app.quit()
 else:win.present()
app=Adw.Application(application_id='local.XboxWireless')
app.connect('activate',activate)
app.run([])
