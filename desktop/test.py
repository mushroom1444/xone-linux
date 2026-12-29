import numpy as np, wave,subprocess,tempfile
R=48000
rng=np.random.default_rng(42)
y=np.zeros((R*42,8),'f')
def time(s):return np.arange(round(s*R))/R
def put(t,c,x):
 i=round(t*R);y[i:i+len(x),c]+=x
def say(t,c,words):
 with tempfile.NamedTemporaryFile(suffix='.wav') as f:
  subprocess.run(['espeak-ng','-v','en-us','-s','155','-w',f.name,words],check=True)
  with wave.open(f.name) as w:
   x=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float)
   x=np.interp(time(len(x)/w.getframerate())*w.getframerate(),np.arange(len(x)),x)
   put(t,c,.32*x/max(abs(x)))
def noise(t,low,high):
 f=np.fft.rfftfreq(len(t),1/R)
 a=np.fft.rfft(rng.normal(size=len(t)))
 x=np.fft.irfft(a*((f>low)&(f<high)),n=len(t))
 return x/np.std(x)
ring=[2,1,7,5,4,6,0,2]
for j,(c,name) in enumerate(zip(ring,['Front center','Front right','Side right','Rear right','Rear left','Side left','Front left'])):
 say(.5+2*j,c,name)
 t=time(.24);put(1.93+2*j,c,.04*noise(t,400,8500)*np.sin(np.pi*t/.24)**2)
say(14.5,2,'Subwoofer. Bass sweep.')
t=time(3);put(17,3,.18*np.sin(2*np.pi*(100*t-10*t*t))*np.sin(np.pi*t/3)**.5)
say(20.5,2,'Two clockwise circles.')
t=time(9);u=(t/4.5)%1
v=np.interp(u*360,[0,30,90,135,225,270,330,360],np.arange(8))
x=noise(t,250,7500)*(.035+.012*np.sin(2*np.pi*t*5))*np.minimum(1,np.minimum(t,9-t)*5)
for j,c in enumerate(ring):put(23,c,x*np.cos(np.minimum(abs(v-j),1)*np.pi/2))
say(32.4,2,'Footsteps from behind, past your left shoulder.')
for j in range(10):
 t=time(.41)
 x=.15*np.sin(2*np.pi*(132*t-100*t*t))*np.exp(-27*t)+.06*noise(t,100,900)*np.exp(-22*t)+.027*noise(t,900,7400)*(np.exp(-37*t)+.65*np.exp(-30*abs(t-.105)))
 x*=np.minimum(1,t*900)*(.65+.35*np.sin(np.pi*j/9))
 v=3.5+j*3.5/9
 for k,c in enumerate(ring):
  if abs(v-k)<1:put(36+.5*j,c,x*np.cos((v-k)*np.pi/2))
assert max(np.max(abs(y),axis=0))<.6
subprocess.run(['ffmpeg','-loglevel','error','-y','-f','f32le','-ar','48000','-ac','8','-channel_layout','7.1','-i','-','-c:a','pcm_s16le','Xbox-7.1-Test.wav'],input=y.tobytes(),check=True)
