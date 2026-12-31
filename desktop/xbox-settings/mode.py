"""Select an Xbox playback profile while keeping the microphone available."""
import subprocess as sp
import time
import sys
from pathlib import Path
card='alsa_card.usb-MediaTek_Inc._XBOX_ACC_000000000-00'
stereo='alsa_output.'+card.split('.',1)[1]+'.stereo-fallback'
targets=[stereo,'xbox51','xbox71']
def pactl(*args):
 return sp.check_output(['pactl',*args],text=True,timeout=3).strip()
def available():
 return set(row.split()[1] for row in pactl('list','short','sinks').splitlines())
def select(i):
 profile=['stereo-fallback','xbox51','xbox71'][i]
 sinks=available()
 usb_targets=['alsa_output.xboxusb.stereo-fallback','xbox51usb','xbox71usb']
 usb='alsa_card.xboxusb' in pactl('list','short','cards').split() and (
     not sinks.intersection(targets) or pactl('get-default-sink') in usb_targets)
 device='alsa_card.xboxusb' if usb else card
 target=(usb_targets if usb else targets)[i]
 if target not in available():
  pactl('set-card-profile',device,'output:'+profile+'+input:mono-fallback')
  for _ in range(40):
   if target in available():break
   time.sleep(.075)
  else:
   pactl('set-card-profile',device,'output:stereo-fallback+input:mono-fallback')
   raise RuntimeError('Surround unavailable. Restoring stereo.')
 pactl('set-default-sink',target)
if __name__=='__main__':
 if sys.argv[1] not in ('0','1','2'):sys.exit(2)
 select(int(sys.argv[1]))
