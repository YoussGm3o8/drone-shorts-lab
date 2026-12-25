# Round 12: ten more ArduPilot demos

Ten shorts in the realistic look of round 11: Mars, one motor, a dead engine over the sea, a plane going backwards, a drone landing on a plane, an antenna that never stops staring, a drone on a cable, a dancing AutoTune, a 1 km race and a search for a lost hiker.

Every flight is a real ArduPilot 4.7.3 SITL run, and the numbers on screen come from its log. What's drawn or staged around it is listed further down.

| # | Short | ArduPilot feature and credit | Short script | Flight |
|---|---|---|---|---|
| 1 | Can ArduPilot fly on Mars? | `GRAVITY_MSS` changed to 3.71, tune by [ArduMorph](https://github.com/YoussGm3o8/ArduMorph) | `shorts/mars.js` | `flights/fly_mars.py` |
| 2 | 4, 3, 2 and 1 motors on the same course | Quad, tricopter, bicopter and singlecopter frames, tunes by ArduMorph | `shorts/fewest.js` | `flights/fly_fewest.py` |
| 3 | Engine out over the sea | `Q_ASSIST_SPEED`, quadplane support by Andrew Tridgell and the ArduPilot developers | `shorts/engineout.js` | `flights/fly_engineout.py` |
| 4 | A drone lands on a flying plane | GUIDED position, velocity and acceleration targets. Inspired by [Andrew Tridgell's quadplane ship landing talk](https://www.youtube.com/watch?v=NY5wKlkeJAs) (DevCon 2022) | `shorts/deck.js` | `flights/fly_deck.py` |
| 5 | The antenna that stares | AntennaTracker | `shorts/tracker.js` | `flights/fly_tracker.py` |
| 6 | How high until the cable wins? | The tether model in SITL (`SIM_TETH_*`) | `shorts/tether.js` | `flights/fly_tether.py` |
| 7 | My plane flies backwards | `MIN_GROUNDSPEED` | `shorts/backwards.js` | `flights/fly_backwards.py` |
| 8 | My drone won't stop dancing | AutoTune by Leonard Hall, made into a library by Andrew Tridgell | `shorts/autotune.js` | `flights/fly_autotune.py` |
| 9 | 1 km race: drone, VTOL, plane | AUTO missions | `shorts/race.js` | `flights/fly_race.py` |
| 10 | Snow search | `DO_SET_ROI_LOCATION`, `DO_REPOSITION`. Inspired by [Alexander Sandström's Remote Aero search and rescue talk](https://www.youtube.com/watch?v=lZ-ApcHNWn8) (DevCon 2024) | `shorts/search.js` | `flights/fly_search.py` |

## What's in here

- `flights/` starts SITL, flies and leaves `runs/<tag>/flight.BIN`. `lib/sim.py` has the helpers, on top of round 9's `lib9`
- `data/` the exported tracks (50 Hz position, attitude and a few log channels), so you can render without flying anything
- `shorts/` one file per short: shots, cameras, captions and sound cues, all driven by the track
- `engine/` the three.js renderer. `kit.js` ties it together, `craft.js` and `craft2.js` are the aircraft, `field.js` and `garden.js` the airfield, `gcs.js` the HUD, plots and captions. The `w12*.js` files are the new things of this round: sea, wind turbines, antenna, cable reel, 1 to 3 motor drones, landing deck, Mars, snow
- `music/` one track per short, written in code and cut to the shots. `lib10/music.py` and `lib10/sfx.py` do the sound
- `tools/` export a run, make the textures, mix and encode

## Run it

Needs Node, Python with `numpy scipy soundfile pillow scikit-image pymavlink`, ffmpeg, fluidsynth, the MuseScore General soundfont (`SF2` if yours isn't in `/usr/share/sounds/sf3`), and the Inter font.

```
npm install
npx @puppeteer/browsers install chrome-headless-shell@stable --path chrome
. ./env.sh
./tools/bake_textures.sh          # once, slow, writes about 420 MB to engine/tex
./pv.sh autotune hook1,climb1     # two stills
./rn.sh autotune 3                # the whole short, out/autotune.mp4
```

No GPU needed, but it's slow without one: over an hour per short on 4 CPU cores.

To fly them again you need ArduPilot 4.7.3 built for SITL (`ARDUPILOT_DIR`). `python flights/fly_race.py quad`, then `python tools/export.py <tag>`. Three are special:

- **Mars:** build a second ArduCopter with `GRAVITY_MSS` set to `3.71f` in `libraries/AP_Math/definitions.h`, then `BIN=<that arducopter> ./amrun.sh flights/fly_mars.py mars`. `earth` and `stock` run the normal one
- **Fewest motors:** `./amrun.sh flights/fly_fewest.py quad10 tricopter bicopter single`, with an ArduMorph clone in `ARDUMORPH`
- **Tracker:** apply `flights/fast_tracker_head.patch` first. The stock simulated head is too slow for a 40 m pass

## What's staged

- **Mars:** the rover, rocks, landscape and dust. The small drone at the start is a separate run. The simulator still gives a GPS position, there's none on Mars. NASA's Ingenuity flew there with its own software, not ArduPilot.
- **Fewest motors:** four flights side by side. Servo and fin angles are drawn 2.2x bigger. The brick is a joke.
- **Engine out:** the splash and everything after it touches the water, the sea and the coast.
- **Landing on a plane:** SITL doesn't simulate the contact. The drone holds its height just over the plate, and the last few centimetres and the tilt are drawn onto the deck. Two separate logs, lined up in time.
- **Tracker:** the beam is drawn 45 degrees wide, a typical number for a small yagi. No radio signal is simulated. The overhead pass is the first thing in the flight and shown last.
- **Cable:** SITL gives the cable's length and pull. How it looks and falls is drawn.
- **Backwards:** turbines, windsock and airfield. Airspeed and wind are the simulator's own values at the plane.
- **AutoTune:** played at about 2x, with small speed changes between kicks so they land on the beat (`tools/kicks.py` finds the kicks). The old and new drones are two moments of one flight.
- **Race:** three flights lined up on the start signal. Stock simulator models with the speed limits turned up, not three aircraft with the same motor and battery.
- **Snow search:** no AI vision. The script knows where the two targets are and calls them out within 34 m. The valley, trees, snowman, hiker and camera picture are drawn, the flight is over flat ground.
- **All of them:** the aircraft are often drawn bigger than life so you can see them on a phone, and some parts are sped up or slowed down.

Simulation only. No real vehicle has flown any of this, or an ArduMorph tune.
