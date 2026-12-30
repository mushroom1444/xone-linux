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
x = np.zeros((48000, m), 'f')
x[12000, 0] = .1
x[24000:34000] = np.random.default_rng(42).choice([-1., 1.], (10000, m))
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
norm = lambda a: np.linalg.norm(a, axis=0)
gain = 20 * np.log10(norm(y[i-80:i+200]) / norm(h[:, :2] * .1))
peak = 20 * np.log10(abs(y).max(axis=0))
print(sys.argv[1], 'gain dB', gain, 'peak dBFS', peak)
np.testing.assert_allclose(gain, 6, atol=.01)
np.testing.assert_allclose(peak, -1, atol=.01)
PY
done
SESSION
