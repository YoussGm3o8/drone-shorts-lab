# Round 19: helicopter, buggy, tractor, boat, wall plane

Five shorts with no normal plane or multicopter flight in them: a helicopter that falls through its own air, a buggy that jumps toy buses, a tractor that backs up trailers, a boat above a waterfall and a plane that parks on a wall. Same realistic look as rounds 11 to 16.

Everything is flown or driven by real ArduPilot 4.7.3 in SITL, and the numbers on screen come from the logs. The stock simulator doesn't have any of these places or problems, so the physics is my own small Python model plugged into SITL over its JSON interface. What's drawn or staged is listed further down.

| # | Short | ArduPilot feature | Short script | Flight | Physics |
|---|---|---|---|---|---|
| 1 | Full power and still falling, then sideways and out | ArduCopter traditional heli, Loiter | `shorts/settle.js` | `flights/fly_settle.py` | `lib/settle.py` on top of `lib/heli.py` |
| 2 | How many buses can it jump, 10 to 120 | ArduRover Auto, a Lua script that holds the nose with the wheels (`flights/lua/level.lua`) | `shorts/jump.js` | `flights/fly_jump.py` | `lib/buggy.py` |
| 3 | Backing up 1 to 6 trailers | ArduRover, stock reverse in Auto against a Lua script in Guided (`flights/lua/backup.lua`) | `shorts/trailer.js` | `flights/fly_trailer.py` | `lib/train.py` |
| 4 | A boat with no anchor above a waterfall | ArduRover boat, Loiter, `LOIT_RADIUS` | `shorts/falls.js` | `flights/fly_falls.py` | `lib/falls.py` |
| 5 | A plane parks on a wall | ArduPlane Auto, a forward rangefinder, a Lua script (`flights/lua/perch.lua`) | `shorts/wall.js` | `flights/fly_perch.py` | `lib/perch.py` |

## What came out

- **Helicopter:** straight down at 100% power it falls at 13 to 16 km/h and hits at 17. The same fall with the stick pushed sideways climbs out. Coming down just as fast while moving forward takes 38% power
- **Buggy:** the stock run over 10 buses lands on its tail. With the script it lands flat on 10, 40 and 100, taking off at 35, 49 and 74 km/h. With 120 buses the wheels are already at top speed and it lands on number 101
- **Tractor:** stock ArduRover jackknifes with one trailer. The script parks 1 to 5 trailers 21, 38, 45, 20 and 7 cm off the middle of the door, and folds with 6
- **Boat:** tops out at 10.6 km/h. Holds inside about 3.5 m until the river gets that fast, and goes over at 14 km/h
- **Wall plane:** pulling up 4.5 m from the wall hits it at 36 km/h, 18 m never gets there, 8 m touches at 15 km/h and stays. It leaves straight up and over the roof

## What's in here

- `flights/` starts SITL, flies and leaves `runs/<tag>/flight.BIN` and `phys.npy`
- `lib/phys.py` is the rigid body and the lock step JSON link to SITL. The other files in `lib/` are the vehicles
- `data/` the exported tracks, so you can render without flying anything
- `shorts/` one file per short: shots, cameras, captions and sound cues, all driven by the track
- `engine/` the three.js renderer. The new things of this round: `w19.js` rotor smoke, `w19b.js` buggy, ramp and buses, `w19c.js` tractor, trailers and barn, `w19d.js` river, waterfall and work boat, `w19e.js` brick house, foam plane with feet, parking ticket
- `music/` one track per short, written in code and cut to the shots
- `tools/` export a run, make the textures, mix and encode

## Run it

Needs Node, Python with `numpy scipy soundfile pillow scikit-image pymavlink`, ffmpeg, fluidsynth, the MuseScore General soundfont (`SF2` if yours isn't in `/usr/share/sounds/sf3`), and the Inter font.

```
npm install
npx @puppeteer/browsers install chrome-headless-shell@stable --path chrome
. ./env.sh
./tools/bake_textures.sh          # once, slow, writes about 800 MB to engine/tex
./pv.sh wall hook_2,feet_2        # two stills
./rn.sh wall 3                    # the whole short, out/wall.mp4. Run it again to go on after a stop
```

No GPU needed, but it's slow without one: about 45 minutes per short on 4 CPU cores.

To fly them again you need ArduPilot 4.7.3 built for SITL (`ARDUPILOT_DIR`):

```
python flights/fly_settle.py sdn 1 60 down          # tag, instance, height, down, side or fwd
python flights/fly_jump.py j100 2 100 21 1          # tag, instance, buses, speed m/s, script on
python flights/fly_trailer.py tr5 3 5 script        # tag, instance, trailers, stock or script
RAD=3.5 python flights/fly_falls.py fh 4 hold .8 1.4 1.8 2 2.2 2.4 2.6 2.8
python flights/fly_perch.py w8 5 8 6                # tag, instance, pull up at (m), seconds to stay
```

`tools/exphys.py` turns `phys.npy` into a track.

## What's staged

- **Helicopter:** rotor, inflow and engine are my model. The average inflow in the vortex ring is a textbook curve (Leishman), the extra part on top is tuned by me, and the engine is small on purpose. The smoke comes from a simple flow model, it isn't a fluid simulation. Dust, broken bits and the teddy are drawn.
- **Buggy:** car, springs, tyres and ramp are my model, the buses are fixed bumps in it. The buses that fly off when it lands on number 101 are animated by hand. Only 10, 40, 100 and 120 were run.
- **Tractor:** wheels roll and never slide. The hitch angles reach ArduPilot as rangefinder readings with some noise. A folded trailer just stops at 68 degrees. Barn, sheep and teddy are drawn.
- **Boat:** river, waterfall and hull are a simple model, the water speeds up near the edge. Going over the edge and the pool below are from the same log. Foam, spray, rocks, trees and duck are drawn.
- **Wall plane:** wing at every angle, propeller wash on the tail, four sprung feet with hooks that hold up to a set force. The broken plane, house, teddy and parking ticket are drawn. People have done this for real, for example the S-MAD plane from the University of Sherbrooke.
- **All of them:** some parts are sped up or slowed down.

Simulation only. No real vehicle has done any of this.
