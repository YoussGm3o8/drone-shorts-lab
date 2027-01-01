# Same drone, same brick, four spots

One short in five versions, drawn with the [round 21 kit](../round21_kit). Four identical drones on a game show stage, the same 2.3 kg house brick in a different spot on each. Which one crashes?

A drone doesn't care much if the weight is high or low, it cares if it's off to one side. On an arm, the motor above the brick has to lift nearly all of it alone.

ArduCopter 4.7.3 SITL, 6 flights per spot, same take-off, same 2 seconds at full speed, same hard stop:

| Spot | Crashes | Busiest motor at most, in % of its top speed (the flights in the video) |
|---|---|---|
| under it | 0 of 6 | 92 |
| on top | 0 of 6 | 94 |
| on a 1 m rope | 0 of 6 | 95, the brick swings out to 51 degrees |
| under one arm, 25 cm out | 6 of 6 | 100, and the opposite one at its slowest. It tips over about 3 s after the take-off command, before it has climbed |

The rules were written down before the first counted flight: [flights/RULES.md](flights/RULES.md). The printout of all 24 is in [flights/RESULTS.md](flights/RESULTS.md).

By hand: drone and brick weigh 5.05 kg, the four motors can lift 7.68 kg. But with the brick on one arm, its motor needs about 2.15 kg of push just to stay level and can give 1.92.

## Where the numbers come from

- Drone: Holybro X650, 2000 g, 750 g battery, 650 mm from motor to motor, 3.5 kg of cargo allowed ([Holybro](https://docs.holybro.com/drone-development-kit/x650-development-kit/overview))
- Motors: T-Motor MN4014 KV330 with a 15 inch propeller at 22.2 V, 1920 g at full power ([T-Motor](https://www.ligpower.com/product/mn4014-kv330-motor-navigator-type.html))
- Brick: 215 x 102 x 65 mm, 2.3 kg, an ordinary facing brick
- My guesses: how hard the bare drone is to turn, air drag, motors that need 50 ms to follow

ArduCopter was tuned on the drone without a brick and never told about it. Left out: the propeller blowing on the brick under the arm (that would only make it worse), battery sag, bending arms.

## What's in here

- `flights/fly.py` starts SITL and flies one spot, `flights/batch.sh` flies all 24. `flights/lib/brick.py` is the drone with the brick and the rope. They also need the files in [round21_kit/pilot/flight/lib](../round21_kit/pilot/flight/lib) and [round21_kit/lib10](../round21_kit/lib10), both copied into `flights/lib`
- `data/` the flights, about 100 rows a second. Columns: time, position (3, down is plus), quaternion (4), speed (3), turn rates (3), motor speeds (4, turns a second: front right, back left, front left, back right), brick position (3), rope pull in N, broken propellers (4), crash time, contact force
- `shorts/fb.py` the shots, `shorts/stage.py` the stage, `shorts/bk.py` the drone, `shorts/fbwords.py` the words and the motor meter
- `shorts/fb_song.py` is the song and the sounds, `sound/` is what they are made with. `shorts/versions.py` puts the five versions together, `shorts/fbcover.py` draws the covers

## Run it

```
bash shorts/setup_fb.sh ~/fb && cd ~/fb && . ./env.sh
$PY fb.py make              # the shots
$PY versions.py             # the five films with their sound
$PY fbcover.py A 1.2        # a cover
```

About 5 hours on 4 CPU cores.

## What's staged

The game show, the bear, the podiums, and the drones flying one after the other in the same studio. The crash, the motors from above and part of the rope flight are slowed down, and so are the openings of versions D and E. The propellers are drawn turning slower than real ones.

Sounds: recordings are CC0 (Kenney, sonic-pi-samples, VSCO 2 Community Edition), the rest is made in code.

Simulation only. No real drone was flown with a brick.
