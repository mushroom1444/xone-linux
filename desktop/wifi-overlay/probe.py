import gi,time,sys
gi.require_version('Atspi','2.0')
from gi.repository import Atspi
Atspi.init()
def walk(a,n=0):
 name=a.get_name()
 if name or a.get_role_name()=='application':
  print(' '*n,a.get_role_name(),name,flush=True)
 for i in range(a.get_child_count()):
  c=a.get_child_at_index(i)
  if c:walk(c,n+1)
d=Atspi.get_desktop(0)
for i in range(d.get_child_count()):
 a=d.get_child_at_index(i)
 print('app',a.get_name())
 if 'control-center' in a.get_name().lower() or 'settings' in a.get_name().lower():walk(a)
def find(a,name,role):
 if a.get_role_name()==role and a.get_name()==name:return a
 for i in range(a.get_child_count()):
  c=a.get_child_at_index(i)
  if c:
   result=find(c,name,role)
   if result:return result
def click(name,role):
 widget=find(app,name,role)
 if widget is None:raise ValueError(name)
 print('Action',name,widget.get_n_actions(),widget.do_action(0),flush=True)
 time.sleep(.65)
app=next(d.get_child_at_index(i) for i in range(d.get_child_count()) if d.get_child_at_index(i).get_name()=='gnome-control-center')
click(next(line.strip().split('toggle button ',1)[1] for line in open('probe-log') if 'toggle button ' in line and ('GHz' in line or 'Automatic' in line)),'toggle button')
click('36 · 5 GHz','link')
click('Pair New Device…','link')
