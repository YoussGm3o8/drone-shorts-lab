# One drone flying over another

One short in five versions, drawn with the [round 21 kit](../round21_kit). A drone stays up by throwing air down, so the one underneath is the one in trouble. How much depends on how fast that air is, more than on how heavy the top drone is.

Two ArduCopters (4.7.3 SITL, JSON link, in lock step at 400 Hz) in one physics world. The lower one is my 249 g quad, holding 3 m in GUIDED. The other one slides in over it at 2 m/s and stops right above.

| On top | Weight | Gap | Fastest air on the lower one | Lower one goes down | After that |
|---|---|---|---|---|---|
| f1, the same drone | 249 g | 1.5 m | 13 km/h | 11 cm | back within 1 cm in about 5 s |
| f2, 6x heavier | 1.5 kg | 1.5 m | 22 km/h | 22 cm | back within 1 cm |
| f3, 25x heavier | 6.3 kg | 1.5 m | 23 km/h | 26 cm | about 5 cm low |
| b1 to b4, 370x heavier | 92 kg | 3 m | 35 km/h | 2.4, 2.2, 2.1, 2.4 m | full power, never gets back up while the big one is there |

b1 to b4 are the same flight with different turbulence. The video uses f1, f2, f3 and b4. In b4, from 5 to 9 s after the big one starts moving in, ArduPilot's own log says throttle out 1.0 the whole time. The motors average 212 turns a second and at least one is always between 213 and 223, its top speed. The top drone in f1 moves 2 cm.

**It never hits the ground.** It stops 0.6 to 0.9 m up. The air has to turn sideways there, so it stops pushing down, and the little drone sits on that cushion until the big one leaves. Then it climbs back to 3 m by itself.

## What is mine, not ArduPilot's

ArduPilot's simulator has nothing for the air between two drones. `flights/lib/pair.py` adds it:

- **Air under a drone:** the jet formulas from [Bauersfeld and others, 2024](https://arxiv.org/abs/2403.13321), measured under six drones from 0.23 to 6.3 kg. They fitted them from 2.5 motor distances down. Closer than that I hold the value.
- **What it does to a propeller:** air already coming down gives less lift at the same motor speed (momentum and blade element theory). It also pushes on the body.
- **Turbulence:** 25% of the local speed, the usual number for the middle of a round jet (Pope, Turbulent Flows).
- **The top one** loses 10% lift at 4 arm lengths and less further away, from [measurements on two small drones](https://arxiv.org/abs/2507.09463).
- **Near the ground** the jet stops below 1.2 half widths and leaves sideways, so that as much air goes out as comes in.

## How far to trust it

- The two small drones above were also my check. Close by my numbers match what they measured. Far away (19 arm lengths) mine takes about 17% of the lift, they measured 2 to 5%. So the 11 cm may be too much.
- Under a real 8 propeller farm drone [people measured](https://www.scielo.br/j/eagri/a/sLm37RWnMVd44PtJh3b9rRD/?lang=en) 9.2, 7.8, 7.0 and 6.5 m/s at 0.5, 0.9, 1.3 and 1.7 m. Mine gives 6.7 to 8.7 there.
- 92 kg is far beyond the heaviest drone those formulas were measured on (6.3 kg), so the last flight is a calculation, not a test. With 10% weaker air the little one still goes down 1.6 m. With 20% weaker air it goes down 0.9 m and holds.
- The farm drone is one with 4 big propellers of 1.37 m, 2.2 m between opposite motors.

## What's in here

- `flights/fly.py` flies one case from `flights/cases.json` with two ArduCopters at once, `flights/run.sh` flies several. `flights/lib/pair.py` is the world with both drones and the air between them, the rest of `flights/lib/` starts and talks to SITL
- `flights/summ.py` prints the table above, `flights/look2.py` one flight step by step, `flights/static.py` compares the air with the paper on two small drones, `flights/export.py` writes the logs the video uses, `flights/logs/` is what each flight said
- `data/` the four flights in the video, and `pile.npz` from the [grapes](../grapes) short for the bear
- `shorts/dw.py` the shots, `shorts/dk.py` the four drones, the park, the pile and the leaves, `shorts/gk.py` the bear, `shorts/leafsim.py` moves every leaf with the same air, `shorts/dwwords.py` the words, arrows and counters
- `shorts/dw_song.py` is the song and the sounds, `sound/` is what they are made with. `shorts/versions.py` puts the five versions together, `shorts/dwcover.py` draws the covers

## Run it

Flights (ArduPilot 4.7.3 built for SITL, its folder in `ARDUPILOT_DIR`):

```
cd flights && mkdir -p runs && bash run.sh f1:0 f2:2
python3 summ.py f1 f2
```

Video:

```
cp -r ../round21_kit ~/dw && cp shorts/*.py ~/dw && cp -r data sound ~/dw && cd ~/dw
bash setup.sh && . ./env.sh
$PY leafsim.py f1 f2 f3 b4 e w
$PY dw.py make
SOUND_KIT=~/dw/sound $PY versions.py ABCDE
```

About 7 hours on 4 CPU cores.

## What's staged

The park, the bear, the rake, the leaf pile and how many leaves fall. The propellers are drawn slower than they turn.

Sounds: the band is the MuseScore General sound bank (MIT licence), other recordings are CC0 (Kenney, sonic-pi-samples, VSCO 2), the rest is made in code. The motors follow the logged motor speeds.

Simulation only. Don't fly under other people's drones.
