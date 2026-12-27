# Round 17: five plane shorts

Can a plane take off from a treadmill, how much wing can it lose, can a paper plane hit a bin 130 m away, how a glider with no engine gets to 510 km/h, and a 2 m wing through a 90 cm door.

Every flight is ArduPlane 4.7.3 (ArduRover for the car) running in SITL. This round the plane itself is a small simulator of my own, `sim/plane17.cpp`, because the stock one can't lose half a wing or roll on a belt. It cuts the plane into strips, works out the lift and drag of each one from its own airspeed, and talks to ArduPilot over the JSON interface. The numbers on screen come from its log. What's drawn or staged around it is listed further down.

| # | Short | What flies it | Short script | Flight | Runs used |
|---|---|---|---|---|---|
| 1 | Treadmill takeoff | TAKEOFF mode, the car on ArduRover MANUAL | `shorts/belt.js` | `flights/fly_belt.py`, `flights/fly_car.py` | b0, b45, bbr, car |
| 2 | Losing the right wing | FBWB | `shorts/saw.js` | `flights/fly_saw.py` | sa, sb |
| 3 | Paper plane and a bin | MANUAL, FBWA, then `flights/lua/paper.lua` | `shorts/paper.js` | `flights/fly_paper.py` | p1, p2, p3, p8 |
| 4 | Dynamic soaring | `flights/lua/ridge.lua` | `shorts/ridge.js` | `flights/fly_ridge.py` | r1 |
| 5 | Barn door on its side | `flights/lua/door.lua` | `shorts/door.js` | `flights/fly_door.py` | d0, k5 |

## What came out

| Short | Result |
|---|---|
| Treadmill | Off the ground after 21.3 m on the runway and 21.4 m on a belt running back at 45 km/h. With the brakes on it goes off the back |
| Wing | At 50 km/h it holds level down to 22% of the right wing and rolls over at 15%. At 97 km/h it holds level with only a stub left |
| Paper plane | Crooked fold: turns away. Held level: 50 m too high over the bin. Steered: in the bin, also when thrown the wrong way |
| Glider | 227 km/h on lap 2, 447 on lap 8, 510 at the peak, 35 g, in 20 m/s of wind |
| Door | 90 cm door, 2 m wing. Level: both wings off. On its side: 66 cm wide, 12 cm left on each side |

## What's in here

- `sim/plane17.cpp` the plane: `sport` (the 2 m plane), `glider` and `paper`. Belt, cut wing, wind behind a ridge and the door frame are all switched on from the flight scripts
- `flights/` starts SITL, flies and leaves `runs/<tag>/`. `lib/p17.py` has the helpers. `flights/export17.py` turns the runs into `data/`
- `data/` the exported tracks (position, attitude and a few channels), so you can render without flying anything
- `shorts/` one file per short: shots, cameras, captions and sound cues, all driven by the track
- `engine/` the three.js renderer from the last rounds. New this time: `w17a.js` (plane, treadmill, car), `w17b.js` (paper plane, city, bin), `w17c.js` (ridge, glider, speed camera), `w17d.js` (barn, bales, hens)
- `music/` one track per short, written in code and cut to the shots

## Run it

Same setup as [round 12](../round12#run-it): Node, Python with `numpy scipy soundfile pillow scikit-image pymavlink`, ffmpeg, fluidsynth, the MuseScore General soundfont and the Inter font.

```
npm install
npx @puppeteer/browsers install chrome-headless-shell@stable --path chrome
. ./env.sh
./tools/bake_textures.sh          # once, slow, writes about 420 MB to engine/tex
./pv.sh door thumb                # one still
./rn.sh door 3                    # the whole short, out/door.mp4
```

To fly them again you need ArduPilot 4.7.3 built for SITL (`ARDUPILOT_DIR`). Then, from this folder:

```
g++ -O2 -o sim/plane17 sim/plane17.cpp
. ./env.sh
python flights/fly_belt.py b0 0 1
python flights/fly_belt.py b45 45 2
python flights/fly_belt.py bbr 45 brake 3
python flights/fly_car.py car 45
python flights/fly_saw.py sa 14 1 .8,.6,.5,.4,.3,.22,.15,0
python flights/fly_saw.py sb 27 2 .8,.6,.5,.4,.3,.22,.15,0
FOLD=-14 python flights/fly_paper.py p1 1 manual 1.5
python flights/fly_paper.py p2 2 fbwa 1.5
SECS=40 python flights/fly_paper.py p3 1 steer 2
SECS=60 Y0=180 python flights/fly_paper.py p8 2 steer 1.5
python flights/fly_ridge.py r1 1 20 80 50 20
DW=.9 XA=30 H=1.7 python flights/fly_door.py d0 1 0 26
DW=.9 XA=36 H=1.6 E0=-.9 KB=.6 YF=2 YP=1 python flights/fly_door.py k5 2 90 26
python flights/export17.py
```

SITL isn't perfectly repeatable, so a new flight can come out a little different from the ones in `data/`.

## What's staged

- **Treadmill:** there's no such treadmill, and the car is drawn twice its size. A bar behind the tail holds the plane still until the throttle goes up. The belt runs at a fixed speed, it doesn't try to match the wheels.
- **Wing:** in the simulator the cut part stops making lift, the plane keeps its weight, and a small stub always stays. The slices popping off are drawn. The last pass is drawn 31 m lower than it was flown.
- **Paper plane:** the city, bridge, traffic and people are drawn. The plane is simulated as 80 cm long, 66 cm of span and 260 g, and drawn 1.3 times that. The bin is drawn 1.7 by 2.7 m, and the plane coming to rest in the paper is drawn too.
- **Glider:** the wind goes from nothing to 20 m/s across a thin clean layer, a real ridge is messier. No compressibility either. The glider has a 3 m span and is drawn 1.6 to 6.5 times bigger.
- **Door:** the part where it tips on its side in front of the door is drawn, not flown. In the crash the simulator takes the wings' lift away at the door, and the flying pieces are drawn. The fast parts are slowed down.

Simulation only. No real plane has flown any of this.
