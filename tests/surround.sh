#!/bin/bash
# Test both profiles in a private PipeWire server without hardware access.
set -euo pipefail
src=$(cd "$(dirname "$0")/.." && pwd)
d=$(mktemp -d)
trap 'rm -rf -- "$d"' EXIT
export HOME=$d XDG_RUNTIME_DIR=$d PIPEWIRE_RUNTIME_DIR=$d
export XDG_CONFIG_HOME=$d/testconfig XDG_STATE_HOME=$d/state XDG_DATA_HOME=$d/data
unset PIPEWIRE_REMOTE
bash "$src/desktop/prepare.sh" "$d"
cd "$d"
dbus-run-session -- bash -eu <<'SESSION'
trap 'kill $(jobs -pr) 2>/dev/null || true' EXIT
pipewire >pw.log 2>&1 &
sleep .4
wireplumber -p policy >wp.log 2>&1 &
sleep .6
pw-cli create-node adapter '{ factory.name=support.null-audio-sink node.name=testout media.class=Audio/Sink audio.position=[ FL FR ] object.linger=true }'
for mode in 51 71; do
    sed 's/target.object = .*/target.object = "testout"/' "xbox$mode.conf" > "test$mode.conf"
    pipewire -c "$PWD/test$mode.conf" &
    sleep .5
    python3 - "$mode" <<'PY'
import numpy as np, sys
m = int(sys.argv[1][0]) + 1
x = np.zeros((96000, m), 'f')
for c in range(m):
    x[9600+2400*c, c] = .1
# Overloaded sustained center tone, then a soft tone to check gain recovery.
t = np.arange(24000) / 48000
x[33600:57600, 2] = 2.8 * np.sin(2*np.pi*1000*t)
x[60000:72000, 2] = .1 * np.sin(2*np.pi*1000*t[:12000])
x[76800:86800] = np.random.default_rng(42).choice([-1., 1.], (10000, m))
x.tofile('test.raw')
PY
    pw-record -P '{ stream.capture.sink = true }' --target=testout --rate=48000 --channels=2 --format=f32 --raw - > out.raw &
    rec=$!
    sleep .3
    map=FL,FR,FC,LFE,RL,RR
    if [[ $mode == 71 ]]; then map=$map,SL,SR; fi
    timeout 6 pw-play --target="xbox$mode" --channel-map="$map" --channels=$((mode/10+1)) --rate=48000 --format=f32 --raw - < test.raw
    sleep .2
    kill "$rec"
    wait "$rec" || true
    python3 - "$mode" <<'PY'
import numpy as np, sys, wave
with wave.open('.config/pipewire/xbox71.wav') as f:
    h = np.frombuffer(f.readframes(160), '<i2').reshape(-1, 14) / 32768
y = np.fromfile('out.raw', 'f').reshape(-1, 2)
i = np.flatnonzero(abs(y[:, 0]) > .001)[0]
m = int(sys.argv[1][0]) + 1
left = [0,8,6,6,4,12,2,10][:m]
right = [1,7,13,13,5,11,3,9][:m]
ref = np.stack([h[:,left], h[:,right]], axis=-1)
# A common time origin cancels in the ear ratio. Include the EQ tail.
impulses = np.stack([y[i-64+2400*c:i+1984+2400*c] for c in range(m)],axis=1)
transfer = np.fft.rfft(impulses,axis=0) / (.1*np.fft.rfft(ref,2048,axis=0))
freq = np.fft.rfftfreq(2048,1/48000)
bands = (freq>=60)&(freq<=16000)
ratio = transfer[bands,:,0]/transfer[bands,:,1]
eq = 20*np.log10(abs(transfer[:,0,0]))-6
def at(hz):
    return eq[np.argmin(abs(freq-hz))]
peak = 20*np.log10(abs(y).max(axis=0))
tone = y[i+30000:i+39600,0]
power = abs(np.fft.rfft(tone.astype(float)))**2
distortion = 100*np.sqrt(max(0,np.delete(power,200).sum()/power[200]))
recovery = np.max(abs(y[i+54000:i+59000,0]))
print(sys.argv[1], 'EQ dB', [round(float(at(f)),2) for f in (70,480,1000,3000,15000)],
      'peak',peak,'tone peak',abs(tone).max(),'tone THD+N %',distortion,'recovery',recovery,
      'max ear ratio deviation',abs(ratio-1).max(),flush=True)
np.testing.assert_allclose(peak, -1, atol=.03)
assert abs(ratio-1).max()<.003
assert 3.8 < at(70) < 5 and -1.6 < at(480) < -.7
assert abs(at(3000))<.2 and -2 < at(15000)<-.8
np.testing.assert_allclose(20*np.log10(abs(tone).max()), -1, atol=.05)
assert distortion < .5
expected=.1*abs(np.fft.rfft(h[:,6],48000)[1000])*10**((6+at(1000))/20)
assert abs(recovery/expected-1)<.01
PY
done
SESSION
