# Round 15: rocket, goalkeeper, boat, helicopter, sub

Five shorts with no plane and no multicopter in them: a rocket that belly flops, a rover in a football goal, a boat that parks itself, a helicopter that loses its tail rotor and an underwater robot that fits through anything. Same realistic look as rounds 11, 12 and 14.

Everything is flown or driven by real ArduPilot 4.7.3 in SITL, and the numbers on screen come from the logs. For four of the five the stock simulator doesn't have the vehicle (or the football), so the physics is my own small Python model plugged into SITL over its JSON interface. What's drawn or staged is listed further down.

| # | Short | ArduPilot feature | Short script | Flight | Physics |
|---|---|---|---|---|---|
| 1 | Belly flop rocket, flips at 40, 20, 17 and 15 m | ArduCopter Single frame, Guided, a Lua script for the flight plan and the flaps (`flights/lua/rocket.lua`) | `shorts/rocket.js` | `flights/fly_rocket.py` | `lib/rocket.py` |
| 2 | Robot goalkeeper, 30 to 130 km/h | ArduRover mecanum frame (`FRAME_TYPE 2`), Manual | `shorts/goalie.js` | `flights/fly_goalie.py` | `lib/goalie.py` |
| 3 | Boat that docks itself | ArduRover Dock mode, `DOCK_HDG_CORR_EN`, `LANDING_TARGET` | `shorts/dock.js` | `flights/fly_dock.py` | `lib/boat.py` |
| 4 | Helicopter without a tail rotor, engine on and off | ArduCopter traditional heli, Loiter and Stabilize | `shorts/notail.js` | `flights/fly_notail.py` | `lib/heli.py` |
| 5 | Six holes and a corkscrew | ArduSub `vectored_6dof` frame (`FRAME_CONFIG 2`), Acro | `shorts/sub6.js` | `flights/fly_sub6.py`, `lib/course.py` | stock SITL |

## What came out

- **Rocket:** falls at 50 km/h on its belly. Flips at 39.9 m and 20.0 m land and stay up. 16.9 m hits at 4.7 m/s, 15.0 m at 7.5 m/s
- **Goalkeeper:** saves everything up to 90 km/h, lets in a 65 km/h curler, saves it (both ways) once the ball tracker fits a curve, and runs out of wheel speed at 110 and 130
- **Boat:** with `DOCK_HDG_CORR_EN 0` it ends up on the wrong side of the pier. With 1 it stops 3 cm off centre, and 4 cm off with 0.3 m/s of sideways current. The berth is 1.7 m wide, the boat 1.1
- **Helicopter:** 4.5 kg, 1.56 m rotor. Engine on, it spins at about 900 deg/s, tips over and hits at 71 km/h. Engine off after 2 s, it touches down at 8 km/h from 40 m and at 7 km/h from 9 m
- **Sub:** 0.5 to 2 cm off the line at the holes. `python tools/clear6.py` works out how much room each hole needs from the log: 1.9 to 4.8 cm, and the holes have 6. The corkscrew needs 10.8 and has 15

## What's in here

- `flights/` starts SITL, flies and leaves `runs/<tag>/flight.BIN`, plus `phys.npy` when the physics is mine
- `lib/phys.py` is the rigid body and the lock step JSON link to SITL. The other files in `lib/` are the vehicles
- `data/` the exported tracks, so you can render without flying anything
- `shorts/` one file per short: shots, cameras, captions and sound cues, all driven by the track
- `engine/` the three.js renderer. The new things of this round: `w15a.js` court, goalkeeper and ball cannon, `w15b.js` marina, boat, yacht and water, `w15c.js` rocket, flame and pad, `w15d.js` helicopter, `w15e.js` pool, underwater light, sub, holes and pufferfish
- `music/` one track per short, written in code and cut to the shots
- `tools/` export a run, make the textures, mix and encode

## Run it

Needs Node, Python with `numpy scipy soundfile pillow scikit-image pymavlink`, ffmpeg, fluidsynth, the MuseScore General soundfont (`SF2` if yours isn't in `/usr/share/sounds/sf3`), and the Inter font.

```
npm install
npx @puppeteer/browsers install chrome-headless-shell@stable --path chrome
. ./env.sh
./tools/bake_textures.sh          # once, slow, writes about 800 MB to engine/tex
./pv.sh sub6 hook_2,stuck_3       # two stills
./rn.sh sub6 3                    # the whole short, out/sub6.mp4
```

No GPU needed, but it's slow without one: over an hour per short on 4 CPU cores.

To fly them again you need ArduPilot 4.7.3 built for SITL (`ARDUPILOT_DIR`):

```
python flights/fly_rocket.py rk20 20                # tag, flip height
python flights/fly_goalie.py goal0
python flights/fly_dock.py dockB 1 0 0              # tag, heading correction, current m/s, instance
python flights/fly_notail.py ntc 0 40 cut 2         # tag, instance, height, keep or cut the engine, after how long
python flights/fly_sub6.py sub6b 0
```

`tools/exphys.py` turns `phys.npy` into a track, `tools/export.py` does it from the flight log (the sub).

## What's staged

- **Rocket:** flame, dust, debris, snapped legs, pad and paint. The engine idles during the fall, it isn't fully off. The four side by side are four separate logs moved apart. The crashed ones in the last shot are put next to the standing one. SpaceX's Starship does this manoeuvre for real, with its own software.
- **Goalkeeper:** robot, wheel grip and ball flight are my model, spin included. The tracker gets the ball position from the simulator with a bit of noise, there's no camera picture. After the fix it fits a parabola and also uses more points (30 instead of 14). Court, cannon, net and gloves are drawn.
- **Boat:** hull, current and bumps are my model. The tag is seen by a simulated camera (angle and distance with noise, 25 times a second, 50 degrees either side). The current fades out inside the berth. With current it brushes the yacht side once. Marina, yacht, water and duck are drawn.
- **Helicopter:** rotor speed, inflow, clutch and engine are my model. With the engine off a script moves the collective like a pilot, ArduPilot keeps it level. Sparks, bent boom, broken glass, debris and the teddy are drawn, and so is the tail rotor that drops in at the end.
- **Sub:** boards, tunnel, pool, cable, bubbles and pufferfish aren't in the simulator, the clearance is worked out from the logged path. The pilot script steers on the simulator's true position, like cameras around a pool. On ArduSub's own estimate it was up to 23 cm off.
- **All of them:** some parts are sped up or slowed down.

Simulation only. No real vehicle has done any of this.
