# Round 22: four multicopter shorts

A battery with no strap, a drone racing a train through a tunnel, 100 tennis balls against one drone, and 45 drones where I switch off the top one.

Every flight is a real ArduPilot 4.7.3 SITL run, and the numbers on screen come from its log. The drone meets something in each short (a train, a sliding battery, balls, other drones), so the vehicle isn't SITL's own model. `lib/phys.py` is a small rigid body quad connected through ArduPilot's JSON interface, `lib/r22.py` adds the train, the battery and the balls, and `lib/swarm.py` runs many drones in one world so that they can hit each other. Every drone in that world has its own ArduCopter.

This is the first round drawn with [round21_kit](../round21_kit), which renders the logs in Blender.

| # | Short | How it's flown | Short script | Flight |
|---|---|---|---|---|
| 1 | I forgot one strap | GUIDED velocity targets, faster and faster, then hard stops. The battery only has friction holding it | `shorts/strap.py` | `flights/fly_strap.py` |
| 2 | Can a drone outrun a train? | GUIDED, three runs: 10 m/s and 30 degrees of lean, no speed limit and 30 degrees, no speed limit and 65 degrees | `shorts/train.py` | `flights/fly_train.py` |
| 3 | Can a drone dodge 100 tennis balls? | 60 times a second a planner tries some 90 pushes against every ball in the air and sends the best as attitude and thrust targets in GUIDED | `shorts/balls.py` | `flights/fly_balls.py` |
| 4 | I turned off 1 of 45 drones | 45 ArduCopters hold a position target each in a pyramid, and the top one gets a forced disarm | `shorts/domino.py` | `flights/fly_domino.py` |

Credit: ArduPilot developers.

## What's in here

- `flights/` starts SITL, flies and leaves `runs/<tag>/`. How to call each script is in its first lines
- `lib/` the physics, `lib10/` the SITL helpers from round 10
- `data/` the exported tracks, so you can render without flying anything
- `shorts/` one file per short: shots, cameras, captions and sound, all driven by the track. `r22lib.py` and `bl.py` are helpers
- `kit_changes/` two files of the kit I changed for this round (arm and battery colours, less dust on the carbon)
- `tools/exp22.py` turns a run into a track

## Render

Set up a copy of [round21_kit](../round21_kit) first, its README says how. Then, from that copy:

```
cp ../round22/shorts/*.py . && mkdir -p data && cp ../round22/data/*.json data/
cp ../round22/kit_changes/*.py r21/
. ./env.sh
export R21_OLD=1                  # how these were drawn. Without it: sharper and steady, but many times slower
$PY strap.py still 1.2,6.0        # two pictures
$PY strap.py render               # every frame, slow, carries on where it stopped
$PY strap.py finish               # out/strap/strap.mp4
```

## Fly again

You need ArduPilot 4.7.3 built for SITL (`ARDUPILOT_DIR`) and Python with `numpy numba pymavlink`. These are the runs I used:

```
python flights/fly_train.py tr_a 0 10 30 60 200
python flights/fly_train.py tr_b 0 40 30 60 300
python flights/fly_train.py tr_c 0 45 65 17 52
python flights/fly_strap.py st_b 0 0 2.0
python flights/fly_balls.py bb_5 0 5 .5 5 14
python flights/fly_balls.py bb_20 0 20 1.5 2 14
python flights/fly_balls.py bb_100 0 100 7 1 15 1 1
TW=6 python flights/fly_domino.py do_p3 0 9 2.2 1.6 0 10
TW=6 python flights/fly_domino.py do_p2 0 9 1.15 1.2 0 10
TW=6 python flights/fly_domino.py do_p1 0 9 .95 1.2 0 10
```

## What I learned

- **Train:** taking the speed limit off wasn't enough. At 30 degrees of lean the drone tops out at 75 km/h. At 65 degrees it leaves the tunnel at 135 and is still speeding up.
- **Strap:** losing the battery off the top doesn't bring the drone down. It hangs on its wires and ArduCopter corrects for the pull. The plug working loose is what ends the flight.
- **Dominoes:** a flat wall of 40 didn't work, the top drone only took down its own column or two. In a pyramid every drone falls between two others. At 1.15 m between columns 11 end up on the ground, at 0.95 m it's 36. Under 0.8 m they already wobble into each other with nobody switched off.

## What's staged

- **Strap:** the grip of the plug and the friction under the battery are my own numbers. The battery's path is from the log, its tumbling is drawn. On the last shot on the grass it was moved next to the drone, in the log it lies about 5 m away.
- **Train:** the drone is already flying when each run starts. The train keeps a steady 100 km/h and pushes no air ahead of it. The last shot of it coming out of the tunnel is a drawing.
- **Tennis balls:** the drone knows where every ball is, a real one would need cameras. The first 0.3 seconds of each path is bent so the ball comes out of a machine. The ball that ends up in the camera is drawn.
- **Dominoes:** any touch breaks a propeller blade. The drones have a thrust to weight ratio of 6, because of the air coming down from the ones above. The lights are drawn. "Down" counts the one I switched off.
- **All of them:** some parts are in slow motion.

Simulation only. No real drone has done any of this.
