# Where does a drone land if its home is a moving boat?

One short with five different openings, drawn with the [round 21 kit](../round21_kit). A drone takes off from a boat and follows it. The battery gets low, so it goes home by itself. Home is the spot where it took off, and the boat left that spot a while ago.

Every flight is a real ArduCopter 4.7.3 SITL run: take off, follow the boat at 25 km/h (Follow mode), low battery at 20%, return to launch.

| What the boat does | Lands this far from the boat | Where |
|---|---|---|
| Keeps sailing, everything as it comes (the one in the video) | 862 m | in the sea, 2 cm from the take-off spot |
| Keeps sailing and sends its own position as the new home, once a second | 317 m | in the sea |
| Same, and stops when the drone turns for home | 32 m | in the sea |
| Same, but it had already stopped | 0 m | on the deck |

## Why

"Home" is saved once, when you arm. It's a place on the map, not the thing you took off from.

Moving home along with the boat isn't enough either. The drone picks its landing spot the moment it turns for home and sticks to it, so anything the boat does after that is a miss. At 25 km/h it needs about 32 m just to stop.

It's one flight for each case, with light wind.

## What's in here

- `flights/fly_boat.py` starts SITL and flies one case: `stock`, `moving`, `stops` or `waits`. `flights/lib/boat.py` is the boat, the deck and the water. `flights/results/` what came out
- To fly it again: ArduPilot 4.7.3 built for SITL, then `cd flights && PYTHONPATH=../../round21_kit/lib10 python fly_boat.py stock 0 stock`
- `data/` the four tracks, made by `flights/export.py`
- `shorts/boatfilm.py` puts everything in its place, `shorts/boat_shots.py` the shots and captions, `shorts/icesea.py` the sea, its foam and the ice, `shorts/rose.py` the boat, `shorts/under.py` the shot under water
- `shorts/lace.py` makes the foam and ripple pictures the sea uses, run it once
- `shorts/boat_song.py` the song and the sounds, one version for each opening, `sound/` what it's made with

## Run it

```
cp -r ../round21_kit ~/boat && cp shorts/* ~/boat && cp -r data sound ~/boat && cd ~/boat
bash setup.sh && . ./env.sh
$PY lace.py
$PY boatfilm.py still 1.2,27
$PY boatfilm.py make --keep           # every shot, can be stopped and started again
$PY versions.py ABCDE
BOAT_V=A $PY sound/kit.py make boat_song.py out/boat/vA out/boat/vA/silent.mp4   # then B to E
```

900 frames in 1080x1920, about 8 hours on 4 CPU cores. The part after the opening is the same in every version and is drawn once.

## My own physics, and what's staged

- Hitting the water, floating and sinking, motors dying in it, and the boat are my own simple models in `flights/lib/boat.py`, not part of ArduPilot's simulator.
- The battery starts at 24% so the flight stays short.
- The icy sea, the waves, the splash and the underwater shot are for the picture. The waves don't push the drone.
- The way back takes 77 seconds, the video shows a few of them.

Simulation only.
