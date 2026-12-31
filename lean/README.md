# How far must a drone lean to beat a train?

One short in five versions, drawn with the [round 21 kit](../round21_kit). A drone hangs over a railway bridge with a train coming up behind it. Same drone, same head start, same train, and the only thing that changes is how far it tips over.

Every flight is a real ArduCopter 4.7.3 SITL run. The drone weighs 1.5 kg and can push 4.6 times its own weight. It hangs 2.2 m over the rails, the train does 100 km/h, and the drone tips when the nose is 30 m behind it.

| Lean | What happens |
|---|---|
| 10° | hit after 1.0 s, doing 6 km/h |
| 45° | hit after 1.1 s, doing 33 km/h |
| 60° | hit after 1.3 s, doing 62 km/h |
| 65° | gets away, 55 cm at the closest, 1.8 s after it tips. 155 km/h after 125 m and still speeding up |
| 70° | gets away with 5.0 m |
| 75° | gets away with 8.5 m |
| 80°, 85° | sinks onto the track, the train catches it |
| 90° | on the track after 1.1 s, hit at 1.2 s |

The video uses 10, 45, 65 and 90.

## Why

A drone has no gas pedal. Its propellers only push one way, up through the top of the drone, so to go forward it has to tip over and let some of that push point ahead.

The part that points up still has to carry the weight. At 65° this drone needs 2.4 times its weight in thrust just to stay level, which it has. At 80° it would need 5.8 times and it only has 4.6, so it sinks, and at 90° nothing holds it up at all.

65° is the least that got away here, not the best angle: 75° was quicker. Another drone or another head start gives another number. With 32 m in place of 30, 65° clears the train by 2.6 m and 55° still gets hit.

## What's in here

- `flights/fly_lean.py` starts SITL and flies one angle, `flights/exp_lean.py` turns the log into a track. They need `lib/` and `lib10/` from [round 22](../round22)
- `data/` the four flights used in the video, 100 frames a second
- `shorts/lean.py` the shots, captions and the five openings. `shorts/bridge.py` the bridge and the valley, `shorts/trainkit.py` the train
- `shorts/lean_song.py` the song, `sound/` what it's made with, `shorts/pulse.py` checks that the beat never breaks, `shorts/leancover.py` puts the words on the covers (`shorts/covc.py` does the one with the four numbers)

## Run it

```
cp -r ../round21_kit ~/lean && cp ../round22/kit_changes/*.py ~/lean/r21/
cp ../round22/shorts/r22lib.py shorts/*.py ~/lean && cp -r data sound ~/lean && cd ~/lean
bash setup.sh && . ./env.sh
V=A $PY lean.py make && V=A $PY lean.py finish
```

`V` is the version, A to E. Only the first 3 seconds differ, so for the others copy parts 02 to 09 from `out/lean_A/parts` first. About 5 hours for all five on 4 CPU cores.

To fly it again, build ArduCopter 4.7.3 for SITL, set `ARDUPILOT_DIR` and run this in a copy of round 22:

```
cp ../lean/flights/*.py flights/
python flights/fly_lean.py l65 0 65
mkdir -p data && python flights/exp_lean.py data l65:lean_65
```

## What's staged

The bridge, the train and the valley are drawn. Slow motion is used in most shots. In version C the four drones side by side are four separate flights put in one picture. The simulated propellers don't break: when the train touches the drone the motors stop, and the sparks and bits are drawn on top.

Sounds: recordings are CC0 (Kenney, sonic-pi-samples, VSCO 2), the rest is made in code.

Simulation only. Stay away from real tracks.
