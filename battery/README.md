# Double the battery, does the drone fly twice as long?

One short with five different openings, drawn with the [round 21 kit](../round21_kit). Five copies of the same small drone, with 1 to 5 of the same battery on top, race on a roof from sunset to night. The last one flying wins.

Every flight is a real ArduCopter 4.7.3 SITL run: take off, hold 1.5 m, come down when the battery is done.

| Batteries | Mass | Minutes | How it ends | Charge left |
|---|---|---|---|---|
| 1 | 248 g | 32.6 | empty | 1% |
| 2 | 329 g | 47.6 | empty | 1% |
| 3 | 409 g | 53.8 | sinks | 2% |
| 4 | 490 g | 48.2 | sinks | 18% |
| 5 | 570 g | 20.9 | sinks | 67% |
| 6 | 651 g | | never leaves the ground | |

## Why

Hovering power grows faster than weight (weight to the power 1.5), so every extra battery gives less than the one before. Two batteries give 46% more time, not 100%.

From 3 up something else ends the flight. The voltage drops as a battery empties, and with it the most the motors can lift. A heavy drone gets to the point where the motors can't hold it any more while there's still charge left.

## Where the numbers come from

- The drone and the battery are a DJI Mini 3's published numbers: 248 g with an 80.5 g, 18.1 Wh battery, 33 minutes of hovering. The model is set so one battery gives that.
- Check: DJI's bigger battery (121 g, 28.4 Wh) should give 44 minutes. The simulator gives 43.5.
- The most it can lift, 549 g, is what an owner of a Mini 2 measured by loading it until it couldn't hover, on one battery. Five batteries share the current, so their voltage drops less and 570 g gets off the ground.

How sure is it? With 10 other guesses for the motors, each set to 33 and 44 minutes again, 2 batteries stays at 48 minutes, and 3 stays the best or within about a minute of it. 4 batteries goes from 33 to 56 minutes and 5 from 8 to 48, those two hang on how strong the motors are.

## What's in here

- `flights/fly_batt.py` starts SITL and flies one drone. `flights/lib/batt.py` is the drone, its motors and its battery. `flights/results/` what came out
- To fly it again: ArduPilot 4.7.3 built for SITL, then `cd flights && PYTHONPATH=../../round21_kit/lib10 python fly_batt.py b2 0 2 P0=9.045 Ph=67.195 Vr=7.358`
- `data/` the five tracks used in the video, made by `flights/export.py`
- `shorts/bk.py` the roof, the city and the sky. `shorts/gk.py` the drone and the bear. `shorts/battery.py` the shots and captions
- `shorts/battery_song.py` the song and the sounds, `sound/` what it's made with

## Run it

```
cp -r ../round21_kit ~/battery && cp shorts/* ~/battery && cp -r data sound ~/battery && cd ~/battery
bash setup.sh && . ./env.sh
VER=A $PY battery.py still 2,18.8
bash make_all.sh                      # every shot of all five versions, can be stopped and started again
VER=A $PY battery.py finish           # A to E
```

About 8 hours on 4 CPU cores. The part after the opening is the same in every version and is drawn once.

## What's staged

- The roof, the city, the bear, the stools and the look of the batteries.
- An hour is squeezed into 15 seconds. The hover in the middle of a flight is smoothed a little, the way down is the real one.

Sounds: recordings are CC0 (Kenney, sonic-pi-samples), the rest is made in code.

Simulation only.
