# How close can a drone get to a jumbo jet?

One short in five versions, drawn with the [round 21 kit](../round21_kit). The same drone tries to hold its spot behind a jumbo jet at take off power, closer every round, and the number on screen is how many of 100 flights lived.

Every flight is a stock ArduCopter 4.7.3 SITL run. ArduPilot has no jumbo jet, so the jet's wind is mine, from published thrust numbers and jet formulas.

| Distance | Lived, of 100 |
|---|---|
| 300 m | 100 |
| 200 m | 89 |
| 175 m | 51 |
| 150 m | 5 |
| 50 m | 1 (0 when the same 100 were flown again) |

All eleven distances, the rules, where every number comes from, how the wind compares with published ones and what isn't in it: [flights/README.md](flights/README.md).

## What's in here

- `flights/` one flight (`fly.cpp`: drone, jet, gusts, fence, link to ArduPilot), the batch runner, the rules written before the first counted flight, every result and the six tracks in the video
- `shorts/jb.py` the runway, jet and fence, `shorts/craftj.py` and `shorts/bk.py` the models, `shorts/shots.py` the shots and captions, `shorts/hud.py` the writing and the hot air, `shorts/versions.py` the five versions, `shorts/cover.py` the covers
- `shorts/jet_song.py` the song and the sounds, `sound/` is what they are made with. The recorded drums, bass and hits are CC0, the rest is made in code, see [sound/CREDITS.md](sound/CREDITS.md)

## Run it

Flights: build ArduCopter 4.7.3 for SITL, then

```
cd flights
g++ -O2 -std=c++17 fly.cpp -o fly
export SITL=~/ardupilot/build/sitl/bin/arducopter
python3 batch.py counted.jsonl 100 500000 300 250 225 200 175 150 125 100 75 50 25
```

Drawing: set up the round 21 kit in `~/k21` and load its `env.sh`, then

```
$PY shorts/jb.py make --keep
$PY shorts/versions.py split
$PY shorts/versions.py
for v in A B C D E; do OPENING=$v $PY sound/kit.py make shorts/jet_song.py song/$v ~/k21/out/jb/v$v/silent.mp4; done
```

## Staged

The beach, the fence, the bear, the streaks in the air and the shimmer. What the drone does after it hits the fence is drawn. The jet has no airline on it.

Credit: ArduCopter and its simulator by the ArduPilot developers.
