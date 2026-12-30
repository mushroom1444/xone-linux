from limiter import add_limiter
import numpy as np,wave
from pathlib import Path
b=Path('/usr/share/openal/hrtf/Default HRTF.mhr').read_bytes()
assert b[:15]==b'MinPHR03'+bytes([128,187,0,0,0,64,1]) and len(b)==37+828*193
# Horizontal plane, left ear. Mirror across the median plane for right ear.
def response(angle):
 i=sum(b[18:27])+(angle//5)%72
 delay=b[37+828*192+i]/4
 a=37+192*i
 samples=np.array([int.from_bytes(b[j:j+3],'little',signed=True)/8388608 for j in range(a,a+192,3)])
 t=np.arange(-16,17)
 h=np.sinc(t-delay%1)*np.hanning(33)
 out=np.zeros(160)
 d=int(delay)
 out[d:d+96]=np.convolve(samples,h/h.sum())
 print(angle,delay,round(np.linalg.norm(out),3))
 return out
r=np.array([response(a) for a in [-30,30,-90,90,-135,135,0]])
for i in [0,2,4]: assert np.argmax(abs(r[i])) < np.argmax(abs(r[i+1]))
r=np.vstack([r,r]).T
with wave.open('xbox71.wav','wb') as w:
 w.setparams((14,2,48000,0,'NONE','NONE'))
 w.writeframes(np.rint(r*0.52*32767).clip(-32768,32767).astype('<i2').tobytes())
base=Path('/usr/share/pipewire/filter-chain.conf').read_text()
cfg=Path('/usr/share/pipewire/filter-chain/sink-virtual-surround-7.1-hesuvi.conf').read_text()
cfg=cfg[cfg.index('    { name = libpipewire-module-filter-chain'):cfg.rindex(']')]
cfg=add_limiter(cfg)
cfg=cfg.replace('flags = [ nofail ]','').replace('Virtual Surround Sink','Xbox Headset Virtual 7.1').replace('hrir_hesuvi/hrir.wav',str(Path.home()/'.config/pipewire/xbox71.wav')).replace('effect_input.virtual-surround-7.1-hesuvi','xbox71').replace('effect_output.virtual-surround-7.1-hesuvi','xbox71.output').replace('node.passive   = true','''node.passive = true
                target.object = "alsa_output.usb-MediaTek_Inc._XBOX_ACC_000000000-00.stereo-fallback"
                node.dont-fallback = true
                stream.dont-remix = true''')
Path('xbox71.conf').write_text(base[:base.rindex(']')]+cfg+base[base.rindex(']'):])
import re
cfg=Path('xbox71.conf').read_text().replace('node.dont-fallback = true','node.dont-fallback = true\n                node.linger = true')
Path('xbox71.conf').write_text(cfg)
cfg=cfg.replace(', "copySL:In", "copySR:In"','')
cfg=re.sub(r'^.*(?:copy|conv)(?:SL|SR).*\n','',cfg,flags=re.M)
cfg=cfg.replace(' RL RR SL SR',' RL RR').replace('channels = 8','channels = 6').replace('xbox71"','xbox51"').replace('xbox71.output','xbox51.output').replace('Virtual 7.1','Virtual 5.1')
Path('xbox51.conf').write_text(cfg)
