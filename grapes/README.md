# How many grapes can a drone lift?

One short, drawn with the [round 21 kit](../round21_kit). 47 grapes weigh about as much as the whole drone, so how many fit until it can't take off, and is that still fine in wind?

Every flight is a real ArduCopter 4.7.3 SITL run on my own 249 g quad with a bowl on top, and the numbers on screen come from its log.

| Load | No wind | 36 km/h wind for 20 s |
|---|---|---|
| 35 grapes | flies | stays put (0.1 m) |
| 47 grapes (240 g with the bowl) | flies, 2.8 times the hover power | slides 17 m |
| 55 grapes | reaches 2 m in 6 s | |
| 56 grapes | tops out at 0.6 m and comes back down, 4 runs out of 4. At full throttle it just keeps hopping like that | |

## Why it stops at 56

The motors lift 549 g in total. That number comes from a DJI Mini 2 owner who got about 300 g off the ground. An older Mavic Mini gave up at 249 g, so this isn't the answer for every small drone.

In the wind there's an earlier limit. The drone has to lean to hold its place, and a leaning drone needs more thrust to stay up. ArduCopter keeps the lean at 10 degrees when the motors are close to their limit, and with 47 grapes that isn't enough to fight 36 km/h.

## What's in here

- `flights/fly_grapes.py` starts SITL and flies a list of loads. `flights/lib/grape.py` is the drone. It also needs the files in [round22/lib](../round22/lib)
- `data/` the three flight logs used (100 Hz) and `pile.npz`, where every grape is
- `shorts/pile.py` drops the 56 grapes one by one into the bowl, so the counter is the number of grapes you can see
- `shorts/gk.py` drone, bowl, grapes, bear, scales, crate, vineyard. `shorts/grapes.py` the shots and captions
- `shorts/grape_song.py` the song and the sounds, `sound/` what it's made with

## Run it

```
cp -r ../round21_kit ~/kg && cp shorts/*.py ~/kg && cp -r data ~/kg && cd ~/kg
bash setup.sh && . ./env.sh
$PY -c "import cv2; cv2.imwrite('tex/clouds_soft.png',cv2.GaussianBlur(cv2.imread('tex/clouds_golden.png',-1),(0,0),5.5))"   # softer sky
export SOUND_KIT=$OLDPWD/sound
$PY grapes.py still 1.2,14.5
$PY grapes.py make && $PY grapes.py finish
```

About 9 hours on 4 CPU cores, it draws in 1080x1920 and averages neighbouring frames so nothing flickers. `make ask hook` draws only those shots, so two machines can share it.

## What's staged

- The climb with 55 is shown at 1.8 times the real speed, with 56 at 3 times (half real speed once it's back on the grass), the wind at 1.55 and the drone flying off at 3. The take-off with 47 is real speed. The one in the first second is the 56 grape drone at 0.85 times real speed, with some extra shaking drawn in.
- The 35 and 47 grape drones flew one at a time, and are drawn next to each other with their grape count over them.
- The bear, the leaves and dropping the grapes in by hand. In the simulation the load is just weight.
- The percentages on the power bar are from the log, compared to the most power the motors took in it.

Sounds: recordings are CC0 (Kenney, sonic-pi-samples), the rest is made in code.

Simulation only. No grapes were harmed.
