# I let 100 random drones evolve

One short in five versions, drawn with the [round 21 kit](../round21_kit). It follows the 100 random motor layouts in [round 16](../round16): this time the best ones get copied, with small mistakes, for 30 rounds.

Every flight is a stock ArduCopter 4.7.3 SITL run. ArduCopter flies, a small physics program (`flights/fly.cpp`) works out where any set of motors would push the drone.

## The rules

Written down before the first run ([RULES.md](flights/RULES.md)) and not changed after.

- 100 drones with 3 to 8 motors in random places
- Best = furthest down the field 5 seconds after full stick forward. Nothing else counts
- The best 10 stay. Each gets 9 copies where every motor moves about 2 cm, and now and then a motor is added, lost or turned around
- 30 rounds, so 3,100 flights with the first hundred

## What came out

| | Distance in 5 s |
|---|---|
| Best of the first 100 | 181 m |
| Best of round 30 | 209 m in its own flight, 205.0 m on average over 20 flights |
| Ordinary X quad, 11 cm arms | 208.6 m on average over the same 20 flights |

- First hundred: 62 finished, 9 crashed, 29 never took off
- From round 9 on, all 100 come from one drone of the first hundred. It already had 8 motors, evolution only moved them around
- The ordinary quad won all 20 races, by 1.2 to 6.6 m
- Taking one motor off the winner costs 17 to 84 m, whichever one it is
- 100 random drones with exactly 4 motors: 34 finished, the best did 167 m
- Seeds 2 and 3 ended with 8 motors too, 205.7 m and 209.9 m

## Why it gets stuck

Four motors in an X is lighter and a bit quicker here. To get there from eight, the drone has to lose a motor, and every drone with one motor less is slower than its parent, so it never makes the best 10. That's a local optimum. Only single motors were tried, so it's a conclusion and not a proof.

## What isn't in the simulation

Propellers disturbing each other's air, arms that bend, and the drones flying together (each one flew alone). The first two would probably hurt the 8 arms more.

Motors: T-Motor V2306 V2 KV1950 from the maker's bench table. Propellers: UIUC propeller database, volume 2, for how the push drops with speed. Battery: 6S 1300 mAh. Gusts of 0.8 m/s.

## What's in here

- `flights/fly.cpp` one flight: starts SITL, moves the sticks, does the physics. `flights/evolve.py` the 30 rounds. `flights/after.py` the family line, the 20 races, one motor less, and the four motor test
- `data/` every drone of all rounds of seed 1 with its result, the tracks the video uses, the last round of seeds 2 and 3, and the logs
- `shorts/evo.py` the beach, drones and crabs, `shorts/evo_shots.py` the shots and captions, `shorts/evo_song.py` the song and sounds, `sound/` what it's made with

## Run it

To fly it again, build ArduCopter 4.7.3 for SITL in `~/ardupilot` (or set `SITL` to the program), then:

```
cd flights && g++ -O2 -ffast-math -o fly fly.cpp
python evolve.py 1            # runs/s1, about 15 minutes on 4 cores
python after.py 1 900 line    # then duel, minus, four
```

The start point in `fly.cpp` is ArduPilot's usual test field. The flights in the video started somewhere else, so numbers can move a little.

To draw it:

```
cp -r ../round21_kit ~/k21 && cp -r shorts ~/k21/evo_src && cd ~/k21 && bash setup.sh && . ./env.sh
export EVO_DATA=<this folder>/data SOUND_KIT=<this folder>/sound
$PY evo_src/evo.py make       # about 4 hours on 4 cores
$PY evo_src/versions.py       # joins the five versions
EVO_V=A python $SOUND_KIT/kit.py make evo_src/evo_song.py out out/evo/vA/silent.mp4
```

## What's staged

The beach, the crabs, copies popping out, arms vanishing. The race is two separate flights in one picture, at about half speed.

Sounds: recordings are CC0 (Kenney, sonic-pi-samples), the rest is made in code. Idea for flying like this: [Evolving Drone Morphologies for Agile Flight](https://arxiv.org/abs/2502.01197).

Simulation only.
