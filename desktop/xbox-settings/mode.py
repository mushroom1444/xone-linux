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
 target=targets[i]
 if target not in available():
  pactl('set-card-profile',card,'output:'+profile+'+input:mono-fallback')
  for _ in range(40):
   if target in available():break
   time.sleep(.075)
  else:
   pactl('set-card-profile',card,'output:stereo-fallback+input:mono-fallback')
   raise RuntimeError('Surround unavailable. Restoring stereo.')
 pactl('set-default-sink',target)
if __name__=='__main__':
 if sys.argv[1] not in ('0','1','2'):sys.exit(2)
 select(int(sys.argv[1]))
