# How many FPS does a drone need?

One short in five versions, drawn with the [round 21 kit](../round21_kit). A 249 g drone hovers in a bedroom while its flight controller is only allowed to look a few times a second. Same drone, same settings, only the number changes.

"FPS" here is how many times a second the control side of ArduCopter runs: flight mode, tilt and rate control, motor output. Between two looks the motors keep the last command. Sensors and the position estimate stay at the normal 400. `flights/brain_rate.patch` adds the setting to ArduCopter 4.7.3, and channel 8 picks the number.

Hovering at 1.1 m, number lowered in the hover, 20 flights each:

| FPS | still flying |
|---|---|
| 2, 5, 8, 10 | 0 of 20 |
| 11 | 1 of 20 |
| 12 | 19 of 20, leaning 18 to 70 degrees |
| 13 | 20 of 20, leaning 1.3 to 2 degrees |
| 14, 15, 20, 30, 400 | 20 of 20 |

A tennis ball at 3 m/s, 48 throws each (different directions and seeds):

| FPS | stayed up |
|---|---|
| 13 | 30 of 48 |
| 15 | 30 of 48 |
| 20 | 36 of 48 |
| 25, 26 | 47 of 48 |
| 27 | 48 of 48 |
| 28 | 47 of 48 |
| 29 | 48 of 48 |
| 30 | 48 of 48, and 144 of 144 with more seeds |
| 40, 60, 100, 400 | 48 of 48 |

How far this holds:
- It depends on the height. Hovering at .73 m the 30 stayed up in 45 of 48, at .88 m in 46 of 48, because there is less room to recover. 400 took 48 and 47.
- It depends on the tune. A softer one hovers from 9 to 11, a sharper one from 15.
- Running the whole flight controller loop at 50 with its own setting gives the same result as my 50.
- At 13 the ball sends it to the floor, and in the simulator it then bounces and climbs back up. The video cuts before that.
- 13 sometimes takes the ball (30 of 48). The film shows one of the throws it doesn't.

`flights/RULES.md` is what I decided would count, written before the big runs. `flights/counts/` is what the runs printed.

The idea was "about 50". The flights said 13 and 30, so the script changed.

## What's in here

- `flights/fps.cpp` is the drone, the room and the ball, talking to ArduCopter's simulator. `sweep.py` flies many at once, `big.py` makes the two tables, `film_flights.py` saves the flights the video shows, `other_checks.py` is the first look at ball speeds
- `data/flights.npz` the flights in the video: time, place, lean, speed, propellers, ball
- `shorts/fps.py` the shots, `shorts/fd.py` the bedroom, `shorts/fk.py` the drone, `shorts/gk.py` the bear
- `shorts/region.py` is new: when the camera stands still it draws the room once, and then only the boxes where something moves. About three times faster
- `shorts/fps_song.py` the song and the sounds. `shorts/edit.py` adds the number, the words and the hits, and puts the five versions together. `edit.py cover` saves the covers

## Run it

Flights, with ArduCopter 4.7.3 built for SITL after `git apply brain_rate.patch` and the binary at `~/fps/arducopter`:

```
g++ -O2 -std=c++17 flights/fps.cpp -o ~/fps/fps
python3 flights/big.py hover
python3 flights/big.py ball 3 13,30,0
```

Drawing:

```
cp -r ../round21_kit ~/fpsfilm && cp shorts/*.py ~/fpsfilm && mkdir -p ~/fpsfilm/data && cp data/*.npz ../flipprop/data/pile.npz ~/fpsfilm/data
cp -r ../flipprop/sound ~/fpsfilm/sound && cd ~/fpsfilm && bash setup.sh && . ./env.sh && export SOUND_KIT=~/fpsfilm/sound
$PY fps.py make --keep
$PY edit.py ABCDE && $PY edit.py cover
```

## What's staged

The bear, the room and the throw of its arm. The two drones side by side are two separate flights put in one picture. The drone's own view in version E is turned toward the bear. Slow motion is marked.

Sounds: recordings are CC0 (Kenney), the song is made in code.

Simulation only. Don't lower this on a real drone.
